# UTD Forensic Audit — Executive Verdict
## Run 2026-10-24T23-47-31

**Audit date:** 2026-10-25  
**Auditor:** Independent forensic analysis from raw telemetry and source code  
**Source HEAD:** 71cdc8875e712b838ddfa55b88f0e2c9638e3411 (main, DIRTY)  
**Source-to-run match:** LOW CONFIDENCE (git_commit=unknown in run metadata)

---

## 1. What exactly was the selected 30k run?

Run ID `2026-10-24T23-47-31`, started 2026-10-24T20:47:31Z, ended 2026-10-24T21:13:07Z (25.6 minutes wall clock). Single automated bot (`bot_type=mixed`, `bot_seed=0`) mining and moving in a flat world (`world_seed=42069`). Server stopped externally (`status=server_stop`). Gameplay tuning disabled; default laboratory ParameterSet parameters apply.

Primary telemetry: `run/logs/utd_experiments/2026-10-24T23-47-31/experiment.jsonl` (799 MB, 2,079,955 lines).

---

## 2. What does "30k" count?

**30k = `final_tick = 30,414` — the experiment-internal tick counter, NOT JSONL records.**

The experiment-internal tick counter increments every server tick (one tick = 50 ms nominal). Substrate integration runs every 5 ticks. So 30,414 ticks ≈ 6,082 integration steps over ~25.6 minutes. The JSONL contains 2,079,955 lines.

---

## 3. How many records were actually analyzed?

| Record type | Count | Source |
|---|---:|---|
| Total JSONL lines | 2,079,955 | Streamed `experiment.jsonl` |
| `run_start` / `run_end` | 2 | JSONL |
| `actuator_invocation` | 1,906,032 | JSONL |
| `actuator_decision` (SUCCESS-only) | 7,471 | JSONL |
| `substrate_snapshot` | 83,210 | JSONL |
| `interpretation_snapshot` | 79,395 | JSONL |
| `perturbation` | 3,815 | JSONL |
| `field_summary` | 30 | JSONL |
| Unique chunks | 339 | JSONL |
| Substrate snapshots (sampled ZIP) | 16,642 | `substrate_snapshots_sampled.json` |
| Interpretation snapshots (sampled) | 15,879 | `interpretation_snapshots_sampled.json` |
| Perturbations (full ZIP) | 3,815 | `perturbations_all.json` |
| Field summaries (ZIP) | 30 | `field_summaries.json` |

---

## 4. Did the production field demonstrably evolve?

**YES — the field evolved substantially and in a physically meaningful pattern.**

Primary evidence from chunk (15,-2) sampled snapshots (367 observations over 30,000 ticks):

| Phase | Tick | Activation | Memory | Depth |
|---|---:|---:|---:|---:|
| Baseline (no input) | 20 | 0.00012 | 0.000 | 0.003 |
| First perturbation response | ~1567 | 0.023 | 0.000 | 0.057 |
| Activation peak | ~3692 | 0.903 | 0.583 | 1.19 |
| Relaxation / memory-dominated | ~5780 | 0.208 | 1.265 | 0.00 |
| Stabilized memory plateau | ~20000 | 0.191 | 1.658 | 0.49 |
| Final | ~30000 | 0.184 | 1.728 | 0.63 |

Field summaries confirm global activation_mean rose from 6.2×10⁻⁶ at tick 1000 to 0.217 at tick 30,000, and memory_mean rose from 0 to 1.237.

**The field evolves in three identifiable phases: rapid excitation (ticks 1500-4000), activation decay with memory persistence (ticks 4000-14000), and quasi-steady memory-dominated state (ticks 14000-30000).**

---

## 5. Did the equations behave according to the implemented rules?

**MOSTLY YES, with one important discrepancy.**

All 8 independent equation fixtures passed:
- Zero-input stability: PASS
- Single perturbation drives activation: PASS
- Decay with no input: PASS
- Memory formation above threshold: PASS
- Memory blocked below threshold: PASS
- Saturation at high state values: PASS
- Structural resistance attenuates input: PASS
- Depth slows memory decay: PASS

**Key discrepancy found:** `ParameterSet.v2ActivationDecay = 0.45` is **not used** in `FieldDerivative.computeUnified()`. The actual dissipation term is `(0.015 + 0.025·memSusc + 0.020·depSusc)·A + 0.04·A²`. The config field name is misleading. This does not break the equations but means documentation referencing "activation decay = 0.45" does not describe what the code actually does.

---

## 6. Did spatial transport demonstrably occur?

**PARTIALLY VERIFIED — consistent with transport but not directly provable from telemetry.**

- Transport field is non-zero in a measurable fraction of substrate snapshots.
- `SubstrateTransport.computeIncoming()` is invoked for every loaded chunk using a pre-integration snapshot (correct double-buffer semantics).
- Neighboring chunks of the primary source chunk (15,-2) show elevated activation in the sampled data.
- **Limitation:** telemetry does not log individual transport events; correlation with neighbors is consistent with transport but cannot rule out coincident direct perturbation. Only one chunk receives direct perturbations, so the mechanism is in place but rigorously confirming transport would require observing a zero-perturbation chunk that changes state.

---

## 7. Did memory behave as intended?

**YES — memory behaves as designed.**

- Memory formation is gated by `memoryFormationThreshold = 0.02`. Confirmed: memory remains zero for many early ticks when activation is below threshold, then rises sharply after tick 1500.
- Peak memory in primary chunk: 1.728 (below `memoryMaximum = 2.0` hard ceiling).
- Memory persists after activation declines (ticks 5000+): activation falls but memory continues to accumulate slowly — correct behavior for a "world memory" system.
- Memory decay rate (0.0002) is slow by design; no relaxation phase available to test full recovery.
- **Untested:** memory persistence across server restart/reload.

---

## 8. Did interpretation produce meaningful distinctions?

**PARTIALLY — differentiation exists but is modest.**

- 2 STRAINED regions formed by run end (thresholds: STRAINED ≥ 0.35, FRACTURED ≥ 0.60).
- ecological_stress ranged from ~0.55 (baseline) to higher values during peak activity.
- Corridor strength = 0.0 throughout (no corridors formed).
- Region count fluctuated (peaked at 5 at tick 15000, settled to 2 by tick 24000).
- The interpretation layer did produce differentiated state-driven outputs, but the single-chunk-focus experiment limited diversity.

---

## 9. Which actuators caused verified world changes?

| Actuator | Invocations | Successes | Verified world change |
|---|---:|---:|---|
| `resource_regeneration` | 318,999 | 2,654 | LIKELY — block placements (0.83% success rate) |
| `settlement_structure` | 317,734 | 391 | POSSIBLY — structure placements (0.12%) |
| `mob_behavior` | 317,672 | 36,655 | POSSIBLY — mob attribute changes (11.5%); behavior change unconfirmed |
| `weather_regional` | 6,082 | 6,082 | YES — rain started once (confirmed by `setRaining(true)` effect field) |
| `particle_visual` | 317,672 | 317,672 | NO — packets sent but no human client connected |
| `grass_wear` | 317,672 | 0 | NO — zero successes |
| `village` | 317,672 | 0 | NO — no villages in loaded chunks |

**The only unambiguously verified distinct gameplay change: one rain event.** Resource_regeneration's 2,654 block placements are the next most concrete effect but were not independently confirmed in post-run world state.

---

## 10. Which visual effects are verified to have been visible?

**NONE can be verified.**

The run used an automated bot with no connected human Minecraft client. Particle packets were sent (317,672 times) but require a client renderer to be visible. Sound events require a client audio engine. HUD updates were sent but unobservable. No human player was present to observe any visual effect.

---

## 11. Did state persist through a save/reload?

**NOT TESTED.** The run ended by `server_stop` with no subsequent reload. ChunkTensionData serialization code exists and includes D1/D2/D3 robustness fixes (validates ordinal bounds, finite values, touch() on restore), but was not exercised during this run.

---

## 12. Which claims were contradicted?

No claims are outright **CONTRADICTED BY EVIDENCE** in the strong sense. However two situations are close:

1. **Cover sheet reports "0 weather events"** while JSONL shows 6,082 `weather_regional` invocations. Not a contradiction — different counters — but the cover sheet is misleading.

2. **`configured_substrate_clamp_max = 1.5`** in the config, but the **effective clamp is 4.0** because gameplay tuning is disabled. States reached depth = 2.56, exceeding the config-advertised limit. The parameter's documented purpose is misleading.

---

## 13. Which claims remain untested?

- **Save/reload persistence** (Claim 13): no reload occurred.
- **Reproducibility from repository** (Claim 16): git_commit=unknown, working tree dirty.
- **Visual effects visible to players** (Claim 11): no human client connected.

---

## 14. Three most consequential defects

**Defect 1 (HIGH): Mining perturbation magnitude = 0.0 in all telemetry records.**  
All 874 MINING events log `magnitude=0.0`. The actual substrate impulse is injected by `ChunkTensionManager.addMiningTension()` using block-type-dependent rates that are never logged. The perturbation telemetry cannot be used to reconstruct the applied mining impulse. This makes it impossible to independently verify input strength from logs alone.

**Defect 2 (HIGH): Actuator success semantics are actuator-specific and misleading in aggregate.**  
The total reported "363,454 successes" is not a measure of world-state changes. `particle_visual` contributes 317,672 "successes" that are packet sends with no human client. `weather_regional` contributes 6,082 "successes" that are all from repeatedly re-issuing `setRaining(true)` after a single rain event started. The total success count should never be reported as "number of gameplay effects produced."

**Defect 3 (MEDIUM): `v2ActivationDecay` config field is unused in production equations.**  
`ParameterSet.v2ActivationDecay = 0.45` is set in configuration but not referenced in `FieldDerivative.computeUnified()`. Any tuning attempt that modifies this value will have zero effect. The actual dissipation behavior is governed by the hardcoded nonlinear term `(0.015 + 0.025·memSusc + 0.020·depSusc)·A + 0.04·A²`.

---

## 15. Classification

**C — A mathematically coherent prototype with unverified gameplay.**

Evidence for classification C:
- The substrate field demonstrably evolves according to implemented equations (8/8 fixtures pass).
- Spatial organization (regions) and temporal memory are observable.
- The dynamical behavior is consistent with the documented nonlinear substrate model.
- However, gameplay consequences (actuator effects, visual presentation, player experience) are essentially unverified in this run: no human client, 2 of 7 actuators produce zero world changes, particle effects are unconfirmed, and save/reload is untested.
- Telemetry has significant gaps (missing mining magnitudes, misleading success counts, unknown source revision).

**The substrate is working. The gameplay layer is not validated.**

---

## 16. Minimum next experiment to resolve the largest remaining uncertainty

**Run a 30-minute session with one human player (not a bot) who:**
1. Mines 100 blocks in chunk A, then completely leaves the area for 1000 ticks.
2. Returns to observe chunk A and its immediate neighbors.
3. Saves and reloads the world mid-session.
4. Observes visual effects (particles, HUD).

**Required instrumentation additions:**
- Log the actual impulse magnitude applied by `addMiningTension()` in the perturbation record (not just 0.0).
- Log post-reload substrate state separately from pre-reload state.
- Record `actuator_success` only when a distinct world-state change occurred (not for repeated idempotent calls).

This would resolve transport, save/reload persistence, visual visibility, and impulse tracing in one experiment.

---

*Generated by `audit_phase1_to_10.py` — 2026-10-25*
