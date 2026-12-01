# UTD Production-Reference Simulator

Headless, deterministic, production-faithful reference execution for the UTD substrate.
All dynamics are executed by the **real production classes** in `src/main/java`; the reference
layer supplies only synthetic world orchestration, inputs, observations and verification.

**Phase 3 status:** production-oracle fidelity plus region, path, persistence, actuator and
event-pathway verification complete. 28/28 golden fixtures match the real production integration
to floating-point roundoff; 14/14 independent arithmetic checks pass; 13 region fixtures, 16 path
fixtures, 12 persistence cases, 4 actuator fixtures and 10 event pathways pass. All 14 F01–F14
families are defined, classified and READY, but **no F01–F14 scientific sweep has been executed**.
No Minecraft client/server is launched.

---

## Quick start

```bash
./gradlew compileReference          # compile the reference source set
./gradlew verifyReference           # 16-check Phase 1 harness
./gradlew verifyPhase2Arithmetic    # 14 independent arithmetic checks
./gradlew verifyProductionParity    # 28 golden production-vs-reference fixtures
./gradlew verifyPhase3Regions       # 13 region lifecycle fixtures
./gradlew verifyPhase3Paths         # 16 path decision/mutation-surface fixtures
./gradlew verifyPhase3Persistence   # 12 NBT persistence/migration cases
./gradlew verifyPhase3Actuators     # 4 actuator decision/geometry/cooldown fixtures
./gradlew verifyPhase3Events        # 10 event pathways / 311 checks
./gradlew verifyPhase3Experiments   # F01-F14 spec, CLASS and manifest validation (no sweep)
./gradlew verifyPhase3              # all Phase 3 checks, no F01-F14 sweep
./gradlew runReference              # default smoke fixture
./gradlew runReference -PrefArgs="--config simulation_lab/reference/fixtures/single_step.properties"
```

Results are written to the fixture's `output.dir` (default under
`simulation_lab/reference/reports/`):

- `trajectory.csv` — deterministic 75-column observation record;
- `trajectory.sha256` — trajectory digest;
- `parameters.txt` — effective production parameter set;
- `run_info.properties` — provenance and non-deterministic metadata.

---

## Why the root Gradle project

The standalone `simulation_lab` build has no production classpath. The reference source set lives
in the root Fabric Loom project so it compiles against the actual production outputs and the
mapped Minecraft classpath. `runReference` is a plain `JavaExec`; it is not Loom's `runClient` or
`runServer`.

---

## Layout

```text
simulation_lab/reference/
├── java/com/utdmod/reference/    runner, grid, scheduler, observations, oracle, harnesses
├── contract/                     pinned production source hashes
├── fixtures/                     Phase 1/2 fixtures + phase3/ region/path/persistence/actuator fixtures
├── experiments/F01..F14/         15-point definitions + reproducible run configs (not executed)
├── analysis/                     future post-processing
├── reports/                      run outputs, phase2/ golden evidence, phase3/ evidence, reports
├── PRODUCTION_CONTRACT.md
├── EQUATION_FIDELITY_MATRIX.md
├── HEADLESS_RUNNER_DESIGN.md
├── IMPLEMENTATION_STATUS.md
├── VERIFICATION_REPORT.md
└── README.md
```

---

## Contract gate

Every production-reference run verifies 30 pinned equation/orchestration sources before doing any
work. A mismatch stops the run with exit code `2` and names the changed file. The manifest is never
updated implicitly.

Refresh is a separate, explicitly authorized action:

```bash
./gradlew refreshReferenceContract -PconfirmContractRefresh=true
```

Review the production diff first.

---

## Fidelity summary

| Layer | Classification |
|---|---|
| Field derivatives, Euler update, gates, timers, clamps | EXACT (production methods execute) |
| Transport, stencil, regional baseline, modal pass, `T(x)` | EXACT equation / population verified by oracle |
| Candidate population, snapshots, double buffering, input arithmetic | EXACT for the simulated event set (parity-proven) |
| Mining / forestry / combat production input methods | EXACT |
| Movement / sleep / portal / enchant / ritual / bulk / deep event detection | PARTIAL (magnitudes + aspects verified; entry hooks runtime-bound) |
| Global recompute (mean/max/variance/active/depth/memory/A) | EXACT within floating-point (oracle) |
| Region lifecycle (formation/connectivity/IDs/classification/inheritance) | EXACT (production execution) |
| Path numerical decisions (eligibility/tendency/direction/cooldowns) | EXACT (production execution) |
| Persistence NBT codec (substrate + modal migration) | EXACT (codec) / PARTIAL (real save I/O) |
| Actuator decisions (ore/crop/surface/grass wear) | EXACT/PARTIAL (decisions) / CLASS D (mutation) |
| Region diagnostics, ecology, telemetry, real world mutation | MISSING / NOT VERIFIED |
| Live-world integration fidelity | NOT VERIFIED |

Phase 2 evidence: 28/28 fixtures, 39,602 compared values, max absolute difference `5.551e-17`,
max relative difference `8.153e-15`, golden outputs byte-identical on repeat. See
`reports/PHASE_2_FIDELITY_REPORT.md`.

Phase 3 evidence: region 13/13 fixtures (441 comparisons), path 16/16 fixtures (631 comparisons),
persistence 12/12 cases (97 checks), actuators 4/4 fixtures (71 comparisons), events 10 pathways
(311 checks), experiment framework 14/14 specifications (179 checks, no sweep). See
`reports/PHASE_3_READINESS_REPORT.md`.

See `EQUATION_FIDELITY_MATRIX.md` for every mechanism and `PRODUCTION_CONTRACT.md` for the
authoritative call sequence.

---

## Rules

1. Do not duplicate or rewrite production equations.
2. Do not modify production sources, defaults or the user's dirty working tree.
3. Unavailable observations are explicit, never zero.
4. Keep CLASS A/B/C/D experiments separate.
5. Do not claim runtime verification from source inspection, arithmetic or compilation alone.
6. A family is IMPLEMENTED only after execution and independent verification.
