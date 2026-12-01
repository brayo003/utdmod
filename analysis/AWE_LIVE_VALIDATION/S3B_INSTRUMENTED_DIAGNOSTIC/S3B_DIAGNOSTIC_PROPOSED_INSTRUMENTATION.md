# S3-B Diagnostic — Proposed Minimal Instrumentation (NOT IMPLEMENTED)

**Status:** **PROPOSED — NOT IMPLEMENTED.** No source file has been modified. No JAR has been rebuilt or deployed.
**Purpose:** Specify the **minimal, strictly observational** instrumentation that would let a future diagnostic answer the §8 questions the deployed build cannot.
**Authorization basis:** §5 — *"Stop and report the exact instrumentation gap and proposed minimal instrumentation patch for separate approval."*
**Requested action:** separate owner approval. Per §11, this is **not** authorized yet.

> Design rule: **observational only.** Every item writes a value that is already computed. No equation, coefficient, rate, threshold, gate, branch, AWE coupling, actuator behaviour or acceptance criterion is changed. If an item cannot be added without a behaviour change, it is not proposed.

---

## 1. What the deployment already gives (unchanged)

- `ExperimentLogger` JSONL events (10 types) + `semantic_provenance`.
- `/utdserver chunkinfo|ecology|regioninfo|regions|perf` read-only dumps.
- Persisted `localUnits` (stage, deg, rec, regen, veg, ground, stab).
- Surface census harness `runtime/s3_surface_census.py`.

Nothing above is removed or altered.

---

## 2. Proposed additions (additive, per-update)

### 2.1 `succession_update` event (resolves §5.1, §5.2, §5.3)

**Where:** at the per-unit succession update boundary — inside `RegionEcologyManager.stepLocalEcology(...)`, immediately around the `SuccessionModel.update(...)` call, so that "before" values are captured before the call and "after" values after it. Emit via a new `ExperimentLogger.logSuccessionUpdate(...)`.

**Emitted once per local succession update.** Fields (one JSON object per line):

| Field | Meaning | §5 |
|---|---|---|
| `event` = `succession_update` | event type | — |
| `tick` | server tick | 5.1 |
| `local_update_seq` | monotonic per-unit sequence number | 5.1 |
| `region_identity`, `chunk` | region id + chunk coords | 5.1 |
| `stage_before`, `stage_after` | succession stage | 5.1 |
| `degradation_before`, `degradation_after` | severity | 5.1 |
| `recovery_before`, `recovery_after` | recovery progress | 5.1 |
| `regen_before`, `regen_after` | regeneration potential | 5.1/5.3 |
| `branch` | one of `RECOVER` / `DEGRADE` / `HOLD` | 5.1 |
| `branch_reason` | the predicate that selected the branch (e.g. `energy>0`, `support>0 && degradation>0`, else none) | 5.1 |
| `recovery_reset` | boolean — did `degrade()` reset recoveryProgress | 5.1 |
| `recovery_increased` | boolean — did recovery progress increase | 5.1 |
| `fresh_disturbance_consumed` | fresh-event accumulator consumed | 5.2 |
| `decaying_memory` | decaying historical disturbance memory | 5.2 |
| `neighbour_pressure_raw` | pre-gate neighbour pressure | 5.2 |
| `neighbour_pressure_gated` | post-gate neighbour pressure | 5.2 |
| `active_disturbance` | energy passed into succession | 5.2 |
| `substrate_mean_tension` | mean tension of the unit's columns | 5.3 |
| `low_tension_ticks` | low-tension tick count | 5.3 |
| `recovery_support` | support value passed to succession | 5.3 |
| `support_gate` / `regen_gate` | pass/fail + reason string | 5.3 |

Implementation sketch (illustrative only; **not applied**):

```java
// RegionEcologyManager.stepLocalEcology — BEFORE the existing call
double stageBefore = ...; double degBefore = local.degradationProgress();
double recBefore = local.recoveryProgress(); double regenBefore = local.regenerationPotential();
// ... existing: SuccessionModel.update(local, disturbanceEnergy, recoverySupport, tick);
// AFTER the existing call — read the already-computed values
ExperimentLogger.logSuccessionUpdate(
    tick, pos, regionIdentity, seq++,
    stageBefore, local.stage(), degBefore, local.degradationProgress(),
    recBefore, local.recoveryProgress(), regenBefore, local.regenerationPotential(),
    branch, branchReason, recReset, recIncreased,
    freshConsumed, decayingMemory, neighbourRaw, neighbourGated, disturbanceEnergy,
    substrateMeanTension, lowTensionTicks, recoverySupport, supportGate, regenGate);
```

All inputs are already computed in the existing call path; the patch only **reads and logs** them.

### 2.2 `ground_restoration` event (resolves §5.4)

**Where:** around each call to `TerrainMutationSafety.restoreGroundToGrass(...)` in `applyRecoveryStage` / `applyGrowing` / `applyRecovery` (and the negative case where the branch is evaluated but not entered).

| Field | §5 |
|---|---|
| `evaluated` (boolean), `eligible` (boolean) | 5.4 |
| `eligibility_inputs` (object: the exact predicate inputs) | 5.4 |
| `action_selected` (string) | 5.4 |
| `intended_transform` (e.g. `coarse_dirt → grass_block`) | 5.4 |
| `mutation_attempted` (boolean) | 5.4 |
| `accepted` (boolean) / `rejected` (boolean) | 5.4 |
| `rejection_reason` (string) | 5.4 |
| `block_before`, `block_after` (block ids) | 5.4 |

### 2.3 `actuator_invocation` gate extension (resolves §5.5)

**Where:** `EcologicalVegetationActuator.actuate(...)` — extend the existing `logActuatorInvocation` payload (or add a companion field) so each rejection carries the **specific gate**:

- add `vegetation_condition` (the tested input) and `min_vegetation_condition` (the gate constant);
- add `reject_gate` ∈ {`NOT_AUTHORISED`, `COOLDOWN`, `NO_TARGET`, `VEGETATION_BELOW_MIN`, `DECISION_NOT_ESTABLISH`} instead of collapsing to `THRESHOLD_NOT_MET`.

Behaviour is unchanged; only the returned/logged **reason** is disambiguated. (`ActuatorOutcome` may gain distinct enum constants, or a parallel `reject_gate` string may be logged — either is purely additive.)

### 2.4 `scheduler_selection` event (resolves §5.6)

**Where:** `RegionEcologyManager.selectChunks(...)` return site.

| Field | §5 |
|---|---|
| `tick`, `region_identity` | 5.6 |
| `selected_chunks` (list of coords), `queue_position` | 5.6 |
| `executed` (boolean), `skip_reason` (string) | 5.6 |

---

## 3. Cost, blast radius and risk

| Item | Blast radius | Risk |
|---|---|---|
| 2.1 succession_update | one read-only log call around an existing call in `stepLocalEcology` | Low — no computation change; log volume scales with local updates (≈ thousands), large but compressible JSONL. |
| 2.2 ground_restoration | read-only log at existing restoration call sites | Low. |
| 2.3 actuator gate | disambiguate outcome/reason only | Low — no gate logic change. |
| 2.4 scheduler_selection | read-only log at `selectChunks` return | Low. |

**Expected telemetry volume.** Comparable order to the prior run's substrate snapshots; must be gzip-compressed as the existing runs are. Disk headroom should be confirmed before a run (the prior run peaked near disk-full).

**Provenance.** A rebuilt JAR would carry a new `build.id`, new `source.fingerprint`, and `git.dirty` state. Because the change is instrumentation only, the **ecological semantics are unchanged**, but the new build is a distinct artifact and must be re-verified (new SHA-256, new provenance record) before any run — and the previous `61a47d98…` artifact must be retained, not overwritten.

---

## 4. What remains out of scope

- No change to `SuccessionModel` equations, coefficients, rates or thresholds.
- No change to Rule N/M/R semantics.
- No change to AWE-5 gate thresholds or actuator behaviour (2.3 only *reports* which gate fired).
- No change to acceptance criteria.
- No production deployment, no commit, no push.

**Awaiting separate owner approval before any of the above is implemented.**
