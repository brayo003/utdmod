# PHASE 6 CHANGELOG

All changes are uncommitted working-tree changes. Nothing was staged, committed, reset, cleaned,
stashed or checked out. Pre-existing user modifications outside the files below were not touched.

---

## 1. Production source changes

### 1.1 `src/main/java/com/utdmod/core/Region.java` (+40 / −0)

- Added `private final int identityId` with contract documentation.
- Added a 20-argument constructor that takes `identityId`.
- Legacy constructor now delegates with `identityId = id`, preserving every existing call site.
- Added `getIdentityId()`.
- **Issue:** P1-1. **Equation effect:** none. **SHA-256:** `9a32747bbd52cd493c0aa7d4245c519adca4f9724cf38dedab54276f92e9407e`.

### 1.2 `src/main/java/com/utdmod/core/RegionManager.java` (+40 / −10)

- Added monotonic `nextIdentityId` and `totalRegionsCreated`, with `getTotalRegionsCreated()`.
- `refresh` inherits `identityId` from the best-overlap predecessor; allocates fresh otherwise and
  increments the cumulative counter.
- Lifecycle diagnostics (`regionCreated`, `regionDestroyed`, `regionMerged`, `regionStateChanged`)
  now report identity, not the ephemeral id.
- `previousRegionsById` (ephemeral) retained for overlap lookup; a fresh identity-keyed map drives
  lifecycle comparisons.
- **Issue:** P1-1, P1-5. **Ephemeral `id` 1..N contract unchanged.**
  **SHA-256:** `eff977257ffc3ff574cb0818696a2114cda01763b2770ebee4cadf76f45a68c3`.

### 1.3 `src/main/java/com/utdmod/core/TensionServerTick.java` (+29 / −7)

- Player enter/exit tracking keys on `getIdentityId()`.
- **Issue:** P1-1. **Effect:** diagnostics only.
  **SHA-256:** `24a775f1f201bebc8246e14380dbd6ce275d5ecd7907e4a56c1b125c686ea12d`.

### 1.4 `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` (+139 / −20)

- All region-keyed maps (`historyByRegion`, `stressByRegion`, `previousStateByRegion`,
  `lowTensionTicksByRegion`) and ecology diagnostic arguments use `getIdentityId()`.
- **Issue:** P1-1. **Effect:** ecology history now follows the physical component across refreshes.
  Not a curated contract source; not hashed in the manifest.
  **SHA-256:** `ad586cb59c709b262e9301b94711225742f770531fc85e7d5706e73939209738`.

### 1.5 `src/main/java/com/utdmod/tension/ParameterSet.java` (+14 / −0)

- `applyConfigOverrides` now also maps `substrateMemoryGain → memoryFormationGain` and
  `substrateMemoryDecay → memoryDecayRate`.
- Inert legacy mappings retained and explicitly documented as compatibility-only.
- **Issue:** P1-2. **Effect at defaults:** none (`0.02 → 0.02`, `0.0002 → 0.0002`).
  **SHA-256:** `e63565009d4010c10262d40e81deb4adf9bda39d93b480929e4236dc25d0dc39`.

### 1.6 `src/main/java/com/utdmod/experiment/ExperimentLogger.java` (+171 / −26)

- Chunk-scoped `logActuatorDecision` no longer increments invocation/success/failure/timing; entry
  construction factored into `buildActuatorDecisionEntry`; world-scoped decisions keep accounting.
  (P1-3)
- `provenanceValue(...)` resolves `git.commit`/`utd.version` from system property → embedded
  manifest → fallback; used in `run_start`, `build.txt`, `manifest.txt`. (P1-4)
- Session peaks tracked at field-summary cadence; cover-sheet labels distinguish cumulative regions,
  active-at-end regions, session peaks and final-snapshot mean. (P1-5)
- `region_identity` added to `field_summary` region entries and `region_summary.csv`, retaining
  `region_id`. (P1-1)
- Test seams `setLogRootForTests` / `resetForTests` added (package-private).
- **Not a curated contract source.** **SHA-256:** `658070ce73ea9afae36fef9e2cbefa850f9d317b9ac72842d1be43a4836d3155`.

### 1.7 `simulation_lab/reference/java/com/utdmod/reference/region/RegionProductionOracle.java`

- `resetProductionRegionState` resets `nextIdentityId` to 1 and `totalRegionsCreated` to 0, keeping
  the production oracle deterministic across fixtures.
- **Issue:** P1-1 test-oracle support. **SHA-256:** `a2747bad9b876b8613430f6cccb02cf450dc899764a07c55fe44f78d29f5a34a`.

---

## 2. Contract update

The curated contract manifest was refreshed **only** through the dedicated task after review:

```
./gradlew refreshReferenceContract -PconfirmContractRefresh=true --offline
```

| Item | Value |
|---|---|
| Old manifest SHA-256 | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Old manifest preserved | `phase6/baseline/source_hashes_before_phase6.txt` |
| New manifest SHA-256 | `60e71da50148e3ed6faf26e2716890551d7d0d1d542c03deac5f355829a32d99` |
| Entries | 30 |
| Changed entries | `Region.java`, `RegionManager.java`, `TensionServerTick.java`, `ParameterSet.java` |
| Documentation | `phase6/contracts/SOURCE_HASH_UPDATE.md` |

No hash was hand-edited. `ExperimentLogger.java` and `RegionEcologyManager.java` are not curated
contract sources, so they do not appear in the manifest.

---

## 3. New tests

| File | Tests | Covers |
|---|---|---|
| `src/test/java/com/utdmod/core/RegionIdentityTest.java` | 2 | Legacy constructor `identityId == id`; identity independent of id |
| `src/test/java/com/utdmod/experiment/ExperimentLoggerAccountingTest.java` | 3 | Invocation + chunk decision = 1/1/timing once; decision alone = 0; global decision = 1/1 |
| `src/test/java/com/utdmod/tension/ParameterConnectivityTest.java` | 2 | Memory overrides reach live fields; defaults remain `0.02`/`0.0002` |

Full suite after changes: **91 test classes, 622 tests, 0 failures, 0 errors, 0 skipped** via
`./gradlew test --offline -q`.

---

## 4. New Phase 6 artifacts

### Fixtures
- `fixtures/F04_P6_growth_long_3x3.properties`
- `fixtures/F04_P6_growth_continuous_3x3.properties`
- `fixtures/F04_P6_saturation_strong_3x3.properties`
- `fixtures/F04_P6_erosion_long_3x3.properties`
- `fixtures/F04_P6_custom_0p042_3x3.properties`
- `fixtures/F01_P6_{walk_live,walk_dense,mining_live,forestry_live,mixed_live,stable_band_math,
  walk_all_cells,mining_all_cells,forestry_all_cells,mixed_all_cells,stable_band_all_cells}.properties`

### Runs
- `runs/F04/` five corrected CLASS A trajectories.
- `runs/F01/` eleven realistic/reachability CLASS A trajectories.
- `runs/determinism/` two repeat trajectories.

### Analysis
- `analysis/P6_F04_3x3_METRICS.csv`
- `analysis/P6_F04_EROSION_FIT.txt`
- `analysis/P6_F01_REACHABILITY_METRICS.csv`
- `analysis/FACTOR_READ_SITES.md` (fulfils the Phase 5 F14 missing-citation finding)

### Reports
- Ten required Phase 6 reports under `phase6/`.

**Historical artifacts:** no Phase 1–5 report, raw record, simulator, fixture, script or source doc
was edited or deleted by Phase 6.

---

## 5. Trajectory hashes (reproducibility)

| Run | SHA-256 |
|---|---|
| `F04/P6_growth_long_3x3` | `753da76c359f150f14bf1dece615a4ab19e5729b12329d6e2b7510c1d18a55e7` |
| `F04/P6_growth_long_3x3` repeat | identical `753da76c…` |
| `F01/P6_mixed_all_cells` | `720d40ad9f3db082b9df9db334079361634bb14710f8904e4054e8b6d69ba671` |
| `F01/P6_mixed_all_cells` repeat | identical `720d40ad…` |

Other arm hashes are in `PHASE_6_REGRESSION_REPORT.md` and the run directories.

---

## 6. What did **not** change

- No field equation, coefficient, clamp, threshold or default.
- No S-formation gate, path-eligibility threshold, or gameplay magnitude.
- No ecology activation (registration remains disabled).
- No Minecraft launch, no CLASS D world mutation.
- No API removal; `Region.id`, telemetry `region_id`, config keys and existing constructors remain.
