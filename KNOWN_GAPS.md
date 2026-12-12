# KNOWN GAPS

Honest limits of this submission, so nobody has to discover them.

## Requirements of the brief this submission does not meet

- **No sub-task routing.** Only one level is implemented: between LLM calls in one session.
  There is no sub-task handed to a fresh context with a written spec.
- **One decision engine, not separated from the policy.** `decide()` in `router/index.ts` is a
  rule-based (non-LLM) engine and the policy in one function; there is no shared engine
  interface, no second engine, no hosted decision model (Jev), and no confidence value.
- **Policy file is incomplete.** `router/policy.json` (version 1.0.0) has allowed models, prices,
  budgets, pacing, step-up and step-down rules. It has **no cost ceiling per task, no latency
  target and no minimum tier for sensitive paths** (payments/, auth/). POLICY.md says so.
- **No reasoning-effort routing.** Effort is fixed at `medium` for every config.
- **Switch-cost estimate omits the cache-write premium.** It prices the new model's cold prefix
  at the normal input rate. Gemini's implicit caching has no separate write charge, but a
  provider with one (e.g. 1.25× on Anthropic) would be underestimated. Estimates are logged
  but not yet compared call by call against the usage reported after the switch.
- **Compaction is not detected** and so is not treated as a cache reset (no run reached Pi's
  compaction threshold, but the code does not handle it).
- **`/route` shows status, not a plain-words explanation** of the latest decisions; the
  explanation is in the trace's `reason` field.
- **Decision records lack the task outcome.** Outcome is joined per task by
  `scripts/results.py`, not written into each JSONL record.
- **Receipt is written only at the end**, so runs killed by Harbor's timeout have none; their
  numbers are rebuilt from the trace.
- **Config A has no run on `sigma67__ytmusicapi-909_interface`**: every attempt failed during
  container setup before any model call (logs kept locally). RESULTS.md marks it.

## Other limits

1. **Free-tier quotas cap the experiment.** OpenRouter `:free` allows 50 requests a day for
   the whole account, so Config B is capped at 6 turns per task and Best may spend only
   3 B requests per task. B's results measure "B under a 6-turn cap", not B's full ability,
   and Best is mostly A. Runs a provider stopped with a 429 are marked **quota-limited**
   in RESULTS.md, as agreed with the tutors.
2. **One run per config per task.** With these quotas there is no repeat, so a single
   solved/unsolved result says little about the difference between configs.
3. **Best saves little money here.** Because B's budget is tiny, the stay-vs-switch
   step-down almost never fires; Best's reference cost is close to A's. The receipts show
   the same tokens priced all on A next to the actual mix, so the saving is measured, not
   claimed.
4. **The signature bypass weakens Gemini.** After a switch from Nemotron, Gemini sees the
   other model's tool calls marked `skip_thought_signature_validator`. Google documents
   this as a last resort that hurts model performance. Without it, every B→A switch fails
   with a 400.
5. **A Gemini quota 429 ends a run.** Pi's auto-retry retried network errors and 503s, but
   not Gemini's `RESOURCE_EXHAUSTED` 429 for the free tier's 250k input-tokens-per-minute
   limit, so two early Config A runs (five tasks at once) stopped there; they are marked
   quota-limited. The router then got an input-tokens-per-minute pacer (110k/min per task,
   two tasks at once) to stay under the limit. For Gemini, the response hook reports error
   statuses (400, 429, 503) but not successful ones; success counts come from the
   request counter.
6. **Some trials never reached Pi.** Installing Node and Pi inside each container needs
   the network; with five tasks at once on home Wi-Fi, several timed out ("Agent setup
   timed out", "Failed to clone nvm"). `scripts/run.sh` now runs two at a time and retries
   only failures that happen before the first model request, so no quota is spent twice.
   Any trial that still never reached Pi is listed as an infrastructure failure.
   Two Best runs (pyinfra, fusesoc) reached Pi but were stopped by Harbor's 50-minute agent
   timeout on a slow connection (long retry waits after 503s); their numbers are rebuilt from
   the route trace and they count as not solved.
7. **Pi's first request here is small.** The tutors measured Pi's first request at about
   33K tokens; under Harbor's `--print` mode mine was about 2K input tokens, and the
   context then grew to 30K+ over a task. The large-request path is exercised later in
   each run, not on the first call.
8. **Emulation.** The SWE-rebench images are x86_64 and ran under emulation on an Apple
   Silicon Mac, so wall-clock times are slower than on a Linux x86 machine.
9. **Prices are reference prices.** Actual spend is $0 on every run. Reference cost uses the
   published paid prices in `router/policy.json` (dated); the two sources for Lightning's
   price differ ($0.02 vs $0.08 input), and the price gap passes 3× with either.
