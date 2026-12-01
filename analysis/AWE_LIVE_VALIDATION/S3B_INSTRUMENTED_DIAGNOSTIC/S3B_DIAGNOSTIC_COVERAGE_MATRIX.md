# S3-B Instrumented Recovery Diagnostic — Coverage Matrix

**Authorization:** "S3-B Instrumented Recovery Diagnostic — Execution Authorization" (§5 instrumentation, §9 coverage matrix, §10 verdicts)
**Experiment ID allocated:** `S3B-DIAG-1` (status: **ALLOCATED / NOT STARTED — BLOCKED at preflight**)
**Build under investigation:** `utdmod-1.4.0-road-ecology.jar`, SHA-256 `61a47d98…`
**Date:** 2026-11-24 (EAT)

---

## 0. How to read this matrix

The matrix reports, for **every field mandated by §5.1–§5.7**, whether the value can be produced from the **deployed build** using **read-only** means (existing JSONL telemetry, existing `/utdserver` commands, existing persisted-NBT reads, or the established census harness):

| Status | Meaning |
|---|---|
| **RECORDED** | Obtainable read-only from the deployed build (emitted telemetry, command surface, persisted state, or census harness). |
| **NOT RECORDED** | **Not obtainable** from the deployed build by any read-only means. Producing it requires a **source instrumentation change**, which §5 forbids under this authorization. |
| **NOT APPLICABLE** | The field has no meaning for this build/experiment (e.g. presupposes an executed run that was never started, or refers to a quantity the model does not compute). |

**Critical qualifier.** Because the diagnostic was **not executed** (see `S3B_INSTRUMENTED_DIAGNOSTIC_REPORT.md`, verdict **BLOCKED**), **no runtime values were collected for any field row below**. This matrix therefore reports **capability**, not observations: for every **NOT RECORDED** field, a run of the deployed build would still produce **nothing**, and the field can only be produced by source instrumentation.

No missing field is represented as `0`. Where a field is missing, the **consequence** column states the effect on the analysis.

**Evidence basis for "RECORDED" (read-only surfaces verified during preflight):**

- JSONL telemetry `logs/utd_experiments/<run_id>/experiment.jsonl(.gz)` — event types actually observed in live run `2026-11-24T15-42-46`: `actuator_invocation`, `substrate_snapshot`, `run_start`, `semantic_provenance`.
- `ExperimentLogger` source emits exactly: `run_start`, `actuator_invocation`, `actuator_decision`, `perturbation_applied`, `integration_step`, `substrate_snapshot`, `interpretation_snapshot`, `perturbation`, `field_summary`, `run_end` (and `semantic_provenance` from the provenance layer).
- `/utdserver chunkinfo <x> <z>` → `[UTD-CHUNK]`, `[UTD-CHUNK-FIELD]` (A/M/D/B/S/T), `[UTD-CHUNK-ECO]` (succession stage/deg/ground/vegetation/regeneration/stability + aggregate `localUpdates`/`regionalUpdates`/`blocksApplied`).
- `/utdserver ecology` → `[UTD-ECOLOGY-REGION]` per-region means.
- Persisted `data/utd_region_state.dat` → `localUnits` records (stage, deg, rec, regen, veg, ground, stab), read by the established NBT tooling.
- Surface census harness `runtime/s3_surface_census.py` → persisted block/cover histograms for a chunk.

**Every field below is, by construction, either per-update or point-in-time.** §5 requires **per-update** records for §5.1–§5.4 and §5.6 and explicitly warns: *"Do not record only aggregate counters. Preserve per-update records."* and *"Do not substitute expected cadence arithmetic for actual target-specific selection records."* The build emits **no per-update records of any of these categories**.

---

## 1. §5.1 — Succession transition (per target-unit update)

| # | Required field | Status | Source / why | Consequence if absent |
|---|---|---|---|---|
| 1 | Experiment ID | **RECORDED** | `run_start.run_id` (run-level only). | None for run identity; not sufficient for per-update correlation. |
| 2 | Game tick | **RECORDED** | `tick` present on `substrate_snapshot`, `actuator_invocation`, etc. | Available, but not tied to a succession update (no such event). |
| 3 | **Local update sequence number** | **NOT RECORDED** | Only aggregate `local_succession_updates` counter exists; no per-unit sequence index is emitted. | Cannot order/enumerate the target unit's actual updates — required for per-update reconstruction. |
| 4 | Region ID | **RECORDED** | `/utdserver regioninfo`, `[UTD-…-REGION] identity=`. | Available at sampling time; not stamped on updates. |
| 5 | Target chunk/unit coordinates | **RECORDED** | `chunk` on telemetry; command args. | Available. |
| 6 | Stage before / after | **NOT RECORDED (per-update)** | Only point-in-time stage via `chunkinfo[UTD-CHUNK-ECO]` / NBT dump. | Cannot observe the transition caused by a specific update. |
| 7 | Degradation severity before / after | **NOT RECORDED (per-update)** | Point-in-time `deg` sampled only. | Cannot compute the per-update delta. |
| 8 | Recovery progress before / after | **NOT RECORDED (per-update)** | Point-in-time `rec` available only via NBT `localUnits` dump (not in `chunkinfo`). | Cannot observe increase **or** reset per update. |
| 9 | Regeneration potential before / after | **NOT RECORDED (per-update)** | Point-in-time `regen` sampled only. | Cannot attribute regen change to an update. |
| 10 | **Did the update execute `recover()` / `degrade()` / neither** | **NOT RECORDED** | `SuccessionModel.update` branch is never logged. | **Directly blocks §8 Q1–Q3.** |
| 11 | **Exact reason for the selected branch** | **NOT RECORDED** | `energy > 0.0` / `support > 0.0` test not logged. | Blocks attribution of each degradation/recovery event. |
| 12 | **Whether `degrade()` reset recovery progress** | **NOT RECORDED** | Reset (`setRecoveryProgress(0.0)`) not logged. | Only *inferable* from sampled signatures (`regen≈0.9, rec=0.000`), never observed. |
| 13 | Whether recovery progress increased during the update | **NOT RECORDED** | No per-update delta. | Blocks §8 Q1. |

---

## 2. §5.2 — Disturbance decomposition (per update)

| # | Required field | Status | Source / why | Consequence if absent |
|---|---|---|---|---|
| 1 | Fresh disturbance consumed this update | **NOT RECORDED** | `freshDisturbance` / `consumeFreshDisturbance()` internal; never emitted. | **§8 Q3 cannot be answered.** |
| 2 | Decaying local disturbance memory | **NOT RECORDED** | Historical memory term internal; never emitted. | Cannot separate current disturbance from residual memory. |
| 3 | Neighbour pressure **before** gating | **NOT RECORDED** | `transitionZoneNeighbourPressure` input mean not logged. | **§8 Q4 cannot be answered.** |
| 4 | Neighbour pressure **after** gating | **NOT RECORDED** | Spread-only gate output not logged. | Cannot verify Rule N behaviour at runtime. |
| 5 | Active disturbance passed into succession | **NOT RECORDED** | Combined `disturbanceEnergy` argument not logged. | Cannot attribute degradation energy. |
| 6 | Other energy contribution + its source | **NOT RECORDED** | No decomposition is emitted. | Cannot enumerate energy contributions. |

> §5.2 states: *"Record the source of each contribution. Do not combine values before logging them."* The build **combines before any logging point exists** — the decomposition is never exposed.

---

## 3. §5.3 — Recovery support and regeneration (per update)

| # | Required field | Status | Source / why | Consequence if absent |
|---|---|---|---|---|
| 1 | Substrate mean tension | **RECORDED** | `[UTD-CHUNK-FIELD] T=`; `substrate_snapshot` (activation/memory); region `meanT`. | Available at sampling; not bound to an update. |
| 2 | Low-tension tick count | **NOT RECORDED** | Internal gate counter (`RECOVERY_MIN_LOW_TENSION_TICKS` path) not emitted. | Cannot verify the recovery-support gate input. |
| 3 | **Recovery-support value** | **NOT RECORDED** | `recoverySupport` argument never emitted. | **§8 Q5 cannot be answered** (cannot confirm positive local support). |
| 4 | Regeneration potential before / after | **NOT RECORDED (per-update)** | Point-in-time `regen` only. | Cannot bind regen to an update. |
| 5 | Support / regeneration eligibility gates | **NOT RECORDED** | Gate outcomes not logged. | Cannot tell which gate gated. |
| 6 | Exact reason a gate passed or failed | **NOT RECORDED** | Not logged. | Blocks §8 Q5/Q6. |

> §5.3 states: *"Do not infer positive local support from a regional `REGION_RECOVERING` event or regional stress reaching zero."* No per-unit support value exists to record, so this requirement cannot be satisfied read-only.

---

## 4. §5.4 — Ground-restoration path (traced **independently** of vegetation cover)

| # | Required field | Status | Source / why | Consequence if absent |
|---|---|---|---|---|
| 1 | Was the ground-restoration branch **evaluated**? | **NOT RECORDED** | `applyRecoveryStage`/`applyGrowing`/`applyRecovery` execution not logged. | **§8 Q7 cannot be answered.** |
| 2 | Was the unit **eligible**? | **NOT RECORDED** | Eligibility predicate not logged. | Blocks §8 Q8. |
| 3 | Exact eligibility conditions + input values | **NOT RECORDED** | Inputs not logged. | Cannot reconstruct why restoration did/didn't proceed. |
| 4 | Was an action **selected**? | **NOT RECORDED** | Selection not logged. | Blocks §8 Q8. |
| 5 | Selected action + intended block transformation | **NOT RECORDED** | Not logged. | Cannot identify attempted transformation. |
| 6 | Was the mutation **attempted**? | **NOT RECORDED** | `TerrainMutationSafety.restoreGroundToGrass` call not logged. | Cannot distinguish "never attempted" from "attempted and rejected". |
| 7 | Mutation **accepted / rejected** | **NOT RECORDED** | Not logged. | Blocks §8 Q8. |
| 8 | Exact rejection reason | **NOT RECORDED** | Not logged. | Blocks §8 Q8. |
| 9 | Block state immediately before / after the attempt | **RECORDED (sampled only)** | Surface census (`s3_surface_census.py`) at chosen ticks. | Coarse: cannot bind a delta to a specific attempt. |
| 10 | Persisted after subsequent updates + save/reload | **RECORDED** | Persisted census after reload. | Survives; available. |

> §5.4 states: *"Do not treat a vegetation actuator rejection as proof that ground restoration was rejected."* The build provides **no** ground-restoration telemetry at all, so this required separation cannot be evidenced.

---

## 5. §5.5 — AWE-5 vegetation actuator (per invocation)

| # | Required field | Status | Source / why | Consequence if absent |
|---|---|---|---|---|
| 1 | Invocation tick | **RECORDED** | `actuator_invocation.tick`. | Available. |
| 2 | **Input vegetation condition** | **NOT RECORDED** | `logActuatorInvocation` logs substrate activation/memory/capacity/readiness/depth — **not** the ecology `vegetationCondition` the gate tests. | Cannot verify the actual gate input per call. |
| 3 | Minimum vegetation condition | **NOT RECORDED (in telemetry)** | `MIN_VEGETATION_CONDITION` is a source constant (0.35); not emitted per call. | Value known from source but not recorded per invocation. |
| 4 | Every other relevant gate input | **NOT RECORDED** | Substrate-authorisation / cooldown inputs not all logged. | Cannot fully reconstruct gate state. |
| 5 | Selected action | **PARTIAL — RECORDED** | `intent` (interpretation primary intent) logged; action not. | Action selection not directly recorded. |
| 6 | Returned result / rejection code | **RECORDED** | `observed_outcome` (e.g. `THRESHOLD_NOT_MET`). | Available. |
| 7 | **Exact gate responsible for rejection** | **NOT RECORDED** | All gate failures at `EcologicalVegetationActuator.actuate()` collapse to a single `THRESHOLD_NOT_MET` (no distinct codes per gate). | **§8 Q9 cannot be answered** — cannot attribute a rejection to a specific gate. |

> §5.5 states: *"Verify the actual inputs and rejection path during this experiment rather than assuming every invocation failed for the same reason."* The build **cannot** distinguish rejection reasons, so every failure is indistinguishable from the log.

---

## 6. §5.6 — Scheduler selection (per target selection)

| # | Required field | Status | Source / why | Consequence if absent |
|---|---|---|---|---|
| 1 | Exact game tick of selection | **NOT RECORDED** | `selectChunks(...)` return not logged. | **§8 Q10 cannot be answered.** |
| 2 | Region ID (per selection) | **NOT RECORDED** | Not logged per selection. | Cannot bind selection to region. |
| 3 | Chunk coordinates (per selection) | **NOT RECORDED** | Not logged per selection. | Cannot confirm target was selected. |
| 4 | Scheduler queue position | **NOT RECORDED** | Not logged. | Unavailable. |
| 5 | Update executed vs skipped | **NOT RECORDED** | Not logged. | Cannot distinguish skip from no-selection. |
| 6 | Skip reason | **NOT RECORDED** | Not logged. | Unavailable. |

> §5.6 states: *"Do not substitute expected cadence arithmetic for actual target-specific selection records."* No target-specific selection records exist in the build.

---

## 7. §5.7 — Control region

| # | Required field | Status | Source / why | Consequence if absent |
|---|---|---|---|---|
| 1 | Surface census | **RECORDED** | `s3_surface_census.py` (persisted histograms). | Available. |
| 2 | Succession | **RECORDED (sampled)** | `chunkinfo` / NBT dump. | Available at sampling; not per-update. |
| 3 | Persistence | **RECORDED (sampled)** | Persisted state + census after reload. | Available. |

---

## 8. Summary of coverage

| §5 category | RECORDED | NOT RECORDED | NOT APPLICABLE | Meets §5? |
|---|---|---|---|---|
| 5.1 Succession transition (13 fields) | 4 | 9 | 0 | **No** |
| 5.2 Disturbance decomposition (6 fields) | 0 | 6 | 0 | **No** |
| 5.3 Recovery support & regeneration (6 fields) | 1 | 5 | 0 | **No** |
| 5.4 Ground-restoration path (10 fields) | 2 | 8 | 0 | **No** |
| 5.5 AWE-5 actuator (7 fields) | 3 (1 partial) | 4 | 0 | **No** |
| 5.6 Scheduler selection (6 fields) | 0 | 6 | 0 | **No** |
| 5.7 Control region (3 fields) | 3 | 0 | 0 | **Yes (for control only)** |

**Decisive finding.** Every **per-update** category §5 mandates for the target unit — §5.1 (branch reason, recover/degrade predicate, reset flag), §5.2 (all disturbance decomposition), §5.3 (recovery support value and gates), §5.4 (ground-restoration evaluation/eligibility/selection/mutation outcome), §5.6 (target-specific scheduler selection) — is **NOT RECORDED** by the deployed build. Only **sampled point-in-time** succession state, **aggregate** counters, **substrate-field** snapshots and **collapsed** actuator outcomes are available.

**Consequence for §8.** Of the twelve §8 questions, only Q11 (persistence) and Q12 (control) are answerable from existing surfaces; Q3, Q4, Q5, Q7, Q8, Q9, Q10 are **not answerable** without source instrumentation; Q1, Q2, Q6 are answerable only as **inferences** from sampled signatures, not as direct runtime facts.

**Consequence for §5/§10.** Because the required instrumentation does not exist and §5 forbids adding it under this authorization, the diagnostic **could not be executed within authorization** → verdict **BLOCKED** (see `S3B_INSTRUMENTED_DIAGNOSTIC_REPORT.md`). The minimal instrumentation patch required to lift the block is specified (not implemented) in `S3B_DIAGNOSTIC_PROPOSED_INSTRUMENTATION.md`.
