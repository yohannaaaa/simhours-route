"""Harbor agent: Harbor's built-in Pi agent plus the pi-route extension.

Use with:
  harbor run ... --agent-import-path harbor_route.agent:RoutedPi \
     -m <provider/model> --ak route_mode=pin-a|pin-b|route|off

What it adds to Harbor's Pi agent, inside the task container only:
  1. Pi settings.json with patient retries (free tiers answer 429 with retry-after ~20-60 s).
  2. The router extension (router/index.ts) and its policy, loaded with --extension.
  3. route_mode written into the uploaded policy, so A, B and Best use the same code path.
No API key is written anywhere: keys reach the container only as environment
variables passed with --ae, and Pi reads them from the environment.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import Field

from harbor.agents.installed.pi import Pi, PiOptions

REPO = Path(__file__).resolve().parent.parent
ROUTER_DIR = REPO / "router"
REMOTE_DIR = "/tmp/pi-route"

PI_SETTINGS = {
    "retry": {
        "enabled": True,
        "maxRetries": 10,
        "baseDelayMs": 15000,
        "maxAgentDelayMs": 60000,
        "provider": {"maxRetries": 0, "maxRetryDelayMs": 60000},
    }
}


class RoutedPiOptions(PiOptions):
    route_mode: str = Field(default="route", description="off | pin-a | pin-b | route")
    policy_path: str | None = Field(default=None, description="Local policy.json to upload")


class RoutedPi(Pi):
    options_model = RoutedPiOptions
    options: RoutedPiOptions

    async def _upload(self, environment, content: str, name: str) -> str:
        remote = f"{REMOTE_DIR}/{name}"
        await self._upload_config_text(
            environment, content=content, remote_path=remote, filename=name
        )
        return remote

    async def run(self, instruction, environment, context) -> None:
        mode = self.options.route_mode
        if mode not in {"off", "pin-a", "pin-b", "route"}:
            raise ValueError(f"route_mode must be off, pin-a, pin-b or route; got {mode}")

        await self.exec_as_agent(environment, command=f"mkdir -p {REMOTE_DIR}")

        # 1. Patient retries, in both places Pi may read settings from.
        settings = json.dumps(PI_SETTINGS, indent=2) + "\n"
        remote_settings = await self._upload(environment, settings, "settings.json")
        await self.exec_as_agent(
            environment,
            command=(
                "for d in ~/.pi/agent /tmp/harbor-pi-agent; do "
                f"mkdir -p $d && cp {remote_settings} $d/settings.json; done"
            ),
        )

        # 2 + 3. The extension and its policy, with this run's mode baked in.
        policy_file = Path(self.options.policy_path) if self.options.policy_path else ROUTER_DIR / "policy.json"
        policy = json.loads(policy_file.read_text())
        policy["mode"] = mode
        policy["traceDir"] = str(self.environment_logs_dir / "route")
        await self._upload(environment, json.dumps(policy, indent=2) + "\n", "policy.json")
        self._route_ext = await self._upload(
            environment, (ROUTER_DIR / "index.ts").read_text(), "index.ts"
        )
        await self.exec_as_agent(environment, command=f"chmod 644 {REMOTE_DIR}/*")

        await super().run(instruction, environment, context)

    def build_cli_flags(self) -> str:
        flags = super().build_cli_flags()
        ext = getattr(self, "_route_ext", None)
        if ext and self.options.route_mode != "off":
            flags = f"{flags} --extension {ext}".strip()
        return flags
