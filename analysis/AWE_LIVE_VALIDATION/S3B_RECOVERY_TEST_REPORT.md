# S3-B Recovery Correction — Test Report

**Build:** `utdmod-1.4.0-road-ecology.jar`
**SHA-256:** `d952a9c564593214142bae57dde4a001c46aa624ff51d2558acac714ae2aa50f`
**Build id:** `20261126_201540`
**Git HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`, dirty tree;
pre-existing work preserved)
**Date:** 2026-11-27

---

## 1. Full offline suite

Command:

```
./gradlew test --offline
```

Result: **BUILD SUCCESSFUL, EXIT=0**.

| Metric | Value |
|---|---:|
| Test classes | 180 |
| Tests | 1,467 |
| Failures | 0 |
| Errors | 0 |
| Skipped | 0 |

Log: `/tmp/opencode/s3b_full_suite.log`.
Machine-readable results: `build/test-results/test/*.xml`.

## 2. Focused correction classes

All present in the full-suite results and passing:

- `com.utdmod.ecology.S3BRecoveryCorrectionTest` — pins the corrected semantics:
  region age cannot force `STRAINED`; lifetime history cannot pin `STRAINED`
  once substrate recovers; sustained low tension releases `STRAINED` to
  `RECOVERY`; genuine stress still escalates and interrupts recovery; stress
  evolves once per region step and saturates; ground restoration precedes
  dead-bush clearing; Rule N admits neighbour pressure only into undisturbed
  units.
- `com.utdmod.ecology.SuccessionModelTest`
- `com.utdmod.ecology.SpatialEcologyTest`
- `com.utdmod.ecology.SpatialEcologyTransportTest`
- `com.utdmod.ecology.RegionEcologyManagerTest`
- `com.utdmod.ecology.EcologySuccessionTest`

## 3. AWE-7 deterministic digest

From `S3B_RECOVERY_CORRECTION_WORK/AWE7_DIGEST_COMPARISON.txt`:

```
Previous digest (baseline): a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f
New digest (this build):    a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f
```

**Unchanged.** Attribution recorded: the neighbour-pressure gate is not a
differentiating path in the AWE-7 integrated-chain scenarios, so the authorized
correction does not alter AWE-7 outputs. No expected digest was rewritten.

## 4. Production changes covered by the authorization

1. `core/Region.getState()` — removed the `age > 900` forced-`STRAINED` floor;
   age still contributes to `ANCIENT`.
2. `ecology/RegionEcologyManager.selectPolicy()` / `nextStress()` — substrate-
   confirmed escalation, sustained-low-tension `RECOVERY`, stress advances once
   per `REGION_STEP`, `treesCut >= 28` escalation only while substrate is
   stressed.
3. `ecology/SuccessionModel.transitionZoneNeighbourPressure()` — Rule N:
   neighbour pressure is admitted only into undisturbed ground
   (`own <= TRANSITION_DELTA`); already-degraded/recovering units receive 0.

No coefficient, threshold, succession rate, actuator threshold, probability, or
cooldown was changed. No new coefficient was introduced. Rule N reuses
`SpatialEcology.TRANSITION_DELTA`.

## 5. Deployed-artifact verification

| Check | Value |
|---|---|
| `build/libs/…jar` SHA-256 | `d952a9c5…aa50f` |
| `runtime/server/mods/…jar` SHA-256 | `d952a9c5…aa50f` (identical) |
| Rule N bytecode in deployed JAR | `own > 1e-6 → return 0` gate present |
| Semantic provenance `running_jar_sha256` | `d952a9c5…aa50f` |
| Semantic provenance `build_id` | `20261126_201540` |

## 6. Regression risks and mitigations

- **Healthy-area spread still works:** Rule N only blocks pressure when
  `own > TRANSITION_DELTA`; undisturbed healthier perimeter still receives
  pressure (covered by `S3BRecoveryCorrectionTest`).
- **Fresh disturbance still degrades:** Rule M is unchanged; a new disturbance
  re-enters DEGRADE (covered by test).
- **Cover gating unchanged:** `MIN_VEGETATION_CONDITION`, cooldowns, and the
  vegetation actuator's substrate preconditions are unchanged. Live run shows
  covers only on authorised substrate.
- **No unconditional regeneration:** recovery still requires
  `recoverySupport > 0` and `degradationProgress > 0`; visual probabilistic
  gates unchanged.
