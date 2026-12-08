# Predictions: will each scenario happen in my own runs this week?

Scored at the final against FAILURES.md with a Brier score (Brier 1950). "Happens" means the
mechanism shows up at least once in my tuning or held-out runs (A, B or Best) between 9 and 12
December 2026, visible in my decision traces or Pi session logs.

| Scenario | Mechanism | P(happens) |
|---|---|---|
| quiet-fallback ("Cheaper and worse") | a model in my pool is refused by the provider and the router falls back | **0.60** |
| cold-prefix ("The bill that quadrupled") | the start of the prompt changes between calls, so cached input stays near zero | **0.45** |
| floor-goes-quiet ("The cheap review") | the policy floor cannot be read and sensitive work routes at the default tier | **0.15** |

## Reasons

**quiet-fallback: 0.60.** I already saw this once. On 8 December my first Pi call on the
free Gemini key failed with a 404, because `gemini-2.5-flash-lite` is "no longer available to new
users" (interim/evidence/, line 7 of the session log). My pool is built on free tiers (Gemini
plus an OpenRouter or NVIDIA model). Free model lists change often and have tight per-minute
limits, so I expect at least one refused model or one fallback this week. It is not higher because
I now pin model ids I have tested, and my plugin will log every fallback in the trace.

**cold-prefix: 0.45.** In my own 8 December session, cached input was 0 on all six successful
calls (`cacheRead: 0`). The prompts were only 1,261 to 1,693 tokens, so I can't yet tell whether
caching is off on the free tier or whether the prompts were simply too short. My plugin uses
`before_provider_request` only for sub-task specs. But any extension or plugin code that writes
something per call near the front of the request (a timestamp, a session id, a routing banner)
would cause exactly this. Roughly even odds, because I don't yet know what my provider reports for
long sessions.

**floor-goes-quiet: 0.15.** I write POLICY.md and the plugin myself, so a key rename is less
likely than at Copperline, where someone else edits the file. My plugin will fail closed: a
missing or unreadable floor pins sensitive paths (payments/, auth/) to the strongest model and
writes a trace record. The remaining risk is that the fail-closed path has a bug, or that a test
fixture uses a different key name. Low but not zero.
