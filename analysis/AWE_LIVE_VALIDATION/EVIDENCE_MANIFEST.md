# EVIDENCE MANIFEST — UTD live validation, Run 1, S3-B correction and reruns

All paths are relative to `analysis/AWE_LIVE_VALIDATION/` unless absolute.
Hashes were computed after each corrected server stopped cleanly. Historical
evidence is listed first and was not regenerated. Sections 2–3 record the first
corrected rerun (build `20261124_012929`) and §3b the second corrected rerun
(build `20261124_101400`).

## 1. Preserved historical evidence (unchanged)

| Artifact | Notes |
|---|---|
| `STAGE1/`, `STAGE2/`, `STAGE3/S3-A.md` | completed stage reports |
| `STAGE3/S3-B.md` | original S3-B result and **FAIL — SOURCE-BUG (original build)** |
| `DEFECT_REPORT.md` | original report + Addendum A (correction) + Addendum B (residual R2, rerun 1) + Addendum C (rerun 2, residual source-bug) |
| `runtime/S3B_census_pre.json`, `S3B_census_mid.json`, `S3B_census_mid_-20_-13.json`, `S3B_census_pre_-21_-11.json`, `S3B_census_rec1_-20_-13.json`, `S3B_census_rec1_-20_-14.json`, `S3B_census_rec1_-19_-13.json`, `S3B_census_control_-24_-12.json` | original surface censuses |
| `runtime/S3B_baseline.json`, `runtime/S3B_monitor.jsonl`, `runtime/S3B_monitor.out` | original monitoring |
| `runtime/S3B_monitor.py`, `runtime/s3b_monitor.py` | original scripts |
| `runtime/server/logs/S3_session.log` (38,733,332 bytes) | original S3 session; SHA-256 `ade7393db22ba3b7c1bf8f0f29ee386aa47e96f17c98e2c18d551c70308ab057` |
| `runtime/server/logs/utd_harness/utd-3-mining/`, `utd-4-mining/` | original harness records (intact) |
| `runtime/server/world_b/` (30 MB) | preserved original world; region state SHA-256 `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` |
| `runtime/server/logs/utd_experiments/2026-11-23T14-48-21/` | original S3-B telemetry |
| `screenshots/S3B_00_joined.png` … `S3B_03_chattest2.png` | original S3-B screenshots |

**Preservation gap (disclosed):** the fresh-world preconditioning attempt reused
harness IDs `utd-1` and `utd-2`, overwriting
`runtime/server/logs/utd_harness/utd-1-mining/` and `utd-2-mining/` (the
originals are no longer on disk). The original counts remain in
`STAGE3/S3-B.md` (utd-2 ledger 33 oak logs; utd-3 0 in target / 219 elsewhere;
utd-4 10 removed) and in `S3_session.log`. No replacement record was
fabricated. The current `utd-1`/`utd-2` records belong to the fresh-world
attempt (start ticks 14,216 and 23,006).

## 2. Fresh-world preconditioning attempt (`world_s3b_fix`, `world_s3b_fix`)

| Artifact | SHA-256 / notes |
|---|---|
| `runtime/S3B_fix_census_pre_-20_-12.json` | `95224ad56967b8a381120c38bb8d82e1e36153f9cb400f26c2dce48dcfc71117` |
| `runtime/S3B_fix_census_pre_-24_-12.json` | `f85a73da819bcb0db48de8e7b7f61c2612e36d16a93368e55eb5382c32263811` |
| `runtime/S3B_fix_census_pre_-40_-12.json` | `3800293dac98b0a6b4e5adc04662babcecba0056e5f2f0734b429075f03b0bae` |
| `runtime/S3B_fix_phase1_monitor.jsonl` | `7ec9fe4486f7c9b57f319c20cd4c42c65520f8af519325175ec9c0a4c4d8f686`; gt 14,619–19,937; `total=0` throughout |
| `runtime/S3B_fix_phase.py` | monitor script for this attempt |
| `runtime/server/logs/S3B_fix_session.log` (2,627,616 bytes) | `10e728a32a57ca9a5de8616f03d65b1dce017dd41aa2bc8335601bbed028a33f` |
| `runtime/server/logs/utd_harness/utd-1-mining/`, `utd-2-mining/` | current records: 0 and 21 oak logs removed; both FAILED on 3,600-tick timeout |
| `runtime/server/world_s3b_fix/` (25 MB) | disposable world; no region formed |

Key result: chunk tension peaked at `0.0027` and decayed to `0.0006`;
`utdserver regions → total=0`; forestry alone cannot reach `STRAINED` on the
corrected build (consistent with the source comment).

## 3. Corrected-build decisive rerun (`world_s3b_fixcopy`)

| Artifact | SHA-256 / notes |
|---|---|
| `runtime/S3B_fixcopy_census_t0_-20_-13.json` | `3cbc8622d98a1c17e72886d2fc84403ba1de9708c03440337abdf51e1937b7bf`; gt 987,391 |
| `runtime/S3B_fixcopy_census_late_-20_-13.json` | `c01398d5b1f73f5b0451ff9b1eb9b883d9dab8fc105d938dc2e987cafe9cd2f6`; gt 996,922 |
| `runtime/S3B_fixcopy_census_late_-19_-13.json` | `652e6b9c0895d1a68d6c7e4cfac4944feef9471583e3e67d6453695f233e3b04`; gt 1,001,580 |
| `runtime/S3B_fixcopy_census_late_-20_-12.json` | `2b9c4ff535d99d71ca20875287159ffaa7783c479a7f650c5569349b9caf8ddc`; gt 997,811 |
| `runtime/S3B_fixcopy_census_late_-19_-12.json` | `4288938104a729b0a3395d6ed708a9d137ac8f3f4a92d6de264f89be00954d05`; gt 998,848 |
| `runtime/S3B_fixcopy_census_late_-22_-13.json` | `ee9dcc902eb0a321e10f5a370e29eb30b5429814e911ff90ccf6bed93746b7cb`; gt 999,579 |
| `runtime/S3B_fixcopy_census_late_-24_-12.json` | `441001d51a159eaa71ea3502e86c8965fdfa5458977d762534340d561a0dadc7`; gt 1,002,588 |
| `runtime/S3B_fixcopy_final_state.json` | `3735796424ac3ae5797049e44f6f5912cad835da92776a03f80fa7fb9f128079`; final `/utdserver` snapshot |
| `runtime/server/logs/S3B_fixcopy_session.log` (954,825 bytes) | `ae7e6c337b56d45c13ebbb2d91308103a276e429250c7364b3c2063c0273d5ed`; 1,223 `REGION_RECOVERING`, 0 `REGION_COOLING`, 1 `REGION_REHEALED` (region 2) |
| `runtime/server/logs/utd_experiments/2026-11-24T05-02-20/experiment.jsonl` | 1.1 GB; run telemetry |
| `runtime/server/world_s3b_fixcopy/` (30 MB) | disposable copy; final region state SHA-256 `f6563047e3b342e067c9cf3c658e89bc20af732b3d266f4e3c76135164d15577` |
| `runtime/s3_surface_census.py`, `runtime/s3_lib.py` | census tooling (reused, unmodified in behaviour) |

Start-of-copy baseline: `runtime/server/world_s3b_fixcopy/data/utd_region_state.dat`
had SHA-256 `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef`,
identical to `world_b`.

## 3b. Second corrected rerun (`world_s3b_r2`, R2 transition-zone rule)

Fresh disposable world `world_s3b_r2` (copy of preserved `world_b`), build
`20261124_101400`, JAR `545616ba…`. Result: no observable recovery; all seven
censuses byte-identical between t0 and late.

| Artifact | SHA-256 / notes |
|---|---|
| `runtime/S3B_r2_census_t0_-19_-12.json` (gt 988,443) | `bf2268b733e87a36ba4bfcad11c58197060f8f36f15abb2b2e3fe4dba00b3af5` |
| `runtime/S3B_r2_census_t0_-19_-13.json` (gt 985,706) | `9eb1364e3d52e97072c1aacfb2704ebaf1286940450400c39c0a3d08f6255ff8` |
| `runtime/S3B_r2_census_t0_-20_-12.json` (gt 987,216) | `8b85c230da4aea4fe3c7c5a4b90d2b6335dda8c52c2d994eac90d28961bc6c93` |
| `runtime/S3B_r2_census_t0_-20_-13.json` (gt 984,662) | `b136702a2be7f73b76818ee544f980f9f4ea3e99ce4830736159bf52287fbaf9` |
| `runtime/S3B_r2_census_t0_-21_-12.json` (gt 989,992) | `fee6b56d853fd0e168df7c185cf34384eabb7b2a5ca84a331d8eb5f1cc4867cc` |
| `runtime/S3B_r2_census_t0_-22_-13.json` (gt 991,057) | `3878cc689d099b9f56b4cac57951ae13f5adf387917f01e1af3511ae60f1e409` |
| `runtime/S3B_r2_census_t0_-24_-12.json` (gt 992,205) | `8d6c76035df8ebe7a09190aa39e53e19054c0fc17593e31a1cd7eee6a7bf4e99` |
| `runtime/S3B_r2_census_late_-19_-12.json` (gt 1,021,090) | `d38254b835e667ac9aa272aed2d94645b0519c1f066283c19a7f768af6972969` |
| `runtime/S3B_r2_census_late_-19_-13.json` (gt 1,019,422) | `a9da81a6cf1652a6938acfc03569e3112ff47c6d1fa6f5eddfaac7ea64035563` |
| `runtime/S3B_r2_census_late_-20_-12.json` (gt 1,020,340) | `7c001e85165e564d415c2969d9bb38f641febf9dead676dd7b6233830abd434a` |
| `runtime/S3B_r2_census_late_-20_-13.json` (gt 1,018,609) | `d903a9ca3151af50a99e46c652ed9aa05f621121666338675a4f632677de65e4` |
| `runtime/S3B_r2_census_late_-21_-12.json` (gt 1,022,129) | `87c61160d0d9883ec1656646c81cd7e1b43394e159683aa40c1b771b55e8a1a7` |
| `runtime/S3B_r2_census_late_-22_-13.json` (gt 1,022,907) | `0f97bf911f57f951580cf5b9c5dd06ff5f703ff63d1f40d868b760416b73174e` |
| `runtime/S3B_r2_census_late_-24_-12.json` (gt 1,023,976) | `1496ef55b22e5824dea677f4ae8cac7951d8603f8479eb261bbc46ab5ee06c9c` |
| `runtime/S3B_r2_monitor.jsonl` (35 samples, gt 1,008,651 → 1,016,869) | `81a10dd39c949b201783bb52715f70f6c6416c1348f85168c3edc5efe2d44dc4` |
| `runtime/server/logs/S3B_r2_session.log` (2,386,391 bytes) | `51264288ac4e06b0381165eb98bc1954cdb218ac4011a7316093ce2b67d6a996`; 3,124 `REGION_RECOVERING`, 0 `REGION_COOLING`, 1 `REGION_REHEALED` (region 2) |
| `runtime/preserved/S3B_r2_session.log` (preserved copy) | `51264288ac4e06b0381165eb98bc1954cdb218ac4011a7316093ce2b67d6a996` |
| `runtime/preserved/S3B_r2_latest.log` | `65445a6ef6f541099ad473bba9e4eb1de08ac672423ce8b7b5f3122e04a65380` |
| `runtime/server/world_s3b_r2/` (30 MB) | disposable copy; final region state SHA-256 `747d8f74b5c6f231d899a6ad89b4581f60981ce146b53774061d1d4fd3b01870` |
| `runtime/preserved/world_s3b_r2_final/` (30 MB, cold copy) | region state `747d8f74…` (identical to the live world) |
| `runtime/preserved/world_s3b_r2_final_utd_region_state.dat` | `747d8f74b5c6f231d899a6ad89b4581f60981ce146b53774061d1d4fd3b01870` |
| `runtime/server/world_s3b_r2/data/utd_region_state.dat` at copy time | `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` (identical to `world_b`) |

All seven chunks report `blocks_equal=true` and `covers_equal=true` between t0
and late. `world_b` remains untouched.

## 4. Reports and matrices

| Artifact | Notes |
|---|---|
| `STAGE3/S3-B_corrected.md` | two corrected-build reports: Part 1 (rerun 1) and Part 2 (rerun 2); overall FAIL — RESIDUAL SOURCE-BUG |
| `DEFECT_REPORT.md` | Addendum A (correction), Addendum B (rerun 1 residual R2), Addendum C (rerun 2 residual source-bug) |
| `ACCEPTANCE_MATRIX.csv` | original S3-B FAIL preserved; `S3-B-corrected` and `S3-B-corrected-r2` rows added; later stages NOT EXERCISED — SUSPENDED |
| `FEATURE_MATRIX.csv` | feature-to-evidence status, including the failed recovery and spatial-coupling features |
| `PROVENANCE.md` | build, HEAD, dirty tree, JAR SHA, AWE-7 digest, worlds/seeds (both corrected builds) |
| `FINAL_REPORT.md` | campaign final report; campaign stopped |
| `STAGE3/S3-B.md` | original report; unchanged except a closing cross-reference (if present) |

## 5. Integrity statement

- No commits or pushes were made.
- `world_b` and its persisted region state are unchanged
  (`b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef`).
- Both corrected reruns are preserved: `world_s3b_fixcopy` (rerun 1) and
  `world_s3b_r2` (rerun 2, plus the cold copy `preserved/world_s3b_r2_final/`).
- The production JAR for the second corrected rerun is `545616ba…`
  (build `20261124_101400`); the first corrected rerun used `ac118d7e…`
  (build `20261124_012929`).
- The AWE-7 deterministic digest is unchanged: `a0163ec5…e1810f` (both builds).
- The only source changes are the two owner-approved corrections and their
  tests; no unrelated equation, coefficient, threshold or rate was changed.
