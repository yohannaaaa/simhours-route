# KNOWN GAPS

Honest limits of this submission, so nobody has to discover them.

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
   Any trial that still never reached Pi is listed as an infrastructure failure. Two Best
   runs (pyinfra, fusesoc) reached Pi but were stopped by Harbor's 50-minute agent timeout
   on a slow connection (long retry waits after 503s); their numbers are rebuilt from the
   route trace and they count as not solved.
7. **Pi's first request here is small.** The tutors measured Pi's first request at about
   33K tokens; under Harbor's `--print` mode mine was about 2K input tokens, and the
   context then grew to 30K+ over a task. The large-request path is exercised later in
   each run, not on the first call.
8. **Emulation.** The SWE-rebench images are x86_64 and ran under emulation on an Apple
   Silicon Mac, so wall-clock times are slower than on a Linux x86 machine.
9. **Prices are reference prices.** Actual spend is $0 on every run. Reference cost uses the
   published paid prices in `router/policy.json` (dated); the two sources for Lightning's
   price differ ($0.02 vs $0.08 input), and the price gap passes 3× with either.
