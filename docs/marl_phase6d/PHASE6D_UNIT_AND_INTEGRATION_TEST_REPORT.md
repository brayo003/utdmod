# Phase 6D unit and integration test report

Final unit command: `GRADLE_USER_HOME=/tmp/utd-gradle-home ./gradlew test --offline --no-daemon`. The suite reports 1,779 tests, 0 failures, 0 skipped (223 XML report files). It covers existing tests plus all 20 frozen model loads/inferences, A2 action-to-target mapping, telemetry sequence continuation, incomplete JSONL tail recovery, and telemetry write-failure retention.

Early test attempts exposed seven pre-existing test compilation errors and three test failures. The test fixes were: missing `Map` import, stale policy accessors/loader call/JSON parser use, config state isolation, and incorrect expected model training seed (the frozen model metadata is 4101). No frozen model was changed. The exact final build log and JUnit XML results are in the evidence directory/build reports.

Level B Fabric integration tests were not run: the repository has no real-server test harness for entity construction/save-load, lifecycle callbacks, contribution/publication, or world objective dispatch. The passing unit suite is not production integration evidence. No causal headless cohort using the new entity architecture was run.
