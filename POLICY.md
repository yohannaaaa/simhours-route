# POLICY: which model answers, and why

The machine-readable version is `router/policy.json` (**policy version 1.0.0**); this file explains it.

**Not in this version:** a cost ceiling per task, a latency target, and minimum tiers for
sensitive paths (payments/, auth/). The code enforces none of them, so they are listed as
gaps in KNOWN_GAPS.md rather than stated here as rules.

## The two models (checked 2026-12-12)

| Role | Provider | Model | Input / output per 1M tokens (published) | Source |
|---|---|---|---|---|
| **A**, stronger, expensive | Google Gemini API (direct) | `gemini-3.5-flash-lite` | $0.30 / $2.50 (cache read $0.03) | Google Gemini API pricing page |
| **B**, cheaper | OpenRouter | `nvidia/nemotron-3.5-lightning:free` | $0.02 / $0.096 (paid listing; `:free` is billed $0) | OpenRouter model page |

**Price gap:** input 0.30 / 0.02 = **15×**, output 2.50 / 0.096 = **26×**. Both are ≥ 3×.
Pi's own model catalogue lists Lightning at $0.08 / $0.20; with those numbers the gap is
still 3.75× and 12.5×. **Two different providers:** Google bills and rate-limits A;
OpenRouter bills and rate-limits B.

**Why these two.** My first A was Gemini 3.8 Flash, but its free tier allows 5 requests a
minute and 20 a day on my project (AI Studio dashboard, 2026-12-11); one SWE-rebench task
needs 30–80 Pi requests, and a real Harbor run died on the 7th request with a 429
(job `2026-12-11__07-05-14`). The lead tutor confirmed a model with a higher quota is
acceptable, so A became Gemini 3.5 Flash-Lite. B is the cheapest `:free` model that
completed a full tool call in Pi in my smoke test (evidence/smoke-B-lightning.txt).

## Limits I hit (they shape the policy)

| Provider / model | Limit | How I know |
|---|---|---|
| Gemini 3.8 Flash, free | 5 requests/min, 20/day | AI Studio dashboard; 429 in a real run |
| Gemini 3.5 Flash-Lite, free | 250,000 input tokens/min | 429 `generate_content_free_tier_input_token_count, limit: 250000` (job `2026-12-12__00-58-46`) |
| OpenRouter `:free` | 20 requests/min, 50 requests/day for the whole account | OpenRouter limits docs; tutors' guide |

## The rules

1. **Start on B.** Early turns (listing files, reading code) are cheap context and don't
   need the stronger model.
2. **Step up to A** at the end of a turn when: B's request budget for this task is spent
   (`maxRequestsB = 3`: 50 a day ÷ 5 tasks × 3 configs leaves about 3); or B answered
   429/503/413; or 2 tool errors in a row; or 4 turns on B without an `edit`/`write`.
3. **Step down to B** only when B has budget and is not cooling down, A has served at
   least 3 turns, the last turn had no tool errors, and switching is cheaper than staying
   (A's warm cache vs B's cold input, see DESIGN.md).
4. **Never switch onto a model** that is out of budget or cooling down; stay and wait.
5. **Pace every request:** 3 requests/min per model per task, and at most 110,000 input
   tokens/min on Gemini (two tasks run at once; together they stay under 250,000).
6. **Retries:** Pi retries transient errors 10 times, 15 s base back-off, 60 s cap.
7. **Caps per task:** A and Best 40 turns, B 6 turns (B's daily quota cannot cover more).
8. **Off switch:** `route_mode=off` disables the extension entirely; `/route a`, `/route b`,
   `/route off`, `/route on` and `/route` (status) give manual control in interactive Pi.

## What I would change with more quota

Raise `maxRequestsB` so B handles all exploration turns, and step up only for edits and
after failed tests. With 3 B requests per task, Best is mostly A, so its cost is close to
A's. That is a quota constraint, not the design's intent (see KNOWN_GAPS.md).
