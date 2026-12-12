# MEMO

**To:** Copperline VP of Engineering  **From:** Yohanna Betsiha  **Date:** 12 December 2026
**Re:** Should we route Pi between models? Results on 5 held-out SWE-rebench tasks

**Recommendation: do not turn routing on yet. Run Pi pinned to the stronger model (Config A).**
On these tasks, routing did not save meaningful money and did not solve more tasks.

**What routing saved and cost.** Pinned to the stronger model (A, Gemini 3.5 Flash-Lite),
Pi solved 1 of 5 tasks. Pinned to the cheaper model (B, Nemotron 3.5 Lightning) it solved 0,
and so did the router (Best). The router's reference cost was only a few percent below what
the same tokens would have cost on A, because about 82% of every request is a cached prefix
that costs a tenth of the normal price, and a new model cannot read the old model's cache:
at the one switch I measured, moving to the other model made the next call about 28 times
dearer than staying. Switching also cost quality: the stronger model loses the cheaper
model's reasoning and has to accept its tool calls without verification. This is one run per
task on free tiers; it is enough to say routing did not pay here, not enough to say it never
will. (Actual spend was $0; all costs are at published prices. Details: RESULTS.md, CLAIMS.md.)

**What an engineer sees.** Every model change is written as one line in
`route-trace.jsonl` with the reason ("B request budget spent", "HTTP 429 from A") and the
estimated cost of staying versus switching. `/route` shows the current model, request
counts and switches; a receipt at the end of each task shows tokens and reference cost per
model next to the cost if everything had run on A.

**How to turn it off.** `/route off` stops automatic switching in a session;
`route_mode=off` (or `"mode": "off"` in `router/policy.json`) disables the plugin entirely
and Pi runs on one pinned model.

**What would change my answer.** Routing can pay only at moments when the cache is already
cold (the start of a sub-task, after an idle gap or a compaction), and with a cheap model
that has the quota to carry real work. A trial with a paid cheap tier and sub-task routing
is the next test; until then, pinning is cheaper, simpler and no worse.
