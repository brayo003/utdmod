# Stage 1 — True-field vs Sham (read-only): result and why it is confounded

**Design executed:** one observation-conditioned policy, identical logic in both conditions;
true = actual spatial fields, sham = per-episode marginal-preserving joint cell permutation.
Matched positions, task params, reward, dynamics; no PPO; substrate/reward frozen.
**Regime:** impulse 0.12, harvest_yield 0.1, regen 0.02.
**Runtime:** 85.7 s, 16 paired runs (8 layouts × 2 sham permutations), no skips.
Artifacts: `stage1_true_vs_sham.py`, `stage1_true_vs_sham.json`.

---

## 1. Control: the sham does not touch the environment

An **obs-blind** fixed form-then-rest schedule run under both envs produced
**byte-identical** return and recovery (`Δ = 0.000e+00`). So the permutation changes only
the observation, not the substrate or reward. Control passes.

## 2. Main result

| metric | true | sham | paired Δ (true−sham) |
|---|---|---|---|
| recovery reward captured | **24.50** | **0.00** | +24.50 |
| recovery-eligible agent-steps | **638** | **0** | +638 |
| recovery share of return | 0.44 | 0.00 | +0.44 |
| **total return** | **55.5** | **109.7** | **−54.2** |
| frac rest | 0.79 | 0.003 | +0.79 |
| frac harvest | 0.21 | 0.997 | −0.79 |
| frac move | ~0.000 | ~0.000 | ~0 |
| harvest Moran's I | −0.002 | −0.002 | ~0 |
| harvest-site HHI / entropy | 0.50 / 0.693 | 0.50 / 0.693 | ~0 |

## 3. Interpretation — what this does and does not show

**It does show** that the location↔value correspondence matters *behaviourally*: with the
true field the agent times disengagement from its own observed memory and captures recovery
(24.5); with the scrambled field it never sees its own memory rise, so it never disengages and
captures **zero** recovery.

**It does NOT show a spatial-information advantage, and must not be reported as positive
mechanism evidence.** Three confounds:

1. **Economic confound (dominant).** At `yield=0.1`, harvest pays `0.10`/step. Recovery pays
   `reward_recovery·M = 0.3·M`. The policy disengages at `M>0.12`, so recovery ≈ `0.036`/step —
   below the `0.10`/step harvest it forgoes. Resting is therefore *economically irrational*:
   the true-field agent gives up more harvest income than it gains in recovery, so its **total
   return is lower** than the always-harvesting sham. The comparison measures a self-inflicted
   cost, not the value of spatial information.
2. **Degenerate sham behaviour.** Because the permutation replaces the agent's *own* cell value
   with a random other cell's, the sham agent never sees its own memory grow, so it collapses to
   an always-harvest policy. The contrast is really "rest-vs-harvest," not "informed-vs-scrambled
   navigation."
3. **No spatial organization exercised.** `frac_move ≈ 0`, harvest Moran's I ≈ 0, HHI = 0.5
   (two fixed cells). Agents never navigated; the spatial metrics are uninformative. So the
   experiment tested *self-state observability*, not the spatial arrangement of the field.

Additionally, the true condition is layout-invariant (local dynamics are translation-invariant),
so the paired statistics are degenerate (true recovery is a constant, sham is uniformly 0). The
large `dz`/`p` values in the JSON are artifacts of zero variance and should **not** be read as
strong evidence.

## 4. Corrected design for a clean Stage 1 (recommended, not yet run)

To actually test *spatial arrangement* rather than self-observability, and to remove the
economic confound:

- **Farmer / seeker split.** Agent 0 (farmer) harvests a fixed source cell for the episode,
  creating a spatially structured memory patch. Agent 1 (seeker) **never harvests** (so it cannot
  perturb the field) and starts at a distance. The **physical field is therefore identical in both
  conditions** — only the seeker's observation differs. This isolates spatial navigation/information
  from everything else.
- **Seeker policy uses only local observation** (self + 4 neighbours): climb the observed `M`
  gradient toward the patch, and rest where `M` is high and `A` is low. True vs sham then differ
  *only* in whether the observed gradient corresponds to the real field.
- **Economically-aware disengagement** (or measure recovery-captured / recovery-efficiency rather
  than total return): rest only when `reward_recovery·M` exceeds the harvest income forgone, i.e.
  roughly `M > yield/reward_recovery = 0.1/0.3 ≈ 0.33`. Otherwise the total-return comparison is
  invalid.
- **Verify navigability first**: because memory diffusion is weak, confirm the patch produces a
  usable local gradient; if not, have the farmer traverse a short path to widen the patch (still
  identical in both conditions, since the farmer's actions are fixed).

## 5. Bounded conclusion of this run

Within this regime and policy, the permutation of the substrate observation **changes behaviour
and eliminates recovery capture**, but it does **not** produce a performance advantage — indeed the
informed agent earns less total return because the recovery reward is economically inferior to the
harvest it forgoes. This is consistent with the Stage 0 economic finding and is a legitimate
*bounded negative* for "spatial information advantage under this policy/reward balance." It is not
evidence that spatial organization is useless, nor evidence that it helps.
