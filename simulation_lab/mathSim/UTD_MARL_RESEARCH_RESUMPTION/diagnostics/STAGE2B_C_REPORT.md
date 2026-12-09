# Stage 2b-C — Reliable PPO Completion: result

**Status: NO EVIDENCE (valid opportunity, registered L1–L5 not met).**
This is a completed, valid experiment — not an execution failure. Frozen sources untouched
(`java_faithful_substrate.py` `52bacdac…`, `faithful_marl_env.py` `e06d3878…`); no Git
operations; no coefficient, hyperparameter, threshold, seed, or episode-count change. All 12
new runs completed and are preserved; no seed was rerun or excluded. Stage 2b-B records were not
touched or combined with this dataset.

Artifacts: `stage2b_c_ppo.py`, `stage2b_c_runs/{seed}_{arm}.json` (12 atomic files),
`stage2b_c_block{0,1,2}.json`, `stage2b_c_ppo_validation.json`, `stage2b_c_ppo.json`, this report.

---

## 1. Execution accounting (new methodology, same science)

| block | seed | arms | workers | wall | gate ≤420 s | result |
|---|---|---|---|---|---|---|
| 1 | 0 | A,B,C,D | 4 | **265.6 s** | **PASS** | 4/4 completed |
| 2 | 1 | A,B,C,D | 4 | **269.9 s** | **PASS** | 4/4 completed |
| 3 | 2 | A,B,C,D | 4 | **266.9 s** | **PASS** | 4/4 completed |

- Each block was a **separate process/session** with a 580 s internal deadline and the 600 s
  absolute ceiling; no session exceeded **269.9 s**.
- **12/12 runs completed. 0 partial, 0 skipped, 0 errors.**
- Total compute across the three sessions: 802.3 s; maximum single session: 269.9 s.
- The 4-run block wall (~266–270 s) matches the measured four-worker contention model
  (Stage 2b-B: ~215–240 s per run under load) and confirms the single-worker extrapolation was
  the sole cause of the 2b-B overrun. The 420 s gate had ~150 s of margin.

## 2. Validation and integrity

Pre-PPO harness validation **passed** before block 1 (before any PPO):

- initial physical state identical across A/B/C/D (`3956ae7bbfd35b6a` at the same start);
- actor-init hash identical across arms within seed and reproducible per seed / different across
  seeds;
- action-invariant physics confirmed; **zero HARVEST actions**;
- A substrate fields zero; D memory fields zero; C sham marginals exact.

Campaign-wide controls (all true):

| control | result |
|---|---|
| all 12 runs present/completed | **true** |
| all three block gates passed | **true** |
| snapshot hash identical (parent + all 12) | `5889ebc7e3ee20b5`, **true** |
| actor-init matched across arms, all 3 seeds | **true** |
| HARVEST actions total | **0** |
| per-run integrity (A-zero, D-zero, C-exact) | **all true** |
| physical divergence across arms | **exactly 0** for seeds 0, 1, 2 (initial + train-final + eval-final) |
| frozen SHA-256 verified before each block | **true** |

Blocks 2–3 re-verified frozen hashes and the snapshot hash before launch, and all run-level
integrity/actor-init/divergence/harvest controls are verified from the recorded data.

## 3. Random-policy baseline (non-PPO, 100 reps/start)

| scope | recovery mean | discovery rate |
|---|---|---|
| eval starts [N,E,S] | 0.3759 | 0.4367 |
| all 8 compass starts | 0.3818 | 0.4925 |

Opportunity remains valid: the patch is reachable, and this composes with the Stage 2b-A
calibration (random 0.54, blind 0.88, scripted 0.97 at D=6, H=800).

## 4. Per-seed evaluation results (all 12 runs)

Recovery is summed recovery reward over 800 greedy eval steps; discovery is fraction of the
three eval starts where the agent entered an arm cell; eligible/patch are mean step counts.

| seed | arm | recovery | discovery | eligible | patch | eval action dist (R,N,S,E,W) | train entropy first→last | weight Δ |
|---|---|---|---|---|---|---|---|---|
| 0 | A | 23.24 | 0.33 | 265.3 | 265.3 | 0.00, 0.65, 0.00, 0.00, 0.35 | 1.507→1.470 | 0.642 |
| 0 | B | **0.00** | **0.00** | 0.0 | 0.0 | 1.00, 0.00, 0.00, 0.00, 0.00 | 1.452→1.391 | 0.542 |
| 0 | C | 0.00 | 0.00 | 0.0 | 0.0 | 1.00, 0.00, 0.00, 0.00, 0.00 | 1.453→1.514 | 0.543 |
| 0 | D | 19.12 | 0.33 | 265.3 | 265.3 | 0.00, 1.00, 0.00, 0.00, 0.00 | 1.452→1.529 | 0.543 |
| 1 | A | 19.12 | 0.33 | 265.3 | 265.3 | 0.00, 1.00, 0.00, 0.00, 0.00 | 1.556→1.452 | 0.321 |
| 1 | B | **19.12** | **0.33** | 265.3 | 265.3 | 0.00, 1.00, 0.00, 0.00, 0.00 | 1.535→1.386 | 0.510 |
| 1 | C | 19.12 | 0.33 | 265.3 | 265.3 | 0.00, 1.00, 0.00, 0.00, 0.00 | 1.536→1.370 | 0.416 |
| 1 | D | 19.12 | 0.33 | 265.3 | 265.3 | 0.00, 1.00, 0.00, 0.00, 0.00 | 1.535→1.279 | 0.536 |
| 2 | A | 0.00 | 0.00 | 0.0 | 0.0 | 1.00, 0.00, 0.00, 0.00, 0.00 | 1.577→1.297 | 0.574 |
| 2 | B | **0.00** | **0.00** | 0.0 | 0.0 | 1.00, 0.00, 0.00, 0.00, 0.00 | 1.515→1.320 | 0.643 |
| 2 | C | 17.63 | 0.33 | 265.3 | 265.3 | 0.00, 0.33, 0.67, 0.00, 0.00 | 1.515→1.488 | 0.660 |
| 2 | D | 0.00 | 0.00 | 0.0 | 0.0 | 1.00, 0.00, 0.00, 0.00, 0.00 | 1.515→1.428 | 0.552 |

B untrained initial-policy baselines: seed 0 = 0.00 (REST), seed 1 = 19.12 (constant N),
seed 2 = 9.56 (mixed, one start reached patch).

### 4.1 Per-start detail (recovery; discovery)

| seed | arm | N (16,10) | E (22,16) | S (16,22) |
|---|---|---|---|---|
| 0 | A | 0.00; no | **69.71; yes** | 0.00; no |
| 0 | B | 0.00; no | 0.00; no | 0.00; no |
| 0 | C | 0.00; no | 0.00; no | 0.00; no |
| 0 | D | 0.00; no | 0.00; no | **57.36; yes** |
| 1 | A | 0.00; no | 0.00; no | **57.36; yes** |
| 1 | B | 0.00; no | 0.00; no | **57.36; yes** |
| 1 | C | 0.00; no | 0.00; no | **57.36; yes** |
| 1 | D | 0.00; no | 0.00; no | **57.36; yes** |
| 2 | A | 0.00; no | 0.00; no | 0.00; no |
| 2 | B | 0.00; no | 0.00; no | 0.00; no |
| 2 | C | **52.90; yes** | 0.00; no | 0.00; no |
| 2 | D | 0.00; no | 0.00; no | 0.00; no |

When a run reaches the patch it parks on an arm cell for ~796/800 steps (the farmer at (16,16)
blocks further motion). Every recovery in this campaign comes from that pattern.

## 5. L1–L5 adjudication (verbatim thresholds)

| criterion | verdict | detail |
|---|---|---|
| **L1 Discovery** (B ≥0.50 in ≥2/3 seeds) | **FAIL** | B discovery 0.00 / 0.33 / 0.00; 0 seeds ≥0.50 |
| **L2 Recovery > A,C,D** (paired, ≥2/3) | **FAIL** | B never exceeds A, C or D in any seed (0/3 for each) |
| **L3 > initial and random baselines** | **FAIL** | B > initial in 0/3; B > random in 1/3 only (seed 1, where B equals its own initial baseline) |
| **L4 Patch occupation > controls and initial** | **FAIL** | B exceeds controls in 0/3; equals but never exceeds its initial baseline |
| **L5 Consistency** (no seed below all controls) | **FAIL** | L2/L3/L4 fail; B ties a control at 0.00 in seeds 0 and 2 and ties all controls in seed 1 |

**Registered label: NO EVIDENCE** (`opportunity valid; registered learning criteria not met`).

Aggregate eval recovery: **B = 6.37** vs A = 14.12, C = 12.25, D = 12.75.
B is below all three controls in aggregate and is never above any control in any seed.

The policy-shift check (TV distance between B's eval and initial action distributions = 0.333,
threshold 0.10) passes numerically, but it is **not** evidence of learning: the shift is toward
degenerate constant-action policies (REST in seeds 0/2, constant N in seed 1), and the seed-1
"success" is exactly the untrained initial policy. This check is only a component of the STRONG
label, which requires L1–L5 to pass first.

## 6. Observed vs statistical vs mechanistic vs untested

**Observed**
- B's greedy evaluation policy is constant REST in seeds 0 and 2 (recovery 0.00) and constant N
  in seed 1 (recovery 19.12, identical to its untrained baseline).
- All positive recoveries come from walking along one cardinal axis into an arm cell and being
  blocked by the farmer, then parking (~796 steps).
- Training recovery in B is near zero and not sustained (seed 0: brief episodes at ep 1/3/10,
  last-3 mean 0.00; seed 1: 0.00 throughout; seed 2: one episode at ep 4, last-3 ≈0.03).

**Statistical**
- No paired seed supports B > A, C or D.
- No seed supports B > its own initial baseline.
- One seed (1) has B above the random baseline, but that seed's B equals its initial policy, so it
  reflects a pre-existing directional bias, not a learned improvement.

**Mechanistic (hypotheses only, not results)**
- The failure is consistent with PPO collapsing to a degenerate constant-action policy under this
  short training budget (16 episodes) and sparse recovery reward; the observed recoveries are
  geometric (axis-aligned approach + farmer blocking), not memory-guided.
- Nothing here indicates whether more training, reward shaping, or a different exploration scheme
  would succeed. Those are untested and out of scope.

**Untested**
- Generalisation to other starts, farmer paths, seeds, or task variants.
- Any positive mechanism claim; Stage 3 mechanism verification cannot be run as designed because
  there is no successful learned behaviour to verify.
- Minecraft parity/functionality; broad UTD, quantum/gravitational, MARL-superiority claims.

## 7. Classification and interpretation boundary

**NO EVIDENCE** — the opportunity was valid and the experiment completed cleanly, but the
registered criteria for learned exploitation of spatially organised UTD memory were not met.
Within this tested scope (D=6, H=800, 16 episodes, this PPO configuration), PPO did not learn to
exploit the memory field better than resource-only, sham, or M-ablation controls.

This is bounded. It does **not** establish general UTD invalidity, universal memory uselessness,
or defeat of any physical claim. It also does not prove that no learning is possible with a
different budget or architecture — that is a separate, newly preregistered question.

## 8. Provenance

- Frozen hashes verified unchanged before every block: `52bacdac…`, `e06d3878…`.
- No Git operations; no frozen-source, coefficient, or hyperparameter modification.
- Atomic per-run writes; 12/12 run files present and parse; 2b-B archive untouched
  (`stage2b_b_ppo.json` still INCONCLUSIVE, 8/12 completed, 12 files present).
- L1–L5 applied verbatim; no threshold change or post-hoc reinterpretation.
