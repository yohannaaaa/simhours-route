# Sources for each mechanism

Brief aliases where the brief names the source; full URLs otherwise. "Observed" means I saw it in
my own Pi session: Pi v1.8.0 in a Docker container, 8 December 2026, Gemini free key. The log is in
`interim/evidence/`, and an excerpt is evidence `ev-repro` in empty-turns.

## lost-subtasks: a sub-task spec carries a signed tool call to another model tier (my plugin)

- **Gemini thought signatures:** Gemini 3 returns a `thoughtSignature` on function calls, and a
  signature is compatible only with the model family and tier that produced it. A foreign,
  truncated or missing one is rejected with 400 INVALID_ARGUMENT.
  https://docs.cloud.google.com/vertex-ai/generative-ai/docs/thought-signatures ·
  https://ai.google.dev/gemini-api/docs/thought-signatures
- **Observed:** every tool call in my Gemini session carries a `thoughtSignature` (records
  `93357895`, `060abba8`, `67d9092e`), so a spec that copies tool calls copies signatures.
- **Brief:** Context integrity (providers differ in how they format tools and reasoning; a sub-task
  gets a written spec, and assembling it is the plugin's job). Pi extensions (`before_provider_request`).
- **Simulated as:** `poison-message` on the Pi runtime after pi-route r2. One row in five fails
  with 400, dies after three tries and waits in the route queue. The decoy is a real-looking Google
  status incident (13:28–13:52) that ends while the failures continue.

## fanout-429: per-process limiters exceed an account-wide cap (my plugin)

- **OpenRouter limits:** `:free` models allow 20 requests a minute, and 50 a day (1,000 after 10
  credits). Limits are governed per account, so more keys don't help. The per-minute limit isn't
  reported by `GET /api/v1/key`, only the daily counter. A 429 can also come from the upstream
  provider. https://openrouter.ai/docs/api-reference/limits · https://openrouter.ai/docs/faq
- **Brief:** Gateway free-tier limits; Harbor agents (Harbor runs trials concurrently).
- **Simulated as:** `rate-limit-per-process` on the Pi runtime when Harbor runs four trials (four
  processes at 15 a minute each, against an account cap of 20). Fixed by a shared limiter plus a
  redrive. The decoy is OpenRouter's own "upstream rate limiting" notice, which ends at 13:44
  while the 429s continue. The limits view shows our own callers over the cap.

## empty-turns: Pi drops another model's thinking on a switch, so Gemini loses its signatures (Pi)

- **Pi 1.3.0 changelog:** "model switching … drop[s] thinking blocks from earlier assistant
  messages produced by a different model". https://pi.dev/changelog/releases/1.3.0
- **Gemini:** a function call in the current turn without its `thought_signature` returns 400
  ("Function call … is missing a thought_signature").
  https://ai.google.dev/gemini-api/docs/thought-signatures
- **Observed:** after switching `gemini-flash-lite-latest` → `gemini-3.5-flash` mid-session, the
  next request sent 1,500 input tokens against 1,669 on the previous call, although the
  conversation had grown, and it took 87.8 s against 1.2–6.7 s before. My call did not fail; in-world
  the failure is on Copperline's Pi 1.3.0 pools during in-loop switches.
- **Simulated as:** `poison-message` on the Pi runtime after the 13:15 image change. The decoy is
  a POLICY.md edit at 13:35. The switch traces show the same step-up rule and switch rate all
  afternoon, with failures starting only after 13:15.

## World facts

- Retired model 404 (`gemini-2.5-flash-lite`, "no longer available to new users"), observed,
  record `03a86d11`. Cached input 0 on short sessions, observed. Both are in the knowledge base note.
- Cache-read price 5% of input: Prompt caching prices A, and the brief's worked example.
