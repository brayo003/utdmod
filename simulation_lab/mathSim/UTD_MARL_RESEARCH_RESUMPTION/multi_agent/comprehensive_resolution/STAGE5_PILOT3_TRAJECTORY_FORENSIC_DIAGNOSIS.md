# Stage 5 Pilot 3 — Trajectory and Event Reconstruction Forensic Diagnosis

**Date:** 2026-12-23  
**Git branch (before and after):** `defect-correction-baseline`  
**Git HEAD (before and after):** `7042bcdf4c9e490ac86000a6863cc9737349d78e`  
**Data root:** `comprehensive_resolution/results/stage5_pilot_v2/final_pilot3/`  
**Source inspected (read-only):** `stage5_pilot_v2/eval_v2.py`, `stage5_pilot_v2/env_v2.py`, `stage5_pilot_v2/config.py`, `stage5_pilot_v2/receiver_v2.py`, `scripts/stage5_pilot_v2_statistics.py`, `preflight/scalar_observation_wrapper.py`

---

## 0. Read-Only Integrity Declaration

This report is a read-only forensic reconstruction of existing Pilot 3 evidence.

- No training or evaluation run was launched.
- No new episode was generated.
- No existing Pilot 3, original Stage 5, Stage 4, Stage 3, or protected artifact was modified.
- No source code, configuration, reward, observation, UTD field, normalizer, or policy checkpoint was changed.
- No Git operation was performed beyond read-only status/branch/HEAD inspection.
- No Dropbox content was touched.
- Missing data were not treated as zero; absent events are reported as absent.
- Every numerical statement below comes from existing `final_pilot3` JSON/NPZ records or the listed source files.

**Git state before and after: branch `defect-correction-baseline`, HEAD `7042bcdf4c9e490ac86000a6863cc9737349d78e` — unchanged.**

**Inspected inventory:** 18 evaluation records and 144 raw `.npz` episode files (6 conditions × 3 seeds × 8 held-out validation configs), 18 training records, and the existing training/evaluation summaries.

---

## 1. Central Question and Short Answer

> **Why does UTD_RAW move toward the target in 66.4% of measured cases but fail to record discovery and meaningful harvesting?**

There are **four distinct, independently verifiable facts**:

1. **The 66.4% figure is a seed-averaging artifact, not a navigation advantage.** Per-seed `target_directed_fraction` values are `[0.497, 0.495, 1.000]`; the mean is `0.664`. The `1.000` comes from **seed 952003**, which made exactly **one effective move in 6,400 evaluation steps** (one MOVE_E in C3v at step 798) and performed **6,399 HARVEST actions** (6,397 at the starting cells and 2 at a one-cell-away position in C3v). The two actually moving seeds are at `49.7%` and `49.5%` toward — chance-level, and pooled across all three seeds the true move-weighted fraction is **49.6%**.
2. **Active UTD_RAW seeds do not navigate to and stay at the target.** They show local E/W oscillation, harvest-and-step scanning, and drift away. Target entries are brief and early: **4** at-target post-steps for seed 952001, **6** for seed 952002, 0 for seed 952003; maximum contiguous target occupancy in any UTD_RAW episode is **2 steps**.
3. **UTD_RAW almost never selects HARVEST while at the target.** Only **seed 952002 C3v and C8v** execute HARVEST at the target, **one step each** (step 79), earning `0.1 + 0.1 = 0.2` total across all 24 validation episodes (mean `0.0083` per episode). All other target visits are MOVE pass-throughs or immediate departures.
4. **Discovery requires a separate condition (`target_usable`: target A < 0.01 and M > 0.1) that none of the UTD_RAW target visits satisfy.** The target begins at A = 0.348 and becomes usable only after decay (first eligible step 85–151 in UTD_RAW configs); every UTD_RAW at-target step occurs outside that window (`usable@T = 0`). BLIND C8v shows the opposite side of the same definition: it HARVESTS at the target for 794 consecutive steps and earns 77.43 harvest reward, but its own harvesting keeps target A at 0.226–0.445, so `target_usable` stays false and discovery remains false.

Thus the failure is **not** a hidden successful navigation signal. It is a combination of (i) a misleading seed-averaged movement metric, (ii) genuine navigation/control failure in the active seeds, (iii) target-state action-selection failure (almost no HARVEST at target), and (iv) a discovery-eligibility timing/dynamics window that UTD_RAW never overlaps.

---

## 2. Exact Metric Definitions

Action encoding (verified in `preflight/scalar_observation_wrapper.py` and by observed displacements in the raw records): **HARVEST = 0, REST = 1, MOVE_N = 2, MOVE_S = 3, MOVE_E = 4, MOVE_W = 5**. (MOVE_N decreases y; MOVE_S increases y; MOVE_E increases x; MOVE_W decreases x.) Note: action `0` is **HARVEST**, not REST.

| Metric | Source definition | Underlying episode variables | Granularity / denominator | Can be positive without discovery? | Can be positive without target occupancy? | Match to intended meaning |
|---|---|---|---|---|---|---|
| `toward_frac` / `target_directed_fraction` | `eval_v2.evaluate_checkpoint`: if `post != prev`, compare Manhattan distance `dpost` vs `dprev`; `dpost<dprev` → `moves_toward`, `dpost>dprev` → `moves_away`, equal → `moves_lateral`. `stage5_pilot_v2_statistics.py`: per seed, `moves_toward/(moves_toward+moves_away)` using per-seed totals (computed from per-episode means); condition value = mean across the 3 seed ratios. | `receiver_positions`, target coordinate, previous position (start for step 1) | Per step; denominator **only effective moves that change distance**, excluding stationary HARVEST/REST/collision steps. Zero denominator → 0.0. Can equal 1.0 from a single move. | Yes | Yes | **Partially misleading**: mathematically defined as a per-seed mean of ratios, so a degenerate seed with one move contributes 1.0; it measures local one-step distance change, not convergence or sustained progress. |
| `discovery_rate` | `eval_v2.evaluate_checkpoint`: per episode `discovered` is set true on first step where `info["at_target"]` AND `info["target_usable"]`; `first_discovery_step = h+1`. Per seed = mean boolean over 8 configs; condition = mean over seeds (equivalently total discoveries / 24 episodes). | post-step `receiver_positions`, post-step target state (`target_A`, `target_M`) | Per episode flag, aggregated per seed/condition | N/A (it is the discovery metric) | **No** — requires exact post-step target cell equality | Matches definition, but is stricter than occupancy and depends on a dynamic substrate eligibility window. |
| `harvest_at_target_reward` | `eval_v2.evaluate_checkpoint`: when `action == 0` (HARVEST) and `info["at_target"]`, add `info["harvest_credited"]` to `harvest_at_target_reward` and increment `harvest_at_target_steps`. | `actions`, post-step `at_target`, `harvest_credited` from `PilotEpisode.step` | Per episode sum; mean across configs/seeds | **Yes** — does not check `target_usable` or `discovered` | **No** — requires `post_pos_r == target` | Matches its literal name, but it is not conditional on discovery usability or on sustained occupancy; one transient HARVEST step counts. |
| `harvest_credited` / target-only harvest reward | `PilotEpisode.step`: `harvest_original = record["harvest"]`; `harvest_credited = harvest_original` if `reward_mode=="original"` or `at_target`, else `0.0`. Objective uses `harvest_credited` instead of `harvest_original`. | environment record `rec_r["harvest"]`, post-step `at_target` | Per step; summed per episode | Yes | **No** for target-only credit (off-target credited = 0) | Matches V2-I1 target-only reward. Actual amount is environment harvest yield and can decline as target resource depletes (BLIND C8v: 0.100 first steps down to 0.0138 at end, sum 77.4316). |
| `objective` | `PilotEpisode.step`: `reward = original_total - harvest_original + harvest_credited + shaping`; `shaping = 0.10*(d_pre - d_post)` in `target_harvest_shaped` mode. | original environment record, target distance pre/post, credited harvest | Per step summed over 800-step episode; mean across configs/seeds | Yes (survival ~8.0 alone) | Yes (survival/shaping) | Matches versioned V2-I1 + V2-I3 reward. Target-only harvest and shaping are both included. |
| target occupancy (`at_target_steps`) | `PilotEpisode.step`: `at_target = bool(post_pos_r == target)`. `eval_v2`: increment `at_target_steps` whenever `info["at_target"]`; record first step as `first_target_occupancy_step`. | post-step receiver position, target coordinate | Per step; episode total/mean per seed | Yes | No | Literal post-step target-cell equality. Counts arrivals on move steps and stationary steps; does **not** count the pre-step starting position and does not require dwell duration. `at_target_steps=398` in PRIVILEGED can mean 398 one-step arrivals in a 2-step oscillation, not 398 consecutive steps. |
| target discovery event | Same as discovery: `at_target` AND `target_usable`; only first occurrence sets `discovered` and `first_discovery_step`. `target_usable = target_post_A < 0.01 and target_post_M > 0.1` (post-step target state). | post-step target A/M from environment grid | Per step event, recorded once per episode | N/A | Required: yes | Matches definition. Requires being at target specifically when the dynamic usability window is open. |
| target harvesting eligibility | There are **two distinct notions**: (a) `target_usable` / `eligible_steps` (A<0.01 & M>0.1), used for discovery/recovery eligibility and counted regardless of receiver position; (b) harvest-at-target credit predicate = `action==0 (HARVEST) and at_target`, independent of `target_usable` and `eligible_steps`. | target A/M, action, post-step position | (a) per step count; (b) per step count/reward | HARVEST credit: yes; target_usable: unrelated | HARVEST credit: no; target_usable: yes (counts anywhere) | Intended semantics are mixed under the word “eligibility”: `eligible_steps` is **not** a harvesting eligibility requirement in `eval_v2`. |

### 2.1 Explicit resolution of the BLIND inconsistency

Positive BLIND `harvest_at_target_reward = 3.226` with `discovery_rate = 0.000` is **not a bug or reporting error**. It is a legitimate consequence of two independent predicates in `eval_v2.py`/`env_v2.py`:

- `harvest_at_target_reward > 0` requires only `action == HARVEST (0)` and post-step position exactly at the target. It does **not** require `target_usable` or `discovered`.
- `discovery` requires `at_target` **and** `target_usable = (post target A < 0.01 and post target M > 0.1)`.
- In BLIND seed 952002 C8v, the agent enters target (11,12) at step 6 and performs HARVEST for steps 7–800 (794 times), earning 77.4316 harvest reward. Because HARVEST raises target activation A, recorded target A at target remains 0.226–0.445 (>0.01) throughout; `target_usable` is false on all 800 steps, so discovery is false.

This is a substrate/metric interaction, not an implementation discrepancy: the agent can earn harvest-at-target reward without satisfying discovery usability. Section 6 gives the exact event reconstruction.

---

## 3. UTD_RAW Trajectory Reconstruction

Validation configs C1v–C8v at distance 6: C1v target (15,15) start (15,9); C2v (19,18) from (25,18); C3v (11,17) from (5,17); C4v (18,11) from (18,5); C5v (12,12) from (12,18); C6v (15,11) from (9,11); C7v (19,11) from (25,11); C8v (11,12) from (5,12). All initial pre-step Manhattan distances are 6.

Definitions used in the table: `minD@step` = minimum distance among the 800 **post-step** recorded positions and first step attaining it; `finalD` = distance at step 800; `net Δ` = initial distance − final distance (positive = closer, negative = farther); `toward/away` = effective moves decreasing/increasing Manhattan distance; `stationary` = recorded steps with no position change (includes HARVEST/REST and blocked moves); `reversals` = sign changes in the sequence of nonzero Δdistance steps; `atT` = post-step target occupancy count; `firstH` = first HARVEST action step. All recorded lateral moves were 0 for UTD_RAW.

### 3.1 Seed 952001 trajectory table

| Config | minD@step | finalD | net Δ | toward/away | stationary | reversals | atT | first entry | firstH | HARVEST@T steps (reward) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C1v | 7@1 | 10 | −4 | 398/402 | 0 | 795 | 0 | — | none (no HARVEST; 800 moves E/W) | 0 (0) |
| C2v | 0@6 | 11 | −5 | 8/13 | 779 | 5 | 3 | 6 | 8 | 0 (0) |
| C3v | 2@4 | 3 | +3 | 4/1 | 795 | 1 | 0 | — | 5 | 0 (0) |
| C4v | 7@1 | 12 | −6 | 397/403 | 0 | 792 | 0 | — | none (800 moves E/W) | 0 (0) |
| C5v | 6@2 | 6 | 0 | 400/400 | 0 | 795 | 0 | — | none (800 moves E/W) | 0 (0) |
| C6v | 3@162 | 7 | −1 | 82/83 | 635 | 158 | 0 | — | 161 | 0 (0) |
| C7v | 0@6 | 11 | −5 | 6/11 | 783 | 1 | 1 | 6 | 8 | 0 (0) |
| C8v | 3@3 | 4 | +2 | 3/1 | 796 | 1 | 0 | — | 4 | 0 (0) |

Representative trajectories:
- **C1v/C4v/C5v:** pure alternating MOVE_E/MOVE_W oscillations across 800 steps; C1v moves west first to x=10 then oscillates between x=11 and x=12 at y=9 (target y=15, so never approaches vertically). C4v similarly oscillates along y=5. C5v oscillates horizontally at y=18 (target y=12). These account for ~1,200 “toward” arrivals that are simply half of local back-and-forth pairs while the agent stays far from / drifts away from the target.
- **C2v:** moves W six steps from (25,18) to target (19,18) at step 6, next step W to (18,18), then dwells HARVEST 12 steps; it briefly returns to target at steps 20 and 22 via MOVE_E, leaving W each time, then continues a “HARVEST 12–68 steps, MOVE_W one cell” scan westward to (8,18) by step 394 and stays there to step 800. It never performs HARVEST while standing on target (at target actions are MOVE_E arrivals / MOVE_W departures).
- **C7v:** analogous: reaches target at step 6, steps W to (18,11), harvests in place, then walks west one cell after each HARVEST block to (8,11), never returning.
- **C3v/C6v/C8v:** short move phase toward target region (min distance 2–3) followed by long stationary HARVEST blocks at a non-target cell; net final distance worsens slightly.

### 3.2 Seed 952002 trajectory table

| Config | minD@step | finalD | net Δ | toward/away | stationary | reversals | atT | first entry | firstH | HARVEST@T steps (reward) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C1v | 6@140 | 17 | −11 | 262/273 | 265 | 485 | 0 | — | 10 | 0 (0) |
| C2v | 2@4 | 4 | +2 | 333/331 | 136 | 633 | 0 | — | 442 | 0 (0) |
| C3v | 0@78 | 8 | −2 | 71/73 | 656 | 109 | 2 | 78 | 1 | 1 (0.1) |
| C4v | 6@461 | 9 | −3 | 153/156 | 491 | 271 | 0 | — | 18 | 0 (0) |
| C5v | 6@1 | 13 | −7 | 24/31 | 745 | 3 | 0 | — | 1 | 0 (0) |
| C6v | 0@53 | 16 | −10 | 243/253 | 304 | 456 | 1 | 53 | 1 | 0 (0) |
| C7v | 0@121 | 9 | −3 | 301/304 | 195 | 564 | 1 | 121 | 110 | 0 (0) |
| C8v | 0@78 | 4 | +2 | 86/84 | 630 | 130 | 2 | 78 | 1 | 1 (0.1) |

Representative trajectories:
- **C3v/C8v:** deterministic “HARVEST 12 steps, MOVE_E one cell” scanning eastward. C3v starts at (5,17), harvests steps 1–12, moves E at step 13, harvests steps 14–25, etc.; it arrives at target (11,17) at step 78, executes **one HARVEST at the target at step 79 (reward 0.1)**, then moves E to (12,17) at step 80 and continues scanning past the target. Later it changes row and drifts far away (finalD=8). C8v is the same pattern on row y=12: arrival step 78, one target HARVEST at 79, then leaves.
- **C6v:** starts with HARVEST blocks/moves, passes through target (15,11) at step 53 via MOVE_E, immediately leaves east and later drifts away (finalD=16).
- **C7v:** early E/W oscillation near x=21–22, later harvest-and-step progression; reaches target at step 121; no HARVEST at target; ends far away.
- **C1v/C2v/C4v/C5v:** local oscillation plus harvesting blocks; even where toward moves are ~half of effective moves, the position drifts to final distances 4–17 and never sustains target occupancy.

### 3.3 Seed 952003 trajectory table

| Config | minD@step | finalD | net Δ | toward/away | stationary | reversals | atT | firstH | actions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| C1v, C2v, C4v, C5v, C6v, C7v, C8v | 6@1 | 6 | 0 | 0/0 | 800 | 0 | 0 | 1 | 800 HARVEST (action 0) in place |
| C3v | 5@798 | 5 | +1 | 1/0 | 799 | 0 | 0 | 1 | 799 HARVEST + one MOVE_E at step 798 |

Seed 952003 is a **HARVEST-everywhere collapse**, not REST: 6,399 of 6,400 actions are HARVEST and one action is MOVE_E. It is stationary almost everywhere; its minimum distance to target is 5 (C3v), so it never gets closer than 5 cells. It contributes the lone `1/1 = 1.0` target-directed fraction used in the 66.4% aggregate.

### 3.4 Trajectory outcome classification

UTD_RAW does **not** show progressive convergence. Seed 952001 and seed 952002 show local oscillation, harvest-and-step scanning, and early transient target visits; seed 952003 is stationary HARVEST collapse. Max contiguous target occupancy across all 24 UTD_RAW episodes is **2 steps** (seed 952002 C3v, C8v), and in both cases only one of those steps is a HARVEST (step 79; arrival at 78 was MOVE_E). Target entry is always early (steps 6, 20, 22, 53, 78, 121); no UTD_RAW target occupancy occurs during the later target-usable window.

---

## 4. UTD Signal Geometry Analysis

### 4.1 Observation layout and dynamic field

The UTD_RAW observation has 32 entries: five 6-entry blocks in order **self, N, S, W, E** with fields `(A, M, D, B, S, resource_norm)`, plus normalized position `(x/31, y/31)`. The UTD_RAW eval record stores raw pre-step observations (`obs_input`) before the fixed log preprocessing in `PilotReceiverPolicy`; the log transform is elementwise monotonic, so neighbor ordering and gradient signs are preserved. Field-A gradient signs were computed as `gx = A(E) - A(W)` and `gy = A(S) - A(N)`; target direction from the pre-step position is `(dx, dy) = target - position`. A prediction is aligned if every nonzero target component has matching gradient sign.

Pilot 1/previous diagnostic found raw field A sign rule exact on the static d6 snapshot (8,184 non-target cells). In live Pilot 3 episodes the substrate changes each step from sender and receiver actions, so this report tests the **recorded dynamic observations**, not just the snapshot.

### 4.2 Directional alignment along actual UTD_RAW trajectories

**Unique visited pre-step cells (unweighted):**

| Seed | Gradient-sign aligned target / unique visited cells | Accuracy |
|---|---:|---:|
| 952001 | 66 / 67 | 98.5% |
| 952002 | 223 / 296 | 75.3% |
| 952003 | 8 / 9 | 88.9% |

**Per-step alignment stratified by pre-step Manhattan distance** (repeated observations at a cell are counted once per step; therefore repeated time at a cell where the dynamic field has changed is visible separately from unique-cell accuracy):

| Distance | Seed 952001 aligned / steps | Seed 952002 aligned / steps |
|---:|---:|---:|
| 0 | 4/4 (100%) | 6/6 (100%) |
| 1 | 36/36 (100%) | 54/80 (67.5%) |
| 2 | 101/101 (100%) | 304/383 (79.4%) |
| 3 | 271/973 (27.9%) | 338/737 (45.9%) |
| 4 | 241/851 (28.3%) | 198/539 (36.7%) |
| 5 | 165/165 (100%) | 61/234 (26.1%) |
| 6 | 433/433 (100%) | 133/221 (60.2%) |
| 7 | 570/870 (65.5%) | 94/204 (46.1%) |
| 7+ | 2,462/2,967 (83.0%) | 2,699/3,996 (67.5%) |
| Total | 4,283/6,400 (66.9%) | 3,887/6,400 (60.7%) |

Seed 952003 is stationary at one starting cell per config (plus one move in C3v). At first observation, the field-A gradient sign aligns with the target at all 8 unique starting cells (8/8); however, repeated observation at those fixed positions during 6,398 stationary pre-steps at distance 6 yields only 2,545/6,398 = 39.8% aligned because the live field changes while the agent HARVESTs in place. The one moved cell in C3v (distance 5, two pre-step observations) is misaligned 0/2. Unique-cell total is 8/9 = 88.9%.

**Interpretation:**
- At the initial/visited cells, the UTD field carries target-directional information in most configs (e.g., seed 952001 unique cells 98.5% aligned; seed 952002 75.3%).
- The information is **not uniformly reliable in the live dynamic field**: per-step alignment is low in some distance bands (seed 952001 at distances 3–4 while oscillating in a fixed corridor; seed 952002 across distances 1–5). Because observations at a fixed position change over time (sender/receiver harvesting modifies A), gradient direction at a revisited cell can differ from the initial snapshot.
- UTD_RAW’s failure is **not** explained by complete absence of signal: the signal is locally informative at many visited states, yet the policy only matches the gradient direction on a minority/near-chance fraction of its moves (Section 5), and it never sustains target occupancy through the usable window. Dynamic misalignment/rotation near target is a **contributing signal-geometry limitation**, not a sole confirmed root cause.

---

## 5. Policy Action Analysis

### 5.1 UTD_RAW action selection

| Seed | Effective moves | Toward | Toward fraction | Action-axis matches gradient sign | Profile |
|---|---:|---:|---:|---:|---|
| 952001 | 2,612 | 1,298 | 0.497 | 1,394 (53.4%) | E/W oscillates in several configs; harvest-and-step scans west in C2v/C7v; short approach then harvest blocks elsewhere |
| 952002 | 2,978 | 1,473 | 0.495 | 1,744 (58.6%) | HARVEST 12-step blocks then single MOVE_E steps; passes target and keeps scanning; later drift/oscillation |
| 952003 | 1 | 1 | 1.000 (1/1) | 0/1 (0%) | HARVEST in place 6,399/6,400 steps |

- **Does the policy use directional information?** Weakly/not consistently: action-axis matches field-A gradient sign only 53–59% of effective moves in active seeds, and toward fraction is ~49.5%. In seed 952001, when the action does match the max-A neighbor direction it usually reduces distance (500/503 = 99.4%), showing the signal can be actionable; in seed 952002 that conditional rate is only 1,013/1,681 = 60.3%, consistent with dynamic gradient misalignment and/or wrong neighbor selection. Overall the policy does not convert the available field geometry into systematic convergence.
- **Behavior near target:** The policy does not have a stable target-harvest state. In seed 952001 C2v/C7v it moves into target then selects MOVE_W on the next step to an adjacent cell where it harvests; in seed 952002 C3v/C8v it arrives at target via MOVE_E, chooses HARVEST exactly once (0.1), then chooses MOVE_E away; in C6v/C7v it passes through and leaves. It never remains and harvests across multiple steps.
- **Action-selection vs navigation:** Both fail. Seed 952001/952002 fail to converge and mostly oscillate/scan; on the rare arrivals they also fail to choose HARVEST at target (except two one-step events). Seed 952003 chooses HARVEST everywhere but never moves to target.

### 5.2 PRIVILEGED policy shows the action-selection failure is not only a UTD observation problem

PRIVILEGED receives exact target delta `(tx-x)/31, (ty-y)/31, dist/62` and still earns `harvest_at_target_reward = 0.000` in every episode.

- Seed 952001 C1v/C3v and seed 952002 C2v/C6v reach target at step 6 and then alternate between target and an adjacent cell: each has 398 post-step target occupancies over 800 steps (e.g., C1v actions at target arrivals are MOVE_N; the next departure is MOVE_S) — **zero HARVEST at target**.
- Seed 952003 C1v moves S six steps to target at step 6, then selects **REST (action 1) for 794 consecutive steps**, discovers at step 85, and earns recovery 148.22 — but still **never selects HARVEST at target**.
- Other PRIVILEGED episodes reach target incidentally then leave or oscillate; all 24 episodes have `harvest_at_target_reward = 0`.

Thus explicit, perfect navigation information does not by itself produce HARVEST-at-target. The policy can learn to reach and even REST at the target (seed 952003 C1v), but not to select HARVEST there in this 24-episode pilot.

### 5.3 BLIND seed 952002 C8v shows sustained HARVEST at target is possible

BLIND seed 952002 C8v moves E six steps from (5,12) into target (11,12) at step 6, then selects HARVEST (action 0) for steps 7–800 (794 actions), earning 77.4316 total harvest reward. It is the only Pilot 3 episode with sustained HARVEST at target. It is seed- and config-specific: BLIND seeds 952001 and 952003 are stationary HARVEST at the start in all configs, and BLIND seed 952002 C7v enters target (19,11) transiently at step 6 via MOVE_W, leaves to adjacent (18,11) at step 7, and HARVESTs there for 793 steps; it never HARVESTs at the target. This confirms HARVEST-at-target selection is representable by the frozen policy, but the learned occurrence is sporadic, not reproducible across seeds.

---

## 6. BLIND Harvest/Discovery Inconsistency Analysis

The entire positive BLIND `harvest_at_target_reward` comes from **one episode: seed 952002, C8v**.

| Field | Value |
|---|---|
| Target / start | (11,12) / (5,12), initial distance 6 |
| Entry | step 6, position (11,12), via MOVE_E |
| Target occupancy | 795 post-steps (steps 6–800 contiguous) |
| HARVEST at target | steps 7–800 = 794 steps; `harvest_at_target_steps=794` |
| Harvest reward | 77.4316 total (first step 0.100, last step 0.0138 as target resource depletes from 66.25 to ~0.014) |
| Discovery | `discovered=False`, `first_discovery_step=None` |
| `target_usable` | false on all 800 steps (`eligible_steps=0`) |
| Target A while at target | 0.2261 → 0.4447 (all > 0.01) |
| Target M while at target | 0.925 → 1.957 (all > 0.1) |
| Reported seed/condition mean | 77.4316/8 = 9.679 per episode for seed 952002; across 3 seeds ×8 = 77.4316/24 = **3.226** |

Event-timing trace:

| Step | pre → post | Action | at target? | target A | target M | target_usable | harvest_credited |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | (5,12)→(6,12) | MOVE_E (4) | no | 0.3481 | 0.9166 | false | 0 |
| 2–5 | continues E | MOVE_E | no | 0.317→0.245 | 0.919→0.924 | false | 0 |
| 6 | (10,12)→(11,12) | MOVE_E | yes | 0.2261 | 0.9251 | false | 0 |
| 7 | stays (11,12) | HARVEST (0) | yes | 0.2455 | 0.9262 | false | 0.100 |
| 8 | stays (11,12) | HARVEST | yes | 0.2624 | 0.9274 | false | 0.100 |
| 9 | stays (11,12) | HARVEST | yes | 0.2773 | 0.9289 | false | 0.100 |
| … | stays (11,12) | HARVEST | yes | rises | rises | false | declines as resource depletes |
| 800 | stays (11,12) | HARVEST | yes | 0.4447 | 1.957 | false | 0.0138 |

**Why no discovery:** `target_usable` requires target A < 0.01; the value never drops below 0.226 and is driven upward by each HARVEST acting on the target. `eligible_steps=0` for the whole episode. **Why positive harvest reward:** the credit predicate is only `action==HARVEST and at_target`, which is true for 794 steps; nothing in that predicate requires `target_usable` or discovery. Even the reported `discovery_rate=0.000` is correct for this episode. There is no reward-calculation bug, logging bug, or aggregation error; the two metrics are defined on separate predicates and are intentionally/actually decoupled. The same episode also shows that continuous target harvesting is self-defeating for discovery (and prevents the target from becoming usable).

---

## 7. Cross-Condition Comparison

### 7.1 Condition-level means over 3 seeds × 8 held-out configs (24 episodes each)

`toward_seedmean` is the reported per-seed mean-of-ratios; `pooled_toward` is total moves_toward / (total toward+away) across all 24 episodes for context. `minD`/`finalD` are means of episode minimum/final post-step distance.

| Condition | Objective | Harvest credited | Recovery | Discovery rate (episodes) | Seeds with discovery | At-target steps/ep | Harvest@target reward | Toward seed-mean | Pooled toward | MinD mean | FinalD mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UTD_RAW | 7.81 | 0.008 | 0.00 | 0.000 (0/24) | 0/3 | 0.42 | 0.008 | **0.664** | 0.496 | 3.96 | 7.96 |
| SCALAR | 8.25 | 0.000 | 0.78 | 0.000 (0/24) | 0/3 | 0.08 | 0.000 | 0.215 | 0.487 | 5.38 | 11.29 |
| BLIND | 11.28 | 3.226 | 0.00 | 0.000 (0/24) | 0/3 | 33.17 | 3.226 | 0.170 | 0.509 | 5.21 | 5.38 |
| SCRAMBLED | 8.00 | 0.000 | 0.00 | 0.000 (0/24) | 0/3 | 0.00 | 0.000 | 0.000 | 0.000 | 6.00 | 6.00 |
| SCRAMBLED_RANDOM | 7.35 | 0.000 | 0.14 | 0.083 (2/24) | 1/3 | 0.58 | 0.000 | 0.493 | 0.493 | 3.71 | 13.83 |
| PRIVILEGED | 34.02 | 0.000 | 25.71 | 0.208 (5/24) | 3/3 | 99.71 | 0.000 | 0.502 | 0.502 | 2.17 | 2.92 |

### 7.2 Per-seed breakdown (preserving seed and configuration identity)

| Condition | Seed | Obj mean | Discovery rate | Seeds/configs discovered | At-target/ep | Harvest@target reward | Toward seed-ratio | MinD mean | FinalD mean |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| UTD_RAW | 952001 | 7.79 | 0.000 | 0/8 | 0.50 | 0.000 | 0.497 | 3.50 | 8.00 |
| UTD_RAW | 952002 | 7.62 | 0.000 | 0/8 | 0.75 | 0.025 | 0.495 | 2.50 | 10.00 |
| UTD_RAW | 952003 | 8.01 | 0.000 | 0/8 | 0.00 | 0.000 | 1.000 | 5.88 | 5.88 |
| SCALAR | 952001 | 7.69 | 0.000 | 0/8 | 0.25 | 0.000 | 0.497 | 3.88 | 10.00 |
| SCALAR | 952002 | 10.25 | 0.000 | 0/8 | 0.00 | 0.000 | 0.000 | 6.00 | 6.00 |
| SCALAR | 952003 | 6.81 | 0.000 | 0/8 | 0.00 | 0.000 | 0.148 | 6.25 | 17.88 |
| BLIND | 952001 | 8.00 | 0.000 | 0/8 | 0.00 | 0.000 | 0.000 | 6.00 | 6.00 |
| BLIND | 952002 | 17.86 | 0.000 | 0/8 | 99.50 | 9.679 | 0.509 | 3.62 | 4.12 |
| BLIND | 952003 | 8.00 | 0.000 | 0/8 | 0.00 | 0.000 | 0.000 | 6.00 | 6.00 |
| SCRAMBLED | 952001 | 8.00 | 0.000 | 0/8 | 0.00 | 0.000 | 0.000 | 6.00 | 6.00 |
| SCRAMBLED | 952002 | 8.00 | 0.000 | 0/8 | 0.00 | 0.000 | 0.000 | 6.00 | 6.00 |
| SCRAMBLED | 952003 | 8.00 | 0.000 | 0/8 | 0.00 | 0.000 | 0.000 | 6.00 | 6.00 |
| SCRAMBLED_RANDOM | 952001 | 7.10 | 0.000 | 0/8 | 0.25 | 0.000 | 0.491 | 5.00 | 15.00 |
| SCRAMBLED_RANDOM | 952002 | 6.86 | 0.000 | 0/8 | 0.12 | 0.000 | 0.492 | 3.88 | 17.38 |
| SCRAMBLED_RANDOM | 952003 | 8.09 | 0.250 | 2/8 (C3v, C8v) | 1.38 | 0.000 | 0.496 | 2.25 | 9.12 |
| PRIVILEGED | 952001 | 35.93 | 0.250 | 2/8 (C1v, C3v) | 99.75 | 0.000 | 0.503 | 0.75 | 1.75 |
| PRIVILEGED | 952002 | 32.26 | 0.250 | 2/8 (C2v, C6v) | 99.88 | 0.000 | 0.502 | 1.62 | 2.50 |
| PRIVILEGED | 952003 | 33.87 | 0.125 | 1/8 (C1v) | 99.50 | 0.000 | 0.502 | 4.12 | 4.50 |

Notable configuration-level facts:
- **UTD_RAW:** only harvest-at-target events are seed 952002 C3v and C8v, one step each (0.1 each). All configs have `finalD >= 3`; C1v/C4v/C5v of seed 952001 never stop moving; seed 952003 has zero target occupancy.
- **SCALAR:** seed 952001 uses moves only (4,834 effective moves: 2,388 MOVE_E, 4,011 MOVE_W, 1 MOVE_S; 0 HARVEST, 0 REST), reaches target only in C2v/C7v for one post-step each at step 6, with no discovery/harvest. Seed 952002 is static (0 effective moves; 5,831 REST and 569 HARVEST), with recovery rewards in C6v (2.87) and C8v (15.20) despite zero target occupancy. Seed 952003 selects mostly MOVE_S (4,820 action choices), 16 MOVE_N, and 1,564 REST, but only 135 effective moves due to boundary blocking; no target occupancy. `toward seed-mean` is low because stationary seeds contribute 0.0; pooled 0.487 is near chance.
- **BLIND:** seeds 952001 and 952003 are stationary HARVEST in place (deceptive objective 8.0, no target activity). Seed 952002 is the only active seed: C8v has 795 at-target post-steps (6 MOVE_E including step-6 arrival, then 794 HARVEST) and 77.43 harvest-at-target reward, though it never discovers; C7v enters target transiently at step 6, leaves to adjacent (18,11), then harvests there for 793 steps with no harvest at target; other configs are mostly stationary or short moves.
- **SCRAMBLED:** seeds 952001/952002 perform 6,400 HARVEST actions in place each; seed 952003 performs 402 HARVEST and 5,998 REST in place. None moves; objective 8.0, no target occupancy/discovery/harvest.
- **SCRAMBLED_RANDOM:** seeds 952001/952002 are active noisy movers (effective moves 3,940 and 6,017; toward fractions 0.491 and 0.492); seed 952003 has 2,536 HARVEST, 489 REST, 1,661 MOVE_E, 1,666 MOVE_W, 8 MOVE_N, 40 MOVE_S (3,357 effective moves; toward 0.496). It reaches target during the usable window in C3v (first discovery 108, at-target steps 2) and C8v (first 111, at-target steps 7), earning recovery 0.65 and 2.57 respectively (plus small recovery 0.04/0.08 in C2v/C7v), but zero harvest at target. It demonstrates random wandering can trigger discovery once `target_usable` opens at step 85, without systematic navigation or target harvesting.
- **PRIVILEGED:** all three seeds navigate strongly to the target in multiple configs. Seeds 952001/952002 use alternating MOVE arrivals at target; each oscillating config has 398 at-target post-steps, and the seeds discover at step 86 in 2 configs each; seed 952003 C1v moves exactly S six times to target, then REST 794 steps, discovers at step 85, and earns recovery 148.22. No PRIVILEGED episode performs HARVEST at target (`harvest_at_target_reward=0`, `harvest_at_target_steps=0`). Mean recovery 25.71 and objective 34.02 occur with zero harvest credited; `recovery_reward` is read directly from the environment record (`rec["recovery"]` in `eval_v2.py`) and is not a harvest metric.

**Does UTD_RAW’s 66.4% translate into downstream advantage?** No. Its true pooled toward fraction (49.6%) and seed-active fractions (~0.50) are indistinguishable from SCRAMBLED_RANDOM (49.3%) and below/at PRIVILEGED (50.2%, which at least converges to near-target). UTD_RAW’s mean min/final distance (3.96/7.96) is worse than PRIVILEGED (2.17/2.92), has less target occupancy (0.42 vs 99.71 steps/episode), zero discoveries (vs 5/24 PRIVILEGED), and only 0.008 harvest-at-target reward (vs 0 PRIVILEGED; BLIND has 3.226 from one fortuitous episode). The 0.2 total harvest-at-target reward across all UTD episodes comes from two one-step events.

---

## 8. Confirmed Causes versus Unresolved Hypotheses

### 8.1 Confirmed metric/reporting limitation: 66.4% target-directed fraction is a seed-averaging artifact

- **Evidence:** Per-seed UTD_RAW ratios `[0.497, 0.495, 1.000]`; seed 952003 has 1 effective move toward and 0 away across 6,400 steps (6,399 HARVEST actions plus 1 MOVE_E). Mean of ratios = 0.664; pooled move-weighted fraction = 2,772/(2,772+2,819) = 0.496. Source: `scripts/stage5_pilot_v2_statistics.py` (`target_directed_fraction = moves_toward/(moves_toward+moves_away)` per seed, then mean across seeds) and `eval_v2.py` move counting (stationary steps excluded from denominator).
- **Affected conditions/seeds:** UTD_RAW seed 952003 specifically; affects any condition with a near-stationary seed (e.g., SCALAR seed 952002 with 0 moves also contributes 0.0, lowering mean to 0.215 despite pooled 0.487). It also makes cross-condition comparison of `toward seed-mean` invalid (BLIND 0.170 seed-mean vs 0.509 pooled; SCALAR 0.215 vs 0.487).
- **Explains UTD_RAW failure?** It explains the *reported 66.4%* claim, not the actual behavior failure; removing it leaves UTD_RAW at chance-level movement and still failing discovery/harvest.
- **Independently reproducible from existing records?** Yes.

### 8.2 Confirmed navigation failure (UTD_RAW active seeds)

- **Evidence:** Seed 952001 toward fraction 0.497, seed 952002 0.495, pooled 0.496; final-distance means 8.0/10.0; C1v/C4v/C5v pure local horizontal oscillations; C2v/C7v reach target at step6 then drift to final distance 11; seed 952002 scans past target and ends 4–17 cells away; mean target occupancy only 0.5/0.75 at-target steps per episode (4/8 and 6/8; max contiguous 2); `usable@T=0`.
- **Source:** `eval_v2.py` `receiver_positions`, `moves_toward/away`, `at_target_steps`; raw `.npz` `receiver_positions`, `actions`.
- **Affected:** UTD_RAW seeds 952001 and 952002 (seed 952003 no movement). Explains failure to reach and remain at target for discovery/harvest.
- **Independently reproducible?** Yes.

### 8.3 Confirmed harvesting/action-selection failure at target

- **Evidence:** UTD_RAW executes HARVEST at target only in seed 952002 C3v/C8v at step 79 (after MOVE_E arrival step 78), one step each, reward 0.1 each; total 2 target-HARVEST actions out of 24 episodes. Seed 952001 C2v/C7v arrive at target then leave/oscillate and harvest adjacent cells, never at target. Seed 952003 never leaves start. PRIVILEGED, despite explicit target delta and high target occupancy, has zero HARVEST-at-target actions: seeds 952001/952002 oscillate via MOVE arrivals, seed 952003 C1v stays at target but chooses REST (action 1), not HARVEST.
- **Source:** `eval_v2.py` `harvest_at_target_steps/reward`; raw `.npz` `actions`, `harvest_at_target`, `harvest_credited`.
- **Affected:** all conditions, especially UTD_RAW seed 952001/952002 and PRIVILEGED all seeds; BLIND seed 952002 is the only sustained counterexample (794 HARVEST steps at target), showing capability exists but is not reproducible.
- **Explains UTD_RAW near-zero harvest-at-target?** Yes directly. Does not alone explain zero discovery (needs usable-window alignment).
- **Independently reproducible?** Yes.

### 8.4 Confirmed target-detection/eligibility timing and habitat-feedback interaction

- **Evidence:** Initial target A = 0.348 in all configs; `target_usable` requires post-step target A < 0.01 and M > 0.1. In UTD_RAW configs with target occupancy, first eligible steps are 102 (seed952001 C2v), 118 (C7v), 151 (seed952002 C3v/C8v), 119 (C6v), 85 (C7v); every UTD_RAW target occupancy occurs at steps 6, 20, 22, 53, 78, 121, and `usable@T=0` across all UTD_RAW episodes. Across conditions, `target_usable` is true for 15,034–17,184 steps overall, but at-target overlap is 0 for UTD_RAW/SCALAR/BLIND/SCRAMBLED, 9 for SCRAMBLED_RANDOM (2 discoveries), and 2,148 for PRIVILEGED (5 discoveries). Continuous HARVEST at target raises A (BLIND C8v: 0.226→0.445; target_usable=0 all episode); continuous REST at target allows A to decay (PRIVILEGED seed952003 C1v discovery at step 85).
- **Source:** `env_v2.PilotEpisode.step` (`target_usable = post_target A<0.01 and M>0.1`, `at_target = post_pos_r==target`, harvest/rest substrate dynamics via environment) and `eval_v2.py` (`if info["at_target"]: if info["target_usable"]: discovered=True`).
- **Affected:** all conditions; all UTD_RAW configs with visits; explains zero discovery despite occasional target visits and explains why BLIND C8v can harvest at target without discovery.
- **Explains UTD_RAW failure?** Partially/directly for zero discovery on those visits: even if it had HARVESTed at step 79, discovery would still require later target usability overlap (and continuous harvesting would prevent A from dropping). For harvest reward failure, it is not the blocker (harvest credit is independent of usable), but it is the Gate C discovery blocker.
- **Independently reproducible?** Yes.

### 8.5 Confirmed signal-geometry limitation (dynamic, partial) plus policy-utilisation failure

- **Geometry finding (confirmed from records):** In live dynamic observations, field-A gradient-sign alignment at unique visited cells is high for seed 952001 (66/67 = 98.5%) and moderate for seed 952002 (223/296 = 75.3%); per-step alignment is lower in certain distance bands (seed 952001 27.9%/28.3% at distances 3–4; seed 952002 26–45% at distances 1–5), consistent with the substrate field being modified during the episode and the same cell having changing gradient over time.
- **Policy-utilisation finding (confirmed behaviorally):** UTD_RAW effective moves match gradient sign on only 53.4% (seed 952001) and 58.6% (seed 952002) of moves; toward fraction ~49.5%; action selection is dominated by local oscillation or periodic HARVEST-step schedules rather than gradient ascent. When action matches max-A direction, seed 952001 reduces distance 500/503 times, showing the signal is actionable; seed 952002 only 1,013/1,681 times, showing either dynamic misalignment or wrong neighbor use.
- **Classification:** Confirmed policy-utilisation failure (behavior); partial confirmed dynamic signal-geometry limitation (availability varies by region/time), but signal absence is not the sole explanation because many visited states carry aligned direction and pilot 1 scripted gradient follower navigates on training configs.
- **Affected:** UTD_RAW all seeds (seed 952003 stationary so no use).
- **Independently reproducible?** Yes from raw arrays.

### 8.6 Confirmed BLIND inconsistency is metric decoupling, not defect

- **Evidence:** Section 6; `harvest_at_target_reward = 77.4316` in seed952002 C8v with `at_target_steps=795`, `harvest_at_target_steps=794`, `eligible_steps=0`, `discovered=False`, target A 0.226–0.445. Condition mean = 77.4316/24 = 3.226.
- **Classification:** Legitimate metric behavior / no implementation or reporting defect. It reveals an experimental tension: targeted HARVEST action raises A and prevents discovery usability unless the agent later rests long enough to lower A.
- **Affected:** BLIND seed952002 C8v only.
- **Independently reproducible?** Yes.

### 8.7 Unresolved / insufficient recorded data

1. **Why seeds collapsed to different deterministic modes (seed 952003 all HARVEST; seed 952002 harvest-step scanning; seed 952001 mixed oscillation/harvest) is not causally reconstructible from the stored Pilot 3 artifacts.** Existing training records contain aggregate training metrics per episode/update but no per-step training trajectories/observations/actions. We can document the evaluation collapse but not attribute it to a specific optimization event without additional logged data.
2. **Why BLIND seed 952002 C8v learned sustained HARVEST at the target while other seeds/configs did not** is not reconstructible from stored training data; it may be a seed-specific route/local optimum, but no per-step training trajectory exists to confirm.
3. **Whether dynamic field-gradient misalignment is mainly caused by receiver HARVEST/REST deposits, sender schedule phase, or observation snapshot geometry** cannot be uniquely separated from existing records; the raw arrays show dynamic misalignment exists, but a counterfactual/controlled probe is required to attribute it.
4. **Whether the frozen policy architecture can learn target-directed HARVEST and discovery-window timing under any corrected reward/observation** is untested beyond Pilot 3; no claim is made that the remaining failure is only "insufficient episodes."

---

## 9. Smallest Recommended Next Experiment (Not Implemented)

### 9.1 Primary recommendation: single-variable target-harvest action-selection probe on the already-navigating PRIVILEGED baseline

**Why this is the smallest informative next step:** PRIVILEGED already reaches the target and even stays/RESTs there (seed 952003 C1v: 794 consecutive REST actions at target, discovery step 85), yet no PRIVILEGED episode selects HARVEST at target (harvest-at-target reward = 0). UTD_RAW additionally fails navigation. Testing the action-selection bottleneck on PRIVILEGED isolates the target-harvest selection failure from UTD navigation/signal geometry using the smallest controlled change.

- **Precise hypothesis:** The target-harvest action-selection failure is due to insufficient relative reward contrast for HARVEST at target versus REST/MOVE/approach shaping, not an inability of the policy architecture to represent the action. Multiplying **only** the target-harvest credited reward coefficient (e.g., from `1.0` to `10.0` times `harvest_original` while keeping V2-I1 target-only condition and shaping coefficient `0.10` fixed) will cause PRIVILEGED checkpoints/retraining to select HARVEST while at target.
- **Single variable / mechanism tested:** Target-harvest reward scale (or, if only evaluation is allowed first, policy forced-action probe at target) — exactly one factor changed; all terrain, UTD equations, observations, preprocessing, seeds, configs, budget, and shaping unchanged.
- **Baseline condition:** Pilot 3 PRIVILEGED, 3 seeds × 8 held-out configs (24 episodes total; seed 952003 C1v is the key positive-control episode with sustained REST at target and discovery at step 85).
- **Outcome that supports the hypothesis:** PRIVILEGED target-HARVEST actions/reward increase from 0 in at least 2/3 seeds; a seed that stays at target selects HARVEST for a sustained run; if it harvests continuously, discovery may fail due A rising, so record both `harvest_at_target_steps/reward` and `discovery_rate`/`eligible_steps`.
- **Outcome that falsifies it:** PRIVILEGED continues to select zero HARVEST actions at target (or only transient accidental moves) despite the amplified target-harvest reward; then reward magnitude alone is insufficient and the bottleneck is policy optimization/architecture or shaping credit assignment, not harvest reward scale.
- **Evidence required:** Per-step `actions`, `receiver_positions`, `harvest_at_target`, `harvest_credited`, `target_A/M`, and `target_usable` in `.npz`; per-seed/per-config summaries; verify held-out validation and matched-control behavior. Do not proceed to a UTD_RAW retrain or mega-run from this probe alone; it tests only the target-action-selection mechanism.

### 9.2 Separate low-cost offline probe (no new episodes): gradient-to-action utilization check

- **Hypothesis:** The existing UTD_RAW deterministic policy underuses the available field-A gradient because its action mapping is largely insensitive to neighbor-block differences (rather than the observation lacking direction at visited cells).
- **Single mechanism:** Sensitivity of existing checkpoint action probabilities to controlled permutation/rotation of the four neighbor blocks at recorded pre-step observations (fixed position, fixed resource, only neighbor order shuffled/rotated), evaluated on existing observations only; no training or new environment episodes required.
- **Baseline:** UTD_RAW Pilot 3 deterministic actions on recorded observations (gradient-sign action agreement 53.4% seed 952001, 58.6% seed 952002).
- **Support:** action probabilities/argmax change systematically with the gradient direction; **falsify:** output remains invariant to neighbor-block permutation (action selection ignores the spatial observation).
- **Evidence collected:** per-state action probability vectors for original vs transformed observation, stratified by seed/config/distance; compare to gradient alignment.

### 9.3 Explicit non-recommendation

Do **not** authorize a Stage 5 mega-run now. Pilot 3 establishes no reproducible UTD_RAW target discovery, no meaningful harvest at target, no sustained target occupancy through the usable window, and no UTD advantage over SCRAMBLED_RANDOM/controls. Increasing episode budget alone is not justified by existing evidence: Pilot 3 already shows the policy failing both navigation and target-harvest action selection at the matched budget, and the 66.4% premise was a metric artifact. Any future confirmatory protocol must also report **both pooled and per-seed `toward` counts/denominators** and separate transient origin-visits from sustained target occupancy.

---

## 10. Final Gate C and Mega-Run Readiness Assessment

### Gate C: NOT READY

The required behavioral chain (`UTD target-relevant info → target-directed navigation → target occupancy → target harvest → discovery → advantage over controls`) fails at multiple confirmed points:

1. **Reported 66.4% directional advantage is not real:** seed 952003 contributes 1/1 move; active seeds are at ~49.5% toward and pooled 49.6%, at chance and indistinguishable from SCRAMBLED_RANDOM (49.3%).
2. **Navigation failure in active UTD_RAW seeds:** local oscillation/harvest-step scanning, transient early target visits, final distances worse than start in most configs; only 0.42 at-target steps/episode and zero `usable@T` overlap.
3. **Target-harvest action selection failure:** UTD_RAW performs HARVEST at target only 2 times total (one step each in seed 952002 C3v/C8v; 0.2 total reward; condition mean 0.0083/episode); PRIVILEGED never performs HARVEST at target even when it navigates and rests there; only BLIND seed 952002 C8v shows sustained target HARVEST (794 steps, 3.226 condition mean due 1 episode), and it never discovers because harvesting keeps A high.
4. **Target-usable timing constraint:** UTD_RAW target visits all occur before/outside the target-usable windows; continuous target harvesting prevents target_usable (BLIND C8v), while REST at target allows discovery (PRIVILEGED seed 952003 C1v); no UTD_RAW episode achieves the required overlap.
5. **BLIND positive harvest/discovery zero is a legitimate metric decoupling**, not a bug; it does not rescue UTD_RAW or establish target exploitation.

### Mega-run readiness: NO

- No reproducible UTD_RAW discovery across independent seeds (0/3 seeds, 0/24 episodes).
- No meaningful UTD_RAW harvest-at-target reward (0.0083 mean/episode, from 2 single-step events).
- No UTD_RAW advantage over controls; SCRAMBLED_RANDOM even achieves 2 discoveries (0.083 rate) with chance movement, and PRIVILEGED achieves 5 discoveries (0.208) with explicit target information.
- The remaining blockers are behavioral and experimental-design issues, not merely missing compute: policy navigation/action-selection failure plus a discovery-usability timing conflict with continuous target harvesting. Resolve with the small controlled experiments in Section 9 before authorizing any mega-run.

---

## Appendix A: Data Provenance

| File/field | Purpose |
|---|---|
| `results/stage5_pilot_v2/final_pilot3/eval_records/<condition>/<seed>_validation_d6.json` | Per-episode metrics: objective, harvest credited, recovery, discovery, at-target steps, eligible steps, toward/away/effective moves, action counts, first occupancy/discovery/eligible steps, target state/resource. |
| `results/stage5_pilot_v2/final_pilot3/eval_raw/<condition>/<seed>/validation_d6_<config>.npz` | 800-step arrays: `obs_input`, `actions`, `receiver_positions`, `harvest_credited`, `harvest_at_target`, `target_usable`, `target_A`, `target_M`, `target_resource`, reward arrays. |
| `results/stage5_pilot_v2/final_pilot3/training_summaries.json` | Aggregate training metrics per condition/seed (no per-step training trajectories). |
| `stage5_pilot_v2/eval_v2.py` (`evaluate_checkpoint`) | Metric definitions for toward/away, at_target, discovery, harvest_at_target, eligibility, and episode aggregation. |
| `stage5_pilot_v2/env_v2.py` (`PilotEpisode.step`) | `at_target`, `target_usable`, `harvest_credited`, shaping, objective, target states, reward mode. |
| `stage5_pilot_v2/receiver_v2.py` | Frozen log preprocessing/identity scaler (not modified). |
| `scripts/stage5_pilot_v2_statistics.py` | Per-seed and condition aggregation definitions (target_directed_fraction, discovery_rate, harvest_at_target_reward). |
| `preflight/scalar_observation_wrapper.py` | Action constants (`HARVEST=0, REST=1, MOVE_N=2, MOVE_S=3, MOVE_E=4, MOVE_W=5`) and 32-dim UTD observation layout. |

## Appendix B: Verification Summary

| Claim | Verification method (read-only) | Result |
|---|---|---|
| 66.4% toward_frac is seed-average artifact | Recompute per-seed totals from eval records/NPZ | Seed sums: 1298/1314 = 0.497; 1473/1505 = 0.495; 1/0 = 1.000; mean = 0.664; pooled = 2772/5591 = 0.496 ✓ |
| Seed 952003 is HARVEST collapse, not REST | Count `actions` in all eight NPZ files | 6,399 action 0 (HARVEST), 1 action 4 (MOVE_E) at C3v step 798; 0 REST ✓ |
| UTD_RAW target occupancy and harvest events | Recompute distances from positions and compare target; filter `actions==0` and distance 0 | Only 4 seed1 + 6 seed2 target post-steps; only C3v/C8v seed2 step79 HARVEST at target, 0.1 each ✓ |
| UTD_RAW target visits outside usable window | Compare `target_usable` with distance==0 per episode | `usable@T = 0` for every UTD_RAW episode; first eligible steps 85/102/118/119/151; all target entries earlier ✓ |
| UTD_RAW gradient-sign alignment | Recompute from recorded raw `obs_input` blocks and positions | Unique cells: seed1 66/67, seed2 223/296, seed3 8/9; per-step table in Section 4.2 ✓ |
| PRIVILEGED never HARVESTS at target | Filter actions at target in all PRIVILEGED NPZ | 0 harvest-at-target steps/reward across all 24 episodes; seed952003 C1v 794 REST at target + discovery step85 ✓ |
| BLIND C8v harvest/discovery decoupling | Inspect seed952002 C8v NPZ and eval record | 794 HARVEST steps at target, 77.4316 reward; target A 0.226–0.445, target_usable 0, eligible 0, discovered False ✓ |
| SCRAMBLED_RANDOM discoveries | Inspect eval records/NPZ for seed952003 | C3v discovery step108, C8v step111; `target_usable` first 85; at-target steps 2 (C3v) / 7 (C8v); no harvest at target ✓ |
| Protected evidence untouched | Read-only status/hash verification and branch/HEAD check | Branch/HEAD unchanged; no source/evidence writes performed ✓ |
