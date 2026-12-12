# simhours-route: a routed harness for the Pi coding agent

TRP2 Week 1 final. A Pi extension that routes each turn between a strong model (A) and a
cheap one (B) and logs every decision, plus the Harbor wrapper that runs it on SWE-rebench.

| File | What it is |
|---|---|
| `router/index.ts` | The Pi extension (pi-route): routing, pacing, 429/503/413 handling, thought-signature patch, `/route` command, JSONL trace, cost receipt, off switch |
| `router/policy.json` | Models, dated prices, budgets, step-up / step-down rules |
| `harbor_route/agent.py` | Harbor agent = Harbor's Pi agent + this extension, its policy and retry settings |
| `scripts/run.sh` | Run Config `A`, `B` or `best` on the held-out tasks |
| `scripts/results.py` | Build `results/` and copy each run's evidence into `evidence/runs/` |
| `DESIGN.md` | Architecture: one diagram, one page |
| `POLICY.md` | Which model answers and why; prices, gaps and limits |
| `RESULTS.md` | A vs B vs Best on the five held-out tasks |
| `KNOWN_GAPS.md` | What this does not show |
| `HELDOUT.md` | The five held-out task IDs, as posted |
| `runs/` | Harbor output per config and task: test result, Pi session with reported usage, receipt |
| `traces/` | One JSONL decision record stream per Best run |
| `FAILURES.md`, `CLAIMS.md`, `MEMO.md` | Plugin failures vs predictions (Brier), claims with evidence, one-page memo |
| `evidence/` | Smoke tests and the full per-run evidence copied by `scripts/results.py` |
| `interim/`, `PREDICTIONS.md`, `README-interim.md` | The Wednesday interim (Sim Hours world) |

## Versions and install

- **Pi** `@earendil-works/pi-coding-agent` **1.9.1** (pinned with `--ak version=1.9.1`)
- **Harbor** **0.28.0**; agent adapter: Harbor's built-in `pi` agent, subclassed as
  `harbor_route.agent:RoutedPi` (uploads the plugin, its policy and Pi retry settings)

Install the plugin into the pinned Pi (inside a container, never where your keys live):
```bash
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.9.1 && mkdir -p ~/.pi/agent/extensions && cp router/index.ts router/policy.json ~/.pi/agent/extensions/
```
Run a configuration through Harbor on a list of task ids:
```bash
scripts/run.sh best copier-org__copier-2646 olofk__fusesoc-776_interface   # or A, B; no ids = all of HELDOUT.md
```

## Credit

Written by me with an AI assistant (Claude). Nothing forked. The idea of a virtual-model
router comes from Pi's `jev-router.ts` extension example and pi-jev-router (MIT), which I read
but did not copy. The Harbor adapter subclasses Harbor's own `Pi` agent (`harbor/agents/installed/pi.py`).

## Configurations

| Config | Model | Router mode | Turn cap |
|---|---|---|---|
| A | `google/gemini-3.5-flash-lite` | `pin-a` | 40 |
| B | `openrouter/nvidia/nemotron-3.5-lightning:free` | `pin-b` | 6 |
| Best | starts on B, routes per POLICY.md | `route` | 40 |

All three use the same extension, pacing and retry settings; only routing differs.

## Run it

Needs Docker Desktop, Harbor 0.28 (`uv tool install harbor`), a Gemini API key and an
OpenRouter key. Keys go in your shell only:

```bash
export GEMINI_API_KEY=...        # never commit
export OPENROUTER_API_KEY=...    # never commit
scripts/run.sh A                 # all five held-out tasks; PAR=2 at a time by default
scripts/run.sh B
scripts/run.sh best
python3 scripts/results.py      # tables in results/, evidence in evidence/runs/
```

Interactive Pi with the router:

```bash
pi --extension router/index.ts --provider openrouter --model nvidia/nemotron-3.5-lightning:free
/route          # status
/route a | b    # force a model
/route off|on   # stop or resume automatic routing
```

`route_mode=off` (or `"mode": "off"` in policy.json) disables the extension completely.

## Cost

Actual spend: **$0** (free tiers only). Reference spend (tokens × published price, prices
dated in `router/policy.json`) is reported per run in each `route-receipt.json` and summed
in RESULTS.md.

Built with an AI assistant (Claude); runs executed and checked by me on my own machine.
