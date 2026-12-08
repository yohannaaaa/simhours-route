# Sources for each mechanism

Aliases follow the TRP2 Week 1 brief's reference list.

## floor-goes-quiet: the policy floor can't be read after a policy edit (inside the plugin)

- **Requirement the scenario tests:** the brief's rule that "policy is separate from the decision
  engine … nothing in the task text can push the policy below a floor". The scenario shows what
  happens when the floor itself silently disappears.
- **Mechanism:** the plugin reads its floor from a named key in POLICY.md. If the key is renamed
  and the plugin treats a missing floor as unset, sensitive work routes at the default tier. Sim
  Hours models this as the `software/model-router@1.0.0` fault hook for a renamed policy field:
  the router dashboard shows `floor … tier 0`, below-floor tasks rise, and review/plan answers on
  the premium model fall from all of them to about half (checked with `world_simulate`, seed 7).
- **Decoy source:** Jev injection report 2026 (one sentence in a ticket moved a hosted
  router's choice on 73.5% of tickets). The scenario's hosted-engine log shows a ticket hint
  lowering the engine's advice. The evidence rules it out: below-floor routing also hits a ticket
  with no hint (auth/session plan), and the policy rule that fired is `default_tier`, not the
  engine's advice.

## quiet-fallback: the provider retires a model and the router falls back silently (provider)

- **Observed myself:** Pi v1.8.0 in a container, 8 December 2026 21:47 UTC. `gemini-2.5-flash-lite`
  returned HTTP 404 `NOT_FOUND`: "This model … is no longer available to new users. Please update
  your code to use models/gemini-3.5-flash-lite". Pi session log committed in `interim/evidence/`
  (record `03a86d11`, `stopReason: error`, all usage 0).
- **Pi behaviour:** Pi extensions (`pi.setModel`, `model_select`): the plugin, not Pi, decides
  what to do when a model is refused. A fallback rule that steps down a tier hides the failure.
- **Simulated:** `software/llm-provider@1.0.0` model-retired hook. The provider status shows
  "model mid-flash retired", router fallbacks rise, and spend falls (checked with
  `world_simulate`, seed 7).

## cold-prefix: a changing prompt prefix defeats the provider cache (Pi / an extension)

- **Documented:** Prompt caching prices A (a cache read is billed at a small fraction of the base
  input price; the cache matches the request prefix, so a change near the front is a miss) and
  Prompt caching prices B (the same for automatic prefix caching). The brief, "Who assembles the
  context?": `before_provider_request` lets a plugin rewrite the outgoing request (Pi extensions),
  and every byte changed near the front of it is a cache miss.
- **Observed myself (partly):** in my 8 December session, `cacheRead` was 0 on all six successful
  calls, with 1,261 to 1,693 input tokens. That shows cached input can stay at zero without
  any visible error. It doesn't yet show the cause.
- **Simulated:** `software/task-runner@1.0.0` changed-prompt-prefix hook. Volume and tier mix are
  unchanged, but spend today is about 4x the healthy world at the same minute (883 vs 206 minor
  units at minute 5, seed 7).

## World facts

- Cache read 5% of base input price, used in the world's price sheet: the brief's worked example,
  citing Prompt caching prices A (0.05 read, 1.25 write) on 5 December 2026.
- Tier price ratio about 20x frontier to lite: inside the brief's "at least three times" pool rule.
  Mirrors my own Gemini observation of about 6x between gemini-3.5-flash and flash-lite
  ($1.50 vs $0.25 per million input tokens, computed by Pi, `totalFromProvider: false`).
