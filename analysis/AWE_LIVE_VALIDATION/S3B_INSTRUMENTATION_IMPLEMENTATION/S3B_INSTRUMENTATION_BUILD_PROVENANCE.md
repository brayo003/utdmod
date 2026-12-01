# S3-B Observational Instrumentation — Build Provenance

Records the build identity, source fingerprint, JAR hash and Git state required by §9.11, and
documents the expected source-fingerprint divergence from the §2 baseline (§2).

---

## 1. Build identity (post-implementation, regenerated in the main repository)

Source: `build/generated/provenance/utd_build_provenance.properties` (Gradle task
`generateBuildProvenance`).

| Key | Value |
|---|---|
| `provenance.version` | `1` |
| `utd.version` | `1.4.0-road-ecology` |
| `build.id` | `20261124_173644` |
| `build.timestamp` | `2026-11-24T17:36:44Z` |
| `git.commit` | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| `git.branch` | `main` |
| `git.dirty` (scoped) | `true` |
| `git.dirty.tree` | `true` |
| `source.fingerprint` | `bded485d111e45f6d581f8b46a2fac4d62e217defba240b02a27d945d476f21b` |
| `source.file.count` | `404` |
| `class.hash.stage` | `runtime_loaded` |

The fingerprint is computed by `generateBuildProvenance` as SHA-256 over
`{src/main/java, src/main/resources, build.gradle}` (path + content, sorted).

---

## 2. Baseline comparison (§2)

| Identifier | §2 baseline | Observed now | Status |
|---|---|---|---|
| HEAD commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` | `6a997755b235f5bd84590bc8d583b8cd8560973e` | **MATCH** |
| Deployed JAR SHA-256 | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` | **MATCH** |
| Source fingerprint | `7f86e81b1d87bcf102a6557a3924c7a4955304da0374b488e1fef26d5173dfea` | `bded485d111e45f6d581f8b46a2fac4d62e217defba240b02a27d945d476f21b` | **DIVERGED (expected)** |
| Source file count | `403` | `404` | **DIVERGED (expected)** |
| AWE-7 state digest | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` | **MATCH** |
| `numerical.csv` SHA-256 | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` | **MATCH** |

---

## 3. Source-fingerprint divergence — explanation

The source fingerprint and file count **differ from the §2 baseline by design**, because §2's
baseline was captured *before* the authorized instrumentation was written. The divergence is fully
accounted for by the additive instrumentation inputs, which are hashed by
`generateBuildProvenance`:

| Input change | Effect |
|---|---|
| New file `src/main/java/com/utdmod/ecology/SuccessionTelemetry.java` | `+1` source file (`403 → 404`) |
| Additive edit to `build.gradle` (registers `runS3BTelemetrySmoke`) | content change → fingerprint change |
| Additive edit to `src/main/java/com/utdmod/replay/SemanticTelemetrySchema.java` (7 constants) | content change → fingerprint change |
| Additive edits to `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | content change → fingerprint change |
| Additive edit to `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java` | content change → fingerprint change |

Notably, `src/main/java/com/utdmod/ecology/SuccessionModel.java` (the Rules N/M/R semantics) is
**not** among the changed inputs, and the two behavioural baselines that are sensitive to simulation
semantics — the AWE-7 state digest and `numerical.csv` — are **byte-identical to the baseline**. This
is the intended outcome of an observation-only task: the *instrumentation* inputs changed; the
*simulation semantics* did not.

Per §2 this divergence is documented here rather than silently accepted. It is an expected
consequence of the authorized scope (additive instrumentation under a dirty tree), not an
unexpected source/branch/Git-state change; no stop condition of §11 was triggered.

---

## 4. Verification commands and outcomes

| Check | Command | Outcome |
|---|---|---|
| Provenance regeneration | `./gradlew generateBuildProvenance --offline --rerun-tasks` | `commit=6a997755… dirty=true source=bded485d111e files=404` — BUILD SUCCESSFUL |
| Deployed JAR hash | `sha256sum build/libs/utdmod-1.4.0-road-ecology.jar` | `61a47d98…` (baseline match) |
| AWE-7 digest | `sed -n '11p' analysis/AWE7_VALIDATION/numerical.csv` | `a0163ec5…` (baseline match) |
| `numerical.csv` hash | `sha256sum analysis/AWE7_VALIDATION/numerical.csv` | `2d06b18f…` (baseline match) |

### 4.1 Provenance restoration note

An **isolated** AWE-7 verification run (performed for §9.3 in a throwaway workspace under `/tmp`)
shared the main repository's `build/generated/provenance` output directory and transiently overwrote
this manifest with `git.commit=unknown` (the throwaway workspace had no Git checkout). The manifest
was regenerated in the main repository with `--rerun-tasks` to restore `git.commit=6a997755…`
(the values in §1 above are the restored, correct ones). No experiment evidence was affected: the
isolated run's own outputs were confined to `/tmp`, and the repository's AWE-7 evidence and
`numerical.csv` remain byte-identical to the baseline.

---

## 5. Verdict

Build provenance is **recorded and internally consistent**. All immutable baselines that govern
simulation semantics (HEAD, deployed JAR hash, AWE-7 digest, `numerical.csv`) match §2 exactly. The
only divergences (source fingerprint, source file count) are expected, additive, and fully
explained by the instrumentation patch itself.
