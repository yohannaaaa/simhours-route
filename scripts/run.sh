#!/usr/bin/env bash
# Run one configuration on held-out tasks through Harbor.
#   scripts/run.sh A|B|best [task ...]       (default: all five from HELDOUT.md)
# Env: PAR = tasks run at the same time (default 2).
# Needs GEMINI_API_KEY and/or OPENROUTER_API_KEY exported in this shell.
# Keys reach the task container only as environment variables (--ae); never written to the repo.
set -u
cd "$(dirname "$0")/.."
CONFIG="${1:?usage: scripts/run.sh A|B|best [task ...]}"; shift
TASKS=("$@")
if [ ${#TASKS[@]} -eq 0 ]; then
  TASKS=(copier-org__copier-2646 nesquena__hermes-webui-330_interface
         pyinfra-dev__pyinfra-1679_interface olofk__fusesoc-776_interface
         sigma67__ytmusicapi-909_interface)
fi
PAR="${PAR:-2}"

case "$CONFIG" in
  A)    MODEL=google/gemini-3.5-flash-lite;                  MODE=pin-a; TURNS=40 ;;
  B)    MODEL=openrouter/nvidia/nemotron-3.5-lightning:free; MODE=pin-b; TURNS=6 ;;
  best) MODEL=openrouter/nvidia/nemotron-3.5-lightning:free; MODE=route; TURNS=40 ;;
  *) echo "config must be A, B or best"; exit 1 ;;
esac

ENVARGS=()
[ -n "${GEMINI_API_KEY:-}" ] && ENVARGS+=(--ae "GEMINI_API_KEY=$GEMINI_API_KEY")
[ -n "${OPENROUTER_API_KEY:-}" ] && ENVARGS+=(--ae "OPENROUTER_API_KEY=$OPENROUTER_API_KEY")

export DOCKER_BUILDKIT=0 COMPOSE_BAKE=false PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
mkdir -p logs

# Infrastructure failures that happen BEFORE Pi sends any model request
# (Docker check, installing node/nvm/Pi in the container). Safe to retry: no quota used.
INFRA='FileExistsError: Job directory|ApiConnectionError|nodename nor servname|Docker daemon is not running|AgentSetupTimeoutError|NetworkConnectionError|Failed to clone nvm|nodejs.org/dist|failed to authorize|DeadlineExceeded'

run_one() {
  local t=$1 log="logs/$CONFIG-$1.txt"
  for try in 1 2 3 4 5; do
    echo "$(date '+%H:%M:%S') start $CONFIG $t (try $try)"
    harbor run -d swe-rebench/swe-rebench-leaderboard \
      -a harbor_route.agent:RoutedPi -m "$MODEL" \
      --ak route_mode=$MODE --ak max_turns=$TURNS --ak reasoning_effort=medium --ak version=1.9.1 \
      --agent-setup-timeout-multiplier 3 \
      "${ENVARGS[@]}" -t "swe-rebench/$t" -n 1 > "$log" 2>&1
    if grep -qE "$INFRA" "$log"; then
      echo "$(date '+%H:%M:%S') infra failure before any model call for $CONFIG $t, retrying"; sleep 30
    else
      echo "$(date '+%H:%M:%S') done $CONFIG $t: $(grep -oE 'Mean: [0-9.]+' "$log" | tail -1)"; return
    fi
  done
  echo "$(date '+%H:%M:%S') GAVE UP on $CONFIG $t (infra)"
}

i=0
for t in "${TASKS[@]}"; do
  run_one "$t" &
  i=$((i+1))
  if [ $((i % PAR)) -eq 0 ]; then wait; else sleep 20; fi
done
wait
echo "$(date '+%H:%M:%S') all $CONFIG runs finished"
