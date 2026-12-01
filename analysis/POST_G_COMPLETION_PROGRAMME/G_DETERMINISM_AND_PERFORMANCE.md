# G — Determinism, Regression and Performance

**Workstream:** G (Build + full test suite + determinism/regression + performance)
**Specification:** `check.txt` workstream list ("Workstream G: Build + full test suite +
determinism/regression + performance")
**Date:** 2026-11-21
**Execution mode:** Headless only. No Minecraft launch. Git read-only. The historical evidence
directory `analysis/AWE7_VALIDATION/` was **not** written by this workstream.

---

## 1. Full build + test suite `[TEST]`

Command:

```
./gradlew clean test --console=plain
```

Result: **BUILD SUCCESSFUL** (7 tasks executed).

Aggregate of the executed JUnit XML under `build/test-results/test/`:

| Metric | Value |
|--------|-------|
| Suites | **170** |
| Tests | **1345** |
| Failures | **0** |
| Errors | **0** |
| Skipped | **0** |

The baseline for this programme was 1344 tests; the count is now 1345 because Workstream B added one
test (`IntegrationManagerTest.fullBootstrapIsASafeNoOpWhenNoCompanionIsPresent`). No pre-existing test
regressed.

## 2. Determinism / regression — AWE-7 digest `[TEST]`

The AWE-7 integrated no-player causal-chain validation was re-run against the current post-Programme
source state, in an isolated workspace so the historical evidence directory is untouched.

### 2.1 Isolation

| Property | Value |
|----------|-------|
| Isolated workspace | `/tmp/opencode/awe7-verify-postg` |
| Copied | `build.gradle`, `settings.gradle`, `gradle.properties`, `gradlew`, `gradle/` |
| Symlinked | `src` → repo `src`; `simulation_lab` → repo `simulation_lab`; `assets` → repo `assets`; `.gradle/loom-cache` → repo Loom cache (needed because Loom's remapped-Minecraft cache is project-local) |
| Output confined to | `/tmp/opencode/awe7-verify-postg/analysis/AWE7_VALIDATION` |
| Command | `./gradlew runAwe7Validation --offline --console=plain` |
| Historical dir written? | **No** |

### 2.2 Result

```
code_revision=6a997755b235f5bd84590bc8d583b8cd8560973e
checks=38
pass=37
fail=0
not_exercised=1
verdict=PASS
integrated_chain=PASS
live_minecraft=NOT EXERCISED
awe8=NOT IMPLEMENTED
```

(The `1 not_exercised` is the live-Minecraft row, out of scope for headless execution. The actuator
`NullPointerException` / `NoClassDefFoundError` lines on the console are the expected headless
behaviour — no players, no profiler, no client-side block registry — and are non-fatal; all 38 checks
still register PASS/not-exercised.)

### 2.3 Digest comparison

| Source | `state_digest` |
|--------|----------------|
| Authoritative AWE-7 baseline | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` |
| This isolated run | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` |

**Byte-identical.** Two further files are byte-identical to the historical Phase F/E baseline:

```
numerical.csv   2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba
SUMMARY.txt     f4ee705cd7aefb61a9041412b6b5f68ca9af8dce28ee3a1488b49cb25468f0fb
```

Conclusion: the POST_G_COMPLETION_PROGRAMME changes are **behaviour-neutral** for the integrated
numerical chain. The deterministic state trajectory is preserved exactly.

## 3. Performance `[TEST]`

Rows from the isolated `performance.csv` (timings are inherently non-deterministic; verdicts are
deterministic):

| Workload | Iterations | ns/op | Unit | Verdict |
|----------|-----------|-------|------|---------|
| `integrated_step_chunks_1` | 200 | 495,949.900 | ns/step | PASS |
| `integrated_chunk_step_chunks_1` | 200 | 495,949.900 | ns/chunk-step | PASS |
| `integrated_step_chunks_9` | 200 | 2,199,764.795 | ns/step | PASS |
| `integrated_chunk_step_chunks_9` | 200 | 244,418.311 | ns/chunk-step | PASS |
| `persistence_write_9_units` | 500 | 131,767.562 | ns/write | PASS |

Chain-level performance rows:

```
P_performance,per_chunk_cost_finite,PASS,"ns/chunk-step=2.444183e+05"
P_performance,persistence_cost_bounded,PASS,"bytes/save=3559 units=9"
```

The per-chunk cost is finite and consistent with the Phase F baseline (`2.438424e+05` ns/chunk-step);
the small difference is measurement noise, as expected for a wall-clock timing row. Persistence cost
is bounded (`bytes/save=3559`, `units=9`).

## 4. Verdict

| Criterion | Status |
|-----------|--------|
| Clean build | **PASS** `[TEST]` |
| Full unit suite (1345 tests) | **PASS** `[TEST]` |
| AWE-7 deterministic digest unchanged | **PASS** `[TEST]` |
| Numerical / summary byte-equality | **PASS** `[TEST]` |
| Per-chunk cost finite & bounded | **PASS** `[TEST]` |
| Persistence cost bounded | **PASS** `[TEST]` |
| Live-Minecraft determinism | **`[RUNTIME-UNVERIFIED]`** — out of scope headlessly |

Retained copies in this directory: `AWE7_ISOLATED_SUMMARY.txt`, `AWE7_ISOLATED_NUMERICAL.csv`,
`AWE7_ISOLATED_PERFORMANCE.csv`, `AWE7_ISOLATED_CHAIN.csv`.
