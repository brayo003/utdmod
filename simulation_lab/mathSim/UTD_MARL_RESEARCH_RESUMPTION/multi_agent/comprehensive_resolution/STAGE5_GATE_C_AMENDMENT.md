# Stage 5 Gate C Amendment

**Artifact:** `STAGE5_GATE_C_AMENDMENT`  
**Version:** `1.0`  
**Date:** 2026-12-23  
**Status:** `REGISTERED_BEFORE_LEARNED_RECEIVER_TRAINING`  
**Classification:** Versioned pre-training amendment; original criteria preserved in the historical record.

## 1. Preserved original registration

The original Gate C text (`GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md` §5.1, §7) remains intact and
unmodified:

- Learned receiver reaches at least 50% of scripted-oracle return (156.22, threshold 78.11) in at
  least four independent training seeds.
- Unit of analysis is the independent training seed.
- Multiplicity: fixed-sequence ≤3 ordered primaries at α=0.05 or ≥8 independent training seeds.
- Practical effect margin ≥10% of the matched harvest-only baseline where applicable.
- The scripted OD-LGS controller already achieved the 156.22 return in Stage 4, but it is scripted
  and not a learned policy; its Stage 4 units are not independent training seeds.

The original total-return criterion is **retained and separately reported** in Stage 5. It is not
presented as evidence of novel learned behavior.

## 2. Why an amendment is required

1. The primary scientific question is whether an independently trained receiver can learn a
   capability beyond the scripted OD-LGS baseline. OD-LGS already earns recovery return equal to
   the original oracle and never harvests (harvest reward 0 in all 768 Stage 4 raw episodes).
2. The original scripted oracle earns zero harvest reward and therefore cannot be a denominator
   for the harvest endpoint.
3. The original practical margin (10% of matched harvest-only baseline) is zero/undefined for the
   scripted Stage 4 harvest baseline.
4. The original operational count rule (≥4 seeds) cannot simultaneously satisfy a one-sided
   binomial test at α=0.05 for N=4 (4/4 p=0.0625).

## 3. Amended Stage 5 primary endpoint and success criterion

**Primary scientific endpoint:** learned receiver **harvest reward** (sum of `reward_resource *
yield` from receiver HARVEST actions) over the 800-step receiver horizon, evaluated as each
training seed's mean across the frozen C1..C8 distance-6 configurations.

**Matched harvest reference and practical margin (versioned amendment S5-A1):**

- New reference oracle: `STAGE5_HARVEST_ORACLE_V1` — privileged navigation to the target using
  target coordinates, then HARVEST at the target for k=250 receiver actions, then REST. The k=250
  schedule was selected pre-training by the registered calibration rule on C1..C8 distance 6.
- Reference harvest reward: `25.000` per episode (mean across C1..C8 distance 6).
- Practical margin: `M_H = 0.10 × 25.000 = 2.500` harvest reward per episode.
- A training seed qualifies if its mean harvest reward across C1..C8 distance 6 is `≥ 2.500`
  (which also requires positive harvest reward).

**Operational Gate C Stage 5 criterion (versioned amendment S5-A2):**

- Use **N = 8 independent training seeds** per condition: `951001..951008`.
- Primary condition: **A_H1** (learned PPO receiver, UTD RAW observation, H=1).
- Gate C (amended primary) passes iff **at least 7 of 8 seeds qualify** (`≥2.500` harvest reward
  each) AND the one-sided exact binomial test against H0: p=0.5 rejects at α=0.05:
  `P(X≥7 | n=8, p=0.5) = 0.03515625` (8/8 p=0.00390625). This is the consistent binomial
  procedure; 4/4 p=0.0625 is recorded as historically insufficient for a binomial test.
- The historical total-return operational criterion (per-seed mean total return ≥78.11 in ≥4/8
  seeds) is reported separately and does not substitute for the harvest primary criterion.

**Required interpretation constraint:** meeting the harvest primary endpoint alone does not prove
trace-specific exploitation, because harvest reward can also be earned away from the target.
Therefore Stage 5 reports harvest-at-target, harvest-away-from-target, recovery, discovery,
total return, degradation, survival, and all controls separately, and claim classification uses
those measurements. No claim of UTD superiority is made without the scalar comparison B_H1.

## 4. Statistical procedure (versioned amendment S5-A3)

- **Unit:** independent training seed; each seed's outcome is the mean across C1..C8 distance-6
  deterministic evaluation episodes. Episodes/configurations within a seed are not independent
  seeds.
- **Training/evaluation separation:** training seeds `951001..951008`; evaluation uses frozen
  configurations and deterministic policy actions; F_H5 temporal-shuffle evaluation uses a
  separate evaluation RNG seed (`970000 + config_index`). Evaluation data are never used for
  training or tuning.
- **Ordered primary comparisons (fixed-sequence gatekeeping, one-sided α=0.05, stop at first
  failure):**
  1. **P1 (primary harvest):** A_H1 qualifies in ≥7/8 seeds at practical threshold 2.500; exact
     one-sided binomial p ≤0.05.
  2. **P2 (retention):** A_H5 harvest reward > F_H5 temporal-shuffled harvest reward; paired exact
     sign-flip permutation test on 8 seed-level paired differences (all 2^8 sign patterns).
  3. **P3 (UTD vs scalar):** A_H1 harvest reward > B_H1 scalar harvest reward; paired exact
     sign-flip permutation test on 8 paired seed-level differences.
- **Secondary comparisons:** A_H3 vs A_H1, A_H5 vs A_H1, A_H1 vs C_H1, A_H1 vs E_H1, C_H5 vs C_H1,
  and secondary endpoints (total return, recovery, discovery rate, harvest frequency, harvest at
  target, harvest away from target, degradation, survival, temporal-history benefit, substrate
  dependence). Paired exact sign-flip tests with Holm correction within the secondary family;
  reported as secondary/exploratory.
- **Effect size:** absolute mean/median paired difference, relative difference with zero-denominator
  handling, standardized paired difference `d_z = mean(diff)/sd(diff)` (Hedges-corrected where
  defined).
- **Confidence intervals:** percentile bootstrap 95% CI (10,000 resamples, RNG seed 20261223) for
  means and paired differences; Wilson 95% intervals for discovery/qualification proportions.
- **Missing/failed runs:** retained in records with failure reasons; never silently excluded.

## 5. Other versioned pre-training amendments

- **S5-A4 (history conditions):** Authorized H=1, H=3, H=5 feedforward history-window
  architecture with identical training budgets/evaluation protocol; genuine history,
  temporal-shuffle control F_H5, and BLIND position-history control C_H5 included. No GRU is
  introduced.
- **S5-A5 (conditions):** Conditions A_H1/A_H3/A_H5, B_H1, C_H1/C_H5, E_H1, F_H5 as registered
  in the Stage 5 execution manifest. Condition D remains the frozen Stage 4 OD-LGS baseline and
  is not rerun.
- **S5-A6 (spatial scramble):** Condition E applies the frozen permutation `(2,0,4,1,3)` to all
  five UTD substrate fields across the five local blocks, preserving field marginals, resource
  values, and normalised position while destroying spatial correspondence.
- **S5-A7 (oracle):** `STAGE5_HARVEST_ORACLE_V1` registered as the harvest-capable oracle
  reference; original Stage 4 `PRIVILEGED_TARGET_ORACLE` preserved with denominator 156.22.
- **S5-A8 (training budget):** 24 receiver-horizon episodes per seed (three cycles over C1..C8
  with distance schedule 6/3/6 and seed-permuted configuration order), 800-step horizon per
  episode, PPO hyperparameters fixed in the Stage 5 execution manifest. Pilot runs, if any, are
  exploratory and excluded from confirmatory evaluation.
- **S5-A9 (Gate C operational interpretation):** Gate C is applied as the pre-registered
  operational + exact-binomial procedure above; no post-outcome threshold or endpoint changes
  are permitted.
