# Admission results

World: `software/yohannamerawi-copperline-routing` 1.0.0, 7 components. Project checklist on
8 December 2026: compiles ✓, target domain (software) ✓, observability ✓ (traces, dashboards,
logs), enough components ✓ (7 of 6).

Import & check on the project card (8 December 2026, 15:17 PT): the world and all three
scenarios compile; each scenario's sealed half was sent.

| Scenario | Id | Admission | Date | Notes |
|---|---|---|---|---|
| The bill that quadrupled | yohannamerawi-cold-prefix | _pending_ | | |
| The cheap review | yohannamerawi-floor-goes-quiet | _pending_ | | |
| Cheaper and worse | yohannamerawi-quiet-fallback | _pending_ | | |

## Known simplifications

- Faults are planted on Sim Hours' published software components (`software/model-router`,
  `software/llm-provider`, `software/task-runner`, `software/usage-meter`). A scenario cannot yet
  call those components' own actions, so the solver's actions are recorded choices: the grader
  scores which action is taken and penalises the unsafe one, but the action does not change the
  simulation. For that reason the scenarios have no containment or fix checks (rubric weights
  `contained: 0`, `fixed: 0`). A perfect solve scores on milestones (2 × 30) and root cause (40).
- Engine advice, traces, the policy diff and the Pi image log are static evidence written by hand.
  The routing dashboard, provider status, cost dashboard and Pi sessions dashboard are computed by
  the simulation and change with the fault.
