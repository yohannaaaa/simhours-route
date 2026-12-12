# DESIGN: pi-route, a routed harness for Pi

One page. Code: `router/index.ts` (the Pi extension), `router/policy.json` (the policy),
`harbor_route/agent.py` (how Harbor loads it), `scripts/run.sh` (how runs are started).

```mermaid
flowchart LR
  subgraph Container["Harbor task container (the only place keys exist, as env vars)"]
    Pi["Pi 1.9.1 --print<br/>agent loop"] -->|"turn_end: usage, tool errors, edits"| R["pi-route extension"]
    R -->|"pi.setModel(A or B)<br/>between turns"| Pi
    Pi -->|"before_provider_request"| Pace["pacer: RPM + input-TPM + cool-down<br/>signature patch for Gemini"]
    Pace --> P{"active model"}
    P -->|"A"| G["Google Gemini API<br/>gemini-3.5-flash-lite"]
    P -->|"B"| O["OpenRouter<br/>nemotron-3.5-lightning:free"]
    G & O -->|"after_provider_response: HTTP status, retry-after"| R
    R --> T[("route-trace.jsonl<br/>route-receipt.json<br/>/logs/agent/route/")]
  end
  H["Harbor (Mac)"] -->|"uploads index.ts, policy.json, settings.json;<br/>--ae GEMINI_API_KEY / OPENROUTER_API_KEY"| Container
  T -->|"copied to jobs/ after the trial"| H
```

**How Pi sends a request, and who answers.** Pi runs one model per turn. The extension
never edits prompts; it only chooses the model *between* turns with `pi.setModel`, so
every request in a turn goes to one provider. Mode `route` (Config Best) starts on **B**
(cheap) and steps **up** to **A** when any of these is true: B's per-task request budget is
spent (3, because OpenRouter `:free` allows 50 requests a day for the whole account),
B returned 429/503/413, two tool errors in a row, or four turns on B without an edit.
It steps **down** to B only if B has budget, A has had 3 turns, there are no tool errors,
and the stay-vs-switch estimate says switching is cheaper:
`stay = prefix × A.cacheRead (warm) or A.input (cold) + out × A.output` against
`switch = prefix × B.input (B's cache is cold) + out × B.output`. Modes `pin-a` and `pin-b`
(Configs A and B) run the same code with switching disabled, so all three configs share
pacing, retries and logging, and differ only in routing.

**413, 429 and 503.** Pi's own retry is set (in `settings.json`, uploaded per task) to
10 attempts, 15 s base back-off, 60 s cap. The extension adds:
- **429**: cool the model down for `retry-after` seconds (30 s if absent); in `route`,
  switch to the other model at the next turn *if* it has budget and is not cooling;
  otherwise stay and let the pacer wait out the cool-down.
- **503**: cool down 10 s; same switch rule (provider overloaded → try the other one).
- **413**: switch provider; retrying the same request cannot help.
- **Before** any of that, the pacer spaces requests (3/min per model per task, and
  110k input tokens/min on Gemini, half the 250k free-tier limit because two tasks run
  at once) so the limits are rarely hit at all.
- **Keys:** one key per provider. OpenRouter says extra keys do not raise limits, so the
  router never rotates keys; it switches *provider* instead.

**Thought signatures.** Gemini 3+ rejects history whose `functionCall` parts lack a
`thought_signature` (400). Calls written by Nemotron never have one, so the first switch
B→A failed in testing (evidence/runs/2026-12-12_best-copier_signature-400). Before each
Gemini request the extension sets the documented bypass value
`skip_thought_signature_validator` on the *other model's* calls only. Gemini's own calls
keep their real signatures.

**Tokens and cost.** Every `turn_end` adds Pi's reported usage (input, cache-read,
output) to the active model's totals. At the end the receipt reports **actual spend $0**
next to **reference spend** = tokens × the published price in `policy.json` (each price
has a source and the date it was checked), plus what the same tokens would have cost
all on A. `scripts/results.py` sums the receipts into `results/` and RESULTS.md.

**Replaying a run.** `route-trace.jsonl` has one line per event: `session_start`,
`request` (model, n, turn), `pace` (wait and why), `provider_error` (status, cool-down),
`turn` (model, stop reason, tool errors, edited, usage), `switch` (from, to, reason, and
the stay/switch estimate that justified it), `signature_patch`, `receipt`. With the
policy file and the Pi session log you can follow every decision in order.

**Keys stay out of the repo.** Keys exist only in the shell (`export`) and are passed
to the container with `--ae`; Pi reads them from the environment. Nothing writes a key
to a file the repo tracks: `jobs/` and `logs/` (where Harbor records its config) are in
`.gitignore`, and `scripts/results.py` scans every copied evidence file for key patterns
and redacts them. **Off switch:** `route_mode=off` (or `"mode": "off"` in policy.json)
makes the extension register nothing.

**Levels of routing.** Implemented: between LLM calls in one session; the next call gets
Pi's full history unchanged (apart from the signature marks above), so it costs the whole
prefix at the new model's cold-cache price. Not implemented: sub-task routing (KNOWN_GAPS.md).

**What a switch loses.** The history stays; Pi drops the previous model's thinking blocks,
Gemini gets no real thought signatures for the other model's calls (bypass value instead),
and the prompt cache does not transfer. **Compaction** would also reset the cache; the plugin
does not detect it yet (KNOWN_GAPS.md).

**Does a model change take effect at the next LLM call? Yes (Pi 1.9.1).** Tested in a
Harbor run: `traces/Best-copier-org__copier-2646.jsonl` has the `switch` at the end of turn 3,
and the next `request` (turn 4) is model A; in the first test that request reached Gemini and
got Gemini's own 400 (`evidence/runs/2026-12-12_best-copier_signature-400/`), which can only
happen if the new model was used for the very next call.

**Tested on real coding tasks.** Not only a smoke test: Configs A, B and Best ran on the
five held-out SWE-rebench tasks through Harbor (`scripts/run.sh A|B|best`), scored by
the tasks' own tests. Results and their limits are in RESULTS.md and KNOWN_GAPS.md.
