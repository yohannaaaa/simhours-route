# FAILURES: every failure of the plugin seen in my runs

Matched to the interim scenarios in PREDICTIONS.md (committed before the first held-out run).
"Plugin failure" means the plugin caused or failed to prevent it; task failures where the
model simply did not find a fix are in RESULTS.md, not here.

| # | Failure | Where seen (file) | Cause | Scenario | Fixed? |
|---|---|---|---|---|---|
| 1 | First B→A switch failed: Gemini `400 Function call is missing a thought_signature` | `evidence/runs/2026-12-12_best-copier_signature-400/` (trace + Pi session) | After the switch, Pi resent Nemotron's tool calls, which carry no Gemini thought signature; Gemini 3+ rejects them | **empty-turns** | Yes: the plugin marks the *other* model's calls with Google's documented bypass value before each Gemini request (`router/index.ts`, `patchForeignSignatures`); all later Best runs show `signature_patch` and no 400 |
| 2 | Two Config A runs ended on Gemini `429 RESOURCE_EXHAUSTED` (input tokens per minute, limit 250,000) | `runs/A-copier-org__copier-2646/pi-session.jsonl`, `runs/A-olofk__fusesoc-776_interface/pi-session.jsonl` | Five trials ran at once; the plugin paced requests per process by count only, not by tokens, so together they went over the shared per-minute token cap. Pi did not auto-retry this 429 | **fanout-429** | Yes: token-per-minute pacing (110k/min per task) and two trials at a time; no later run hit it |
| 3 | Router could not fall back to B on later 429/503s from A | `traces/Best-olofk__fusesoc-776_interface.jsonl` (`switch_skipped`, "target out of budget or cooling") | B's 3-request budget was spent by turn 3 in every task | none (by design) | No: a quota limit, disclosed in KNOWN_GAPS.md |
| 4 | Best on pyinfra and fusesoc stopped by Harbor's 50-minute agent timeout before the receipt was written | `runs/Best-pyinfra-dev__pyinfra-1679_interface/`, `runs/Best-olofk__fusesoc-776_interface/` | Pacing (3 req/min) plus Pi's long retry waits after 503s on a slow network; the receipt is written only at the end | none | Partly: `scripts/results.py` rebuilds those runs' numbers from the trace; the receipt should also be written incrementally (not done) |

**lost-subtasks** did not happen: the plugin has no sub-task routing (see KNOWN_GAPS.md), so
the mechanism had no way to fire.

## Brier score of PREDICTIONS.md

| Scenario | Predicted | Happened | (p − outcome)² |
|---|---|---|---|
| fanout-429 | 0.60 | 1 | 0.1600 |
| empty-turns | 0.35 | 1 | 0.4225 |
| lost-subtasks | 0.15 | 0 | 0.0225 |
| **Brier score** | | | **0.2017** (always guessing 0.5 scores 0.25) |

**The misses.** *empty-turns* cost the most: I put 0.35 on it because my one manual switch
on 8 December did not fail and I guessed Pi might keep same-family signatures. The real
switch was cross-provider (Nemotron → Gemini), where no signature exists at all, so it was
close to certain to fail; I should have predicted per switch direction. *fanout-429*
happened for the reason I named (more than one trial at once), even though I had planned to
run one trial at a time; deadline pressure made me run five, and the limit that broke was
tokens per minute, which my plan did not cover.
