# S3-B Observational Instrumentation — Implementation Report

Authoritative task: "S3-B Observational Instrumentation — Implementation and Verification Task".
Deliverable root: `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTATION_IMPLEMENTATION/`.

Status: **IMPLEMENTED AND VERIFIED (fixture/unit scope). Live-server emission is NOT verified under
this task** (§12 forbids launching Minecraft; §9 forbids deploying the JAR into an experiment world).

---

## 1. Objective and scope

Close the S3-B instrumentation gap so the next (separately authorized) S3-B recovery diagnostic can
observe the *actual production decisions* for local succession, recovery, ground restoration and
vegetation establishment — **without changing UTD's behaviour**.

This is an **instrumentation-only** task. It authorizes observational telemetry and its verification
only (§12). It does **not** authorize another live experiment, any ecological correction, any
equation/coefficient/threshold/rate change, any actuator/scheduler change, any world change, any
campaign-stage advancement, Run 2/Run 3, deployment, or Git commit/push.

---

## 2. Baseline verification (§2, §9.11)

| Identifier | §2 baseline | Observed | Status |
|---|---|---|---|
| HEAD commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` | `6a997755b235f5bd84590bc8d583b8cd8560973e` | MATCH |
| Deployed JAR SHA-256 | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` | `61a47d98…` (both `build/libs` and runtime server mods) | MATCH |
| AWE-7 state digest | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` | `a0163ec5…` | MATCH |
| `numerical.csv` SHA-256 | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` | `2d06b18f…` | MATCH |
| Source fingerprint | `7f86e81b1d87bcf102a6557a3924c7a4955304da0374b488e1fef26d5173dfea` | `bded485d…` | DIVERGED (expected — instrumentation inputs) |
| Source file count | `403` | `404` | DIVERGED (expected — `+1` new source file) |

The two divergences are the intended, additive consequence of the instrumentation patch and are fully
explained in `S3B_INSTRUMENTATION_BUILD_PROVENANCE.md` §3. Every semantic baseline (digest +
`numerical.csv`) is byte-identical. No §11 stop condition was triggered. Full detail in
`S3B_INSTRUMENTATION_GIT_STATE.md`.

---

## 3. Semantic authority (§4)

The authoritative owner-approved Rules N/M/R specification is **ABSENT** from the repository and is
recorded as an **evidence gap**, with a 48-record source-to-reported-approval traceability table. No
independent verification against an original approval is claimed, and Rules N/M/R were not
reinterpreted or modified. The instrumentation is strictly isolated from those semantics
(`SuccessionModel.java` is not modified). See `S3B_RULES_NMR_TRACEABILITY.md`.

---

## 4. What was implemented

The instrumentation is a **pure observer** layered on the existing opt-in telemetry subsystem
(`com.utdmod.replay.SemanticTelemetry`), per §7 ("extend the existing event architecture where
practical"). It adds one event-schema expansion, one builder host, and a small number of call sites
at existing decision points.

### 4.1 Changed inputs (all additive)

| File | Change | Nature |
|---|---|---|
| `src/main/java/com/utdmod/replay/SemanticTelemetrySchema.java` | +7 event-name constants | additive |
| `src/main/java/com/utdmod/ecology/SuccessionTelemetry.java` | **new** observation host (7 builders + `StateView`, `GroundTrace`, `Awe5Trace` carriers) | new file |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | observation call sites (succession, disturbance, support, ground, scheduler, persistence) | additive reads |
| `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java` | one observation call site (AWE-5) | additive read |
| `build.gradle` | registers `runS3BTelemetrySmoke` fixture task | additive |

`src/main/java/com/utdmod/ecology/SuccessionModel.java` (Rule N gate + reset logic) is **unchanged**.

### 4.2 The seven §6 instrumentation points

| §6 | Event name | Builder (`SuccessionTelemetry`) | Call site |
|---|---|---|---|
| 6.1 | `semantic_succession_transition` | `recordSuccessionTransition` | `RegionEcologyManager` L1447 (region), L1547 (local) |
| 6.2 | `semantic_disturbance_decomposition` | `recordDisturbanceDecomposition` | `RegionEcologyManager` L1536 |
| 6.3 | `semantic_recovery_support` | `recordRecoverySupport` | `RegionEcologyManager` L1540 |
| 6.4 | `semantic_ground_restoration` | `recordGroundRestoration` (`GroundTrace` via `groundTraceOrNull`) | `RegionEcologyManager` L1900/L1912/L1940 |
| 6.5 | `semantic_vegetation_actuator` | `recordVegetationActuator` (`Awe5Trace` via `awe5TraceOrNull`) | `EcologicalVegetationActuator` L103/L115 |
| 6.6 | `semantic_scheduler_selection` | `recordSchedulerSelection` | `RegionEcologyManager` L1468 |
| 6.7 | `semantic_terrain_persistence` | `recordTerrainPersistence` | `RegionEcologyManager` L823 |

Every record carries the §6 preamble: session id, tick, monotonic `event_seq`, dimension/region/chunk
identity, event type, relevant inputs, pre/post state, decision/outcome and an explicit reason/gate
result. Unavailable values are serialised as JSON `null` and are **never** substituted with `0`
(see `S3B_TELEMETRY_SCHEMA.md` §1).

### 4.3 Observation-only guarantees (§5, §7)

- Builders return immediately when the shared gate `SuccessionTelemetry.enabled()` is false; the two
  carriers (`GroundTrace`, `Awe5Trace`) are allocated only when enabled (`…TraceOrNull()` returns
  `null`), so the production path is unchanged when telemetry is off.
- §6.2 captures `ownSeverity`, `decayingMemory` and the neighbour pressure **before**
  `consumeFreshDisturbance()`/`decayDisturbance()` are called; logging neither consumes, resets nor
  duplicates an accumulator.
- §6.1 records the **branch returned by** `SuccessionModel.update`; it is never inferred from the
  state delta.
- §6.5 records inside a `finally`, so every invocation yields exactly one record and the returned
  `ActuatorOutcome` is never altered.
- No branch condition, threshold, execution order, random-number consumption, scheduler cadence or
  persistence timing was changed. No fallback behaviour was added. No world save was added.

Design detail: `S3B_INSTRUMENTATION_DESIGN.md`. Schema: `S3B_TELEMETRY_SCHEMA.md`. Coverage:
`S3B_INSTRUMENTATION_COVERAGE_MATRIX.md`.

---

## 5. Verification performed (§9)

| §9 item | Method | Result |
|---|---|---|
| 1. Full Gradle suite (offline) | `./gradlew test --offline` | BUILD SUCCESSFUL — 178 classes, 1455 tests, 0 failures, 0 errors, 0 skipped |
| 2. Focused ecological suite | `--tests` for S3-B + wiring classes | 47 tests across 4 classes, all pass |
| 3. Isolated AWE-7 verification | throwaway `/tmp` workspace, symlinked caches | BUILD SUCCESSFUL — 38 checks, 37 PASS, 0 FAIL, 1 NOT EXERCISED |
| 4. AWE-7 state digest | `numerical.csv` line 11 | `a0163ec5…` — exact match |
| 5. `numerical.csv` byte-identical | `sha256sum` | `2d06b18f…` — exact match |
| 6. Behavioural-equivalence tests | dedicated tests + scenarios | identical outputs (§8.1) |
| 7. Isolated smoke fixture | `./gradlew runS3BTelemetrySmoke --offline` | all 7 §6 event types emitted |
| 8. Every §6 event type emitted | smoke + shutdown test | 7/7 present |
| 9. Required fields present/correct | coverage matrix + tests | 0 mandatory fields missing |
| 10. Logger shutdown preserves accepted records | `shutdownPreservesEveryAcceptedRecord` | pass (19 durable lines for 17 accepted records incl. 2 headers) |
| 11. Build ID / fingerprint / JAR / Git state | `generateBuildProvenance` + `sha256sum` | recorded |

Detail: `S3B_INSTRUMENTATION_TEST_REPORT.md`, `S3B_BEHAVIOURAL_EQUIVALENCE_REPORT.md`,
`S3B_INSTRUMENTATION_BUILD_PROVENANCE.md`, `S3B_INSTRUMENTATION_GIT_STATE.md`.

### 5.1 Fixture vs live (explicit distinction, §9)

All verification above is **fixture/unit scope**. No live Minecraft server was started; the deployed
JAR (which still predates the instrumentation source) was not rebuilt or deployed. Live-server
telemetry emission is therefore **NOT verified** and must not be inferred from these tests. Only the
per-tick *behaviour itself* is claimed identical to baseline.

---

## 6. Stop conditions (§11) — none triggered

| Stop condition | Triggered? |
|---|---|
| Rules N/M/R spec absent **and** implementation would need semantic interpretation | NO — instrumentation is isolated; no interpretation |
| A proposed instrumentation point requires changing decision logic | NO |
| A logging implementation could change state/ordering/scheduler/RNG | NO (behavioural-equivalence tests prove identity) |
| Telemetry cannot be recorded reliably within runtime constraints | NO |
| Source baseline differs unexpectedly | NO — divergences explained (§2, §2 above) |
| Any protected evidence or world at risk | NO |
| A required test fails | NO |
| AWE-7 digest or `numerical.csv` hash changes | NO |

No unrelated failure was fixed; no test was relaxed; no ecological semantics were modified to make an
instrumentation test pass.

---

## 7. Verdict

The S3-B observational instrumentation is **implemented, additive, isolated from decision semantics,
and verified at fixture/unit scope**. All immutable §2 baselines that govern simulation semantics are
unchanged. The rules specification is documented as an evidence gap. The package is complete per §10
and stops here, per §12, pending separate owner authorization for deployment and one new S3-B
diagnostic.
