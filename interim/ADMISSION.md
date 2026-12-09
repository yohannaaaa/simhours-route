# Admission results

World `software/yohannamerawi-copperline-routing` 1.2.0, 7 components (4 simulated units:
route queue, Pi runtime with pi-route, model provider, decision traces; the published
`software/usage-meter@1.0.0` cost dashboard; POLICY.md and runbook; #pi-routing). Project
checklist on 8 December 2026, 18:47 PT: all six items green.

| Scenario | Id | Admission | Checked | Caused by |
|---|---|---|---|---|
| Sub-tasks that never come back (1.1.0) | yohannamerawi-lost-subtasks | **admitted** | 2026-12-09 UTC | my plugin |
| The sub-task storm (1.1.0) | yohannamerawi-fanout-429 | **admitted** | 2026-12-09 UTC | my plugin |
| Pi forgets after a switch (1.1.0) | yohannamerawi-empty-turns | **admitted** | 2026-12-09 UTC | Pi |

Each admitted scenario passed all six checks: schema, Oracle 5×, no-op/no-drift, baselines,
browser = headless, and no sealed leak.

## Drafts that did not pass, and what I learned

| Draft | Result | Why |
|---|---|---|
| The cheap review, Cheaper and worse, The bill that quadrupled (world 1.0.0) | failed | Faults were planted on published composed components (`software/model-router`, `software/llm-provider`, `software/task-runner`). A scenario can't call their actions or check their state, so there were no fix checks (`no_symptom_checks`). Each also failed the sealed-leak check (`sealed_string_in_tool_result`). I rebuilt the routing path from simulated units whose faults, actions and checks the grader supports. |
| The key that would not let go | failed | `symptom_not_observed` / `symptom_resolves_itself`: the planted key rotation never made the runtime's calls fail in the simulation, so there was nothing to find. Replaced by "Pi forgets after a switch". |

These drafts stay unadmitted in Sim Hours and are not part of the submission.

## Version history of the admitted scenarios

Version 1.0.0 of all three was admitted on world 1.1.0 (8 December 2026) and scored 52/100 by
the AI grader: realism 60/60/20 and sealed half 60 each. The feedback was that there were no cited
sources or real telemetry, the empty-turns premise was invented, and the trails were linear. Version
1.1.0 on world 1.2.0 grounds each mechanism in provider or Pi documentation and in my own session
log, adds a third milestone, gives each decoy a timeline that overlaps the incident, and makes
every fix two steps.
