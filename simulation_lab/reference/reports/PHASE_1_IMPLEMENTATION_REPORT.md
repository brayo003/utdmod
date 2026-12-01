# Phase 1 Implementation Report — UTD Production-Reference Simulator

**Date:** 2026-11-14
**Baseline:** working tree at HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)
**Scope:** Phase 1 infrastructure only. No F1–F14 scientific sweep was executed.
**Verdict:** infrastructure implemented and headlessly verified; orchestration and live-world
fidelity remain PARTIAL; Minecraft integration fidelity is NOT VERIFIED.

---

## A. Implementation summary

### Created

| Area | Files |
|---|---|
| Runner core (16 Java) | `ReferenceMain`, `ReferenceConfig`, `ReferenceRunner`, `ReferenceTickLoop`, `ReferenceIntegrator`, `ReferenceSelfTest`, `SyntheticGrid`, `SyntheticChunk`, `InputType`, `ScheduledInput`, `StepRecord`, `StepCsvWriter`, `ParameterSnapshot`, `Gates`, `Hashing`, `Keys` |
| Contract (3 Java) | `ContractSources`, `ContractVerifier`, `ContractRefresh` |
| Contract data | `contract/source_hashes.txt` (30 sources) |
| Fixtures | `phase1_smoke`, `zero_state`, `single_step`, `gates_timers`, `transport_symmetric`, `unloaded_boundary`, `modal_aspects` |
| Documentation | `README.md`, `PRODUCTION_CONTRACT.md`, `EQUATION_FIDELITY_MATRIX.md`, `HEADLESS_RUNNER_DESIGN.md`, `IMPLEMENTATION_STATUS.md`, `VERIFICATION_REPORT.md`, this report |
| Family placeholders | `experiments/F01..F14/README.md` (all NOT IMPLEMENTED) |
| Reserved | `analysis/README.md`, `resources/README.md` |

### Modified

| File | Change |
|---|---|
| `build.gradle` | added `reference` source set, configuration inheritance, `runReference`, `verifyReference`, `refreshReferenceContract` |

No production Java file, default, equation or test was modified. No historical simulator was
deleted. No Minecraft process was launched. No ecology was activated.

---

## B. Git preservation

### Before / after

| Check | Before | After |
|---|---|---|
| Dirty/untracked entries | 249 | 251 |
| Entries removed | — | **0** |
| Entries added | — | ` M build.gradle`, `?? simulation_lab/reference/` |

Command evidence:

```bash
git status --porcelain > .../git_status_before.txt   # 249
git status --porcelain > .../git_status_after.txt    # 251
comm -23 <(sort before) <(sort after)                # no output
```

All 249 pre-existing entries were preserved, including user deletions and the untracked
`src/main/java/com/utdmod/core/ActionBarQueue.java`. No `git clean`, `reset`, `checkout`,
`restore`, `stash` or `add -A` was run.

### Root `build.gradle`

| State | SHA-256 |
|---|---|
| Original | `0c52ce073429daccff99e72692ffe3ef8843f3b9c03722cfb9683e3315a15518` |
| Final | `4ec5d5aadae424a968b894a1868f153059593128f89ae522e81d22d032fa2d17` |

### Exact modified-file list

- `build.gradle` (only pre-existing file modified)
- every path listed under `simulation_lab/reference/` (new, untracked)

### Core source hashes

All twelve Phase 0 hashes were re-verified against the working tree and matched exactly before
implementation and again after implementation. The 30-source contract also verifies after
implementation (`CONTRACT OK`).

### Consumed sources that are dirty relative to HEAD

Eight consumed production files carry pre-existing user modifications. Their working-tree versions
are authoritative and pinned:

```text
 M src/main/java/com/utdmod/core/RegionManager.java
 M src/main/java/com/utdmod/core/TensionServerTick.java
 M src/main/java/com/utdmod/event/TensionEvents.java
 M src/main/java/com/utdmod/field/GrassWearActuator.java
 M src/main/java/com/utdmod/research/ResearchPerturbationBridge.java
 M src/main/java/com/utdmod/tension/AspectType.java
 M src/main/java/com/utdmod/tension/ChunkTensionManager.java
 M src/main/java/com/utdmod/tension/TensionThresholds.java
```

The untracked `ActionBarQueue.java` is preserved but is not consumed by the reference runner and is
therefore excluded from the equation contract.

---

## C. Build integration

### Actual configuration

```groovy
sourceSets {
    reference {
        java.srcDirs = ['simulation_lab/reference/java']
        resources.srcDirs = ['simulation_lab/reference/resources']
        compileClasspath += sourceSets.main.output + sourceSets.main.compileClasspath
        runtimeClasspath += sourceSets.main.output + sourceSets.main.runtimeClasspath
    }
}
configurations {
    referenceImplementation.extendsFrom implementation
    referenceRuntimeOnly.extendsFrom runtimeOnly
}
```

Tasks: `runReference` and `verifyReference` are `JavaExec` with
`classpath = sourceSets.reference.runtimeClasspath`; `refreshReferenceContract` is guarded by
`-PconfirmContractRefresh=true`.

### Did it compile and execute?

Yes.

```text
./gradlew compileReference     → BUILD SUCCESSFUL
./gradlew verifyReference      → 16/16 PASS, BUILD SUCCESSFUL
./gradlew runReference         → BUILD SUCCESSFUL, 40 steps, 1025 records
```

The first compilation produced five genuine errors (a duplicate `aspectExposure` field and one
missing getter in the self-test). Both were fixed **in reference code**; no production file was
touched.

### Resolved classpath checks

1. Production classes resolve — `SubstrateState`, `FieldDerivative`, `ParameterSet`,
   `SubstrateTransport`, `SpatialStencil`, `RegionalBaseline`, `ModalState`,
   `SubstrateObservationModel` all linked and executed.
2. Minecraft dependencies resolve through Loom's mapped classpath (`net.minecraft.util.math.ChunkPos`
   is used directly).
3. No Minecraft server/client starts — plain `JavaExec`, no `fabric.dli.main`, no Loom run task.
4. Existing tests unchanged — `./gradlew test` still passes 615 tests.
5. No production class is duplicated in the reference tree.

---

## D. Production contract

### Pinned sources

- Manifest: `simulation_lab/reference/contract/source_hashes.txt`
- Entries: **30**
- Manifest SHA-256: `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725`

Additional dependencies discovered during implementation and added beyond the original twelve:

- `config/UTDConfig.java`
- `tension/FieldStepContext.java`
- `tension/CouplingMatrix.java`
- `tension/SubstrateObservationModel.java`
- `tension/TensionThresholds.java`
- `tension/ModalParams.java`, `tension/ModalState.java`, `tension/AspectType.java`
- `tension/ChunkTensionManager.java`
- `core/TensionManager.java`
- `event/TensionEvents.java`
- `research/AspectContributionTable.java`, `PerturbationType.java`, `ResearchPerturbationBridge.java`
- `interpretation/SubstrateSemantics.java`, `DepthNormalization.java`
- `replay/SemanticReplayEvent.java`

### Verification behaviour

`ContractVerifier` hashes the manifest, parses every `<sha256>  <path>` line, hashes each working-tree
source, and reports `MISSING`, `CHANGED` or malformed entries. `ReferenceMain` runs it before loading
a config; a mismatch exits with code `2` and names the changed source. The manifest is never updated
during ordinary execution. Refresh is a separate, confirmed Gradle task.

### Verified behaviour

- acceptance: `CONTRACT OK entries=30`
- rejection: a mutated first hash produces `CHANGED …` and `ok=false`
- no implicit refresh path exists outside `refreshReferenceContract`

---

## E. Reference architecture

### Actual classes

`ReferenceMain` → `ContractVerifier` → `ReferenceConfig` → `ReferenceRunner` →
`ReferenceIntegrator` → production classes → `StepCsvWriter`.

### Actual update sequence

`ReferenceIntegrator.step` reproduces
`ChunkTensionData.integrateAllSubstrateStates`:

1. snapshot every persisted state (`SubstrateState.snapshotCopy`);
2. decay mining rates (`×0.980`, remove `<0.01`);
3. for each loaded+materialized cell in sorted `(x,z)` order:
   `SpatialStencil.fromChunkNeighbors` → `SubstrateTransport.computeIncoming` →
   `computeAbsoluteThroughput` → `RegionalBaseline.mooreNeighborhoodTarget` →
   `ModalState.meanExposure` → consume impulse → `SubstrateState.integrateCopy`
   (Euler + timers + gates + EWMA + clamps);
4. apply all next states after the loop (double buffering);
5. if modal enabled, `ModalState.integrateStep(new ModalParams())` for the same candidates;
6. compute post-apply global mean and semantic observations.

Cadence is isolated in `ReferenceTickLoop`: 5-tick integration, 20-tick region hook (counted),
200-tick diagnostics hook (counted), every-tick global metric.

### Synthetic world

- configurable N×N grid;
- 4-cardinal and 8-Moore lookups;
- loaded + materialized → integrated;
- unloaded + materialized → visible to neighbours, not integrated;
- unloaded + unmaterialized → absent, omitted (never a zero neighbour);
- lazy materialization on impulse/modal touch.

### Observations

`trajectory.csv` has 75 columns: identity, contract/parameter hashes, time, A/M/D/B/S, impulse,
EWMA, timers, gates, organisation, derivatives, S decomposition, transport/throughput/regional
data, stencil, tensions, aspect channels, and explicit unavailable region/path fields.

---

## F. Fidelity matrix

Full detail: `EQUATION_FIDELITY_MATRIX.md`.

| Category | Classification | Explanation |
|---|---|---|
| `FieldDerivative.computeUnified` (A/M/D/B/S) | **EXACT** | production method executes unchanged |
| `SubstrateState.integrateCopy` / `applyUnifiedFieldStep` | **EXACT** | Euler, timers, gates, EWMA, clamps, derived observables |
| `ParameterSet.runtime()` defaults | **EXACT** | hashed per run |
| `SubstrateTransport`, `SpatialStencil`, `RegionalBaseline` | **EXACT equation** | production arithmetic; synthetic neighbour population |
| `ModalState.integrateStep` | **EXACT** (when enabled) | production modal pass, after substrate apply |
| `SubstrateObservationModel.computeLocalTension` | **EXACT** | production local tension |
| `SubstrateInterpretationEngine.computeSemantics` | **EXACT** (read-only) | observation only |
| Integration ordering / double buffering | **PARTIAL** | reimplemented around production classes, not invoked from `ChunkTensionData` |
| 5-tick cadence | **PARTIAL** | same modulo rule, no server hook |
| 20/200-tick hooks | **MISSING** | counted only; bodies not executed |
| Input magnitudes and mining multiplier/forestry spread | **PARTIAL** | arithmetic reproduced from production call sites |
| Research/event gating | **MISSING** | inputs assumed authorized |
| Global tension | **PARTIAL** | loaded mean only; variance/max/storm missing |
| Regions, paths, ecology, actuators, persistence codec, telemetry | **MISSING** | explicit unavailable observations |
| Gate observation mirrors | **PARTIAL** | verified reflectively; never fed back |
| Deliberate numerical approximations | **none** | no simplification introduced |

No row is labelled EXACT merely because a production class was reused; population semantics and
orchestration are classified separately.

---

## G. Verification results

### Commands and actual results

| # | Check | Command | Result | Evidence |
|---|---|---|---|---|
| 1 | Modified-file inspection | `git status --porcelain` + `comm` | PASS | only `build.gradle` + new reference tree |
| 2 | Pre-existing dirty files preserved | before/after comparison | PASS | 0 removals |
| 3 | Pinned core hashes | `sha256sum` ×12 | PASS | all match Phase 0 |
| 4 | Additional dependency hashes | `ContractVerifier` | PASS | 30/30 match |
| 5 | Compile reference source set | `./gradlew compileReference` | PASS | BUILD SUCCESSFUL |
| 6 | Contract acceptance | `verifyReference` | PASS | `contract.accept` |
| 7 | Contract mismatch rejection | `verifyReference` | PASS | `contract.reject_on_mismatch` |
| 8 | Zero-state initialization | `verifyReference` | PASS | A=M=D=B=0, S=0.5 |
| 9 | Production defaults | `verifyReference` | PASS | dt, gates, S, weights |
| 10 | Five-tick cadence / impulse consumption | `verifyReference` | PASS | steps at ticks 5, 10 |
| 11 | 0.25 s timer increment | `verifyReference` | PASS | 0 → 0.25 |
| 12 | Update ordering / pre-step snapshot | `verifyReference` | PASS | transport equals direct production call |
| 13 | Single-cell hand calculation | `verifyReference` | PASS | A=0.003087, EWMA=0.0021 |
| 14 | Unloaded-neighbour representation | `verifyReference` | PASS | absent ≠ zero; persisted-unloaded contributes |
| 15 | Deterministic output | `verifyReference` + repeated runs | PASS | identical SHA-256 |
| 16 | No Minecraft startup | `verifyReference` + `pgrep` | PASS | no forbidden tokens/process/property |
| 17 | No production modification | `verifyReference` | PASS | contract OK |
| 18 | Gate mirrors | `verifyReference` | PASS | reflective equality |
| 19 | `OfflineFieldReplay` parity | `verifyReference` | PASS | consistency evidence only |
| 20 | Mining multiplier / aspects | `verifyReference` | PASS | `0.042 + 0.042*1.12`; 0.05/0.03 |
| 21 | Modal integration/observation | `verifyReference` | PASS | `0.08/1.08`, exposure `×0.01` |
| 22 | Smoke experiment | `./gradlew runReference` | PASS | 40 steps, 1025 records |
| 23 | All fixtures execute | six additional `runReference` calls | PASS | see table below |
| 24 | Existing test suite | `./gradlew test` | PASS | 615 tests, 0 failures |
| 25 | Live-world parity | — | **NOT EXECUTED** | requires Minecraft |
| 26 | Region/path/ecology fidelity | — | **MISSING** | not implemented |

### Self-test totals

```text
SELF-TEST SUMMARY: passed=16 failed=0
```

### Fixture results

| Fixture | Steps | Records | Final global tension | Trajectory SHA-256 |
|---|---|---|---|---|
| `phase1_smoke` | 40 | 1025 | 0.000474717213 | `9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058` |
| `zero_state` | 20 | 21 | 0.000000000000 | `6a72357e43585036b8c9c0684dc7b0ecab1a2ae24224a3ae81cd5133680bf6c7` |
| `single_step` | 1 | 2 | 0.001448235180 | `996c51fbc433b4aab9ad21906bf78cbb72bfebe8efebc2416e5e83af78631bda` |
| `gates_timers` | 5 | 6 | 0.087199034303 | `1983335f832dc18faf85fab7ff8edadf5a41f80d5ec40c3e5aeeafafc7d79c8d` |
| `transport_symmetric` | 5 | 18 | 0.108918766270 | `9484993c241c847831d59adc2f471c39e8834d81c3f9391e91be54c34f700135` |
| `unloaded_boundary` | 5 | 6 | 0.176310587618 | `c52ae7d1291e698468007b02df818fc473b0daa18b7eba47925f917a8b20bdc9` |
| `modal_aspects` | 5 | 6 | 0.001367137161 | `837371f12b041db117ac5353bf66bd0030ea432c2c90f6be3ee4b7449e308315` |

### Examination of actual output

- step-0 rows show `A=M=D=B=0`, `S=0.5`, coherence `1.0`, organisation `0.75`;
- the first stone impulse produces `A=0.003087` and `burst_ewma=0.0021`;
- `gates_timers` shows memory gate `1.0`, stability gate `0.001388…` after the first 0.25 s;
- modal fixture shows extractive intensity `0.074074…` and exposure `0.0007407…`;
- unloaded-boundary rows show `incoming_transport=0`, `loaded_neighbor_count=0`, `A` decays;
- region/path columns are empty with `NOT_IMPLEMENTED` and a reason list.

---

## H. Determinism

### Smoke — two full runs

```text
run 1: 9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058
run 2: 9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058
cmp:   RUNS BYTE-IDENTICAL
```

### Modal — two full runs

```text
run 1: 837371f12b041db117ac5353bf66bd0030ea432c2c90f6be3ee4b7449e308315
run 2: 837371f12b041db117ac5353bf66bd0030ea432c2c90f6be3ee4b7449e308315
```

### Hashes

| Artifact | SHA-256 |
|---|---|
| Smoke config | `e21e72f0d6a254b1de752f282438b4cf3c652ed1921fa7add510e929d9350ea7` |
| Default parameter set | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Contract manifest | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |

Determinism sources: sorted chunk iteration, fixed parameter capture, no randomness or wall-clock
in the trajectory, stable CSV column order, LF endings. The UTC timestamp is isolated in
`run_info.properties`.

---

## I. Limitations

Every item below remains unverified, approximated, or missing:

1. **Orchestration parity** — `ReferenceIntegrator` reproduces the production sequence but is not
   invoked from `ChunkTensionData`. Live-world call-sequence parity is unproven.
2. **Minecraft integration fidelity** — no client or server was launched; entity/chunk/world
   behaviour is not exercised.
3. **Player input paths** — movement/sprint/swim/elytra detection, block-break and use events,
   research gating and perturbation acceptance are not reproduced.
4. **Regions** — formation, maturity, split/merge, decay, region tension and events are MISSING.
5. **Paths** — eligibility, wear, corridor growth and persistence are MISSING.
6. **Ecology / actuators / weather / presentation** — MISSING.
7. **Storm state, contamination memory, chunk-state transitions** — MISSING.
8. **Persistence** — only the in-memory state-transfer API is used; no NBT round-trip.
9. **Global aggregation** — only the loaded mean is recorded; variance, max, active fraction,
   mean depth/memory/activation and storm hysteresis are missing.
10. **Observability mirrors** — gates/erosion/organisation columns are observation-only and
    reflectively checked; they are not authoritative.
11. **Input magnitudes** — copied from production call sites and re-scheduled; they do not prove
    event-ordering parity.
12. **Scheduling hooks** — 20- and 200-tick hooks are counted, not executed.
13. **Randomness** — probabilistic spawns/events are excluded.
14. **Single-run evidence** — all results are from one machine/JVM; no cross-platform check.

No limitation was concealed by substituting zero: unavailable fields serialize empty and carry a
reason list.

---

## J. F1–F14 readiness

**All families are NOT IMPLEMENTED.** None has been executed or verified. The table states what
infrastructure already exists and what is still required.

| Family | Status | Existing infrastructure | Missing before implementation |
|---|---|---|---|
| F1 S formation/damage/recovery | NOT IMPLEMENTED | S state, gates, burst, hand calculation | dedicated fixtures, independent expected series |
| F2 Activation dynamics | NOT IMPLEMENTED | production dA, coupling, clamps | impulse/decay/gate sweeps |
| F3 Memory dynamics | NOT IMPLEMENTED | production dM, memory gate | qualification/diffusion fixtures |
| F4 Field Depth dynamics | NOT IMPLEMENTED | production dD, ledger, exposure filters | depth-ledger fixtures |
| F5 B and regional coupling | NOT IMPLEMENTED | regional baseline, Moore target | multi-cell regional fixtures |
| F6 Spatial transport | NOT IMPLEMENTED | transport/stencil, symmetric fixture | flux/gradient/conservation experiments |
| F7 Aspect/modal dynamics | NOT IMPLEMENTED | modal pass + observation | aspect schedule suites, persistence |
| F8 Local/global tension | NOT IMPLEMENTED | `T(x)`, global mean | variance/max/storm, distribution experiments |
| F9 Region lifecycle | NOT IMPLEMENTED | unavailable columns | region adapter + lifecycle harness |
| F10 Path formation | NOT IMPLEMENTED | unavailable columns | path adapter + wear harness |
| F11 Equilibria/stability | NOT IMPLEMENTED | deterministic long runs | equilibrium criteria/search |
| F12 Bistability/hysteresis | NOT IMPLEMENTED | impulse control | paired ascending/descending schedules |
| F13 Relaxation/recovery | NOT IMPLEMENTED | decay paths | long-horizon fixtures |
| F14 Parameter sensitivity | NOT IMPLEMENTED | parameter hashing/override plumbing | sweep harness and statistics |

Exposing a state variable is not completion. Each family requires its own fixtures, independent
checks and a signed-off report.

---

## K. Next phase

Before golden fixtures and the full experiment programme, the following infrastructure work is
required. Items 1–3 need separate authorization because they touch production-adjacent behaviour
or require a runtime.

1. **Orchestration parity harness (highest priority).** Either extract a pure
   `SubstrateIntegrationPass` from `ChunkTensionData` under separate authorization, or build a
   fake world/chunk adapter that drives the real `integrateAllSubstrateStates` and compares its
   output cell-by-cell with `ReferenceIntegrator`. Until then orchestration stays PARTIAL.
2. **Region observation adapter.** Read-only snapshot of `RegionManager` output (id, size, age,
   maturity, mean tension, state) so F9 columns stop being unavailable.
3. **Path observation adapter.** Read-only eligibility/wear/corridor data for F10.
4. **Persistence round-trip harness.** NBT encode/decode of `SubstrateState` and `ModalState` to
   verify timer/EWMA/exposure persistence.
5. **Complete global aggregation.** Match `TensionManager.recompute` fully (mean, variance, max,
   active fraction, mean depth/memory/activation, storm hysteresis).
6. **Input gating model.** Either reproduce `ResearchConfig`/`ResearchPerturbationBridge` acceptance
   or make the "assumed authorized" assumption a first-class, per-fixture declaration.
7. **Golden fixture framework.** Independent expected values (closed-form where possible), numeric
   tolerances, and contract/parameter hashes embedded in expectations.
8. **Schema versioning.** Add a stable observation-schema version so F1–F14 can extend columns
   without breaking analysis.
9. **Live-world parity run.** Requires explicit authorization to launch Minecraft; compare a
   scripted scenario against the reference and record the result honestly.
10. **Family harnesses.** Implement and verify F1–F14 one at a time, keeping CLASS A/B/C/D separate.

No F1–F14 sweep should begin before items 1, 5, 7 and 8 are complete.

---

## Completion criteria status

| Criterion | Status |
|---|---|
| Reference source set exists | DONE |
| Runner reuses actual production classes | DONE |
| Source contract pinned and verified | DONE |
| Synthetic grid and input scheduler work | DONE |
| Production integration cadence represented | DONE (5-tick); 20/200 counted |
| Complete available state observations emitted | DONE |
| Missing observations explicit | DONE |
| Runner executes without Minecraft | DONE |
| Deterministic output demonstrated | DONE |
| Implementation report exists | DONE |
| Existing working tree preserved | DONE |

**Phase 1 is complete as infrastructure.** It is **not** evidence of F1–F14 completion or
live-world parity.
