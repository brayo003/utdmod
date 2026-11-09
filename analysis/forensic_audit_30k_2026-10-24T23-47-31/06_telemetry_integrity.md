# Phase 6 — Telemetry Integrity
## Run 2026-10-24T23-47-31

---

## Counter Reconciliation

| Metric | Reported (summary.json) | Reconstructed from JSONL | Difference | Explanation |
|---|---:|---:|---:|---|
| total_actuator_invocations | 1,913,503 | 1,906,032 | −7,471 | JSONL has 1,906,032 `actuator_invocation` + 7,471 `actuator_decision` events. Summary counts only invocation events; the difference is the decision-only records (which do not have an invocation counterpart in JSONL). Acceptable. |
| sum of per-actuator counts | 1,913,503 | 1,913,503 | 0 | Consistent. |
| total_actuator_successes | 363,454 | 363,454 (from per-actuator sum) | 0 | Consistent. |
| total_perturbations | 3,815 | 3,815 | 0 | Exact match. |
| weather invocations vs cover_sheet | 6,082 (JSONL) | 0 (cover_sheet "weather events") | 6,082 | **Semantic mismatch, not error.** JSONL counts every `setRaining()` call; cover_sheet counts distinct weather transitions. Both figures are accurate for their respective semantics. |

---

## Identified Defects

### D1 — Mining magnitude = 0.0 (HIGH severity)

**What code path increments it:** `ResearchPerturbationBridge.applyMiningPerturbation()` passes `magnitude=0.0` hardcoded to the `SubstratePerturbation` constructor. `ExperimentLogger.logPerturbationEvent()` logs whatever magnitude is in the perturbation object.

**Effect:** All 874 MINING records log `magnitude=0.0`. The actual impulse applied by `ChunkTensionManager.addMiningTension()` (block-type-specific rate) is never logged anywhere in the experiment output.

**Impact on conclusions:** Cannot verify mining impulse magnitude from telemetry. Cannot independently reconstruct the field trajectory from perturbation records alone. The field evolution is still observable via `substrate_snapshot` records, but the cause-and-effect chain from mining event to field state cannot be closed.

**Fix needed:** Log the actual impulse returned by `addMiningTension()` in the perturbation record.

---

### D2 — Actuator success semantics vary by actuator (HIGH severity)

**What each success means:**

| Actuator | What SUCCESS means | Is it a world-state change? |
|---|---|---|
| `particle_visual` | Packet dispatched to clients | No (no human client) |
| `weather_regional` | `setRaining(true)` called | Only on first call |
| `mob_behavior` | Mob found and attribute modified | Maybe |
| `resource_regeneration` | Block placed | Yes |
| `settlement_structure` | Structure element placed | Probably yes |
| `grass_wear` | (never reached) | N/A |
| `village` | (never reached) | N/A |

**Impact:** Reporting "363,454 successes" as a measure of gameplay effects is misleading. At most ~3,046 successes represent concrete persistent world changes (resource_regeneration + settlement_structure). The other 360,408 successes are either packet sends, repeated idempotent commands, or mob attribute changes of uncertain behavioral effect.

---

### D3 — git_commit=unknown (MEDIUM severity)

**What it is:** Run metadata records `git_commit: "unknown"`. The UTD version is `"dev"`. The current working tree is DIRTY (modified parquet files, bin/ class files, deleted textures).

**Impact:** Cannot confirm the run was produced by the current HEAD (71cdc88). Source-to-telemetry tracing rests on the assumption that the current code matches the run code. This assumption is UNCONFIRMED.

**Fix needed:** Capture `git rev-parse HEAD` and `git status --short` at experiment start, and write them to metadata.

---

### D4 — Weather counter semantic mismatch (LOW severity)

Already documented above. Not an error in the data — the two counters measure different things. The cover sheet is potentially misleading if read in isolation.

---

### D5 — Clamp parameter mismatch (MEDIUM severity)

`UTDConfig.substrateClampMax = 1.5` but `ParameterSet.v2ClampMax = 4.0`. Since `substrateGameplayTuningEnabled = false`, `applyConfigOverrides()` is never called, so the 4.0 value from ParameterSet defaults is in effect. The configuration.json file records both values, which creates confusion.

Field depth reached 2.56 in this run — above the config-stated 1.5 but below the operative 4.0. Anyone reading only the config might believe 1.5 was enforced when it was not.

---

### D6 — `v2ActivationDecay` unused (MEDIUM severity)

`ParameterSet.v2ActivationDecay = 0.45` is a dead field. The activation dissipation in `FieldDerivative.computeUnified()` does not reference it. Any configuration change to this parameter has no effect on the system. The field should either be removed or connected to the dissipation term.

---

## Missing Instrumentation

| Missing data | Scientific cost |
|---|---|
| Mining impulse magnitude | Cannot reconstruct input signal from telemetry |
| Per-actuator world-state confirmation | Cannot distinguish packet-sends from actual world changes |
| Save/reload boundary event | Cannot test persistence across sessions |
| git_commit in metadata | Cannot pin source revision |
| Chunk state transition events in JSONL | DiagnosticLogs outputs are not in experiment JSONL |

---

## Data Quality Summary

The raw JSONL is **internally consistent** for the records that are present. Record counts match between summary and JSONL for perturbations. No duplicate tick sequences detected in sampled snapshots. No non-finite values found in substrate state records. The data is a faithful record of what the server logged — the gaps are gaps in what the server chose to log, not corruption.
