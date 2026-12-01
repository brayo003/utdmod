# S3-B Instrumentation Compliance Correction — Build Provenance Report

Spec §12 item 14. Records the build/source provenance before and after the correction.

---

## 1. Build manifest (regenerated during this task)

Source: `logs/BUILD_PROVENANCE_GENERATION.log`,
`build/generated/provenance/utd_build_provenance.properties`.

| Field | Value |
|---|---|
| `provenance.version` | 1 |
| `utd.version` | `1.4.0-road-ecology` |
| `build.id` | `20261124_185515` |
| `build.timestamp` | `2026-11-24T18:55:15Z` |
| `git.commit` | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| `git.branch` | `main` |
| `git.dirty` | `true` (pre-existing dirty tree) |
| `source.fingerprint` | `f4967ebcaad5563470202c1051b49bfa17851ac40223869cb102a99ede7ff91e` |
| `source.file.count` | 404 |
| `class.hash.stage` | `runtime_loaded` |

Command: `./gradlew generateBuildProvenance --offline --rerun-tasks` → `BUILD SUCCESSFUL` (exit 0).

## 2. Comparison against the prior (instrumentation-implementation) provenance

| Field | Prior implementation build | This correction | Note |
|---|---|---|---|
| `build.id` | `20261124_173644` | `20261124_185515` | new provenance capture |
| `build.timestamp` | `2026-11-24T17:36:44Z` | `2026-11-24T18:55:15Z` | — |
| `source.fingerprint` | `bded485d111e45f6d581f8b46a2fac4d62e217defba240b02a27d945d476f21b` | `f4967ebcaad5563470202c1051b49bfa17851ac40223869cb102a99ede7ff91e` | **changed** (see §3) |
| `source.file.count` | 404 | 404 | unchanged (no main-source file added/removed) |
| `git.commit` | `6a997755…` | `6a997755…` | unchanged |

The prior value is corroborated by the `semantic_provenance` header inside the earlier smoke record
(`source_fingerprint=bded485d…`, `source_file_count=404`, `build_id=20261124_173644`).

## 3. Why the fingerprint changed (expected)

The correction is **additive instrumentation**: it edited existing main sources and added a new
*test* source file. The build-time fingerprint covers the main source set, so editing existing main
sources changes the fingerprint while the file **count stays 404** (no main source file was added or
removed).

Changed main/test sources (`logs/POST_CORRECTION_HASHES.txt` vs `logs/PREFLIGHT_HASHES.txt`):

| File | Pre-flight | Post-correction | Changed |
|---|---|---|---|
| `SuccessionTelemetry.java` | `b657525d…` | `702593bd…` | yes (Req B/C/D builders) |
| `RegionEcologyManager.java` | `0a375582…` | `e1f6c609…` | yes (Req B/C/D call sites) |
| `SemanticTelemetry.java` | `09dd0540…` | `83be409f…` | yes (Req A async writer) |
| `SemanticTelemetrySchema.java` | `4dd4a25b…` | `cb4c857c…` | yes (accounting event name) |
| `S3BInstrumentationTelemetryTest.java` | `2276c4e9…` | `025e45ab…` | yes (2 tests added) |
| `S3BInstrumentationQueueOverflowTest.java` | `3e2cace5…` | `3e2cace5…` | no |
| `S3BRecoveryCorrectionTest.java` | `310969bc…` | `310969bc…` | no |
| `S3BTelemetrySmokeFixture.java` | `8b3d4725…` | `249586f7…` | yes (not-evaluated cases) |
| `build.gradle` | `bde1dba2…` | `bde1dba2…` | no |
| **`SuccessionModel.java`** | `3ded927c…` | `3ded927c…` | **no** (Rule N owner file untouched) |
| **`LocalEcologyState.java`** | `a77830db…` | `a77830db…` | **no** (Rule M field untouched) |
| `EcologicalVegetationActuator.java` | `118bcfa0…` | `118bcfa0…` | no |

New test file added by the correction: `src/test/java/com/utdmod/replay/S3BNonBlockingPersistTest.java`
(`fb5f1244…`) — a test source, not part of the main-source fingerprint count.

## 4. Frozen baselines re-checked at build time

| Artifact | Expected | Observed | Result |
|---|---|---|---|
| Deployed/runtime JAR `build/libs/utdmod-1.4.0-road-ecology.jar` | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` | identical | **unchanged, not redeployed** |
| `analysis/AWE7_VALIDATION/numerical.csv` | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` | identical | **unchanged** |

## 5. Verdict

Build provenance was regenerated and is recorded. The **only** change is the expected
`source.fingerprint` shift produced by additive instrumentation edits to existing main sources;
HEAD, branch, file count and the frozen baselines are unchanged. No JAR was deployed and no
Minecraft launch occurred. **§12 item 14: SATISFIED.**
