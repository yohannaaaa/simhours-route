# CLAIMS: each with its confidence and the file behind it

Confidence is how sure I am the claim holds beyond these runs. Nothing here reaches past the
five held-out tasks, one run per configuration per task.

| # | Claim | Confidence | Evidence |
|---|---|---|---|
| 1 | On these 5 held-out tasks, A passed 1 (pyinfra), B passed 0, Best passed 0 | High (it is what happened) | `RESULTS.md`, `runs/*/test-stdout.txt`, `runs/*/harbor-result.json` |
| 2 | Best did **not** do better than A on these tasks; with one run per cell the difference (1 vs 0) is within run-to-run noise | High that Best was not better; low on any size of difference | `RESULTS.md` |
| 3 | Actual spend was $0 for every run | High | Free-tier keys only; `router/policy.json` prices are reference prices |
| 4 | Best's reference cost was only a few percent below the same tokens priced all on A | Medium (5 runs, two cut short) | per-task "Same tokens all on A" column in `RESULTS.md`; `runs/Best-*/route-receipt.json` |
| 5 | Switching onto a cold model cost about 28× more than staying on the warm cache for that call (pyinfra, turn 3: $0.0030 vs $0.0001) | High for that call; the ratio depends on prefix size and prices | `traces/Best-pyinfra-dev__pyinfra-1679_interface.jsonl` (`switch` record) |
| 6 | About 82–83% of input tokens in A and Best were cache reads | Medium (Gemini reports implicit-cache reads; not checked against Google's billing) | `results/figures.md`, `runs/*/pi-session.jsonl` usage |
| 7 | A model change made with `pi.setModel` at `turn_end` takes effect at the next LLM call in Pi 1.9.1 | High | `traces/Best-copier-org__copier-2646.jsonl`: `switch` at turn 3, next `request` at turn 4 is model A; the Pi session shows that reply from `gemini-3.5-flash-lite` |
| 8 | The plugin was loaded inside Harbor runs | High | every `traces/Best-*.jsonl` and `runs/*/route-trace.jsonl` starts with `session_start` written by the plugin inside the task container |
| 9 | A cross-provider switch onto Gemini 3+ fails with a 400 unless foreign tool calls get a thought signature; the bypass value fixes it | High | `evidence/runs/2026-12-12_best-copier_signature-400/` vs later Best traces (`signature_patch`, no 400) |
| 10 | Gemini 3.5 Flash-Lite's free tier enforces 250,000 input tokens per minute, and Pi 1.9.1 did not auto-retry that 429 | Medium (seen twice) | `runs/A-copier-org__copier-2646/pi-session.jsonl` |

**Weakest claim:** #4. Two of five Best runs were stopped by a timeout, B's budget was 3
requests per task, and there is one run per task; the saving is measured, but it says little
about what routing would save with a usable B quota.
