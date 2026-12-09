# Predictions: will each scenario happen in my own runs this week?

Scored at the final against FAILURES.md with a Brier score (Brier 1950). "Happens" means the
mechanism shows up at least once in my tuning or held-out runs (A, B or Best) between 9 and 12
December 2026, visible in my decision traces, Pi session logs or Harbor run files.

| Scenario | Mechanism in my runs | P(happens) |
|---|---|---|
| fanout-429 | parallel trials or sub-tasks go over a free-tier per-minute cap and get 429s | **0.60** |
| empty-turns | a switch between Gemini models inside a tool loop gets a 400 for a missing or invalid thought signature | **0.35** |
| lost-subtasks | a sub-task spec that carries a signed tool call fails on another tier | **0.15** |

## Reasons

**fanout-429: 0.60.** My pool is free tiers. OpenRouter `:free` is capped at 20 requests a minute
per account, and one SWE-rebench trial makes dozens of calls in bursts. If Harbor runs more than
one trial at once, or my plugin fans out sub-tasks, a per-process limiter will go over. It's not
higher because I plan to run Harbor with one trial at a time and build the limiter shared from
the start.

**empty-turns: 0.35.** My own session shows both halves: Gemini signs every tool call, and the
first request after a switch was smaller than the history (1,669 → 1,500 tokens). My router will
switch inside tool loops (step-up after failing tests), and Gemini 3 enforces signatures on
function calls. My one switch didn't fail, so it isn't certain. Pi 1.8.0 may already keep
same-family signatures.

**lost-subtasks: 0.15.** I write the sub-task spec myself, and I'll make it plain text only: no
copied tool-call parts, no provider fields. The mechanism only fires if I copy raw parts across
tiers, which this design avoids. It's not zero, because a shortcut that reuses the parent's last
messages would reintroduce it.
