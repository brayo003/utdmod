# AWE-9 regression report

## Commands and results

| Validation | Result | Evidence |
|---|---|---|
| Focused incremental metric test | PASS | `IncrementalGlobalMetricsTest`; run with Gradle 8.6 offline |
| Focused region membership index test | PASS | `RegionMembershipIndexTest`; run with Gradle 8.6 offline |
| Full Gradle `test` suite | PASS | 1,137 tests, 0 failures, 0 errors, 0 skipped |
| AWE-7 headless replay | PASS | 37 PASS, 0 FAIL, 1 NOT EXERCISED; digest unchanged |
| AWE-8 evidence integrity | PASS | Existing `AWE8_MANIFEST.sha256` verified; AWE-8 directory left unchanged |
| AWE-7 evidence integrity | PASS | Existing `AWE7_MANIFEST.sha256` verified; AWE-7 directory left unchanged |

Full-suite command:

```text
GRADLE_USER_HOME=/tmp/awe8-gradle /tmp/awe8-gradle/wrapper/dists/gradle-8.6-bin/afr5mpiioh2wthjmwnkmdsd5w/gradle-8.6/bin/gradle test --offline --console=plain
```

AWE-7 was run with existing Gradle 8.6 and an init script that directs its working directory to `/tmp/awe8-awe7-replay`; its output did not replace the repository's historical evidence. It emitted headless fake-world actuator exceptions already identified by AWE-7 as diagnostic limitations. The harness summary was 37 PASS, 0 FAIL, 1 NOT EXERCISED, and digest `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`.

## Scope and exceptions

The full unit suite verifies the changed code with the repository tests. It does not verify live Fabric chunk-event ordering, actual persistent-state lifecycle, server-thread timing, disk flush behavior, long-duration queue stability, or Minecraft world effects. AWE-3 historical guard failures remain the historical AWE-8 documented exceptions; they were not rewritten or suppressed.

The AWE-7 replay failed once before a compatibility bridge was added because its existing harness reflects the private `RegionManager.regions` field. After adding the bridge, AWE-7 passed with the original digest. The first failed attempt used only `/tmp` output and did not modify historical evidence.
