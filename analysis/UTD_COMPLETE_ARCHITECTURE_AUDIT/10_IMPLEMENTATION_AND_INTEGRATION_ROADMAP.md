# 10 — Implementation and integration roadmap (audit recommendations)

No code changes are made by this audit. Priorities are ordered by reducing uncertainty and activating existing value before expanding functionality.

| Priority | Task | Basis / affected areas | Dependencies | Acceptance criteria / validation |
|---:|---|---|---|---|
| 1 | Confirm target Minecraft instance and compatible mod/loader set | Actual launcher profile was not accessible; asset metadata conflicts with declared Loader 0.15.10 | Owner identifies SKLauncher instance | Profile inventory with MC/Loader/API and loaded JAR IDs; no duplicate/conflicting providers. |
| 2 | Complete source call/reachability pass for remaining production classes | 276 files metadata-only in this inventory | None | Every file caller/status and tests documented; unreachable/legacy labels supported by call-site evidence. |
| 3 | Trace visualization from server state to client renderer | `network/`, `client/renderer/overlay/visual/` | 2 | Packet sender→receiver→render mapping; screens/features and runtime screenshots/telemetry. |
| 4 | Trace and characterize input channels | events, signals, player, research, mining | 2 | Input contract table for each vanilla action, units, caps, loaded-state safety and tests. |
| 5 | Review scheduling, cache lifecycle, retained-state complexity | `ChunkTensionData`, `InterpretationService`, ecology managers | 2 | No unbounded map or lifecycle retention without explicit policy; focused tests and later AWE-8 benchmark. |
| 6 | Verify native ecological actuators live | region succession and vegetation/world writes | Compatible development instance | Actual world changes, safety boundaries, persistence/reload and no forced load demonstrated. |
| 7 | Select AI system; evaluate MobAwareness first only if loader/API allows | Mob candidate JARs and UTD conditioning | 1; API inspection | Demonstrate available stable event/API; adapter input provenance; coexistence test with UTD; one primary AI behavior provider. |
| 8 | Integrate Scriptor observation if a supported event/API exists | Scriptor JAR/source docs and UTD event/input contract | 1, 4 | Cast/ritual event observed once, normalized and recorded; no spell logic duplicated; integration test. |
| 9 | Decide JustQuests based on demo narrative | JustQuests candidate and missing event integration | 1 | Retain only if quest objectives add meaningful demonstration; if used, quests remain presentation/progression layer. |
| 10 | Build numerical + visual demonstration dashboard from existing telemetry | `experiment`, `replay`, client visualization | 3, 4 | Same session offers field values/timeseries and visible effect; provenance and state identity visible. |
| 11 | Return to AWE-8 performance gate | Current roadmap milestone; explicitly outside this audit | 2, 5 and project authorization | Required scale workloads, memory/timing/backlog and resource bounds evidenced. |
| 12 | Conduct live campaign | Existing `demo/slim/live_campaign` | AWE-8 pass and compatible profile | Actual Minecraft effects, persistence, player interventions and runtime costs recorded. |

Do not start by adding new substrate dimensions. First expose and verify current five-field, environmental, interpretation and visualization path.
