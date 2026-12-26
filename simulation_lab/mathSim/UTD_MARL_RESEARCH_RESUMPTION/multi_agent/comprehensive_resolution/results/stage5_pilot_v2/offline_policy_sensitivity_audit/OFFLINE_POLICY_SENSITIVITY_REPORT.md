# Stage 5 Pilot v2 — Offline Policy Sensitivity and Target-State Forensic Audit

**Scope.** Read-only audit of existing Stage 5 Pilot v2 inference artifacts. No training, fine-tuning, new episodes, Minecraft launch, source/reward/observation/policy/config changes, evidence regeneration, or existing-file modification occurred. All numerical claims below are traceable to episode-level records retained in the accompanying JSON files.

**Artifact root.** `results/stage5_pilot_v2/final_pilot3/` (18 evaluation record JSONs, 144 raw episode NPZ files, 18 checkpoints: 6 conditions × 3 training seeds × 8 held-out validation configs). Conditions: `UTD_RAW`, `SCALAR`, `BLIND`, `SCRAMBLED`, `SCRAMBLED_RANDOM`, `PRIVILEGED`. Seeds: `952001`, `952002`, `952003`.

**Companion files in this directory**
- `policy_action_sensitivity.json` — Investigation A (including metadata and exact inference verification).
- `target_usability_timing_reconstruction.json` — Investigation B (episode-level reconstructions and C7v check).
- `privileged_action_selection_analysis.json` — Investigation C.
- `cross_condition_metric_reconstruction.json` — Investigation D.
- `integrity_manifest.json` — before/after Git state, protected-file hashes, and hashes of new deliverables.

---

## 1. Exact Inference Pipeline, Preprocessing, and Action Mapping

**Inference path verified.** `PilotReceiverPolicy.load_checkpoint` → frozen preprocessing (`preprocess`) → `PPODiscreteActor` logits → softmax probabilities → deterministic `argmax`. Recomputing logits/probabilities from the raw stored pre-step observations (`obs_input`) and taking argmax reproduced every stored action in all six conditions and all three seeds: **0 mismatches out of 115,200 steps** (19,200 steps per condition: 24 episodes × 800 steps). Full verification and mean logits per category/episode are in `policy_action_sensitivity.json`.

**Actions (discrete 6):** `0=HARVEST, 1=REST, 2=MOVE_N, 3=MOVE_S, 4=MOVE_E, 5=MOVE_W`.

**Observation layout.**
- `UTD_RAW`: 32-dimensional observation. First 30 dimensions are five 6-entry spatial blocks `(self, N, S, W, E)`; each block contains fields `(A, M, D, B, S, resource_norm)`. Dimensions 30:32 are `(x/31, y/31)`.
- Preprocessing for `UTD_RAW`: frozen sign-log transform `T(x) = sign(x) · log10(1 + |x| / 1e-8) / 8` applied independently to fields `A, M, D, B, S` in each of the five blocks; `resource_norm` and position are unchanged. No running normalizer is used.
- `PRIVILEGED`: identity preprocessing on 32-dim `[(tx-x)/31, (ty-y)/31, dist/62, x/31, y/31, 1, 0, ...]`.
- `SCALAR`: log transform on the 12 scalar entries, padded to 32 dims.
- `obs_input[s-1]` in each NPZ is the raw pre-step observation for step `s` (1-based); `receiver_positions[s-1]`, target `A`/`M`, `target_usable`, `harvest_at_target` and rewards are post-step records for step `s`. `input/obs` stored raw observations before policy preprocessing.

**Validation configs (all 8 held out):** C1v target (15,15) start (15,9); C2v (19,18) from (25,18); C3v (11,17) from (5,17); C4v (18,11) from (18,5); C5v (12,12) from (12,18); C6v (15,11) from (9,11); C7v (19,11) from (25,11); C8v (11,12) from (5,12).

---

## 2. Investigation A — UTD_RAW Policy Sensitivity to Spatial UTD Information

### 2.1 Baseline behavior

Overall deterministic-action distribution over 19,200 steps: stored/argmax actions `HARVEST=0.6438` (12,361), `REST=0.0000` (0), `MOVE_N=0.0020` (39), `MOVE_S=0.0000` (0), `MOVE_E=0.1788` (3,432), `MOVE_W=0.1754` (3,368). Mean policy probabilities: `[HARVEST 0.2799, REST 0.0645, MOVE_N 0.1147, MOVE_S 0.1146, MOVE_E 0.2120, MOVE_W 0.2143]`.

Per-seed all-step mean probabilities (full logits and category breakdowns in JSON):

| Seed | n | HARVEST | REST | N | S | E | W | Stored action mix |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 952001 | 6400 | 0.2440 | 0.0300 | 0.1078 | 0.1501 | 0.2156 | 0.2525 | H .592, E .201, W .207 |
| 952002 | 6400 | 0.2284 | 0.1117 | 0.1393 | 0.1051 | 0.2046 | 0.2109 | H .340, E .335, W .319, N .006 |
| 952003 | 6400 | 0.3672 | 0.0519 | 0.0969 | 0.0887 | 0.2158 | 0.1796 | H 0.99984, E 0.00016 |

Selected trajectory-category mean probabilities (UTD_RAW, pooled; per-seed in JSON):

| Category | n steps | HARVEST | REST | N | S | E | W |
|---|---:|---:|---:|---:|---:|---:|---:|
| all_steps | 19200 | 0.2799 | 0.0645 | 0.1147 | 0.1146 | 0.2120 | 0.2143 |
| successful_approach | 2772 | 0.1892 | 0.0739 | 0.1420 | 0.1304 | 0.2292 | 0.2352 |
| failed_approach | 4067 | 0.1951 | 0.0862 | 0.1422 | 0.1187 | 0.2140 | 0.2437 |
| move_away_effective | 2819 | 0.1942 | 0.0863 | 0.1429 | 0.1231 | 0.2365 | 0.2170 |
| move_blocked | 1248 | 0.1973 | 0.0860 | 0.1407 | 0.1088 | 0.1632 | 0.3040 |
| target_adjacent_prestate | 116 | 0.2640 | 0.1554 | 0.0949 | 0.0842 | 0.2305 | 0.1710 |
| exact_target_occupancy_prestate | 10 | 0.2431 | 0.1334 | 0.0776 | 0.0891 | 0.2376 | 0.2191 |
| gradient_aligned_target | 10715 | 0.2595 | 0.0648 | 0.1252 | 0.1202 | 0.2087 | 0.2216 |
| gradient_misaligned_target | 8485 | 0.3056 | 0.0642 | 0.1014 | 0.1076 | 0.2162 | 0.2051 |
| stationary_harvest_in_place | 5600 | 0.3710 | 0.0519 | 0.0959 | 0.0889 | 0.2096 | 0.1827 |
| harvest_in_place_any | 12361 | 0.3281 | 0.0553 | 0.0995 | 0.1097 | 0.2075 | 0.1999 |

Notably, the policy is **not** sharply target-preferring: target-adjacent pre-states still assign the largest probability to HARVEST (0.264) and only 0.155 to REST; exact-target pre-states are near-flat over HARVEST/E/W. Mean logits for every per-seed/per-episode category are retained in the JSON.

**Field-A gradient alignment of effective moves.** Using `gx=A(E)-A(W)`, `gy=A(S)-A(N)`, and target direction from pre-step position, moves matched the sign of the available gradient component in only **53.37%** (1,394/2,612) of effective moves for seed 952001 and **58.56%** (1,744/2,978) for seed 952002; seed 952003 made one effective move (0%). This is near chance, not coherent gradient following.

### 2.2 Counterfactual spatial-block transformations

Transform definitions: `neighbor_field_ablation` zeroes fields `A,M,D,B,S` of the four neighbor blocks (self block, neighbor `resource_norm`, and position unchanged); `neighbor_block_ablation` (supplementary) zeroes all six fields of neighbor blocks; `ns_exchange` swaps N/S blocks and maps `N↔S`; `ew_exchange` swaps E/W and maps `E↔W`; `rotate_90_cw` maps `(N,S,E,W)` to `(E,W,S,N)` and maps actions `N→E→S→W→N`; `rotate_180` swaps `N↔S` and `E↔W`. All transforms operate on raw obs_input and are then passed through the exact frozen preprocessing/inference path.

Overall across all 19,200 UTD_RAW steps:

| Transform | Mean full TV | Top-action match | Raw directional TV | Equivariant directional TV | Mapped-back top-direction match |
|---|---:|---:|---:|---:|---:|
| original | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 1.0000 |
| neighbor_field_ablation | 0.2054 | 0.5223 | 0.2324 | 0.2324 | 0.4548 |
| neighbor_block_ablation (supp.) | 0.2096 | 0.4510 | 0.2113 | 0.2113 | 0.3377 |
| ns_exchange | 0.0144 | 0.9026 | 0.0153 | 0.0650 | 0.8969 |
| ew_exchange | 0.0515 | 0.6208 | 0.0620 | 0.1355 | 0.1355 |
| rotate_90_cw | 0.0505 | 0.6499 | 0.0510 | 0.3141 | 0.0536 |
| rotate_90_ccw (supp.) | 0.0536 | 0.7277 | 0.0559 | 0.3220 | 0.0027 |
| rotate_180 | 0.0618 | 0.5839 | 0.0731 | 0.1670 | 0.1427 |

The floor under directional transforms is the fixed directional bias in the action head: transformed distributions are generally much closer to the unchanged original distribution (raw directional TV) than to the geometrically expected transformed distribution (equivariant directional TV). The N-S mapped-back rate (0.897) is dominated by the fact that N-S exchange leaves E and W directions unchanged and the policy overwhelmingly selects E/W. E-W exchange, 90° rotations, and 180° rotation show low mapped-back matches (0.136, 0.054, 0.143), and 90° rotations produce **zero** forward-mapped matches for seed 952001.

Per-seed and state-specific exceptions (full per-seed-category table in JSON):
- **Neighbor-field ablation:** overall TV is large for every seed (0.204, 0.176, 0.236), but for seed 952003 TV comes from probability mass redistribution while the argmax remains HARVEST (top-match 0.9998). Thus seed 952003 is visibly affected by spatial fields but cannot turn that sensitivity into different actions.
- **Coherent directional reversals in specific conditions:** E-W exchange on target-adjacent pre-states seed 952001 gives mapped-back match 0.833 (n=36); E-W successful-approach seed 952002 gives 0.815 (n=1473); 180° successful-approach seed 952002 gives 0.680 (n=1473); 90° target-adjacent seed 952002 has top-action match 0.838 but forward mapped directional behavior is not globally consistent. Seed 952003 is essentially insensitive to all rotations (TV ≤0.001) despite large ablation TV.
- **Gradient-aligned vs misaligned states:** field ablation TV is similar in aligned and misaligned states for each seed (e.g., seed 952001 0.186 vs 0.241; seed 952002 0.186 vs 0.160), not selective for target-relevant gradient states.

**Classification: `Partially spatially responsive`.** The policy demonstrably depends on spatial neighbor blocks (large neighbor-field ablation TV), so "spatially insensitive" is false. However, it does not reliably follow spatial-direction transformations in an action-direction-equivariant way: responses are weak/biased, rotation-insensitive in one seed, and only state/seed-specific in others. It does not exhibit coherent directional use of UTD geometry for control.

---

## 3. Investigation B — Target Occupancy, Usability, Discovery, and HARVEST Reconstruction

**Predicates and indexing.** Step `s` (1-based) uses array index `s-1`. `target_occupancy` = post-step `receiver_positions == target`. `target_usable` = post-step `target_A < 0.01` and `target_M > 0.1`. `discovery` = first step where post-step occupancy and post-step `target_usable` coincide (matching `eval_v2`). `harvest_at_target` = action `HARVEST` with post-step position at target; `harvest_credited` is the separate harvest reward; `reward_recovery` is distinct. "Usable interval" is contiguous steps with post-step `target_usable == true`. Pre-state usability is the previous step's post-state usability.

**Record consistency.** Reconstructing all 72 episode records (UTD_RAW, PRIVILEGED, BLIND) from raw NPZ arrays produced **0 mismatches** against reported JSON fields (`first_target_occupancy_step`, `first_eligible_step`, `first_discovery_step`, `discovered`, `at_target_steps`, `eligible_steps`, `harvest_at_target_steps`, `harvest_credited`, `recovery_reward`, `reward_objective`, `target_usable_steps`).

### 3.1 UTD_RAW all 24 episodes

| Episode | Usable intervals | Occupancy steps | Overlap | HARVEST@target | HAT credited | Recovery | First occ | First usable | Discovery |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 952001:C1v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952001:C2v | [102,800] | 6,20,22 | 0 | 0 | 0 | 0 | 6 | 102 | — |
| 952001:C3v | [102,800] | none | 0 | 0 | 0 | 0 | — | 102 | — |
| 952001:C4v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952001:C5v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952001:C6v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952001:C7v | [118,800] | 6 | 0 | 0 | 0 | 0 | 6 | 118 | — |
| 952001:C8v | [91,800] | none | 0 | 0 | 0 | 0 | — | 91 | — |
| 952002:C1v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952002:C2v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952002:C3v | [151,800] | 78,79 | 0 | 1 (step 79) | 0.1 | 0 | 78 | 151 | — |
| 952002:C4v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952002:C5v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952002:C6v | [119,800] | 53 | 0 | 0 | 0 | 0 | 53 | 119 | — |
| 952002:C7v | [85,118],[157,800] | 121 | 0 | 0 | 0 | 0.0418 | 121 | 85 | — |
| 952002:C8v | [151,800] | 78,79 | 0 | 1 (step 79) | 0.1 | 0 | 78 | 151 | — |
| 952003:C1v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952003:C2v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952003:C3v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952003:C4v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952003:C5v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952003:C6v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952003:C7v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |
| 952003:C8v | [85,800] | none | 0 | 0 | 0 | 0 | — | 85 | — |

**UTD_RAW summary:** 6 of 24 episodes ever occupy the target, for **10 target-occupancy steps total** (seed 952001: 4 steps; seed 952002: 6 steps; seed 952003: 0). **Usable windows are open for 685–716 steps per episode after onset** (85–151), yet overlap between occupancy and usability is **zero in every episode**. Therefore **0/24 episodes discover** (discovery frequency 0). There are exactly **2 HARVEST-at-target actions** (seed 952002 C3v and C8v, step 79), both when target is **not usable** (`post_A=0.05945`, `post_M=0.9001`); each yields credited harvest 0.1 (total 0.2; 0.0083/episode). Recovery reward is 0.0418 only in seed 952002 C7v at step 109 (receiver at (20,11), adjacent to target, inside usable interval), 0.0017/episode. Target `A` at visited steps ranges 0.0232–0.2261 and `M` 0.872–0.930, i.e. all target visits occur before/outside `A<0.01` usability, except C7v step 121 where `A=0.01243` after usability had closed.

**HARVEST-at-target event detail (both UTD_RAW events):** at step 79, pre-position = post-position = target (e.g., C3v (11,17); C8v (11,12)), `pre_A=0.02322`, `post_A=0.05945` (harvest action increases target A), `post_M=0.90007`, `target_usable=false`, `harvest_credited=0.1`, `reward_recovery=0`, objective reward 0.11. Thus harvest credit is awarded **independently of target usability/discovery**, and the action is harmful to future usability (raises A).

### 3.2 C7v discrepancy resolution (UTD_RAW seed 952002)

Both reported numbers are correct for **different predicates**:

- `first_eligible_step = 85`: the first step at which post-step `target_usable` is true (`target_A < 0.01`, `target_M > 0.1`). At step 85 receiver is at (22,11), far from target (19,11); `post_A = 0.009810`, `post_M = 0.8957`.
- `first_target_occupancy_step = 121`: receiver first stands on target at step 121 (`MOVE_W` from (20,11) to (19,11)); `post_A = 0.012426`, `post_M = 0.87198`, **not usable**.
- Why the gap: usable interval is `[85,118]`, then closes at step 119. At step 119, action HARVEST at adjacent cell (20,11) raises post-step target `A` from `0.009330` to `0.010297` (>0.01), ending usability. Steps 120–156 remain non-usable (`A` rising to ~0.0153); usability reopens at step 157 (`A=0.009979`, receiver at (22,11)). Target occupancy at step 121 occurs entirely inside the closed gap `[119,156]`, so it does **not** meet the discovery predicate (occupancy AND usable on same post-step). Discovery never occurs in this episode.

This is not an indexing or timing error; it separates position-independent usability eligibility from occupancy/discovery timing. `target_usability_timing_reconstruction.json` retains the full window and all step rows.

### 3.3 PRIVILEGED and BLIND target-state findings

**PRIVILEGED:** all 24 episodes have usable windows `[85,800]` (716 usable steps each). 11 episodes occupy target; total **2,393 target-occupancy steps** and **2,148 usable-target occupancy steps**, **5 discoveries** (seed 952001 C1v/C3v step 86; seed 952002 C2v/C6v step 86; seed 952003 C1v step 85). Occupancy patterns: seed 952001 C1v/C3v and seed 952002 C2v/C6v have 398 single-step target visits each (target 2-cycle), all inside usable windows (358 overlap steps each); seed 952003 C1v arrives step 6 and remains on target 795 steps (716 overlap), giving recovery 148.22. **Zero HARVEST-at-target actions in all 24 PRIVILEGED episodes**, despite 2,148 usable-target steps. Total recovery reward 617.117 (25.71/episode); credited harvest reward 0. Some episodes with 1-step arrival or no occupancy still accrue recovery reward (e.g., 14.37/28.79), confirming recovery reward is not synonymous with harvest or discovery.

**BLIND:** mostly no occupancy; 716 usable steps in most episodes but **0 overlap in all 24** (0 discovery, 0 usable-target steps). Exceptions: seed 952002 C7v occupies target at step 6 only and has 0 usable steps; seed 952002 C8v occupies target 795 steps and performs **794 HARVEST-at-target actions**, credited **77.4316** harvest reward, but target is never usable (0 usable steps, 0 discovery). Other BLIND episodes (C2v/C6v) usable 715 steps, C3v 0 usable steps. Pooled BLIND target occupancy is therefore dominated by one episode (33.17/episode), illustrating why episode-level traceability matters.

---

## 4. Investigation C — PRIVILEGED Action Selection

**No HARVEST at target anywhere.** Across all 24 PRIVILEGED episodes (19,200 steps; 2,393 post-step target states; 2,388 pre-state-at-target decisions; 2,143 of those with usable pre-state), action counts at target pre-state are **HARVEST=0**, **REST=794**, and movement actions 1,594 (all departures or oscillation). Discovery-step action is never HARVEST: seed 952001 C1v/C3v use moves, seed 952002 C2v/C6v use moves, seed 952003 C1v uses REST while already on target at threshold crossing. Seed consistency is **behaviorally inconsistent across seeds**:
- Seed 952001: 2 sustained oscillatory target-adjacent loops (C1v 398 visits and C3v 398 visits, MOVE_S/MOVE_N cycles around target), 2 single-visit arrivals (C2v, C4v), 4 no occupancy. Discovered C1v/C3v at step 86.
- Seed 952002: 2 sustained oscillatory loops (C2v/C6v, 398 visits each, MOVE_E/MOVE_W cycles), 3 single-visit episodes (C3v, C7v, C8v), 3 no occupancy. Discovered C2v/C6v at step 86.
- Seed 952003: 1 sustained REST-at-target episode (C1v, 795 occupancy steps, 794 REST actions, discovery 85), 1 single-visit episode (C4v), 6 no occupancy. The heuristic label `oscillatory_target_adjacent_loop` was applied to single-visit episodes whose sole at-target decision was a departure move; actual occupancy counts are in `privileged_action_selection_analysis.json`.

**Policy action probabilities are nearly flat and stable over time/state.** Overall PRIVILEGED mean probabilities: `[HARVEST .1429, REST .1558, MOVE_N .1776, MOVE_S .1911, MOVE_E .1644, MOVE_W .1681]`; at-target pre-state: `[.1429, .1603, .1792, .1882, .1608, .1686]`; during usable post-state: `[.1429, .1558, .1777, .1910, .1644, .1681]`; immediately before discovery: `[.1530, .1470, .1738, .1837, .1670, .1755]`; discovery step: `[.1532, .1468, .1738, .1838, .1663, .1761]`; immediately after discovery: `[.1531, .1469, .1738, .1838, .1670, .1755]`. The max action probability at target/usable states is only ~0.19–0.21; no sharp HARVEST or REST preference emerges. Discovery windows show the policy repeatedly choosing the same 2-cycle moves independent of threshold crossing: probabilities before step 85 and after discovery are essentially identical (e.g., seed 952001 C1v rows 84–90 alternate probabilities with no discontinuity at discovery step 86; seed 952002 C6v same; seed 952003 C1v constant REST probability ~0.2268 through step 85).

**Interpretation caution.** High recovery reward in PRIVILEGED samples correlates with sustained target presence/rest (e.g., seed 3 C1v) but this offline audit does **not** establish reward scaling as the cause of PRIVILEGED action selection; observed action probabilities are approximately uniform, unchanged at discovery, and show no HARVEST selection even when usable. Seeded behavioral modes (axis-specific 2-cycle in seeds 1/2 vs stationary REST in seed 3) are established; reward-causality is not.

---

## 5. Investigation D — Cross-Condition Metric Comparison

All metrics are computed from episode-level raw arrays (24 episodes/condition, 800 steps each). `toward_fraction = moves_toward / (moves_toward + moves_away)`, with 0.0 if denominator is 0 (matches `stage5_pilot_v2_statistics.py`). Pooled = total numerator / total denominator across episodes; seed-averaged = arithmetic mean of the 3 per-seed metrics. `min distance` uses post-step positions only (prior report definition); including-initial values are retained in JSON. All 144 condition-episode record comparisons (moves, occupancy, eligible steps, harvest, recovery, discovery) produced 0 mismatches.

| Condition | Toward pooled | Toward seed-avg | Discovery freq | Target occ/ep | Usable-target/ep | HAT actions/ep | HAT credited reward/ep | Recovery reward/ep | Min dist | Final dist | Objective/ep |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UTD_RAW | 0.4958 | 0.6639 | 0.0000 (0/24) | 0.4167 | 0.0000 | 0.0833 | 0.0083 | 0.0017 | 3.9583 | 7.9583 | 7.8056 |
| SCALAR | 0.4872 | 0.2149 | 0.0000 (0/24) | 0.0833 | 0.0000 | 0.0000 | 0.0000 | 0.7826 | 5.3750 | 11.2917 | 8.2519 |
| BLIND | 0.5091 | 0.1697 | 0.0000 (0/24) | 33.1667 | 0.0000 | 33.0833 | 3.2263 | 0.0000 | 5.2083 | 5.3750 | 11.2848 |
| SCRAMBLED | 0.0000 | 0.0000 | 0.0000 (0/24) | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 6.0000 | 6.0000 | 7.9955 |
| SCRAMBLED_RANDOM | 0.4929 | 0.4932 | 0.0833 (2/24) | 0.5833 | 0.3750 | 0.0000 | 0.0000 | 0.1395 | 3.7083 | 13.8333 | 7.3511 |
| PRIVILEGED | 0.5024 | 0.5024 | 0.2083 (5/24) | 99.7083 | 89.5000 | 0.0000 | 0.0000 | 25.7132 | 2.1667 | 2.9167 | 34.0214 |

**Per-seed toward fractions (pooled denominator includes moves; seed average weighs each seed equally):**

| Condition | 952001 | 952002 | 952003 | Notes |
|---|---:|---:|---:|---|
| UTD_RAW | 0.4969 (n=2612) | 0.4946 (n=2978) | 1.0000 (n=1) | seed 3 made only 1 effective move, a toward move |
| SCALAR | 0.4967 (n=4834) | 0.0000 (n=0) | 0.1481 (n=135) | seed 2 stationary; seed 3 mostly away |
| BLIND | 0.0000 (n=0) | 0.5091 (n=821) | 0.0000 (n=0) | only seed 2 moves |
| SCRAMBLED | 0.0000 (n=0) | 0.0000 (n=0) | 0.0000 (n=0) | all stationary |
| SCRAMBLED_RANDOM | 0.4909 (n=3940) | 0.4924 (n=6017) | 0.4963 (n=3357) | all seeds move; near chance |
| PRIVILEGED | 0.5027 (n=6400) | 0.5022 (n=6400) | 0.5025 (n=2418) | near chance, equal across seeds |

**Pooled vs seed-averaged explanation.** The two estimators differ only when per-seed denominators differ (they do not differ for discovery because every seed has 8 episodes, so 5/24 = mean(0.25,0.25,0.125)). For UTD_RAW, seeds 1 and 2 have ~0.495–0.497 with denominators 2,612/2,978 moves, while seed 3 has ratio 1/1=1.0; unweighted seed averaging gives `(0.4969+0.4946+1.0)/3 = 0.6639`, whereas pooling weights by move volume and gives `(2772)/(2772+2819)=0.4958`. Similarly SCALAR seed-avg (0.2149) is pulled by seeding with zero denominator (0.0), BLIND seed-avg 0.1697 vs pooled 0.5091 because only one seed moves, and SCRAMBLED/SCRAMBLED_RANDOM differences reflect the same weighting. No aggregate should be interpreted without the per-seed denominators retained in JSON.

**Cross-condition interpretation.** UTD_RAW's pooled toward fraction (0.4958) is essentially at chance and virtually identical to SCRAMBLED_RANDOM (0.4929) and PRIVILEGED (0.5024); its seed-averaged 0.6639 is an artifact of seed 952003's single 1/1 move and must not be read as directional control. UTD_RAW has 0/24 discovery versus 2/24 for SCRAMBLED_RANDOM and 5/24 for PRIVILEGED, and 0 usable-target occupancy steps versus 9 (SCRAMBLED_RANDOM) and 2,148 (PRIVILEGED). Thus UTD_RAW shows no UTD-specific advantage on target utilization, discovery, or harvesting. BLIND's large pooled target-occupancy and harvest-credit means are entirely due to seed 952002 C8v camping/harvesting at a never-usable target (794 HAT actions), not target usability coordination. PRIVILEGED reaches and occupies usable targets (89.5 steps/episode) yet also never harvests at target, revealing a shared action-selection failure mode rather than lack of target knowledge alone.

---

## 6. Investigation E — Evidence Classification and Mechanism Separation

| Mechanism | Status | Basis |
|---|---|---|
| No directional UTD use | **Supported but not established** | Neighbor-field ablation changes probabilities strongly (TV 0.205; all seeds), so some spatial-field dependence exists; but all rotation/exchange transforms yield action distributions closer to unchanged original than geometrically expected (e.g., 90° CW equivariant TV 0.314 vs raw TV 0.051; 180° 0.167 vs 0.073), mapped-back match ≤0.143 except N-S (dominated by invariant E/W), and seed 952003 is rotation-insensitive (TV ≤0.001). Cannot claim zero directional use given state-specific reversals. |
| Directional use without coherent movement | **Unresolved** | Seed 1/2 show state-specific directional reversals (E-W target-adjacent seed1 0.833 mapped-back; E-W successful-approach seed2 0.815; 180° seed2 0.680), yet effective moves align with field-A gradient only ~53–59%, and movement is ~50% toward/away; this audit cannot separate directional policy sensitivity from action-prior/motor bias. |
| Dynamic gradient misalignment | **Supported but not established** | Field-A gradient alignment is near chance (53.4% seed1, 58.6% seed2, 0% on one seed3 move). Policy probability differences between aligned and misaligned states are modest (HARVEST .260 vs .306), and trajectory dynamics alter A/M; cannot establish misalignment as sole/sufficient cause. |
| Reaches target but fails discovery–harvest coordination | **Confirmed** | 10 UTD_RAW target-occupancy steps (6 episodes), 0 overlap with usable windows; 2 HARVEST-at-target actions both when unusable (post A .023→.059); 0 discoveries; seed 952002 C7v enters target only while usability is closed [119,156]. Even PRIVILEGED, with 2,148 usable-target steps and 5 discoveries, never selects HARVEST at target. |
| Seed-specific behavioral mode collapse | **Confirmed** | Seed 952003: 6,399/6,400 stored HARVEST actions, 5,600 steps in fully stationary episodes, and 1 effective move total; PRIVILEGED seed 952003 C1v has 794 REST actions at target vs seeds 952001/952002 axis-specific MOVE 2-cycles; SCRAMBLED all stationary (0 effective moves); BLIND seed 952002 C8v performs 794 HARVEST actions on a never-usable target. |
| Reward structure incompatible with intended sequence | **Supported but not established** | HARVEST at target credits 0.1 even when target is not usable (2 UTD_RAW events; BLIND 794 actions/77.43 reward) and raises target A, while PRIVILEGED earns 25.71/episode recovery reward without HARVEST; reward and usability are decoupled. Offline audit cannot establish causal reward-shaping failure or exclude other causes; no reward/UTD changes are proposed here. |

**Summary of established vs unresolved.** Established by exact reconstruction: the policy checkpoint and inference pipeline are reproducible; UTD_RAW is partially spatially responsive to neighbor fields but not rotation-equivariant; UTD_RAW never discovers a usable target (0/24) and its only target harvest actions occur while unusable; PRIVILEGED occupies usable targets frequently and discovers 5/24 episodes but never chooses HARVEST at target; seed 952003 exhibits a distinct stationary mode; BLIND's apparent target engagement is one seed-952002 C8v episode with a permanently unusable target. Not established: whether directional UTD information is genuinely used in a goal-directed way, causality of gradient misalignment, and whether reward structure/scaling causes the observed behavior.

**Limitations.** Offline audit only; uses deterministic argmax behavior (stochastic sampling not examined); 3 training seeds × 8 validation configs per condition (small seed count); category labels are descriptive post-hoc classifications; counterfactual transforms are diagnostic probes of the frozen policy, not retrained policies; pooled/seed-averaged metrics are sensitive to zero-move degeneracies and are reported with denominators and episode IDs; reward causality cannot be inferred from correlation alone.

---

## 7. Decision Gate

**`MORE FORENSIC WORK REQUIRED`**

Rationale: UTD_RAW demonstrates partial spatial-field sensitivity but no coherent directional control, no discovery, and no UTD-specific advantage over SCRAMBLED_RANDOM/PRIVILEGED on target utilization or harvesting; multiple mechanisms (directional-use interpretation, gradient misalignment, reward-structure causality, and seed-specific mode collapse) remain unresolved and require additional offline forensic analysis before any controlled experiment can be justified. This gate does **not** authorize a mega-run, training, or any change to reward coefficients, shaping, UTD equations, observation architecture, or PPO configuration.

---

## 8. Integrity Statement

Detailed machine-verifiable hashes and before/after Git state are in `integrity_manifest.json`.

- **Git branch:** `defect-correction-baseline`
- **Git HEAD:** `7042bcdf4c9e490ac86000a6863cc9737349d78e`
- **Tracked files modified:** none. Git status contains 33 untracked entries before and after, with no tracked modifications. The line count is unchanged because the parent `results/stage5_pilot_v2/` directory was already untracked and Git collapses nested untracked directories; the audit directory and its six new files are untracked inside it (verified directly by file listing and hashes).
- **New untracked files created (this audit directory only):** `OFFLINE_POLICY_SENSITIVITY_REPORT.md`, `policy_action_sensitivity.json`, `target_usability_timing_reconstruction.json`, `privileged_action_selection_analysis.json`, `cross_condition_metric_reconstruction.json`, `integrity_manifest.json`.
- **Protected files:** SHA-256 hashes of all 228 protected artifacts (existing Stage 5 Pilot v2 results/records/NPZs/checkpoints, source modules, prior reports) were recorded before computation and rechecked after; all unchanged.
- **No training, fine-tuning, evaluation command, or Minecraft launch was invoked.** Only read-only file loading, hashing, and local deterministic forward passes through the existing checkpoints were performed.
- **No existing data were overwritten or regenerated.** All outputs were written as new files in `results/stage5_pilot_v2/offline_policy_sensitivity_audit/`.
