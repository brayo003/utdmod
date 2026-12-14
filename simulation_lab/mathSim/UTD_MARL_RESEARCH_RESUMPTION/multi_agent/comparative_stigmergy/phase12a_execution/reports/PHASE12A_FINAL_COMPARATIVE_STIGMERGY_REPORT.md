# Phase 12A — Final Comparative Stigmergy Report

**Execution directory:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comparative_stigmergy/phase12a_execution/`  
**Completed:** 2026-12-13  
**Scope:** Stage 1 substrate characterization, Stage 2 fixed-policy comparison, Stage 3 PPO readiness, and this consolidated report.

---

## 0. Bottom line

- **All three stages completed.** Stage 1 and Stage 2 have no failed runs. Stage 3 is an audit: it passed 158 of 170 checks and found **12 readiness blockers** (two root causes), listed below.
- **No PPO training was performed.** Stage 3 only instantiated networks, ran forward passes, selected actions under `torch.no_grad()`, exercised buffers/checkpoint I/O, and ran fixed-action episodes. Training updates = **0**.
- **No production source was modified.** Frozen-source verification is true for every stage; `git status` shows only untracked research directories and no tracked diff.
- **Stage 1:** the conventional fields (A1/A2/B) are linear diffusive/evaporative scalar memories. UTD (C) is a multi-field, threshold-gated medium: activation is a slow-decaying trace, `fieldDepth`/`baseline` accumulate, and `memory` stays exactly zero after a single deposit. Same-cell repeated deposition is nonlinear for UTD baseline, while one-step separated deposits superpose exactly.
- **Stage 2 (Tier 1 common reward):** under the five pre-registered fixed policies, UTD's common reward was **exactly equal** to A1, A2 and B in every one of the 30 policy × observation-mode cells (5 policies × 2 modes × 3 comparisons; all paired deltas 0). Native and capacity-controlled observations also produced **identical** rewards for every model/policy. There is therefore **no distinguishable UTD advantage or disadvantage on the Tier-1 common reward under this fixed-policy set**, and **no observation-mode effect**.
- **Stage 2 (control):** D (no substrate) differed from A1/A2/B/C only under `substrate_ascent`, where all substrate backends rested instead of harvesting and D kept harvesting. That is a shared policy/bootstrap effect, not a UTD-specific difference.
- **Stage 2 (Tier 2, C only, not comparable to Tier 1):** UTD-native reward for `trace_follow_rest` was dominated by **self-recovery** (mean 49.51 per agent) rather than other-agent deposits. Suppressing the other agent's deposits changed the receiver's reward by only **+0.104** on average (range `2.95e-8` to `0.312`); suppressing the receiver's own deposits changed it by **+49.26**. This is evidence of self-conditioning, not social stigmergic benefit, for this policy.
- **No comparative winner is declared.** Stage 2 measured task reward under a fixed, deliberately simple policy set and does not test learning or coordination.

---

## 1. Scope, isolation, and guarantees

- New code and artifacts live only under `comparative_stigmergy/phase12a_execution/`.
- The validated comparative implementation (`environment/`, `models/`, `interfaces/`) was imported read-only. No UTD physics, reward, regeneration, coefficient, frozen-source, adapter, or validated-test file was edited.
- Tier 1 (common: A1/A2/B/C/D, neutral regeneration, common task reward) and Tier 2 (UTD-native: C only) are kept separate in every table, result file, and conclusion. They are never pooled or ranked.
- The experimental unit for comparative statements is the `(scenario, seed)` block, N = 6. Timesteps are never treated as independent replicates.
- Sign-flip p-values are descriptive only. They are one-sided for a positive delta, so a consistent negative delta yields p near 1.0; direction and block-level min/max are the primary evidence.

---

## 2. Designs actually executed

### Stage 1

| item | value |
|---|---|
| grid | 32 × 32 |
| deposit centre | (16, 16) |
| single-deposit seed | `12000` |
| single-deposit horizon | 600 steps |
| low-yield control | same seed/geometry, horizon 300, harvest yield 0.05 |
| no-deposit control | 300 steps |
| repeated deposition | 40 deposits, 600 steps |
| multi-source density | 1, 4, 9, 16 sources, spacing 4, 400 steps |
| boundary | corner (1,1) vs centre, 300 steps |
| superposition | sources (12,16) and (20,16), 50 steps |
| same-cell interference | 1 vs 2 deposits, 50 steps |
| repeated sweep | k = 1, 2, 4, 8, 16, 32; +300-step tail |
| environment-coupled | both agents HARVEST 60 steps then REST, horizon 400; Tier 1 all models, Tier 2 C only |

### Stage 2

| item | value |
|---|---|
| grid | 32 × 32 |
| horizon | 800 steps |
| scenarios | `open_uniform`, `center_patch`, `adjacent_start` |
| starts | open/center: (8,16),(24,16); adjacent: (15,16),(17,16) |
| seeds | `12101`, `12102` |
| blocks | 3 scenarios × 2 seeds = **N = 6** |
| policies | `harvest_in_place`, `harvest_rest_cycle`, `resource_forager`, `substrate_ascent`, `trace_follow_rest` |
| observation modes | `native` and capacity-controlled (`cc`, 32-D) |
| Tier 1 | A1, A2, B, C, D |
| Tier 2 | C only |
| main episodes | 300 Tier-1 + 60 Tier-2 = **360**, 0 failures |
| attribution replays | 30 Tier-1 + 12 Tier-2 = **42** fixed-action arms |
| experiment record | one JSON per main episode under `results/stage2/runs/` |

### Stage 3

| item | value |
|---|---|
| seed | `12500` |
| fixed-action episode length | 12 steps |
| checks | 170 |
| training updates | 0 |
| PPO module | `UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py` |

---

## 3. Stage 1 — substrate characterization

Full report: `reports/STAGE1_SUBSTRATE_CHARACTERIZATION_REPORT.md`  
Headline JSON: `results/stage1/STAGE1_SUBSTRATE_CHARACTERIZATION.json`  
Raw records: `results/stage1/raw/`  
Figures: `plots/stage1/`

### 3.1 Measured single-deposit behaviour

| model | channel | peak half-life | centre→1% | log-decay/step | residual mass fraction | final mass |
|---|---|---:|---:|---:|---:|---:|
| A1 | pheromone | 1 | 17 | -0.0573 | 4.53e-14 | 4.53e-14 |
| A2 | pheromone | 1 | 17 | -0.0573 | 4.53e-14 | 4.53e-14 |
| B | T_plus | 1 | 17 | -0.0573 | 4.53e-14 | 4.53e-14 |
| B | T_minus | 1 | 17 | -0.0573 | 4.53e-14 | 4.53e-14 |
| C | activation | 11 | 115 | -0.0200 | 1.17e-4 | 1.03e-6 |
| C | memory | — | — | — | — | 0 |
| C | fieldDepth | — | — | +0.000274 | — | 9.41e-4 |
| C | baseline | — | — | -0.00062 | — | 3.27e-3 |
| C | structuralResistance | — | — | ~0 | 1.0 | 512 (uniform 0.5) |
| D | — | — | — | — | — | no state |

The conventional fields decay rapidly and almost completely by 600 steps. UTD activation decays roughly three times more slowly; depth and baseline grow rather than decay. `memory` is exactly zero after one deposit because its formation is threshold-gated—this is a measured gate, not a missing channel.

### 3.2 Spatial spread, superposition, and interference

- Conventional radius grows to ~12.7 cells at t=400; UTD activation radius is ~4.6 cells, fieldDepth ~1.87, baseline ~1.35. UTD `structuralResistance` is a spatially uniform background; its radius reflects the grid, not a localized deposit.
- One-step separated deposition superposes **exactly** for every conventional channel and every UTD channel (relative residual 0). UTD is linear for a single simultaneous injection.
- Same-cell double deposition is exactly 2× for A1/A2/B, and near 2× for UTD activation/fieldDepth. UTD `baseline` is strongly nonlinear (peak ratio **3.54** at t=50). Nonlinearity appears under repeated injection, not under one-step superposition.
- Corner and centre final masses match for every channel in all models (ratio 1).

### 3.3 Density, repeated deposition, and environment coupling

- A1/A2/B impulse mass scales linearly over 1/4/9/16 simultaneous sources.
- UTD activation mass scales sublinearly at this resolution; baseline and depth grow nonlinearly. `memory` remains zero at the moment of deposition through k=32, but a nonzero memory tail appears after 300 further steps for k=16 and k=32.
- With the scripted two-agent HARVEST-then-REST episode, all Tier-1 models ended with mean resource 100 and common reward 10 per agent. UTD ended with memory mass 0.103; A1/A2/B ended with pheromone mass 1.02e-6. Tier 2 C ended with the same memory 0.103 but a slightly lower UTD-native reward (9.9956 vs 10).
- Numerical stability: no NaN/Inf, no negative values, all bounded. 0 failures.

Stage 1 therefore establishes a real mechanism contrast—UTD is not a scalar pheromone—but does not by itself establish any coordination advantage.

---

## 4. Stage 2 — fixed-policy comparison

Full report: `reports/STAGE2_FIXED_POLICY_COMPARISON_REPORT.md`  
Results JSON: `results/stage2/STAGE2_FIXED_POLICY_RESULTS.json`  
Episode records: `results/stage2/runs/`  
Figures: `plots/stage2/`

### 4.1 Execution integrity

- 360/360 main episodes completed; **0 failures**.
- 42/42 attribution replay arms completed.
- Policy-invariance control passes exactly: `harvest_in_place`, `harvest_rest_cycle`, and `resource_forager` never read the substrate; their Tier-1 reward totals match the D control with max absolute delta **0.0** in every block/mode.
- Frozen sources unchanged.

### 4.2 Tier 1 — common reward

Mean total reward for both agents over the six blocks. Native and CC are identical, so each cell is shown once.

| model | harvest_in_place | harvest_rest_cycle | resource_forager | substrate_ascent | trace_follow_rest |
|---|---:|---:|---:|---:|---:|
| A1 | 133.32 | 79.45 | 95.89 | 16.00 | 45.32 |
| A2 | 133.32 | 79.45 | 95.89 | 16.00 | 45.32 |
| B | 133.32 | 79.45 | 95.89 | 16.00 | 45.32 |
| C | 133.32 | 79.45 | 95.89 | 16.00 | 45.32 |
| D | 133.32 | 79.45 | 95.89 | 133.32 | 45.32 |

**UTD vs conventional backends.** C vs A1/A2/B is an exact tie in all 30 policy × mode cells (mean Δ = 0, min = 0, max = 0). The direct pairwise summary has 10/10 “mixed” cells for each of A1-vs-C, A2-vs-C and B-vs-C only because the zero-difference cells are not counted as a strict advantage; every cell is in fact exactly zero.

**UTD vs no substrate.** C vs D is tied in 8/10 cells. The two non-tied cells are `substrate_ascent` in native and CC: C = 16.00, D = 133.32, mean Δ = **-117.32** (range -160.00 to -31.96). A1, A2 and B show the identical deficit. The cause is visible in the behaviour: at zero initial signal, `substrate_ascent` does not bootstrap a deposit, so all substrate backends enter REST and stay there; D falls through to HARVEST. This is a policy/bootstrap artefact shared by all substrates, not evidence about UTD.

**Behavioural differences without reward differences.** The reward equality is not behavioural identity:

- `trace_follow_rest`: A1/A2 rested near the other agent's trace (mean 96.67 REST steps within 1 cell; co-location 0.48), B exposed no net signal (`access = 0`), and C rested on its own trace (`access = 0.947`, rest fraction 0.75).
- `harvest_in_place`: access was 1.0 for A1/A2, 0.95 for C, 0 for B and D; reward was nevertheless identical.
- The common reward is therefore insensitive to these behavioural differences in this design.

### 4.3 Observation-mode comparison

All 30 native-vs-CC paired cells have mean, min and max delta **0.0**. This holds for every Tier-1 model/policy and for C in Tier 2. Under these deterministic policies, the observation representation did not change reward.

### 4.4 Tier 2 — UTD-native (C only, separate)

Mean total reward over the six blocks; native and CC are identical.

| policy | reward total | reward agent 1 | harvest total | access fraction |
|---|---:|---:|---:|---:|
| harvest_in_place | 130.57 | 65.28 | 114.58 | 0.947 |
| harvest_rest_cycle | 78.07 | 39.04 | 62.09 | 0.947 |
| resource_forager | 91.25 | 47.59 | 75.25 | 0.124 |
| substrate_ascent | 16.00 | 8.00 | 0.00 | 0.000 |
| trace_follow_rest | 143.85 | 71.92 | 28.85 | 0.947 |

Reward decomposition for `trace_follow_rest` (per agent): harvest 14.42, recovery **49.51**, degradation -0.00448, survival 8.00. The high Tier-2 total is mostly the UTD-native recovery term.

### 4.5 Attribution replay (Tier 2, `trace_follow_rest`, CC)

| arm | mean Δ receiver reward | min | max |
|---|---:|---:|---:|
| other agent's deposits suppressed (agent 0) | **+0.104** | 2.95e-8 | 0.312 |
| receiver's own deposits suppressed (agent 1) | **+49.26** | — | — |

In Tier 1 the common reward is substrate-independent, so all attribution deltas are exactly 0. The Tier-2 result shows that the policy's UTD-native reward is almost entirely self-generated. This is a self-conditioning effect; it is **not** evidence that another agent's trace helps.

### 4.6 What Stage 2 does and does not show

- It shows that, under this pre-registered fixed-policy set, **UTD has no measurable common-reward advantage or disadvantage relative to A1/A2/B, in either observation mode**.
- It shows that the **no-substrate control differs only through a policy that fails to bootstrap on substrate**; this is not a substrate quality difference.
- It shows that UTD-native reward under `trace_follow_rest` is dominated by self-recovery, with negligible other-agent contribution.
- It does **not** show that the substrates are equivalent for learning. The policy set did not produce a substrate-sensitive payoff difference, so it cannot rank the backends. A future pre-registered policy set with forced initial exploration and explicit trace-following would be needed to test that question.

---

## 5. Stage 3 — PPO readiness (no training)

Full report: `reports/STAGE3_PPO_READINESS_REPORT.md`  
JSON/check log: `results/stage3/STAGE3_PPO_READINESS.json`, `logs/stage3_test_log.txt`

**Result: 170 checks, 158 passed, 12 blocking failures, 0 training updates.**

### 5.1 Compatibility summary

| model | tier | mode | obs dim | episode/reproducibility | PPO forward | checkpoint save API | direct weight round-trip | checkpoint load API |
|---|---|---|---:|---|---|---|---|---|
| A1, A2 | common | native | 12 | pass | **fail** | not reached | not reached | not reached |
| B | common | native | 17 | pass | **fail** | not reached | not reached | not reached |
| D | common | native | 7 | pass | **fail** | not reached | not reached | not reached |
| C | common | native | 32 | pass | pass | **fail** | pass | pass |
| A1, A2, B, C, D | common | cc | 32 | pass | pass | **fail** | pass | pass |
| C | utd_native | native/cc | 32 | pass | pass | **fail** | pass | pass |

### 5.2 Blockers

1. **PPO input projection is wrong below 32-D.** `PPODiscreteActor` and `PPOCritic` construct `nn.Linear(32, observation_dim)` when `observation_dim < 32`. That expects a 32-feature input, but native A1/A2/B/D observations are 12/12/17/7-D. The forward pass raises a matrix-shape error. Native C is 32-D and works.
2. **`PPOAgent.save_checkpoint` is broken.** It references an undefined local name `buffer` while assembling the checkpoint config and raises `NameError` before writing. The load path, direct state-dict round-trip, optimizer state loading, and rollout buffer all work.

No production file was edited to fix these. The readiness conclusion is that **the 32-D capacity-controlled path is usable for a future campaign after the checkpoint-save fix**, while native low-dimensional observations need padding/adaptation or a corrected projection. No training was attempted, so learnability and sample efficiency remain untested.

---

## 6. Tests, verification, and evidence

| item | result |
|---|---|
| Existing validated comparative suite | **75/75 checks passed**, 668.91 s (`results/cstig_test_results.json`) |
| Stage 1 failures | **0** |
| Stage 2 failures | **0** (360 main + 42 replay arms) |
| Stage 3 checks | **158 passed / 12 blocked** |
| PPO training updates | **0** |
| Frozen-source verification | true in Stages 1, 2 and 3 |
| Production tracked-file changes | none (`git status` shows only untracked research directories) |
| Commits/pushes | none |

Frozen-source hashes were re-checked and match the prior validated values, including:

- faithful MARL env `e06d3878…3773`
- Java faithful substrate `52bacdac…a9a5`
- accelerated substrate `3a6033ec…ad13`
- `ma_env` `334dfd09…ead5`
- Phase-8 Stage-3 env `6bb4f5f1…aca7`

Complete hashes for every artifact are in `PHASE12A_EVIDENCE_MANIFEST.json` and the human-readable `PHASE12A_EVIDENCE_MANIFEST.md`.

---

## 7. Incompleteness and limitations

1. **No learning result.** No PPO training, no campaign, no sample-efficiency or coordination claim.
2. **Stage 2 reward insensitivity.** The five pre-registered deterministic policies did not create a substrate-sensitive common-reward difference. This limits Stage 2 to a null comparative result, not evidence of equivalence under learning.
3. **Small, deterministic design.** N = 6 fixed blocks (3 scenarios × 2 seeds), two seeds only. Sign-flip values are descriptive, not population inference.
4. **Tier 2 is C-only.** No Tier-2 comparison to A/B/D is possible or claimed.
5. **Attribution is one policy.** Suppression replays use `trace_follow_rest` in CC; they do not cover every policy.
6. **Stage 3 is an interface audit.** Native low-dimensional PPO compatibility and checkpoint saving are blocked; no training was run to test workarounds.
7. **Stage 1 memory.** Single-deposit memory is zero by threshold; the evidence for memory formation comes from repeated deposition, not the single-deposit horizon.

---

## 8. Confirmations

- New outputs are confined to `comparative_stigmergy/phase12a_execution/`.
- Production UTD physics, rewards, regeneration, coefficients, frozen sources, and validated adapters were **not modified**.
- **No PPO training occurred**: zero optimizer updates, zero learned policies.
- **No commits or pushes were made.**
- No packages were installed; no Minecraft process was launched; no unrelated directory was modified.

---

## 9. Artifact index

- Stage 1: `reports/STAGE1_SUBSTRATE_CHARACTERIZATION_REPORT.md`, `results/stage1/`, `plots/stage1/`
- Stage 2: `reports/STAGE2_FIXED_POLICY_COMPARISON_REPORT.md`, `results/stage2/`, `plots/stage2/`
- Stage 3: `reports/STAGE3_PPO_READINESS_REPORT.md`, `results/stage3/`
- Evidence: `PHASE12A_EVIDENCE_MANIFEST.json`, `PHASE12A_EVIDENCE_MANIFEST.md`
- Execution notes: `README.md`, `logs/`
