# Stage 5 Corrected Audit

**Date:** 2026-12-23  
**Branch:** `defect-correction-baseline`  
**HEAD:** `7042bcdf4c9e490ac86000a6863cc9737349d78e`  
**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`  
**Status:** Corrected audit and specification closure; Stage 3 and Stage 4 artifacts preserved unchanged.

This document corrects the Stage 5 pre-implementation audit and the Stage 5 correction audit
against the actual repository, source code, raw Stage 4 data, and executed Stage 5 pre-training
calibration. It is the authoritative audit record for the executed Stage 5 work.

## 1. Repository and integrity state

- Branch: `defect-correction-baseline`.
- HEAD at Stage 5 start: `7042bcdf4c9e490ac86000a6863cc9737349d78e`.
- Working tree at start: no tracked modifications; two untracked Stage 5 audit documents.
- Existing Stage 3 and Stage 4 evidence, raw data, manifests, reports, and source files are
  preserved unchanged. New Stage 5 artifacts are confined to new `stage5/`, `scripts/stage5_*.py`,
  `manifests/stage5_*`, `results/stage5_*`, and Stage 5 report/amendment/audit files.
- Available dependencies: Python 3.10, NumPy, PyTorch, SciPy, Numba, Gymnasium; 4 CPU cores,
  approximately 1 GB available RAM at execution start. Production environment runs the frozen
  accelerated `AccelGrid` backend single-threaded (`~7 ms/step`, 800-step receiver horizon
  `~5.6 s/episode`).

## 2. Corrected Stage 4 experimental-unit interpretation

- `C1..C8` are eight frozen target/direction/park configurations (RG-2 targets and parks).
  They are environmental configurations, not independent training seeds.
- Stage 4 has 8 configurations × 4 controller seeds = 32 units per distance per arm. Within an
  arm, the 4 controller seeds are independent environment replications differing only in the
  scripted controller RNG seed; they share deterministic IC-0, the same sender schedule, same
  horizon, same target/park geometry, and the same scripted OD-LGS rule. They are **not**
  independently trained policy seeds.
- Under the registered protocol, an independent training seed is one independently initialized
  and trained policy run. Episodes, steps, cells, or evaluation configurations from one trained
  policy are repeated measurements, not independent training seeds.
- Stage 4 units legitimately support paired configuration/controller-seed comparisons of
  scripted controllers (for example Gate B discovery rates with Wilson intervals and paired
  exact tests). They cannot be transferred to claims about independently trained policies,
  learned-policy Gate C training-seed counts, or policy-level statistical inference.
- Preserved conclusion: the scripted OD-LGS controller achieves the reported recovery reward
  (mean total 156.22, recovery 148.22, survival 8.00, harvest 0.00; 32/32 discovery at distance 6
  for RAW/M_ONLY/B_ONLY). It does **not** literally pass the learned-policy Gate C requirement
  because it was never learned.

## 3. Oracle implementation reconciliation

The Stage 4 `PRIVILEGED_TARGET_ORACLE` path in `preflight/stage4_runner.py` was traced directly:

- Before receiver release (global steps 1..400, 0-based t=0..399), the receiver is forced to REST.
- At global step 401 (`t=400`) the receiver first acts. If its position differs from the target,
  it uses `_step_towards(pre_pos_r, target)` (axis-first movement, x then y); once at the target
  it chooses REST. It never chooses HARVEST.
- The reported discovery horizon step 85 is the first horizon step at which the receiver occupies
  the target **and** the target post-step state is usable (`A < 0.01 AND M > 0.1`). The target
  becomes usable at global step 485 (horizon step 85); it is not the navigation arrival step
  (which is 6 steps from start distance 6). The truncated audit snippet showing
  `a_receiver = REST` omitted the preceding navigation branch; the actual execution path moves
  toward the target.
- The 156.22 mean total return is correctly attributed to the privileged oracle and is comparable
  to Stage 4 RAW/M_ONLY/B_ONLY/SCALAR_RAW controllers under identical horizon, sender schedule,
  reward, and configurations. The Stage 5 snapshot-based reproduction of the rest-only oracle
  gives mean total `156.222848`, matching the Stage 4 value `156.22`.

## 4. Stage 5 endpoint separation

The following endpoints are kept separate and are not collapsed into a single score:

1. **Total return** — sum of receiver reward under the existing production reward function.
2. **Recovery return** — reward from the existing recovery eligibility condition
   (`A < 0.01 AND M > 0.1` at the receiver's post-step cell).
3. **Harvest return** — reward from HARVEST actions (primary Stage 5 endpoint), decomposed into
   harvest at target and harvest away from target.
4. **Discovery** — receiver occupies the target cell on a post-step within the 800-step receiver
   horizon while the target is usable (`A < 0.01 AND M > 0.1`).
5. **Retention** — whether temporal history beyond the current observation contributes to
   subsequent behavior, tested with genuine history H=1/3/5, temporal shuffle F_H5, and
   position-history BLIND controls C_H1/C_H5.
6. **Substrate dependence** — whether learned performance depends on spatial/temporal structure
   of the UTD substrate, tested with spatially scrambled UTD E_H1, BLIND C_H1/C_H5, scalar
   stigmergy B_H1, and temporal shuffle F_H5.

## 5. Harvest-capable oracle calibration

A new versioned privileged reference oracle, `STAGE5_HARVEST_ORACLE_V1`, was calibrated before
receiver training on C1..C8 at distance 6 using the frozen pre-horizon snapshot. It has explicit
privileges: target coordinates for navigation, target state/resource for candidate schedules,
and horizon step. The original Stage 4 oracle and its 156.22 denominator remain preserved.

Calibration candidate grid included rest-only, continuous harvest, harvest-then-rest for
k ∈ {50,100,150,200,225,250,275,300,350,400,500,600} HARVEST actions at target, periodic
schedules (period 2/3/5/10, width 1), resource-threshold schedules (10/20/40/60), and
activation-threshold schedules (0.005/0.01/0.02). Selection rule (pre-registered): among
candidates with positive mean harvest reward, maximize mean total receiver reward; tie-break
smaller harvest steps then name.

Selected oracle: **navigate to target using privileged coordinates, HARVEST at the target for
k = 250 receiver actions, then REST for the rest of the 800-step horizon.**

Calibration results across C1..C8 distance 6:

| Oracle schedule | Mean total | Mean harvest | Mean recovery | Mean harvest steps |
|---|---:|---:|---:|---:|
| Original rest-only (Stage 4 oracle check) | 156.223 | 0.000 | 148.223 | 0 |
| Continuous HARVEST at target | 85.431 | 77.432 | 0.000 | 794 |
| **Selected harvest-then-rest k=250** | **196.470** | **25.000** | **163.470** | **250** |

Continuous HARVEST maximizes harvest reward alone but destroys recovery reward; intermittent
harvest-then-rest k=250 maximizes total reward with positive harvest reward under the existing
reward and dynamics. Full candidate grid and per-configuration records are in
`results/stage5_oracle/stage5_oracle_calibration.json`; selected oracle traces, substrate
changes, resource depletion, degradation, and env-seed variability are in
`results/stage5_oracle/stage5_harvest_oracle_reference.json`.

## 6. Practical-effect margin resolution

The original Gate A/B text defines a practical margin of 10% of a matched harvest-only baseline
"where applicable". For the Stage 5 harvest endpoint, the scripted Stage 4 arms all earn zero
harvest reward, so treating that as the baseline gives a zero/undefined margin. This is resolved
by a versioned pre-training amendment (`STAGE5_GATE_C_AMENDMENT.md`): the matched harvest
reference is the nonzero reproducible harvest reward of `STAGE5_HARVEST_ORACLE_V1` over the same
frozen C1..C8 distance-6 protocol, and the practical margin is 10% of that reference:

- Reference harvest reward: `25.000`.
- Practical margin: `0.10 × 25.000 = 2.500` harvest reward per episode.
- The original registered criterion is preserved in the historical record; it is not rewritten.

## 7. Gate C statistical specification closure

The original Gate C wording mixes an operational count rule (≥50% of oracle return in ≥4
independent training seeds) with a possible binomial significance test. The previously computed
one-sided binomial values are respected: 4/4 p=0.0625; 5/5 p=0.03125; 7/8 p=0.03515625;
8/8 p=0.00390625. A binomial test cannot be applied to 4/4 at α=0.05 without contradiction.

Stage 5 registers a consistent pre-training procedure using **N = 8 independent training seeds**
per condition (`951001..951008`):

- **Historical total-return criterion (reported separately, preserved):** per-seed mean total
  return ≥ 78.11 (50% of 156.22) in ≥4 of 8 seeds. This is an operational criterion only; it is
  not presented as proof of novel learned behavior.
- **Primary Stage 5 endpoint:** learned receiver harvest reward (seed-level mean across C1..C8
  distance 6). Success requires a seed to meet the practical threshold `≥ 2.500` harvest reward
  per episode. Operational gate: ≥7 of 8 qualifying seeds AND one-sided exact binomial test
  against H0: p=0.5 at α=0.05 (`P(X≥7 | n=8, p=0.5) = 0.03515625`).
- **Fixed-sequence ordered primary comparisons at α=0.05 (one-sided), stop at first failure:**
  1. P1: Condition A_H1 harvest reward meets practical threshold in ≥7/8 seeds (exact binomial).
  2. P2: Retention — A_H5 harvest reward > F_H5 temporal-shuffled control (paired exact sign-flip
     permutation test on 8 seed-level paired differences).
  3. P3: UTD vs scalar — A_H1 harvest reward > B_H1 scalar control (paired exact sign-flip test).
- Secondary comparisons (A_H3/A_H5 vs A_H1, A_H1 vs C_H1/E_H1, recovery, discovery, total return,
  harvest at target, etc.) use paired exact sign-flip tests with Holm correction within the
  secondary family and are clearly labeled secondary/exploratory.
- Effect sizes: absolute and relative paired differences, standardized paired difference
  `d_z = mean(diff)/sd(diff)` with Hedges correction where defined. Confidence intervals:
  percentile bootstrap 95% CI (10,000 resamples, seed 20261223) for seed-level means/differences;
  Wilson 95% intervals for proportions; exact sign-flip p-values reported alongside.
- Missing/failed seeds are reported and never silently dropped.

## 8. Conditions and controls

| ID | Receiver | Substrate / observation | History | Purpose |
|---|---|---|---|---|
| A_H1 | Learned PPO | UTD RAW (32-dim) | H=1 | Primary learned receiver |
| A_H3 | Learned PPO | UTD RAW | H=3 | Short history comparison |
| A_H5 | Learned PPO | UTD RAW | H=5 | Extended history comparison |
| B_H1 | Learned PPO | Scalar RAW (12-dim padded to 32 with zeros; frozen scalar params) | H=1 | UTD vs scalar stigmergy |
| C_H1 | Learned PPO | UTD BLIND (substrate fields zero; resource/position retained) | H=1 | Substrate-independent control |
| C_H5 | Learned PPO | UTD BLIND | H=5 | Position/history control |
| E_H1 | Learned PPO | UTD spatially scrambled RAW (frozen permutation applied to all five substrate fields across the five local blocks) | H=1 | Spatial substrate dependence |
| F_H5 | Learned PPO | UTD RAW with temporal order of the authorized H=5 history buffer randomly permuted each decision | H=5 shuffled | Temporal-history dependence |

Condition D (frozen OD-LGS UTD RAW) is the preserved Stage 4 baseline and is not rerun.
Condition E preserves each substrate field's marginal distribution across the five local cells,
resource values, and normalised position, while destroying spatial correspondence. Condition F
preserves the marginal distribution/multiset of the H=5 observation buffer and never includes
future observations.

## 9. Implementation and leakage validation

The independent receiver is implemented in `stage5/receiver.py` using the existing
`PPODiscreteActor`, `PPOCritic`, `PPOAgent`, and `RolloutBuffer` read-only, with separate actor
and critic parameters/optimizers, six discrete actions, per-feature running normalization saved
in checkpoints, reproducible seeds, and no shared parameters across conditions. Observations are
constructed only from the authorized receiver observation interface; no target coordinates,
sender internal state, privileged oracle information, future observations, or evaluation labels
enter the policy input. Automated leakage/observation tests are in `stage5/leakage_tests.py` and
were executed before training (`results/stage5_leakage_tests.json`: 68/68 passed). Training is
blocked if any test fails.

## 10. Remaining limitations disclosed

- The learned receiver is trained on receiver total reward under the existing environment reward
  function; harvest reward is evaluated as the primary scientific endpoint. A policy could earn
  harvest reward away from the target, so harvest-at-target and recovery are reported separately
  and trace-specific exploitation claims require them.
- Condition C retains authorized resource and position channels; resource depletion at the
  target is a known potential proxy signal and is monitored in evaluation records.
- The scalar comparator has one scalar field P in place of five UTD substrate fields and is
  zero-padded to the same 32-dim per-frame input for architectural comparability; information
  content is not identical by design and this mismatch is disclosed.
- Training compute is constrained (4 CPU, ~1 GB RAM); training budget is fixed before training
  at 24 episodes per seed and is not tuned on evaluation episodes.
