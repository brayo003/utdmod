# Offline Test and Build Results

**Date:** 2026-11-30 (UTC)
**HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (`main`)
**Mode:** offline only. No Minecraft client, server, world, Baritone process or campaign harness was
launched. No equation, coefficient, threshold, rate or acceptance criterion was changed.

This document records what actually ran, the exit status, and the boundary between offline evidence
and live-only work. Commands were executed from the repository root.

## 1. Result summary

| Check | Command | Exit | Verdict | Actual result |
|---|---|---:|---|---|
| Full JUnit suite | `./gradlew test` | 0 | **PASSED** | 185 XML result files, **1,514 tests, 0 failures, 0 errors, 0 skipped** |
| Offline scientific harness | `./gradlew runOfflineVerification` | 0 | **PASSED** | 7 CSVs written under `OFFLINE_COMPLETION/evidence/` |
| Build without tests | `./gradlew build -x test` | 0 | **PASSED** | `BUILD SUCCESSFUL`; main and sources JAR produced |
| Evidence manifest | `sha256sum -c analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` | 0 | **PASSED** | Every listed file verified; manifest excludes itself |
| Minecraft live campaign | — | — | **NOT_RUN** | Prohibited in this phase |
| S3-B full gate | — | — | **BLOCKED** | Requires a fresh disposable world and an independent control |
| G-11 mining-timeout diagnosis | — | — | **BLOCKED** | Requires a live client/server and harness |
| Jade plain-terrain rendering | — | — | **BLOCKED** | Jade 13.3.1 cannot send server data for a block without a block entity |
| Model / coefficient / criterion changes | — | — | **NOT_APPLICABLE** | Explicitly forbidden; none attempted |
| Git mutation (commit/push/reset/clean/stash/revert) | — | — | **NOT_APPLICABLE** | Not performed; dirty tree preserved |

## 2. Full JUnit suite

```text
$ ./gradlew test
> Task :test
BUILD SUCCESSFUL in 1m 3s
6 actionable tasks: 1 executed, 5 up-to-date
TEST_EXIT=0

XML_FILES=185 TESTS=1514 FAILURES=0 ERRORS=0 SKIPPED=0
```

Interpretation:

- The suite was **not** run as `clean test` in this final pass. Compilation was already up to date
  from the immediately preceding build, and the `test` task executed against that output.
- The count grew from the prior 1,506 by 8: four G-01 tests in
  `src/test/java/com/utdmod/ecology/IntegrationDisturbanceWiringTest.java` and four G-03 tests in
  `src/test/java/com/utdmod/integration/jade/JadeIntegrationTest.java`.
- The targeted run of those two classes also passed earlier with exit 0; the full run above is the
  authoritative result because it includes every test.
- No test was skipped or excluded for this record.

## 3. Offline scientific harness

```text
$ ./gradlew runOfflineVerification
> Task :runOfflineVerification
[offline] wrote .../evidence/wp3a_aspect_classification.csv
[offline] wrote .../evidence/wp3a_equal_exposure_counterfactuals.csv
[offline] wrote .../evidence/wp3b_decay.csv
[offline] wrote .../evidence/wp3b_decay_event_sequence.csv
[offline] wrote .../evidence/wp4_awe3_magnitude.csv
[offline] wrote .../evidence/wp5_structural_independence.csv
[offline] wrote .../evidence/wp6_ancientness.csv
[offline] done
BUILD SUCCESSFUL in 9s
HARNESS_EXIT=0
```

Evidence SHA-256:

| File | SHA-256 |
|---|---|
| `wp3a_aspect_classification.csv` | `74c6d95395d0eee2db15d4e7deffc66af170f6e892318c6ebe2e380c362dba25` |
| `wp3a_equal_exposure_counterfactuals.csv` | `a97426f7cf206a4f0ffd120076f8734e72e9c6e54714b2d9397a0f17aef2f38c` |
| `wp3b_decay.csv` | `c1131756c9d33acf67b41e263460d2b6b76a23e39b021290edfbad195eb95531` |
| `wp3b_decay_event_sequence.csv` | `15e6f6010573ed7e3882fe0f79068b8ff911380df1dcad6ac3e2e1a610919298` |
| `wp4_awe3_magnitude.csv` | `291cc50a331d02bacd4dffb2bb5066294016060185e0d7648222d27cb219add8` |
| `wp5_structural_independence.csv` | `5fd9eb7f86b38cd169aae8fca45a4e22e3700e8479e1da8bc7ddb5ac614e2e3b` |
| `wp6_ancientness.csv` | `15ea0f950b73e590b07beb9a005935a3112fd2d5839668fc43b6aaf312788ac2` |

The harness runs the production `ModalState`, `ModalParams`, `SubstrateState`,
`EcologicalEndogenousCoupling`, `SubstrateObservationModel`, `MobConditioningEngine`,
`ModalInterpretationEngine` and `Region.getState()` classes. It reimplements only the surrounding
driver loops so the run is deterministic and needs no world.

## 4. Build

```text
$ ./gradlew build -x test
> Task :jar
> Task :remapJar
> Task :sourcesJar
> Task :check
> Task :remapSourcesJar
> Task :assemble
> Task :build
BUILD SUCCESSFUL in 1m 33s
BUILD_EXIT=0
```

Final artifacts:

| Artifact | SHA-256 |
|---|---|
| `build/libs/utdmod-1.4.0-road-ecology.jar` | `a9bb44742335a509f13e980ec7ff0ab666c867adae3de7b92ae8a3a7f626a57e` |
| `build/libs/utdmod-1.4.0-road-ecology-sources.jar` | `9c20c5c7b983bee20a07131ce6c8a9c784ee18af1a2e2fae8a5eeae911f31622` |

The hashes differ from the earlier build in `PROVENANCE_TABLE.md` because the JAR was rebuilt in
this final pass. `PROVENANCE_TABLE.md` has been updated to these values. No source change was made
between the two builds other than the test additions already described.

## 5. Manifest

The amendment-J command was used:

```bash
find analysis/AWE_LIVE_VALIDATION -type f \
  ! -name 'AWE_LIVE_MANIFEST.sha256' \
  -print0 | sort -z | xargs -0 sha256sum \
  > analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256
```

Verification used an independent `sha256sum -c` pass from the repository root. Exit status was `0`
and no listed file failed. The manifest was generated only after every document in this directory
was final.

## 6. What these results do and do not prove

**Proved offline:**

- the production source compiles and the full existing regression suite passes;
- the four G-01/G-03 additions are covered by tests;
- the WP3–WP6 numerical experiments are reproducible from production code;
- the JAR and sources JAR build;
- every file in the evidence tree matches the recorded manifest.

**Not proved offline (must stay runtime-only):**

- that GM/GD/GS print correctly against a live `ServerWorld`;
- that `field_summary` contains the new scheduler block under a running server;
- that Jade renders UTD data on an entity, block entity or plain block in a real client;
- that JustQuests advances objectives or awards once;
- that Scriptor words cast and rate-limit live;
- that mob attribute modifiers appear, reverse and do not accumulate;
- that events are delivered live with correct payloads;
- that the S3-B gate passes;
- that S5-D's missing startup configurations work.

A passing offline suite is not a scientific live pass. The next live action is still the S3-B
full gate in a fresh disposable world, and it requires explicit owner authorization.
