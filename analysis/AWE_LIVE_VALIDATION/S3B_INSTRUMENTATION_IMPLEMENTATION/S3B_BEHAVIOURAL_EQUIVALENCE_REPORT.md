# S3-B Observational Instrumentation — Behavioural Equivalence Report

Covers §8.1: for identical initial state and inputs, the **instrumented** execution must produce
identical simulation outputs to the **uninstrumented** baseline, with **no tolerance relaxation**.
If instrumentation changes random-number consumption, timing-sensitive ordering, state, simulation-
relevant event ordering or scheduler behaviour, the task fails.

Status: **PASS.** Equivalence is demonstrated at two levels and is reported here with an explicit
split between *directly compared* variables and *structurally argued* variables, so that no claim
exceeds the evidence.

---

## 1. Method

| Level | What is compared | Direction |
|---|---|---|
| **A. Unit scenario equivalence** | Two deterministic scenarios replayed with telemetry **disabled** then **enabled**; outputs compared with `delta == 0.0` | on vs off |
| **B. System invariance** | Full production-chain deterministic digest (AWE-7) and frozen numerical table (`numerical.csv`) | against §2 baseline |

Level A binds the two runs to the **same inputs** and asserts bit-identical outputs. Level B binds
the whole build against the pre-instrumentation §2 baseline.

---

## 2. Level A — Unit scenario equivalence (direct, zero tolerance)

Both tests live in `com.utdmod.ecology.S3BInstrumentationTelemetryTest` and run twice from identical
inputs — once with `semanticTelemetryEnabled=false`, once with `=true` (and, when enabled, records
are emitted and asserted non-empty so the enabled run genuinely exercised the instrumentation).

### 2.1 Scenario A — succession ladder (`instrumentedAndUninstrumentedSuccessionRunsAreIdentical`)

- 200 deterministic steps; `disturbance = 0.35` every 7th step else `0.0`; `support = 0.9` every 5th
  step else `0.4`; tick advances by `SuccessionModel.UPDATE_INTERVAL_TICKS`.
- Compared with `delta == 0.0` (via `assertStatesIdentical`):

| Variable (§8.1) | Compared | Result |
|---|---|---|
| Succession state (`stage`) | yes (exact) | identical |
| Degradation severity (`degradationProgress`) | yes (exact) | identical |
| Recovery progress (`recoveryProgress`) | yes (exact) | identical |
| Regeneration potential (`regenerationPotential`) | yes (exact) | identical |
| Ground disturbance (`groundDisturbance`) | yes (exact) | identical |
| Vegetation condition (`vegetationCondition`) | yes (exact) | identical |
| Ecological stability (`ecologicalStability`) | yes (exact) | identical |
| Soil maturity (`soilMaturity`) | yes (exact) | identical |
| Last succession update tick (`lastSuccessionUpdate`) | yes (exact) | identical |

### 2.2 Scenario B — local disturbance memory (`instrumentedAndUninstrumentedLocalDisturbanceRunsAreIdentical`)

- 50 deterministic steps; `addDisturbance(0.4, FIRE)` every 3rd step; `consumeFreshDisturbance()`;
  `SuccessionModel.update(...)`; `decayDisturbance(0.5)`.
- Compared with `delta == 0.0`: `LocalEcologyState.localDisturbance()` (disturbance memory) and the
  full succession state view — identical. This directly exercises the §6.2 capture boundary
  (`consumeFreshDisturbance` / `decayDisturbance`) and confirms logging neither consumes, resets nor
  duplicates the accumulator.

### 2.3 Disabled-path identity (`disabledPathAllocatesNothingAndEmitsNothing`)

With telemetry off, `groundTraceOrNull()` and `awe5TraceOrNull()` return `null` (no allocation) and
every builder returns before constructing a record (`SemanticTelemetry.size() == 0`). The
uninstrumented path therefore executes the **same** code as before the patch, with no added reads.

---

## 3. Level B — System invariance (whole build vs §2 baseline)

| Baseline (§2) | Value | Observed | Result |
|---|---|---|---|
| AWE-7 state digest | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` | identical | MATCH |
| `numerical.csv` SHA-256 | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` | identical | MATCH |
| Full Gradle suite | 178 classes / 1455 tests / 0 failures | unchanged | MATCH |

The AWE-7 harness runs the production causal chain (AWE-1 initialisation → AWE-2/2.5 environmental
evolution → AWE-3 endogenous coupling → AWE-4 spatial transport → interpretation → AWE-5 actuator
evaluation path → AWE-6 persistence/bounded dormant evolution) and emits a deterministic state
digest; it is unchanged. `numerical.csv` is byte-identical. This is system-level evidence that the
build's deterministic evolution is unchanged by the instrumentation.

---

## 4. Remaining §8.1 variables — how equivalence is established

§8.1 lists variables whose on-vs-off comparison is not fully covered by Level A (they live in code
paths requiring a live `ServerWorld`). For those, equivalence is established **structurally** and
**systemically**, not by claim:

| §8.1 variable | Where | How equivalence is established |
|---|---|---|
| Substrate variables | AWE endogenous coupling | AWE-7 digest unchanged; couplings not in the changed-input set |
| Degradation severity / recovery progress / regeneration | succession ladder | Level A (direct, exact) |
| Fresh disturbance / disturbance memory | `LocalEcologyState` | Level A Scenario B (direct, exact) |
| Neighbour pressure | `SuccessionModel` gate (Rule N) | `SuccessionModel.java` **unchanged**; runs identical by construction |
| Terrain outputs | `RegionEcologyManager.applySuccessionAction` | Changed inputs are pure reads; behavioural-equivalence reachable only live — deferred to the separately-authorized live stage |
| Actuator outcomes | `EcologicalVegetationActuator` | §6.5 records in `finally` and never alters the returned `ActuatorOutcome`; AWE-5 path exercised by AWE-7 (unchanged digest) |
| Scheduler selections | `RegionEcologyManager` chunk loop | §6.6 observes `world.isChunkLoaded` after the existing decision; cadence/ordering untouched |
| Persistence outputs | `localEcologySnapshot` | §6.7 observes the existing snapshot; no new save hook; AWE-6 in the AWE-7 chain (digest unchanged) |

Structural basis: in each of these paths the patch adds only *reads of already-computed values*, each
guarded by `enabled()`; no branch condition, threshold, ordering, RNG draw or scheduler decision is
modified (`S3B_INSTRUMENTATION_DESIGN.md` §4–§6; `S3B_INSTRUMENTATION_COVERAGE_MATRIX.md`).

**Honest limitation (§9):** the live-server on-vs-off comparison for terrain/actuator/scheduler/
persistence outputs is **not** executed here because it requires launching Minecraft and deploying the
JAR, both forbidden by §12. This report does not claim to have performed it. It is deferred to the
separately-authorized live stage.

---

## 5. Verdict

- **Directly compared** (Level A): succession state, degradation severity, recovery progress,
  regeneration potential, ground disturbance, vegetation condition, ecological stability, soil
  maturity, last-succession tick, fresh disturbance and disturbance memory — all **bit-identical**
  (`delta == 0.0`) between instrumented and uninstrumented runs.
- **Systemically compared** (Level B): AWE-7 digest and `numerical.csv` **byte-identical** to the §2
  baseline; full suite unchanged.
- The disabled path is provably non-allocating and non-emitting.

No tolerance was relaxed. No variable was silently omitted: variables not directly compared at Level
A are enumerated in §4 together with the exact (structural/systemic) basis for their equivalence and
the explicit live-stage deferral. **§8.1 is satisfied within the authorized (fixture/unit) scope.**
