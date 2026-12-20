# Reproduce the Independent Cross-Audit Succession Simulation

This directory is analysis-only. It does not modify production source, equations, coefficients,
thresholds, configuration defaults, deployed JARs, or campaign worlds.

## Layout

- `com/utdmod/ecology/CrossAuditSuccessionSim.java` — independent transcription of the real
  `SuccessionModel.update` recurrence, compiled in package `com.utdmod.ecology` so it can call the
  actual production `SuccessionModel.update` for validation. It is **not** part of the mod build.
- `configs/configurations.tsv` — four diagnostic configurations:
  - `CUR`: corrected production `dt = dtTicks / 20.0` (physical seconds), latency unwired;
  - `PHY`: physical `dt = dtTicks / 20.0` at 20 TPS, latency unwired;
  - `CUR+LAT`: corrected production `dt`, diagnostic counterfactual wiring of the retired latency
    predicate (reimplemented locally in the simulator, not present in production);
  - `PHY+LAT`: physical `dt`, diagnostic retired-latency counterfactual.
- `configs/suite.properties` — rate, duration, support, cadence, starting-state, schedule, and
  bisection parameters. These are simulation definitions, not production settings.
- `run.sh` — reproduces compilation and execution.
- `validation/` — bit-exact comparison of the transcription against production
  `SuccessionModel.update`, branch coverage, edge cases, fuzz runs, and diagnostic variant
  self-checks.
- `results/` — deterministic run outputs and generated summary.

## Command

From the repository root:

```bash
bash analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/simulation/run.sh
```

The script:

1. Creates a temporary Gradle init script under `/tmp/cross_audit_sim` to print the test runtime
   classpath (`./gradlew -q printTestRuntimeClasspath`).
2. Compiles `CrossAuditSuccessionSim.java` with `javac` into a temporary classes directory.
3. Runs `java -cp <compiled>:$CP com.utdmod.ecology.CrossAuditSuccessionSim <simulation-root> <simulation-root>/configs`.

No Gradle production build task is invoked by the simulator, and no production file is written.

## Validation Contract

Before producing any simulation table, the simulator compares its independent oracle against the
real production `SuccessionModel.update` using production `dt` and latency unwired. Comparison is
bit-exact for all doubles (`Double.doubleToLongBits`) and also checks stage and returned
`Transition`. Coverage includes:

- null state;
- all seeded starting states (healthy, D1–D4, partial recovery, high H);
- forced DEGRADE, RECOVER, HOLD, MATURE, and NULL_STATE paths;
- healthy completion (`D <= D_COMPLETE -> HEALTHY`) and `MATURE_RECOVERY` completion (D retained);
- recovery ladder progression across thresholds;
- hysteresis mapping probes for degradation and recovery ladders;
- setter clamping for NaN, ±Infinity, negative, and out-of-range values;
- NBT round-trip for all progression fields;
- dt edge cases (zero/negative elapsed ticks, non-4 intervals, first update);
- 56-case non-finite/invalid input matrix;
- 16 deterministic fuzz traces × 2,000 steps plus a backward/equal-tick trace.

The expected validation result is `34792 update calls, 0 failures`. `results/` and `validation/`
are regenerated deterministically by the command above.

## Header Notes for CSV Outputs

- All rates are in forestry trees per second unless noted. One forestry event carries normalized
  energy `1.0 / 6.0`; a single update is capped at `MAX_PER_STEP = 2.0` energy.
- Simulation steps are server ticks at 20 TPS. A region revisit cadence of `R` ticks has physical
  elapsed time `R / 20` seconds. Under the corrected production formula, computed `dt` equals
  physical elapsed time (`R / 20` s).
- Times in `results/run_results.csv` are seconds from simulation start for stage milestones, and
  seconds after the disturbance stop for `recovery_onset_s` and `t_healthy_s`.
- `D_at_stop`, `H_at_stop`, `R_at_stop`, `stability_at_stop`, and `stage_at_stop` are captured at
  the first update at or after `on_s`.
- `CONC-MEGA84` schedules all 84 trees at the end of the 600 s disturbance window (`on_s`), so the
  capped 2.0-energy event and its subsequent recovery are both reflected in the stop/quiet metrics.

## Do Not Treat As Production Changes

`CUR`/`PHY` both now represent the corrected production physical timestep (Decision A). The
`+LAT` variants are diagnostic counterfactuals only and are not present in production after the
Decision B retirement (CP-8). Any further production change requires owner approval through
`OWNER_DECISION_IMPLEMENTATION/FINAL_OWNER_DECISION_AND_IMPLEMENTATION_VERDICT.md`.
