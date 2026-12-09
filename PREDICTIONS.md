# Predictions: will each scenario happen in my own runs this week?

Scored at the final against FAILURES.md with a Brier score (Brier 1950). "Happens" means the
mechanism shows up at least once in my tuning or held-out runs (A, B or Best) between 9 and 12
December 2026, visible in my decision traces, Pi session logs or Harbor run files.

| Scenario | Mechanism in my runs | P(happens) |
|---|---|---|
| fanout-429 ("The sub-task storm") | parallel work goes over a provider's request limit and gets 429s | **0.55** |
| lost-subtasks ("Sub-tasks that never come back") | a sub-task spec carrying one provider's reasoning or tool format fails on another provider | **0.30** |
| empty-turns ("Pi forgets after a switch") | after a model switch a request fails because of what Pi dropped or reformatted | **0.25** |

## Reasons

**fanout-429: 0.55.** My pool is free tiers (Gemini free tier, plus OpenRouter `:free` or
NVIDIA's free catalog, which cohort members put at about 40 requests a minute). A single
SWE-rebench task makes dozens of calls, and my plugin's sub-task level adds parallel calls on top.
If I let Harbor run more than one task at a time, I expect to hit a limit. It's not higher because
I plan to run Harbor with concurrency 1 and keep one shared limiter in the plugin.

**lost-subtasks: 0.30.** My plugin builds a written spec for each sub-task. My own Gemini log shows
provider-specific reasoning fields (`thoughtSignature`), and my pool mixes providers. If the spec
copies any of that, the child request can fail. It's lower than fanout-429 because I plan to pass
plain-text summaries only, and that is a choice I control.

**empty-turns: 0.25.** I already saw the first call after a switch send fewer input tokens
(1,669 before, 1,500 after), so Pi does change the context on a switch. But I saw no error. A
failure needs a turn that becomes invalid for the next provider. That is most likely when
switching between providers with different reasoning formats, which my cross-provider pool will
do, but rarely on any one call.
