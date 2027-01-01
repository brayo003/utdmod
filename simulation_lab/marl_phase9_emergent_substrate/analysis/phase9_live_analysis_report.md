# Phase 9F Live Mobile-Skeleton Analysis

- Script version: `phase9-live-analysis-v1`
- Generated UTC: `2027-01-01T12:42:49Z`
- Primary sessions: `FULL_substrate_enabled_final2`, `SUBSTRATE_DISABLED_final2`
- Analysis window: telemetry at/after session setup marker for the four freshly spawned skeleton UUIDs; raw pre-marker diagnostics excluded from primary metrics.

## Condition Summary

| Metric | FULL substrate enabled | SUBSTRATE_DISABLED |
|---|---:|---:|
| Decisions (post-setup) | 378 | 181 |
| Unique entities | 4 | 4 |
| Active decision tick span | 440 | 440 |
| Effective HOLD | 0.071 | 0.022 |
| Effective APPROACH | 0.696 | 0.680 |
| Effective RETREAT | 0.233 | 0.298 |
| Effective REPOSITION | 0.000 | 0.000 |
| Effective AIM | 0.000 | 0.000 |
| Effective FIRE | 0.000 | 0.000 |
| Effective EVADE | 0.000 | 0.000 |
| Coordination override disabled decisions | 378 / 378 | 181 / 181 |
| COMMAND_ACCEPTED accepted / rejected | 342 / 9 | 174 / 3 |
| PHYSICAL_RESPONSE_OBSERVED | 333 | 169 |
| PHYSICAL_RESPONSE_BLOCKED | 12 | 3 |
| NO_PHYSICAL_RESPONSE | 28 | 4 |
| ACTION_TIMEOUT | 0 | 4 |
| Observed displacement mean / median | 0.906 / 0.951 | 0.908 / 0.952 |
| Collisions / immobilized / navigation_failure | 0 / 0 / 333 | 0 / 0 / 169 |
| Attack attempted / hit / projectile observed | 0 / 0 / 0 | 0 / 0 / 0 |
| Task outcomes / success rate | 346 / 0.419 | 176 / 0.670 |
| Task outcomes in-zone / outside / no-position | 145 / 201 / 0 | 118 / 54 / 4 |
| Substrate contributions accepted/applied | 356 | 0 |
| Unique observed contribution IDs in policy observations | 1630 | 0 |
| Decisions with observed contribution IDs | 378 / 378 | 0 / 181 |
| Decisions without task outcome event (pending cutoff) | 32 | 5 |
| Collective task: entities present at END / in zone | 4 / 2 | 1 / 1 |
| Collective task: all 4 present+in-zone at END | False | False |

## Common 300-Tick Horizon Sensitivity

| Condition | Decisions | Effective actions | Physical observed | Mean displacement | Task outcomes | Task success rate | Entities |
|---|---:|---|---:|---:|---:|---:|---:|
| FULL | 247 | {'APPROACH': 195, 'HOLD': 9, 'RETREAT': 43} | 231 | 0.899 | 238 | 0.479 | 4 |
| SUBSTRATE_DISABLED | 156 | {'APPROACH': 105, 'HOLD': 3, 'RETREAT': 48} | 150 | 0.910 | 153 | 0.673 | 4 |

## Linked Lifecycle Integrity Checks

### FULL
- `all_analyzed_decisions_from_spawned_uuids`: True
- `all_decisions_published_only`: True
- `all_decisions_no_deterministic_override`: True
- `no_duplicate_decision_ids`: True
- `execution_ids_unique_per_command_and_linked_to_one_decision`: True
- `all_lifecycle_ids_link_to_decisions`: True
- `at_most_one_task_outcome_per_decision`: True
- `command_acceptance_distinct_from_physical_response`: True
- `physical_response_distinct_from_task_outcome`: True
- unique decision IDs: 378
- unique execution IDs: 351
- decisions observed contribution IDs mean: 163.54761904761904
- published epoch mismatches/missing: 0
- task outcome by physical state: {"('NO_PHYSICAL_RESPONSE', True, 'IN_TASK_ZONE')": 1, "('PHYSICAL_RESPONSE_BLOCKED', False, 'OUTSIDE_TASK_ZONE')": 8, "('PHYSICAL_RESPONSE_BLOCKED', True, 'IN_TASK_ZONE')": 4, "('PHYSICAL_RESPONSE_OBSERVED', False, 'OUTSIDE_TASK_ZONE')": 193, "('PHYSICAL_RESPONSE_OBSERVED', True, 'IN_TASK_ZONE')": 140}

### SUBSTRATE_DISABLED
- `all_analyzed_decisions_from_spawned_uuids`: True
- `all_decisions_published_only`: True
- `all_decisions_no_deterministic_override`: True
- `no_duplicate_decision_ids`: True
- `execution_ids_unique_per_command_and_linked_to_one_decision`: True
- `all_lifecycle_ids_link_to_decisions`: True
- `at_most_one_task_outcome_per_decision`: True
- `command_acceptance_distinct_from_physical_response`: True
- `physical_response_distinct_from_task_outcome`: True
- unique decision IDs: 181
- unique execution IDs: 177
- decisions observed contribution IDs mean: 0.0
- published epoch mismatches/missing: 0
- task outcome by physical state: {"('ACTION_TIMEOUT', False, 'NO_POSITION_MEASUREMENT')": 4, "('PHYSICAL_RESPONSE_BLOCKED', True, 'IN_TASK_ZONE')": 3, "('PHYSICAL_RESPONSE_OBSERVED', False, 'OUTSIDE_TASK_ZONE')": 54, "('PHYSICAL_RESPONSE_OBSERVED', True, 'IN_TASK_ZONE')": 115}

## Probe Controls

### NoAI:1b negative mobility probe (`probe_noai`)
- events: {'COMMAND_ACCEPTED': 6, 'DECISION_SELECTED': 95, 'NO_PHYSICAL_RESPONSE': 89, 'PHYSICAL_RESPONSE_BLOCKED': 6, 'TASK_OUTCOME_RECORDED': 6}
- command_accepted true/false: 0 / 6
- physical state counts: {'PHYSICAL_RESPONSE_BLOCKED': 6, 'NO_PHYSICAL_RESPONSE': 89}
- decision actions: {"('APPROACH', 'HOLD', 'FALLBACK', 'TARGET_MISSING')": 89, "('RETREAT', 'RETREAT', 'APPLIED', 'ACTION_ALLOWED')": 6}
- note: Probe was run before the setup marker and isolated fresh-world reruns; only used as a diagnostic negative/positive mobility probe.

### NoAI:false positive mobility probe (`probe_ai`)
- events: {'COMMAND_ACCEPTED': 197, 'DECISION_SELECTED': 291, 'NO_PHYSICAL_RESPONSE': 98, 'PHYSICAL_RESPONSE_BLOCKED': 2, 'PHYSICAL_RESPONSE_OBSERVED': 191, 'TASK_OUTCOME_RECORDED': 197}
- command_accepted true/false: 195 / 2
- physical state counts: {'NO_PHYSICAL_RESPONSE': 98, 'PHYSICAL_RESPONSE_BLOCKED': 2, 'PHYSICAL_RESPONSE_OBSERVED': 191}
- decision actions: {"('APPROACH', 'APPROACH', 'APPLIED', 'ACTION_ALLOWED')": 192, "('APPROACH', 'HOLD', 'FALLBACK', 'DECISION_COOLDOWN')": 3, "('APPROACH', 'HOLD', 'FALLBACK', 'TARGET_MISSING')": 51, "('APPROACH', 'HOLD', 'FALLBACK', 'VANILLA_GOAL_OWNERSHIP')": 14, "('HOLD', 'HOLD', 'HOLD', 'HOLD_REQUESTED')": 2, "('RETREAT', 'HOLD', 'FALLBACK', 'DECISION_COOLDOWN')": 24, "('RETREAT', 'RETREAT', 'APPLIED', 'ACTION_ALLOWED')": 5}
- note: Probe was run before the setup marker and isolated fresh-world reruns; only used as a diagnostic negative/positive mobility probe.

## Caveats

- Substrate-enabled adds accepted contributions and published ledger entries; in the 300-tick common horizon compare action/task distributions. Live sessions also differ because entities can leave the platform or die when executing learned RETREAT actions. Headless eval/ablations provide the controlled causal tests; live data confirms physical execution and substrate-mediated differences.
- Conditions are closed-loop runs with slightly different captured tick spans; compare rates and use common-horizon sensitivity too.
