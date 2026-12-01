# PHASE 7 REGRESSION REPORT

**Scope:** verify that the Phase 7 persistence/identity corrections did not change field dynamics,
reference parity or existing behaviour, and document every observed failure, correction and
expected difference.

All Gradle commands were run **sequentially** and with `--offline`. Minecraft was not launched.
No test expectation was weakened or deleted.

---

## 1. Full unit/integration suite

Command:

```text
./gradlew --offline test --rerun-tasks --console=plain
```

Gradle result:

```text
BUILD SUCCESSFUL in 21s
6 actionable tasks: 6 executed
```

JUnit XML aggregate (`build/test-results/test/TEST-*.xml`):

| Metric | Result |
|---|---:|
| Test classes (XML files) | 96 |
| Tests | **664** |
| Failures | **0** |
| Errors | **0** |
| Skipped | **0** |

The previous `test` invocation was `UP-TO-DATE`, so it was not accepted as evidence. The
`--rerun-tasks` run recompiled production/test sources and re-executed all tests. The 664/0/0/0
result matches the pre-continuation reported count.

Phase 6 recorded 622 tests. The current tree reports 664. The difference is **not** a clean
Phase 7 delta because the baseline working tree already contained other uncommitted test changes;
Phase 7's own new classes are listed below and were executed separately (51 targeted tests,
including pre-existing modal/persistence classes).

---

## 2. `ECONNRESET` incident diagnosis

### 2.1 Reported symptom

```text
ECONNRESET: The socket connection was closed unexpectedly during fetch()
```

### 2.2 Operation involved

The pinned contract refresh is a local Gradle `JavaExec` task:

- `build.gradle:259-274` registers `refreshReferenceContract`;
- main class `com.utdmod.reference.contract.ContractRefresh`;
- it reads repo-relative source files, computes SHA-256, and writes
  `simulation_lab/reference/contract/source_hashes.txt`;
- it makes no HTTP request and launches no Minecraft process;
- `-PconfirmContractRefresh=true` and `--confirm` are required.

The refresh mechanism is therefore not itself a network operation. The `fetch()` wording belongs to
the agent/tool transport, not to `ContractRefresh`.

### 2.3 Evidence examined

| Evidence | Finding |
|---|---|
| `~/.gradle/daemon/8.6/daemon-205971.out.log` (2026-11-15) | Compile failure at 14:50, three serialization-test failures at 14:51, then **`Contract refreshed: 30 entries`** and `BUILD SUCCESSFUL in 4s` at 14:54:40 |
| Contract directory | Manifest present, 30 entries, mtime 14:54:40, no `.tmp`, `.part`, `.lock` or backup file |
| Manifest contents | All 30 hashes verified with `sha256sum -c`; every entry `OK` |
| Refresh re-run | `No source hash changes`; same manifest SHA-256 |
| Older daemon logs | The only `SocketException`/`Network is unreachable` entries are dated 2026-10-23 and 2026-11-03 and are Loom dependency-download failures |
| 2026-11-15 refresh window | No `ECONNRESET`, `Connection reset`, `SocketException` or `Failed download` entry in the daemon log |
| Repo-wide search | No `ECONNRESET` in repository source or Phase 7 logs; only a vendored Python library string |

### 2.4 Direct answers about the interrupted operation

| Question | Answer |
|---|---|
| What was executing? | The supported local `refreshReferenceContract` `JavaExec`, which rewrites `source_hashes.txt` |
| Did it modify files before failing? | Yes — the manifest was written completely at 14:54:40; the socket error did not corrupt it |
| Are outputs still at the Phase 6 baseline? | **No.** They advanced to the Phase 7 manifest with exactly the three expected source changes |
| Is there a partial temporary file, lock or cache? | **No** partial/lock/temp artifact was found |
| Does an offline/cached path exist? | Yes — Gradle `--offline` works because dependencies are cached; it was used for recovery and all verification |
| Can the refresh be repeated safely? | Yes — the re-run rewrote identical content and reported `No source hash changes` |

### 2.5 Partial output / lock / cache

None found:

- no partial manifest;
- no temporary file;
- no lock file;
- no stale generated artifact in the contract directory;
- no dependency version or Gradle configuration change was needed.

### 2.6 Cause

**Verified:**

- the contract writer did not fail and did not leave partial output;
- no Gradle dependency resolution failed during the 2026-11-15 refresh window;
- the pinned manifest was written completely and matches the current sources.

**Undetermined:**

- the exact trigger of the harness-level `ECONNRESET` in the previous execution. The evidence is
  consistent with a transport/socket interruption around the tool invocation, not with a
  contract-generation failure. Without the original client-side stack trace or socket peer, the
  precise cause cannot be asserted.

### 2.7 Recovery and outcome

The supported mechanism was re-run in this continuation:

```text
./gradlew --offline refreshReferenceContract -PconfirmContractRefresh=true
Contract refreshed: 30 entries
Manifest sha256: 818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3
No source hash changes.
BUILD SUCCESSFUL in 1s
```

**The pinned contract refresh succeeded.** The original refresh at 14:54:40 changed exactly three
contract sources:

| Source | Old hash | New hash |
|---|---|---|
| `ChunkTensionData.java` | `c657541ea1a831f7bf71906f4681a19eb504ca5d40d132673c0c90e51f8737aa` | `ad6494368b6827b3231435788deca296e98382190c40ca93b8c2094c0c26cad2` |
| `RegionManager.java` | `eff977257ffc3ff574cb0818696a2114cda01763b2770ebee4cadf76f45a68c3` | `de0aade72b7741b4a17ee7f410d001674ace863bfd6a6bd27bdfee58db1cec75` |
| `TensionEvents.java` | `0dbed4a98e646d43b14291fd28aa379c07f14befb1eafe889bc31fb655664298` | `e25abdf0093839a2b573041fc6f5b46c98e3202ce329912542031ed0d4b0f964` |

Manifest: `60e71da50148e3ed6faf26e2716890551d7d0d1d542c03deac5f355829a32d99`
→ `818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3`

No pinned hash was edited manually. The manifest remains untracked and unstaged.

---

## 3. Targeted Phase 7 tests

Command (single filtered Gradle invocation, `--rerun-tasks`):

```text
./gradlew --offline test \
  --tests com.utdmod.core.RegionIdentityTest \
  --tests com.utdmod.tension.ChunkTensionSerializationRemediationTest \
  --tests com.utdmod.tension.ChunkTensionTtlPersistenceTest \
  --tests com.utdmod.tension.ModalPersistenceTest \
  --tests com.utdmod.ecology.RegionHistoryCounterTest \
  --tests com.utdmod.ecology.RegionEcologyCacheLifecycleTest \
  --tests com.utdmod.tension.ChunkTensionFreezeSemanticsTest \
  --rerun-tasks
```

| Class | Tests | Failures | Errors | Skipped |
|---|---:|---:|---:|---:|
| `RegionIdentityTest` | 10 | 0 | 0 | 0 |
| `ChunkTensionSerializationRemediationTest` | 12 | 0 | 0 | 0 |
| `ChunkTensionTtlPersistenceTest` | 6 | 0 | 0 | 0 |
| `ModalPersistenceTest` | 7 | 0 | 0 | 0 |
| `RegionHistoryCounterTest` | 7 | 0 | 0 | 0 |
| `RegionEcologyCacheLifecycleTest` | 5 | 0 | 0 | 0 |
| `ChunkTensionFreezeSemanticsTest` | 4 | 0 | 0 | 0 |
| **Total** | **51** | **0** | **0** | **0** |

---

## 4. Required reference verification

### 4.1 `verifyReference`

```text
PASS contract.accept
PASS contract.reject_on_mismatch
PASS zero_state_initialization
PASS production_parameter_defaults
PASS five_tick_cadence_and_input_consumption
PASS quarter_second_timer_increment
PASS pre_step_double_buffer_ordering
PASS single_cell_hand_calculation
PASS unloaded_neighbor_is_not_zero_state
PASS deterministic_output
PASS no_minecraft_runtime_startup
PASS no_production_source_modification
PASS observation_gate_mirrors_match_production
PASS single_cell_parity_with_offline_replay
PASS mining_rate_multiplier_and_aspects
PASS modal_integration_and_observation

SELF-TEST SUMMARY: passed=16 failed=0
```

### 4.2 `verifyPhase2Arithmetic`

```text
PASS mining_base_mapping
PASS zero_input_stability
PASS single_impulse_hand_calculation
PASS mining_rate_accumulation
PASS five_tick_cadence
PASS snapshot_isolation
PASS transport_symmetry
PASS burst_ewma_decay
PASS memory_timer_qualification_and_reset
PASS modal_intensity_arithmetic
PASS forestry_centre_impulse
PASS global_mean_arithmetic
PASS structural_resistance_evolution
PASS sleep_relief_decreases_activation

PHASE 2 ARITHMETIC SUMMARY: passed=14 failed=0
```

### 4.3 `verifyProductionParity`

```text
CONTRACT OK entries=30 manifestSha256=818ad3180df148f99c99e85672c7cf5c435a6acf675deaa5304347935fac16e3
PARITY SUMMARY: fixtures=28 status=PASS
```

All 28 fixtures passed. The largest observed relative error was `8.153e-15`
(`p2_12_regional_baseline`, metric `mean`); most fixtures were exactly `0.000e+00`. This is
floating-point noise, not a dynamics change.

### 4.4 Extra Phase 3 harnesses

Because `RegionManager` and `TensionEvents` changed, the Phase 3 region, event and persistence
harnesses were also run:

| Harness | Result |
|---|---|
| `verifyPhase3Persistence` | `cases=12 checks=98 failures=0` |
| `verifyPhase3Regions` | `fixtures=13 refreshes=21 comparisons=441 failures=0` (after fixture correction) |
| `verifyPhase3Events` | `pathways=10 checks=311 failures=0` |
| `verifyPhase3` (aggregate) | `REGION 441/0`, `PATH 631/0`, `PERSISTENCE 98/0`, `ACTUATOR 71/0`, `EVENT 311/0`, `EXPERIMENT-FRAMEWORK 179/0`, `PHASE 3 SUMMARY: failures=0` |

---

## 5. The one observed regression and its resolution

### 5.1 Failure

The first `verifyPhase3Regions` run after implementation reported 3 failures in the `split` fixture:

```text
FAIL [2,0;]age at tick 40: production=1.0 reference=2.0 diff=1.0 tol=0.0
FAIL [2,0;]maturity at tick 40: production=2.1390374331550804E-4 reference=5.825434339103814E-4 diff=3.6863969059487337E-4 tol=1.0E-12
FAIL split tick 40 expected ages [2, 2], got [1, 2]
```

### 5.2 Root cause

The fixture expected **both** split daughters to inherit the predecessor's age and maturity. That is
exactly FND-11, the split-aliasing defect Phase 7 was asked to fix. The reference model also still
implemented the old “both inherit” rule and iterated HashMap keys without sorting, so it could not
mirror the corrected production policy.

### 5.3 Correction (evidence-backed, not a weakened assertion)

- `ReferenceRegionModel` now carries `identityId`, sorts component seeds, ranks predecessors by
  overlap/identity/id, and claims each predecessor identity at most once.
- `RegionProductionOracle` passes the production `identityId` into the reference view.
- `split.properties` now expects `ages=1,2`: the canonical daughter inherits, the sibling is fresh.
- The fixture comment explicitly records why the old expectation was wrong.

### 5.4 Re-run

```text
REGION SUMMARY: fixtures=13 refreshes=21 comparisons=441 failures=0
```

The number of comparisons is unchanged (441); no check was deleted or relaxed.

---

## 6. Expected behavioural differences

| Surface | Before Phase 7 | After Phase 7 | Reason |
|---|---|---|---|
| Split region identity | Both children inherit one identity | One inheritor + fresh siblings | FND-11 correction |
| Split region age/maturity | Both inherit | Canonical inherits; sibling age 1 / maturity fresh | Consequence of identity correction |
| Legacy chunk-only record after save | Dropped | Preserved | FND-12 |
| TTL age after load | Reset to now | Persisted value preserved; missing migrates to load time | FND-13 |
| Version tag | Write-only | Read, validated, quarantined if unsupported | FND-14 |
| Modal save while disabled | Omitted | Written | Config must not destroy recorded state |
| Regional history keys | Ephemeral id | Stable identity | Prevent aliasing/leakage |
| Animal/crop counters | Dead | Wired exactly once | FND-15 partial |
| Ecology transient caches | Unbounded | Evicted after 6000 ticks | FND-19 partial |

No field equation, coefficient, threshold, cadence, gameplay magnitude or config default changed.
The 28/28 parity result with max relative error `8.153e-15` confirms the field path is unchanged.

---

## 7. Verdict

| Check | Result |
|---|---|
| Full suite | **664 / 0 failures / 0 errors / 0 skipped** |
| Targeted Phase 7 tests | **51 / 0 failures** |
| `verifyReference` | **16 / 0** |
| `verifyPhase2Arithmetic` | **14 / 0** |
| `verifyProductionParity` | **28 / 28 fixtures PASS** |
| Phase 3 aggregate | **failures=0** |
| Contract | **30 entries, `818ad318…`, matches sources** |
| Regressions introduced | **None remaining**; one outdated reference expectation corrected with evidence |
| Minecraft launched | **No** |
| Ecology enabled | **No** |
| CLASS D activated | **No** |
