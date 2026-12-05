# PASS_FREEZE_INDEX — UTD Live Campaign

**Freeze timestamp:** 2026-12-06 00:35 EAT · **HEAD:** `93ae4cc` · **Branch:** `defect-correction-baseline`

Concise index mapping each frozen PASS to its authoritative evidence. Paths are relative to
`/home/lenovo/Git/new_world/`. Full metadata and limitations: `PASS_FREEZE_MANIFEST.md`.
Per-file hashes: `PASS_FREEZE_SHA256.tsv`.

## Frozen PASS — 19 experiments

| # | ID | Title | Verdict | Report (authoritative) | Raw / telemetry |
|---|---|---|---|---|---|
| 1 | S1-A | Startup / mod initialisation | PASS | `analysis/AWE_LIVE_VALIDATION/STAGE1/S1-A.md` | server log (world `world_a`) |
| 2 | S1-B | Optional-dependency isolation | PASS | `analysis/AWE_LIVE_VALIDATION/STAGE1/S1-B.md` | 4 config start/shutdown logs |
| 3 | S1-C | Public state provider / Jade | PASS | `analysis/AWE_LIVE_VALIDATION/STAGE1/S1-C.md` | `STAGE1/screenshots/S1C_*.png` |
| 4 | S1-D | Baseline performance (measurement) | PASS | `analysis/AWE_LIVE_VALIDATION/STAGE1/S1-D.md` | `[FIELD]` tick telemetry |
| 5 | S2-A | Deterministic initialisation | PASS | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-A.md` | two-world equality (seed 20261121) |
| 6 | S2-B | Loaded autonomous development | PASS | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-B.md` | world `world_s2` F M 0.166847→0.484750 |
| 7 | S2-C | Endogenous coupling | PASS¹ | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-C.md` | derived GM/Coupl vs control |
| 8 | S2-D | Spatial differentiation | PASS¹ | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-D.md` | propagule/litter series |
| 9 | S2-E | Perturbation and recovery | PASS¹ | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-E.md` | activation series; decay 2,003 t |
| 10 | S3-A | Vegetation establishment | PASS | `analysis/AWE_LIVE_VALIDATION/STAGE3/S3-A.md` | in-world `short_grass` @ t17305/18505 |
| 11 | S3-D | Terrain wear / path formation | PASS | `…/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S3-D_terrain_wear.md` | `RAW/s3d_wear_loop.txt`, `RAW/s3d_wear_verify.txt` |
| 12 | S3-E | Resource regeneration (live) | PASS | `…/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S3-E_resource_regeneration.md` | `RAW/S3E_ore_census_20261205.txt` |
| 13 | S3-I | Actuator: `village` | PASS¹ | `…/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S3-I_village.md` | `RAW/s3i_village.txt` |
| 14 | S4-C | Persistence vs. initialisation | PASS | `…/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S4-B_S4-C_persistence.md` | `RAW/S4_pre_restart_*.txt`, `RAW/S4_post_restart_*.txt` |
| 15 | S5-A | JustQuests integration | PASS | `…/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-A_justquests.md` | `RAW/S5/s5a_justquests.txt` |
| 16 | S5-B | Scriptor integration | PASS | `…/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-B_scriptor.md` | `RAW/S5/s5b_scriptor.txt` |
| 17 | S5-C | Jade tooltip cross-reference | PASS¹ | `…/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-C_jade.md` | `RAW/S5/s5c_jade.txt` |
| 18 | S5-D | Optional-dependency matrix | PASS¹ | `…/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-D_optional_dependency.md` | `RAW/S5/s5d_dependency_matrix.txt` |
| 19 | S5-H | SubstrateSourceRegistry enforcement | PASS | `…/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S5-H_registry.md` | `RAW/S5/s5h_registry.txt` |

¹ **PASS frozen at recorded scope** — carries a preserved limitation (S2-C observability;
S2-D open G-13; S2-E one sub-item NOT DEMONSTRATED; S3-I untested branch families; S5-C no L1
pixels; S5-D reduced subset C1/C5/C6/C7/C8, C2/C3/C4 NOT EXERCISED). See manifest §3.

## Frozen scope summary

- **Frozen PASS:** 19 (Stage 1 ×4, Stage 2 ×5, Stage 3 ×4, Stage 4 ×1, Stage 5 ×5).
- **Not frozen (excluded):** FAIL ×3, PARTIAL ×6, INCONCLUSIVE ×2, BLOCKED ×4, NOT EXERCISED ×6.
- Frozen PASS experiments must **not** be rerun merely to regenerate evidence. Reopening is
  permitted only on a documented source change, an evidence-integrity issue, or an
  owner-approved verification requirement.
