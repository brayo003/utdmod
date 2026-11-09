# UTD Forensic Audit — Test Results

**Date:** 2026-10-28  
**HEAD:** `71cdc8875e712b838ddfa55b88f0e2c9638e3411`  
**Working tree:** dirty (pre-existing user modifications preserved; no commit/push/reset)

**Updated 2026-10-28 after finalization pass.**

---

## Compilation

```bash
./gradlew test --tests 'com.utdmod.tension.*' --tests 'com.utdmod.research.*' \
  --tests 'com.utdmod.replay.*' --tests 'com.utdmod.interpretation.*' \
  --tests 'com.utdmod.field.*' --tests 'com.utdmod.core.*' \
  --tests 'com.utdmod.experiment.*'
```

- `:compileJava` — **SUCCESS** (8 mixin shadow/inject warnings, pre-existing; no errors)
- `:compileTestJava` — **SUCCESS**
- Exit code: **0**

---

## Broad package suite (relevant packages)

| Metric | Count |
|---|---|
| Test classes (XML reports) | 58 |
| Tests | **378** |
| Passed | **378** |
| Failed | **0** |
| Errors | **0** |
| Skipped | **0** |

Parsed from `build/test-results/test/TEST-*.xml` after the command above. (Updated after finalization pass)

---

## New regression tests (this audit)

| Class | Tests | Focus |
|---|---|---|
| `com.utdmod.tension.ImpulseSchedulingContractTest` | 7 | H1 scheduling / accumulation / lifecycle |
| `com.utdmod.replay.LiveSemanticTelemetryCompletenessTest` | 5 | H2 live perturbation + correlation |
| `com.utdmod.replay.SemanticSnapshotPhaseTest` | 3 | H3 integration phase |
| `com.utdmod.replay.OfflineReplayEventAccountingTest` | 10 | H4 negative/malformed/horizon/grid |
| `com.utdmod.replay.SemanticTelemetryBufferTest` | 4 | H5 overflow + persist + stress |

**New total: 29 tests, all passed.**

---

## Finalization pass additional tests (2026-10-28)

| Class | Tests | Focus |
|---|---|---|
| `com.utdmod.replay.EventIdentityDisambiguationTest` | 9 | Event ID uniqueness, propagation, multi-chunk, aspects |
| `com.utdmod.replay.SemanticTelemetryBufferTest` (added) | 5 | Session reopen, failure counting, overflow with persist, idempotent flush |

**Finalization total: 14 tests, all passed.**

**Combined session total: 43 tests (29 + 14).**

Focused command used during development:

```bash
./gradlew test \
  --tests 'com.utdmod.tension.ImpulseSchedulingContractTest' \
  --tests 'com.utdmod.replay.*' \
  --tests 'com.utdmod.research.SleepReliefPerturbationTest' \
  --tests 'com.utdmod.research.AspectEventWiringTest' \
  --tests 'com.utdmod.tension.ModalIntegrationLoopTest'
```

Also green after fixes.

---

## Pre-existing suites exercised (samples)

- `OfflineFieldReplayTest`, `OfflineReplayFidelityTest`, `LiveSemanticTelemetryWiringTest`
- `SleepReliefPerturbationTest`, `AspectEventWiringTest`, `ModalIntegrationLoopTest`
- Broader `tension.*`, `research.*`, `interpretation.*`, `field.*`, `core.*`, `experiment.*`

No tests were deleted, skipped, or weakened to pass.

---

## Known limitations / untested runtime

| Item | Status |
|---|---|
| Live Minecraft client+server session | **Not run** in this audit |
| End-to-end `integrateAllSubstrateStates` with real `ServerWorld.isChunkLoaded` | Offline-proven via candidate helpers + equation tests; live still required |
| Multiplayer / region-load TPS with persist on | Not claimed |
| Pending-impulse survival across world save mid-queue | Proven **lost** by NBT unit test; live confirmation optional |
| Full 50k overflow under production load | Policy unit-tested via bounded capacity helper; not a server perf certificate |

---

## Unsupported success claims (explicitly avoided)

- No claim that live Minecraft telemetry session was completed.
- No claim that coefficient calibration is ready.
- No claim that disabled telemetry was verified in a running game beyond source + unit gates.
- Persist flush-on-record is opt-in; not asserted free under heavy load.
