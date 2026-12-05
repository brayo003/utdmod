# EXPERIMENT_INDEX — COMPREHENSIVE_CAMPAIGN_CONTINUATION

Bounded checkpoint batch, 2026-12-05. One report per logically related
experiment group. Raw evidence lives in `RAW/`, verdicts in `EXPERIMENTS/`.

| ID | Title | Verdict | Report | Raw evidence |
|---|---|---|---|---|
| S4-B | Persistence across server restart | **PARTIAL PASS** | `EXPERIMENTS/S4-B_S4-C_persistence.md` | `RAW/S4_pre_restart_*.txt`, `RAW/S4_post_restart_*.txt`, `RAW/S4_pre_shutdown_serverlog_tail.txt` |
| S4-C | Persistence vs. initialization (save-reload) | **PASS** | `EXPERIMENTS/S4-B_S4-C_persistence.md` | same bundle |
| S4-A | Dormant evolution (unloaded) | **PARTIAL PASS** | `EXPERIMENTS/S4-A_dormant_evolution.md` | `RAW/S4G_live_census_20261205.txt` |
| S4-D | Restart during pending work | **INCONCLUSIVE** | `EXPERIMENTS/S4-D-F-G_lifecycle_dimension.md` | `RAW/S4_pre_restart_*.txt`, `RAW/S4_post_restart_*.txt` |
| S4-F | Active integration / interpretation lifecycle | **PARTIAL PASS** (epoch internals unobservable) | `EXPERIMENTS/S4-D-F-G_lifecycle_dimension.md` | `RAW/S4F_telemetry_samples.txt` |
| S4-G | Chunk lifecycle & dimension isolation | **PARTIAL/INCONCLUSIVE** | `EXPERIMENTS/S4-D-F-G_lifecycle_dimension.md` | `RAW/S4G_live_census_20261205.txt` |
| S3-E | Resource regeneration (live) | **PASS** | `EXPERIMENTS/S3-E_resource_regeneration.md` | `RAW/S3E_ore_census_20261205.txt` |
| S3-D | Terrain wear and path formation | **PASS** | `EXPERIMENTS/S3-D_terrain_wear.md` | `RAW/s3d_wear_loop.txt`, `RAW/s3d_wear_verify.txt` |
| S3-C | Mining vs forestry surface distinction | **FAIL** | `EXPERIMENTS/S3-C_mining_vs_forestry.md` | `RAW/s3c_mining_forestry.txt`, `RAW/s3c_census_188_186.json`, `RAW/s3c_census_189_186.json` |
| S3-F | Weather coupling (substrate-driven) | **INCONCLUSIVE** | `EXPERIMENTS/S3-F_weather_coupling.md` | `RAW/s3f_weather_coupling.txt` |
| S3-G | Combined actuator interference & safety | **FAIL** (safety PASS; no-toggling criterion FAIL) | `EXPERIMENTS/S3-G_actuator_interference.md` | `RAW/s3g_actuator_interference.txt`, `RAW/s3g_mutation_analysis.txt` |
| S3-H | Individual actuator coverage — `mob_behavior` | **PARTIAL** (dispatch PASS; disabled default PASS; enabled output **BLOCKED**) | `EXPERIMENTS/S3-H_mob_behavior.md` | `RAW/s3h_mob_behavior.txt` |
| S3-I | Individual actuator coverage — `village` | **PASS** (target-absence control + trigger + live breeding-age output observed) | `EXPERIMENTS/S3-I_village.md` | `RAW/s3i_village.txt` |
| S3-J | Individual actuator coverage — `particle_visual` | **PARTIAL PASS** (dispatch + trigger-proven + server-side spawn PASS; rendered visual & negative control unobservable) | `EXPERIMENTS/S3-J_particle_visual.md` | `RAW/s3j_particle_visual.txt` |
| S3-K | Individual actuator coverage — `weather` | **BLOCKED / INCONCLUSIVE** (registered PASS; per-chunk path hard-skipped → 0 live invocations, A14; world-level `RegionalWeatherCoordinator` runs live and decides RAIN ~every tick, but world already raining → 0 transitions, effect not isolable) | `EXPERIMENTS/S3-K_weather.md` | `RAW/s3k_weather.txt` |
| S5-A | JustQuests integration (evaluation + actuation) | **PASS** (all four `utdmod:*` objectives positive+negative; completion→`utdquest actuate`→bounded substrate change; duplicate does not re-fire) | `EXPERIMENTS/S5-A_justquests.md` | `RAW/S5/s5a_justquests.txt` |
| S5-B | Scriptor integration (registration + word execution) | **PASS** (4 words registered; all executed live; infuse 0.040524; tension_response scales with tension; regional fizzles on no-region chunk; source-verified only: CHUNK_UNLOADED/UNREGISTERED_SOURCE) | `EXPERIMENTS/S5-B_scriptor.md` | `RAW/S5/s5b_scriptor.txt` |
| S5-C | Jade tooltip cross-reference | **PASS** (every field traced DTO→codec→model and matched to independent `utdserver` ground truth on GROWING+DORMANT; absent state labelled, never zeroed; L1: on-screen pixels not captured) | `EXPERIMENTS/S5-C_jade.md` | `RAW/S5/s5c_jade.txt` |
| S5-D | Optional dependency matrix | **PASS** (reduced subset C1/C5/C6/C7/C8: UTD boots + ecology tick active with any/all companions removed; no crash; held-out companion integration line absent; C6 = live "starts without Jade". C2/C3/C4 NOT EXERCISED) | `EXPERIMENTS/S5-D_optional_dependency.md` | `RAW/S5/s5d_dependency_matrix.txt` |
| S5-H | SubstrateSourceRegistry enforcement | **PASS** (5-tick per-source/per-chunk rate limit LIVE: accept→RATE_LIMITED→accept + server-log WARN; UNREGISTERED_SOURCE source+unit verified) | `EXPERIMENTS/S5-H_registry.md` | `RAW/S5/s5h_registry.txt` |

## Verdict legend
`PASS` · `FAIL` · `PARTIAL PASS` · `BLOCKED` · `INCONCLUSIVE` · `NOT EXERCISED`

## Batch scope note
The batch was chosen as a self-contained group that does **not** depend on the
failed S3-B forestry surface gate. The live world `world_run1_s3b` contains a
single developed region (identity=1, DORMANT), which is sufficient to prove the
persistence mechanism (S4-B partial, S4-C) but not the four-region matrix that
S4-B's full acceptance requires.

See `MASTER_REPORT.md` for the consolidated picture and
`DEPENDENCY_AND_BLOCKER_REGISTER.md` for what remains.

---

## ADDENDUM — 2026-12-06 — PASS FREEZE / CAMPAIGN RECONCILIATION (additive)

The verdicts in this index are preserved unchanged. For the frozen-PASS subset and the
campaign-wide reconciled status of all Stage 1–6 experiments, use:

- `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/PASS_FREEZE_INDEX.md` — 19 frozen PASS mapped to
  authoritative evidence.
- `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/RECONCILED_MASTER_MATRIX.md` — all 40 experiments with
  status, outstanding criteria, dependencies and the Category-A (eligible) / Category-B (known
  FAIL) split.
- `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/PASS_FREEZE_MANIFEST.md` — scope limitations per PASS.

No entry above was rewritten and no verdict was upgraded.
