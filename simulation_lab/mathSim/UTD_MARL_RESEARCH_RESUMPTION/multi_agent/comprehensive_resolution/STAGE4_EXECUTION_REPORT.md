# Stage 4 Execution Report — Deployable Observability and Autonomous Discovery (Gate B)

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`
**Protocol:** `manifests/stage4_execution_manifest.json`, version 1.1, status `FROZEN_BEFORE_RECEIVER_EXPERIMENTS` (amendments S4-A1..S4-A7).
**Date:** 2026-12-23

**Evidence labels used in this report**
- `VERIFIED FROM SOURCE` — checked directly against production source/artifacts.
- `INDEPENDENT REPRODUCTION` — recomputed/validated independently of the original Stage 3 artifact.
- `DESIGN PROPOSAL` — pre-registered design choice, not an outcome.
- `ACTUAL EXPERIMENTAL RESULT` — observed outcome from executed production runs.
- `HYPOTHESIS` — proposed explanation, not established.
- `NOT TESTED` — outside Stage 4 scope or not evaluated.

---

## 1. Integrity Verification

`VERIFIED FROM SOURCE` — `results/stage4_reproducibility_integrity_manifest.json`:

| Check | Observed | Result |
|---|---|---|
| Branch | `defect-correction-baseline` | Matches required baseline |
| HEAD | `7faec68b27d06ac9004bdcd6a55afda2580d30da` | Matches required baseline |
| Protected files | 754/754 present and SHA-256 unchanged | PASS |
| Stage 2b-D units | 72/72 present | PASS |
| Git working tree | Only pre-existing untracked `UTD_MARL_COMPREHENSIVE_AUDIT.md` and `multi_agent/comprehensive_resolution/` | Confined; no unexpected changes |
| Destructive Git commands | None performed | Confirmed |

All Stage 4 artifacts were created under the allowed workstream directory. No commits, pushes, resets, rebases, or branch changes were performed.

## 2. Stage 3 Evidence Verification

`VERIFIED FROM SOURCE` — Stage 3 was verified before Stage 4 execution and re-verified in the final integrity manifest:

- All 16 Stage 3 result files (`protocol_a_A1..A8.json`, `protocol_b_B1..B8.json`) parse successfully.
- Reported values agree with the Stage 3 execution report (`protocol_a_values_agree_with_report = true`, `protocol_b_values_agree_with_report = true`).
- Zero invalid runs in both protocols; Protocol A success count = 7, Protocol B success count = 8.
- `STAGE3_EXECUTION_REPORT.md`, `STAGE3_PREFLIGHT_REPORT.md`, and `results/scalar_persistence_preflight.json` were not overwritten; Stage 3 preflight hashes match the preflight manifest, and Stage 3 result hashes are recorded in the Stage 4 integrity manifest.
- Stage 3 terminal status remains present in `STAGE3_EXECUTION_REPORT.md`.

## 3. Frozen Stage 4 Protocol and Amendments

`DESIGN PROPOSAL` (frozen before receiver experiments) — manifest v1.1:

- Environment: production `make_ma_env("A", seed=0, max_steps=1200)`, accelerated backend single-threaded, IC-0, 32×32 grid, 2 agents, `harvest_yield=0.1`, `impulse=0.12`, `regen=0.02`, production reward unchanged. Production defaults `kappa=0.0`, `M_ref=0.05` are numerically coupling-off (S4-A6).
- Configurations: 8 RG-2 configurations C1–C8; start distances 3 and 6; sender parks at Manhattan distance 12.
- Sender agent 0: HARVEST for 400 steps at target, axis-first movement to park, then REST. Receiver agent 1: forced REST global steps 1–400, acts global steps 401–1200 (800-step receiver horizon); total 1200 steps.
- Independent units: 8 configs × 4 controller seeds = 32 units per distance per arm. Seed formula `940000 + 1000*config_index + 10*distance + seed_index`, `numpy.random.RandomState(seed)`, environment seed 0 fixed/inert.
- Deployable UTD arms: `RAW`, `LOG`, `M_ONLY`, `B_ONLY`, `A_ONLY`, `D_ONLY`; reference `BLIND`. Scalar arms: `SCALAR_RAW`, `SCALAR_LOG`, `SCALAR_BLIND`, `SCALAR_SCRAMBLED`. Privileged diagnostic: `PRIVILEGED_TARGET_ORACLE` (never deployable, excluded from Gate B). Total 12 unique arms × 32 units × 2 distances = 768 episodes.
- Receiver controller (S4-A1, OD-LGS): frozen observation-only controller. Potential = sum of available transformed substrate channels (UTD RAW/LOG sum A,M,D,B,S; `*_ONLY` named channel; scalar RAW/LOG/BLIND/SCRAMBLED scalar P). If max potential ≤ 0, choose uniformly over ordered `(MOVE_N, MOVE_S, MOVE_W, MOVE_E)` via `rng.randint(0,4)`; else move toward best positive neighbor difference > 1e-12 with RNG tie-break, else REST latch. No target/sender/global inputs; no training or parameter fitting.
- Discovery definition (unchanged): receiver occupies target cell at a post-step within receiver steps 401–1200 while target post-step state satisfies `A < 0.01 AND M > 0.1`. False discovery = target occupancy before first true discovery while unusable. Invalid/missing units count as failures and are reported.
- Scalar arms run the production environment unchanged plus an isolated scalar P field overlay updated each step; scalar observation replaces UTD substrate channels with P while keeping the same five-cell geometry, resource, and position.
- Gate B criterion (unchanged): at least one deployable interface achieves ≥ 2× BLIND discovery rate at start distance 6.

Amendments registered before receiver outcomes were inspected: S4-A1 controller; S4-A2 distances/initial positions; S4-A3 independent units/seeds; S4-A4 scalar arms; S4-A5 replay validation; S4-A6 environment constants; S4-A7 explicit scalar arm namespace (pre-outcome abort of a colliding-label run; see §13).

## 4. Scalar Persistence Validation

`INDEPENDENT REPRODUCTION` — `results/stage4_scalar_persistence_validation.json` (sender-only validation; no receiver performance data used; frozen parameters `delta=0.004497752612825716`, `d=0.0006723946508132617`, `decay=0.9998`; no refitting; Stage 3 artifact not overwritten):

- Agreement with Stage 3 preflight artifact: all checks true (parameters frozen, persistence, spatial profile at recovery-ready, target time series, temporal metrics, time to threshold).
- Persistence criterion: both UTD M and scalar P remain > 0.1 for every step of the 800-step post-departure horizon — **met** (UTD 800/800; scalar 800/800; UTD recovery-eligible steps 716).
- Time to threshold: UTD `M > 0.1` at step 96; UTD recovery-eligible (`A < 0.01 AND M > 0.1`) at step 485; scalar `P > 0.1` at step 23.
- Spatial profile at recovery-ready: Pearson r = 0.99883, R² = 0.99757, RMSE = 0.00494, max abs residual = 0.01969 across 85 cells. At horizon end: r = 0.89370, R² = 0.72087, RMSE = 0.03222.
- **Temporal-shape mismatch disclosed:** scalar P rises earlier and decays faster after recovery-ready. Temporal RMSE/R²: wait window 0–300 steps 0.1270 / −4.6328; post-ready to horizon end 0.2422 / −3.8488; full 800-step horizon 0.2306 / −2.4172.
- **Broader far tail disclosed:** beyond Manhattan radius 3, scalar P is broader than UTD M and the P/M ratio grows with radius. At radius 6, P/M = 102.09 at horizon end and 138.10 at recovery-ready. Retained and disclosed; not tuned against receiver outcomes.
- Boundary behavior: zero-padded, no wrap; final-state reference update max abs error 0.0.

## 5. Scalar Wrapper Validation

`VERIFIED FROM SOURCE` — `results/stage4_scalar_wrapper_validation.json` (synthetic/state-inspection validation; no receiver outcomes used):

- All checks pass: RAW identity; LOG formula with P only and resource/position unchanged; BLIND zeroes P but keeps resource/position; SCRAMBLED permutes P only; P replaces substrate channels; scalar field harvest deposition only and no deposition without harvest; zero-padded update; five-cell `self,N,S,W,E` geometry matches production; out-of-bounds blocks zero; shape `(5,2)` accepted and wrong shapes rejected; unknown arm rejected; frozen parameters unchanged; input not mutated; no target/sender/global/privileged arguments.
- Production files unchanged (SHA-256 recorded); `parameters_refitted = false`.

## 6. Observation-Arm Validation

`VERIFIED FROM SOURCE` — `results/stage4_observation_arm_validation.json`:

- All checks pass for RAW, LOG, BLIND, M_ONLY, B_ONLY, A_ONLY, D_ONLY, SCRAMBLED: RAW identity; LOG formula and resource/position unchanged; LOG zero is zero; each `*_ONLY` keeps only its named channel; BLIND zeroes substrate and keeps resource/position; input not mutated; shape rejected; unknown arm rejected; production script and preflight agree; no privileged inputs in signature.
- Deployable arms: `RAW`, `LOG`, `M_ONLY`, `B_ONLY`, `A_ONLY`, `D_ONLY`; reference `BLIND`; diagnostic `SCRAMBLED`. Production files unchanged; receiver outcomes not used.

## 7. Discovery Design and Execution

`ACTUAL EXPERIMENTAL RESULT`:

- All 768 discovery episodes were executed on the production backend (elapsed ~3011.7 s for the main run; privileged oracle rerun separately after a logging fix, see §13).
- `results/stage4_discovery_records.json` contains 768 records; `results/stage4_invalid_runs.json` reports 0 invalid/missing records (`n_expected_records=768`, `n_records_present=768`, `n_invalid_or_missing=0`).
- 768 raw episode `.npz` files under `results/stage4_raw/` (observations, actions, rewards, positions, collisions, substrate/target state; observations are pre-step records as produced by the runner).
- Replay/offline evaluator validated before reliance (`results/stage4_replay_validation.json`, `VERIFIED FROM SOURCE`): all 4 synthetic edge-case scenarios exact (`random_walk_boundary_collision`, `corner_boundary_stress`, `collision_and_swap`, `harvest_heavy_random`), and 6 representative recorded episodes (RAW, LOG, M_ONLY, BLIND, SCALAR_RAW, PRIVILEGED_TARGET_ORACLE) pass with replay-vs-production exact (0 diffs in observations/rewards/positions/movement/collision/substrate/boundary checks) and recorded float32 comparisons ≤ 1e-6 (max reward diff 1.49e-8, max target-state diff 2.98e-8). Main discovery experiments ran directly on production and did not substitute replay.
- Discovery occurrence, time, distance travelled, moves, false discoveries, rates, and per-unit outcomes are recorded in `results/stage4_discovery_records.json` and `results/stage4_statistics.json`. Discovery is target occupancy while usable; it is **not** exploitation (receiver harvest reward was 0 for all arms; receiver never selected HARVEST).

## 8. Distance-3 Results

`ACTUAL EXPERIMENTAL RESULT` — 32 independent `(configuration, controller_seed)` units per arm, 0 invalid/missing:

| Arm | Discoveries / 32 | Rate | 95% Wilson | Mean total reward | Mean recovery reward | Mean moves | Mean distance | False-discovery episodes | Mean time to first discovery |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| BLIND | 15 | 0.46875 | [0.3087, 0.6355] | 8.5083 | 0.5084 | 781.12 | 781.12 | 9 | 335.73 |
| RAW | 32 | 1.00000 | [0.8928, 1.0000] | 156.2229 | 148.2229 | 3.00 | 3.00 | 32 | 85.00 |
| LOG | 0 | 0.00000 | [0.0000, 0.1072] | 23.3200 | 15.3201 | 4.00 | 4.00 | 0 | — |
| M_ONLY | 32 | 1.00000 | [0.8928, 1.0000] | 156.2229 | 148.2229 | 3.00 | 3.00 | 32 | 85.00 |
| B_ONLY | 32 | 1.00000 | [0.8928, 1.0000] | 156.2229 | 148.2229 | 3.00 | 3.00 | 32 | 85.00 |
| A_ONLY | 0 | 0.00000 | [0.0000, 0.1072] | 11.3858 | 3.3858 | 8.00 | 8.00 | 32 | — |
| D_ONLY | 0 | 0.00000 | [0.0000, 0.1072] | 7.9999 | 0.0000 | 5.00 | 5.00 | 0 | — |
| PRIVILEGED_TARGET_ORACLE (diagnostic only) | 32 | 1.00000 | [0.8928, 1.0000] | 156.2229 | 148.2229 | 3.00 | 3.00 | 32 | 85.00 |

Paired vs BLIND at distance 3: RAW, M_ONLY, B_ONLY each +0.53125 absolute difference (paired bootstrap 95% CI [0.34375, 0.71875]; rate ratio 2.1333, bootstrap ratio CI [1.5238, 3.5556]; exact McNemar two-sided p = 1.53e-5, one-sided p = 7.63e-6). LOG, A_ONLY, D_ONLY each −0.46875 (CI [−0.65625, −0.28125]; two-sided p = 6.10e-5).

## 9. Distance-6 Results (Gate B Primary)

`ACTUAL EXPERIMENTAL RESULT` — 32 independent units per arm, 0 invalid/missing:

| Arm | Discoveries / 32 | Rate | 95% Wilson | Mean total reward | Mean recovery reward | Mean moves | Mean distance | False-discovery episodes | Mean time to first discovery |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| BLIND | 9 | 0.28125 | [0.1556, 0.4537] | 8.3788 | 0.3788 | 778.06 | 778.06 | 3 | 281.78 |
| RAW | 32 | 1.00000 | [0.8928, 1.0000] | 156.2228 | 148.2229 | 6.00 | 6.00 | 32 | 85.00 |
| LOG | 0 | 0.00000 | [0.0000, 0.1072] | 23.3200 | 15.3201 | 7.00 | 7.00 | 0 | — |
| M_ONLY | 32 | 1.00000 | [0.8928, 1.0000] | 156.2228 | 148.2229 | 6.00 | 6.00 | 32 | 85.00 |
| B_ONLY | 32 | 1.00000 | [0.8928, 1.0000] | 156.2228 | 148.2229 | 6.00 | 6.00 | 32 | 85.00 |
| A_ONLY | 0 | 0.00000 | [0.0000, 0.1072] | 11.3858 | 3.3858 | 11.00 | 11.00 | 32 | — |
| D_ONLY | 0 | 0.00000 | [0.0000, 0.1072] | 7.9999 | 0.0000 | 8.00 | 8.00 | 0 | — |
| PRIVILEGED_TARGET_ORACLE (diagnostic only) | 32 | 1.00000 | [0.8928, 1.0000] | 156.2228 | 148.2229 | 6.00 | 6.00 | 32 | 85.00 |

Paired vs BLIND at distance 6: RAW, M_ONLY, B_ONLY each achieve +0.71875 absolute difference (paired bootstrap 95% CI [0.5625, 0.875]; rate ratio 3.5556, bootstrap ratio CI [2.2857, 8.0]; exact McNemar two-sided p = 2.38e-7, one-sided p = 1.19e-7; discordant arm-only = 23, blind-only = 0). LOG, A_ONLY, D_ONLY each −0.28125 (CI [−0.4375, −0.125]; two-sided p = 3.91e-3).

BLIND baseline at distance 6 is not near-zero (9/32 = 0.28125, Wilson [0.1556, 0.4537]), so the ratio criterion is not driven by a near-zero denominator.

## 10. UTD vs Scalar Results

`ACTUAL EXPERIMENTAL RESULT` — matched scalar arms use frozen sender-only parameters and the isolated scalar wrapper; no post-outcome tuning, no refitting, no threshold changes:

| Distance | Comparison | Scalar rate | UTD rate | Scalar mean total reward | UTD mean total reward | Scalar matches/outperforms UTD discovery | Reward match/outperform |
|---|---|---:|---:|---:|---:|---|---|
| 3 | SCALAR_RAW vs RAW | 1.00000 | 1.00000 | 156.2229 | 156.2229 | Yes (equal) | Yes (equal) |
| 3 | SCALAR_LOG vs LOG | 1.00000 | 0.00000 | 156.2229 | 23.3200 | Yes | Yes |
| 3 | SCALAR_BLIND vs BLIND | 0.46875 | 0.46875 | 8.5083 | 8.5083 | Yes (equal) | Yes (equal) |
| 3 | SCALAR_SCRAMBLED (diagnostic) | 0.00000 | — | — | — | Diagnostic only | — |
| 6 | SCALAR_RAW vs RAW | 1.00000 | 1.00000 | 156.2228 | 156.2228 | Yes (equal) | Yes (equal) |
| 6 | SCALAR_LOG vs LOG | 1.00000 | 0.00000 | 156.2228 | 23.3200 | Yes | Yes |
| 6 | SCALAR_BLIND vs BLIND | 0.28125 | 0.28125 | 8.3788 | 8.3788 | Yes (equal) | Yes (equal) |
| 6 | SCALAR_SCRAMBLED (diagnostic) | 0.00000 | — | — | — | Diagnostic only | — |

Paired comparisons: SCALAR_RAW vs RAW and SCALAR_BLIND vs BLIND are identical outcomes on all 32 units at both distances (0 discordant, McNemar p = 1.0). SCALAR_LOG vs LOG is discordant scalar-only on 32/32 units at both distances (McNemar two-sided p = 4.66e-10 at both distances): scalar LOG succeeded where UTD LOG failed. SCALAR_SCRAMBLED discovered 0/32.

This is reported as the observed matching/outperforming result without reinterpretation: the scalar field matches UTD on RAW and BLIND outcomes and outperforms UTD LOG on discovery/reward under this frozen protocol, despite the disclosed temporal-shape mismatch and broader far tail beyond radius 3. These results do not establish mechanistic equivalence or that the scalar field would match UTD under other protocols, arms, or environments (`HYPOTHESIS` / `NOT TESTED`).

## 11. Observation and Mechanistic Diagnostics

`ACTUAL EXPERIMENTAL RESULT` — `results/stage4_mechanistic_diagnostics.json`; associational summaries are separated from interventional controller-input diagnostics.

### 11.1 Observation distributions
- RAW self channels (overall): A mean 0.00656 (median 1.68e-5, max 0.2899); B mean 0.3256 at distance 0 (overall distribution broad, max 0.4111); M at distance 0 mean 0.7126 (max 0.9307), distance 1 mean 0.01790, distance 2 mean 0.000209, distance 3 mean 1.86e-6; D small (distance 0 mean 7.7e-4, max 0.00384). Resource/position retained.
- LOG self channels compress low magnitudes: A distance 0 mean 0.4189 (distance 1 0.8075, distance 2 0.7393, distance 3 0.6732); B distance 0 mean 0.9387 (distance 1 0.7914, distance 2 0.7002, distance 3 0.6310). LOG therefore makes far low-magnitude values large and similar across distances, changing local gradient ordering.
- Field-only arms: A_ONLY overall mean 0.00499, max 0.3170; B_ONLY overall mean 0.1436, max 0.4111 (distance 0 mean 0.3256); D_ONLY overall mean 0.00250, max 0.00854; M_ONLY overall mean 0.2491, max 0.9307. By distance: A at distance 0 mean 0.0646, distance 1 0.00549, distance 2 0.000355, distance 3 5.3e-6; B distance 0 0.3256, distance 1 0.0214, distance 2 0.003995, distance 3 0.001117; D distance 2 0.00541, distance 3 0.00334; M distance 0 0.7126, distance 1 0.01790, distance 2 0.000209, distance 3 2e-6.
- Scalar RAW/LOG by channel: scalar P distance 0 mean 0.5147 (RAW) / 0.9584 (LOG), distance 1 0.7498 (LOG), distance 2 0.5995 (LOG), distance 3 0.4387 (LOG), distance 4–5 0.183 (LOG); resource unchanged; P values broadly large under LOG, consistent with the disclosed broader far tail.
- Boundary effects: receiver boundary steps = 0, corner steps = 0, edge steps = 0, missing-neighbor blocks = 0 across 51,200 receiver steps. No receiver boundary truncation occurred in these trajectories.

### 11.2 Substrate accessibility
- Pre-target self M: at distance 1 mean 0.0179 (max 0.0180), distance 2 0.000209, distance 3 1.86e-6, distance 4 1.28e-8, distance 5 7.24e-11; `any_local_M > 0.1` fraction is 1.0 at distance 1 and 0.0 at distances 2–5. Thus the >0.1 gradient cue is locally accessible only adjacent to the target; discovery from distance 3/6 requires traversing a very low-magnitude tail where local differences are nonzero but tiny.
- Trajectory all local cells by cell distance to target: M `>0.1` fraction 1.0 at distance 0, 0.99843 at distance 1, 0.0 at distance 2+; B `>0.1` fraction 1.0 at distance 0, 0.33093 at distance 1, 0.0 at distance 2+; A `>0.1` fraction 0.02006 at distance 0, 0.00157 at distance 1, 0.0 at distance 2+; D `>0.1` fraction 0.0 at all distances. A_ONLY/D_ONLY therefore provide no usable >0.1 local potential for the controller to ascend toward the target, consistent with their 0/32 discovery.
- Pre-target local five-cell M at recovery-ready: at target-adjacent cells mean ~0.0179; target local five-cell profile aggregate at recovery-ready: A ≈ 0.010010, M ≈ 0.139429, B ≈ 0.108905, D ≈ 0.001843 (near-identical across N/S/W/E and self due to IC-0 symmetry and deterministic sender schedule).
- Sender-only config profiles across C1–C8 show the same spatial structure scaled by configuration geometry; radial means recorded in the diagnostics JSON.

### 11.3 Controller response
- Action probabilities (receiver steps 401–1200): BLIND random search ~25% each move direction, 0 REST; gradient-capable arms mostly REST latch (~98.6–99.6% REST) with small movement fractions; HARVEST = 0 for every arm (receiver never harvested).
- Controller modes: BLIND 100% random_search; all other arms mostly latch_rest with small gradient_ascent fractions (e.g., d6 RAW/M_ONLY/B_ONLY 0.0075 gradient_ascent, 0.9925 latch_rest; d6 A_ONLY 0.01375 gradient_ascent; d6 D_ONLY 0.01; d6 LOG 0.00875).
- Conditional action probabilities on observation bins are associational: M_ONLY potential >0.1 yields 99.87% REST (action 1) and tiny move fractions; low-potential bins show random-search-like moves. RAW potential >0.1 yields 99.44% REST.
- M gradients: best-neighbor-minus-self M mean −0.5745, median −0.5658, min −0.8000, max +0.7977, positive fraction 0.005625 (288 of 51,200 steps). When M gradient is positive, moves align with best M neighbor 100% (288/288); when gradient is zero/negative, action is REST (1.0). This is consistent with the frozen OD-LGS rule and the action-reproduction match fraction of 1.0.
- Pre/post target occupancy: pre-target occupancy mode probabilities random_search 0.2501, latch_rest 0.7378, gradient_ascent 0.0121; post-target occupancy latch_rest 0.9215, random_search 0.0759, gradient_ascent 0.0026 (associational summary over receiver steps).
- Causal controller-input interventions (open-loop do-modification on recorded states; not closed-loop discovery estimates): for RAW, zeroing M changes actions on 99.5% of steps (mode change 99.5%), zeroing B changes 31.75% (mode change 31.75%), zeroing A/D/S changes 0.0%; zeroing all substrate changes 99.873% (mode change 1.0). For M_ONLY, zeroing M or all substrate changes 99.873% (mode change 1.0); zeroing A/B/D/S changes 0.0%. For SCALAR_RAW, zeroing P changes 99.873% (mode change 1.0). Baseline action reproduction match fraction = 1.0 for all three.
- Closed-loop channel-removal behavior (interventional arms): at both distances RAW/M_ONLY/B_ONLY 32/32 discovery, LOG/A_ONLY/D_ONLY 0/32, BLIND 15/32 (d3) and 9/32 (d6). This is a closed-loop interventional comparison of observation channels under the frozen protocol.
- Causal interpretation rule: correlational/conditional action frequencies are labelled associational; causal claims are restricted to the controller-input do-interventions and the actual closed-loop channel-removal arms.

### 11.4 Privileged diagnostics (separate, never deployable)
- `PRIVILEGED_TARGET_ORACLE`: 32/32 discovery at distance 3 and 32/32 at distance 6, mean total reward 156.22, mean moves 3/6, mean time to first discovery 85.0 steps. This uses target coordinates directly, is diagnostic-only, and is excluded from Gate B and deployable evidence.

## 12. Statistical Analysis

`ACTUAL EXPERIMENTAL RESULT` — `results/stage4_statistics.json`:

- Unit of analysis: independent `(configuration, controller_seed)` pair. 8 configurations × 4 controller seeds = 32 independent units per distance per arm. Timesteps, cells, episodes, or repeated observations were not counted as independent units; no N inflation. Per-unit outcomes are listed in `results/stage4_statistics.json` and `results/stage4_discovery_records.json`.
- Rates reported with 95% Wilson score intervals; paired comparisons against BLIND use paired bootstrap (10,000 resamples) for difference and ratio intervals and exact McNemar tests on discordant units.
- Gate B primary test at distance 6: BLIND 0.28125 (9/32) vs deployable RAW, M_ONLY, B_ONLY each 1.0 (32/32); ratio 3.5556, absolute difference +0.71875, 95% paired bootstrap difference CI [0.5625, 0.875], ratio CI [2.2857, 8.0], exact McNemar two-sided p = 2.38e-7.
- Near-zero BLIND baseline disclosure: BLIND distance-6 rate is 0.28125, not near zero (`near_zero_blind_baseline = false`); absolute rates and differences are reported alongside ratios.
- Practical interpretation: under this frozen setup, local gradient-following on M or B (and full RAW) reliably reaches the target from distance 6, while BLIND random search succeeds in a minority of units and spends ~778 effective moves; A_ONLY/D_ONLY/LOG provide no usable discovery advantage and often latch in place or fail to produce a positive gradient toward the target. Discovery is occupancy, not harvesting/exploitation; receiver harvest reward is 0.

## 13. Invalid Runs and Deviations

`ACTUAL EXPERIMENTAL RESULT`:

- Invalid/missing runs: `results/stage4_invalid_runs.json` reports 0 invalid or missing of 768 expected records; no duplicate/extra/missing keys; no selective retries. Invalid/missing handling was pre-registered as failure.
- Deviation 1 (pre-outcome, protocol amendment S4-A7): an initial run used colliding scalar/UTD arm labels. It was aborted before any receiver outcome was inspected; partial raw files were deleted, no outcomes entered the protocol, and scalar arms were renamed `SCALAR_*` before execution. Transformation semantics and matched settings were unchanged.
- Deviation 2 (privileged diagnostic only): the first main run hit a `TypeError` logging `best_diff=None` in the privileged `PRIVILEGED_TARGET_ORACLE` episodes. Deployable/scalar/BLIND arms were unaffected. The runner was fixed to log `NaN` when `best_diff` is `None`; the 64 privileged oracle episodes were rerun (`results/stage4_oracle_records.json`, all 64 valid, 32/32 discovered at both distances) and merged into `results/stage4_discovery_records.json`. Deployable and scalar records from the original execution were not changed.
- Validation-script corrections: the replay validation script's raw-observation comparison was corrected to compare pre-step observations against recorded pre-step arrays (recorded arrays are float32; tolerance 1e-6; replay-vs-production remains exact). The mechanistic diagnostics script had a bin-aggregation key fix before final output. These changes affected only validation/diagnostic scripts, not production code, protocol settings, or receiver outcomes.
- No threshold or discovery-definition changes; no post-outcome tuning; no production substrate/reward/protected file/Stage 2b-D/Stage 3 result modifications.

## 14. Gate B Decision

`ACTUAL EXPERIMENTAL RESULT`:

**Gate B PASS at start distance 6.** The frozen criterion requires at least one deployable observation interface to achieve ≥ 2× BLIND discovery rate at distance 6. Three deployable interfaces meet it:
- `RAW`: 32/32 = 1.0 vs BLIND 9/32 = 0.28125 (ratio 3.556×; absolute difference +0.71875; 95% Wilson [0.8928, 1.0]).
- `M_ONLY`: 32/32 = 1.0 vs BLIND (ratio 3.556×; absolute difference +0.71875).
- `B_ONLY`: 32/32 = 1.0 vs BLIND (ratio 3.556×; absolute difference +0.71875).

`LOG`, `A_ONLY`, `D_ONLY` achieve 0/32 and do not meet the criterion. The privileged target oracle is excluded from Gate B evidence. The maximum distance supported by Stage 4 discovery experiments is distance 6 (the largest tested start distance); distances beyond 6 were not tested.

## 15. Limitations and Supported Discovery Scope

`ACTUAL EXPERIMENTAL RESULT` / `HYPOTHESIS` / `NOT TESTED`:

- Supported scope: autonomous discovery (usable-target occupancy) from start distances 3 and 6, for 8 frozen IC-0 configurations, 32 independent units per distance per arm, production 32×32 grid, fixed sender dwell-then-leave schedule, and the frozen OD-LGS controller. Deployable `RAW`, `M_ONLY`, `B_ONLY` discover reliably at both tested distances; `LOG`, `A_ONLY`, `D_ONLY` do not under this protocol.
- Discovery is not exploitation: receiver harvest reward is 0 across all arms; no claim is made about harvesting, resource extraction, or post-discovery reward maximization.
- Mechanistic diagnostics explain the observed pattern associatively and interventionally: M and B carry local gradients above threshold near the target and nonzero tails farther away; A/D do not produce usable >0.1 potential; LOG compresses far-field values and changes gradient ordering; OD-LGS follows positive local M/potential gradients when present and otherwise random-searches or latches. Causal claims are limited to the do-interventions and closed-loop channel-removal arms.
- Scalar comparison is a matched behavioral comparison, not a proof of mechanistic equivalence: scalar matches UTD on RAW and BLIND outcomes and outperforms UTD LOG on discovery/reward under the frozen protocol, while its temporal shape and far tail beyond radius 3 differ and are disclosed.
- Generalization beyond the tested configs, distances, grid, horizon, sender schedule, controller, or environment settings is `NOT TESTED`.

## 16. Raw Data and Manifest Locations

All paths relative to `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`:

- Frozen protocol: `manifests/stage4_execution_manifest.json`
- Runner/controller: `preflight/stage4_runner.py`
- Discovery records (768 units incl. merged oracle rerun): `results/stage4_discovery_records.json`
- Privileged oracle rerun records: `results/stage4_oracle_records.json`
- Raw trajectories/observation records: `results/stage4_raw/` (768 `.npz` files)
- Scalar persistence validation: `results/stage4_scalar_persistence_validation.json`
- Scalar wrapper validation: `results/stage4_scalar_wrapper_validation.json`
- Observation-arm validation: `results/stage4_observation_arm_validation.json`
- Replay validation: `results/stage4_replay_validation.json`
- Statistics and per-unit outcomes: `results/stage4_statistics.json`
- Invalid-run records: `results/stage4_invalid_runs.json`
- Observation-distribution and mechanistic diagnostics: `results/stage4_mechanistic_diagnostics.json`
- Reproducibility/integrity manifest (hashes of artifacts and raw files): `results/stage4_reproducibility_integrity_manifest.json`
- Validation/analysis scripts: `scripts/stage4_scalar_persistence_validation.py`, `scripts/stage4_wrapper_validation.py`, `scripts/stage4_replay_validation.py`, `scripts/stage4_statistics.py`, `scripts/stage4_mechanistic_diagnostics.py`, `scripts/stage4_integrity_manifest.py`

## 17. Explicit Statement of What Has Not Been Established

`NOT TESTED` / `HYPOTHESIS`:

- No Stage 5 learned receiver training, PPO/policy optimization, learned sender, Stage 6 incentive design, or Stage 7 joint-welfare/generalization evaluation was performed.
- No unregistered receiver/scalar parameter fitting, post-outcome tuning, threshold change, or discovery-definition change was performed.
- It has not been established that discovery generalizes beyond the 8 frozen configs, distances 3/6, 32×32 IC-0 environment, fixed sender schedule, and frozen OD-LGS controller.
- It has not been established that discovery implies exploitation, harvesting, or sustained post-discovery reward; receiver harvest reward was 0 in all arms.
- It has not been established that the scalar field is mechanistically equivalent to UTD M/A/B/D fields; the disclosed temporal mismatch and broader far tail remain unresolved and the matched performance result is reported without reinterpretation.
- It has not been established that the privileged oracle is deployable or valid Gate B evidence; it is diagnostic-only and excluded.
- It has not been established that observations of local substrate gradients constitute a general discovery mechanism outside this controlled protocol; causal conclusions are restricted to the controller-input do-interventions and closed-loop channel-removal arms.
- No claim is made about performance at start distances greater than 6 or under altered reward, substrate, collision, or regeneration settings.

STAGE 4 EXECUTION: COMPLETE — GATE B PASS
