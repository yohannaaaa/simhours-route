# Sources for each mechanism

Aliases follow the TRP2 Week 1 brief's reference list. "Observed" means I saw it in my own Pi
session: Pi v1.8.0 in a Docker container, 8 December 2026, Gemini free tier. The log is in
`interim/evidence/`.

## lost-subtasks: a sub-task spec carries reasoning another provider wrote (my plugin)

- **Documented:** the brief's Context integrity requirement says providers differ in how they
  format tools and reasoning, and a sub-task gets a written spec instead of the full history.
  Pi extensions (`before_provider_request`): the plugin assembles the sub-task's context itself.
- **Observed:** my Gemini responses carry provider-specific reasoning fields (`thoughtSignature`
  on tool calls, `textSignature` on text) in the session log. A spec that copies such a block
  into a request for another provider carries a field that provider doesn't define.
- **Simulated as:** `poison-message` on the Pi runtime after the pi-route r2 release. One in five
  rows fails with `KeyError: 'signature'`, dies after three tries and waits in the route queue.

## fanout-429: per-process rate limits exceed the account plan (my plugin)

- **Documented:** Gateway free-tier limits (OpenRouter API limits): request limits apply per
  account or key, not per process. Harbor agents: Harbor runs tasks concurrently, so sub-tasks and
  parallel trials multiply the request rate.
- **Context from my setup:** my pool uses free tiers. Cohort members reported NVIDIA's free catalog
  at about 40 requests a minute, and OpenRouter free models have daily request caps.
- **Simulated as:** `rate-limit-per-process` on the Pi runtime after it is scaled to four
  processes for a 400-sub-task batch. Each process enforces 30 a minute against a plan of 40, so
  the provider answers 429. Fixed by a shared limiter.

## empty-turns: Pi drops the previous model's thinking after a switch (Pi)

- **Documented:** the brief's Context integrity requirement: "Pi drops another model's thinking
  blocks after a switch." Pi extensions (`pi.setModel`, `model_select`).
- **Observed:** in my session the last call on `gemini-flash-lite-latest` sent 1,669 input tokens.
  The first call after switching to `gemini-3.5-flash` sent only 1,500, although the conversation
  had grown. That is consistent with Pi dropping the earlier model's reasoning data on a switch.
  The in-world Pi 1.8.1 image and its empty-turn error are my extrapolation.
- **Simulated as:** `poison-message` on the Pi runtime after the 13:15 image rollout. Turns left
  with no content are rejected, die after three tries and wait in the route queue. Fixed by rolling
  back the image and redriving.

## Other observations used in the world

- **Retired model:** `gemini-2.5-flash-lite` returned HTTP 404 "no longer available to new users"
  (log record `03a86d11`). This is why the runbook says to read the runtime log before changing
  anything.
- **Cached input stayed at 0** on all six successful calls (1,261 to 1,693 input tokens). The world
  says the provider bills cached input at 5% of the input price, per Prompt caching prices A and
  the brief's worked example. Short sessions don't benefit from caching.
- **Latency:** the first call after switching to `gemini-3.5-flash` took 87.8 s, against 1.2 to 6.7 s
  before the switch. This is behind the POLICY.md latency target in the world.
