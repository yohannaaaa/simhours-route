# Admission results

World `software/yohannamerawi-copperline-routing` 1.1.0, 7 components (4 simulated units:
route queue, Pi runtime with pi-route, model provider, decision traces; the published
`software/usage-meter@1.0.0` cost dashboard; POLICY.md and runbook; #pi-routing). Project
checklist on 8 December 2026, 18:47 PT: all six items green.

| Scenario | Id | Admission | Checked | Caused by |
|---|---|---|---|---|
| Sub-tasks that never come back | yohannamerawi-lost-subtasks | **admitted** | 2026-12-08 PT | my plugin |
| The sub-task storm | yohannamerawi-fanout-429 | **admitted** | 2026-12-08 PT | my plugin |
| Pi forgets after a switch | yohannamerawi-empty-turns | **admitted** | 2026-12-08 PT | Pi |

Each admitted scenario passed all six checks: schema, Oracle 5×, no-op/no-drift, baselines,
browser = headless, and no sealed leak.

## Drafts that did not pass, and what I learned

| Draft | Result | Why |
|---|---|---|
| The cheap review, Cheaper and worse, The bill that quadrupled (world 1.0.0) | failed | Faults were planted on published composed components (`software/model-router`, `software/llm-provider`, `software/task-runner`). A scenario can't call their actions or check their state, so there were no fix checks (`no_symptom_checks`). Each also failed the sealed-leak check (`sealed_string_in_tool_result`). I rebuilt the routing path from simulated units whose faults, actions and checks the grader supports. |
| The key that would not let go | failed | `symptom_not_observed` / `symptom_resolves_itself`: the planted key rotation never made the runtime's calls fail in the simulation, so there was nothing to find. Replaced by "Pi forgets after a switch". |

These drafts stay unadmitted in Sim Hours and are not part of the submission.
