# AWE-7 — Implementation Report

**Code revision:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (baseline HEAD; no commit created)
**Date:** 2026-11-19
**Scope:** `demo/slim/uul` §AWE-7, lines 1041–1062

## 1. Summary

AWE-7 required an integrated no-player experiment over already-implemented AWE-0..6 systems. The
repository had no such experiment. AWE-7 therefore adds one deterministic harness, one Gradle entry
point, one evidence directory and the stage reports. It changes **no production dynamics, equations,
coefficients, persistence schema or actuator policy**.

## 2. Files added

| File | Purpose |
|---|---|
| `simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java` | Integrated 9-chunk no-player experiment; writes `analysis/AWE7_VALIDATION/` and exits non-zero on failure |
| `analysis/AWE7_ARCHITECTURE.md` | Stage architecture and ownership |
| `analysis/AWE7_IMPLEMENTATION_REPORT.md` | This report |
| `analysis/AWE7_VALIDATION_REPORT.md` | Criterion-by-criterion validation |
| `analysis/AWE7_PERFORMANCE_REPORT.md` | Measured integrated cost |
| `analysis/AWE7_PERSISTENCE_REPORT.md` | Persistence and dormant-lifecycle results |
| `analysis/AWE7_VALIDATION/` | Machine-readable evidence and per-file SHA-256 digests |
| `analysis/AWE7_MANIFEST.sha256` | Stage manifest |

## 3. Files modified

| File | Change | Justification |
|---|---|---|
| `build.gradle` | Added `runAwe7Validation` JavaExec task | The established stage-entry convention (`runAwe1`..`runAwe6`) |
| `simulation_lab/reference/java/com/utdmod/reference/ReferenceSelfTest.java` | Added `Awe7Evidence.java` to the documented constructor-bypassed adapter allowlist | `verifyReference` forbids `net.minecraft.server.world.ServerWorld` except in named adapter files; AWE-7 uses the same documented AWE-3/4/5 pattern. The launch-token scan remains active. |
| `analysis/AWE1_INITIALIZATION/AWE_PROGRAM_STATUS.md` | Added the AWE-7 completion record and updated the stage row | The authoritative status file is updated only after implementation and evidence |

No file under `src/main/java` was modified. No test under `src/test/java` was modified.

## 4. Why no production change was required

The roadmap asks for integration and numerical demonstration, not for a new mechanism. Every required
capability already exists:

- initialization: `EnvironmentalInitialization`;
- process evolution: `EnvironmentalProcess`, `SuccessionProcess`;
- coupling: `EcologicalEndogenousCoupling`, `EndogenousCoupling`, `FieldDerivative`,
  `SubstrateState.integrateCopy` via `ChunkTensionData.integrateAllSubstrateStates`;
- spatial: `RegionEcologyManager` plan/commit plus `SpatialEcologyTransport`;
- interpretation: `SubstrateInterpretationEngine`;
- actuator: `FieldActuatorRegistry` and `EcologicalVegetationActuator`;
- persistence: `LocalEcologyState` and `RegionPersistentState`;
- dormant: `DormantEvolution`.

The missing item was a single experiment that drives them together. AWE-7 adds that experiment only.

## 5. Harness design

The harness creates a deterministic 3x3 chunk field at overworld chunks `(100..102, 100..102)`, world
seed `20261119`, base world tick `6000`. It installs a real `Region` covering the nine chunks so the
production spatial planner sees owned neighbours.

Each simulated step:

1. captures a pre-step local snapshot;
2. advances each local unit through `DormantEvolution.plan/step` (one 1-second active-horizon slice);
3. applies the production regional stage hook with zero disturbance;
4. plans and commits AWE-4 litter exchanges;
5. advances the substrate through `ChunkTensionData.integrateAllSubstrateStates` with the production
   endogenous provider installed.

After 60 steps it:

- checks every chain item and the two causal controls;
- runs the registered actuator over every interpreted chunk (two passes: the first arms the production
  jitter, the second evaluates);
- round-trips all nine local units through the `RegionPersistentState` local-unit contract;
- drains a 300-second dormant gap through the bounded AWE-6 operator and compares it with active
  1-second stepping;
- repeats the complete run from a fresh state and compares a SHA-256 digest;
- checks bounds and a 30-minute dormant stability run;
- measures integrated cost at 1 and 9 chunks.

## 6. Determinism

There is no RNG in the harness. Initialization is a deterministic function of seed, chunk coordinate
and supplied context. Contexts are fixed per chunk. Chunk order is the fixed grid order. Spatial
exchange uses the production pre-step snapshot and unique unordered pairs. The repeat-run digest is
byte-identical.

## 7. Reproduce

```bash
cd /home/lenovo/Git/new_world
./gradlew runAwe7Validation
```

The task exits `0` only when all required headless checks pass. It writes
`analysis/AWE7_VALIDATION/`. No Minecraft server or client is started.

Regression commands:

```bash
./gradlew test
./gradlew verifyReference
./gradlew verifyPhase2Arithmetic
./gradlew verifyProductionParity
./gradlew verifyPhase3
```

Writing AWE-1..6 evidence harnesses were rerun in a disposable copy
(`/tmp/opencode/awe7-regression`) so historical evidence timestamps were not rewritten.

## 8. Non-claims

No live Minecraft runtime was started. No live world was created or modified. No block was placed.
No TPS measurement is claimed. No physical UTD claim is made.
