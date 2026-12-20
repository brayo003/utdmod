# Succession reachability simulation — reproduce

This directory is diagnostic audit material, not production source. It does not modify any file
under `src/main`.

`com/utdmod/ecology/SuccessionReachabilitySim.java`:

- declares `package com.utdmod.ecology` so it can call the real `SuccessionModel.update()` and read
  the real package-private constants;
- transcribes `update()`/`degrade()`/`recover()` exactly, validates the transcription step-for-step
  against `SuccessionModel.update()` across 5 regimes × 4000 steps, and only then runs variants;
- writes `../ADDENDUM_2026-12-16_SIMULATION_RESULTS.md` and
  `../succession_reachability_runs.csv` into the audit directory.

## Run (from the repo root, after `./gradlew test` has populated build/classes)

```bash
cat > /tmp/printcp.gradle <<'EOF'
allprojects {
    afterEvaluate { p ->
        if (p.plugins.hasPlugin('java')) {
            p.tasks.register('printTestRuntimeClasspath') {
                doLast { println p.sourceSets.test.runtimeClasspath.asPath }
            }
        }
    }
}
EOF
CP=$(./gradlew -q printTestRuntimeClasspath -I /tmp/printcp.gradle 2>/dev/null | tail -1)
rm -rf /tmp/auditsim && mkdir -p /tmp/auditsim
javac -cp "$CP" -d /tmp/auditsim \
    analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT/simulation/com/utdmod/ecology/SuccessionReachabilitySim.java
java -cp "/tmp/auditsim:$CP" com.utdmod.ecology.SuccessionReachabilitySim \
    analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT
```

Expected first line:

```
VALIDATION PASSED: transcription matches SuccessionModel.update exactly ...
```

No production code, coefficients, or thresholds are changed by this harness.
