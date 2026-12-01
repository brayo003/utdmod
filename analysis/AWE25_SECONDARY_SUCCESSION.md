# AWE-2.5 Secondary Succession

**Evidence:** `analysis/AWE25_VALIDATION/experiments.csv`, `trajectories.csv`, `audits.csv`
**Experiments:** S3, S7, audit B (with S4 and audit D)
**Verdict:** engineering **PASS**; live gameplay **NOT EXERCISED**

---

## 1. Definition and state signature

Secondary succession is recovery of a site that **has an ecological past**. In the model the site is
recognised by retained state, not by a label:

- durable soil maturity `S > 0`, or
- retained litter/cover giving `legacy > 0`, and
- the existing `SuccessionState` history (degradation, recovery, ground disturbance, vegetation
  condition, stage), which continues to be updated by `SuccessionModel` as before.

The distinction is therefore a state comparison:

\[
\text{primary} \iff S \approx 0 \ \land\ \text{legacy} \approx 0,
\qquad
\text{secondary} \iff S > 0 \ \lor\ \text{legacy} > 0
\]

`S` is reduced by disturbance but is not reset to zero, so a disturbed developed site remains
secondary. A genuinely bare site has neither term and remains primary.

## 2. What disturbance preserves

`SuccessionProcess.applyDisturbance(environment, succession, D)` is the only disturbance interface in
AWE-2.5. It does **not** mutate blocks and does **not** reset ecological state. It:

1. removes a severity- and vulnerability-weighted fraction of each cover class;
2. moves the removed cover 1:1 into litter (with the AWE-2 50/50 overflow rule);
3. reduces soil maturity exponentially: `S ← S·e^(−0.80D)`;
4. leaves `P`, `G`, `Hs`, `V`, `N`, `L` and `L`-derived legacy readable.

It does not touch `FieldDerivative`, the substrate, or the actuator pipeline.

The existing production disturbance signal is the interpreted local/neighbour disturbance already
used by `SuccessionModel.update`. AWE-2.5 consumes the same value once per environmental step, so the
same event is not invented twice; the two consumers write different state (progression ladder versus
cover/soil).

## 3. Matched recovery experiment (S3)

A developed site is disturbed, then compared with a **fresh site matched on post-disturbance cover
and nutrients** but with no legacy litter or soil.

Developed state before disturbance:

`P=0.05`, `G=0.35`, `Hs=0.12`, `V=0.08`, `N=0.35`, `L=0.40`, `S=0.80`.

Severe pulse `D=1.0`:

| Quantity | Before | After |
|---|---:|---:|
| cover | 0.6000 | 0.3327 |
| cover removed | — | 0.2673 |
| litter | 0.4000 | 0.4904 |
| soil | 0.8000 | 0.3595 |

The site retains `S=0.3595` and elevated litter, so it is clearly not reset to primary.

Recovery to `cover ≥ 0.80` under `fertile`:

| Site | Time |
|---|---:|
| disturbed legacy | **123 s** |
| fresh matched site | **181 s** |
| ratio | **0.680** |

The legacy site recovers in roughly two-thirds of the time. The advantage is not a timer: it comes
from higher `S_eff` opening the grass/shrub/tree ramps earlier and from retained litter contributing
to `legacy`.

## 4. Isolating the durable variable (audit B)

To prove the new state variable carries history that AWE-2 variables cannot, both sites start with
**identical instantaneous `E` and identical litter**:

`P=0.05`, `G=0.20`, `Hs=0.10`, `V=0.05`, `N=0.35`, `L=0.25`; only `S` differs.

| Site | `S` | Tree at 300 s |
|---|---:|---:|
| no legacy | 0.00 | 0.2599 |
| legacy | 0.80 | 0.7082 |

The difference is `0.448` tree cover at the same elapsed time with the same AWE-2 state. This is a
direct demonstration that `soilMaturity` is not redundant with `P, G, Hs, V, N, L, C`.

A second comparison (disturbed legacy versus matched-cover primary) recovers to `cover ≥ 0.70` in
**96 s** versus **126 s** (ratio `0.762`).

## 5. Disturbance severity and retained resources (S7)

Initial state `P=0.05`, `G=0.40`, `Hs=0.15`, `V=0.20`, `N=0.35`, `L=0.30`, `S=0.70`, context
`fertile`, then recovery to `cover ≥ 0.80`.

| `D` | Cover removed | Litter after | Soil after | Recovery (s) |
|---:|---:|---:|---:|---:|
| 0.10 | 0.0538 | 0.3538 | 0.6462 | 30 |
| 0.35 | 0.1689 | 0.4689 | 0.5290 | 68 |
| 0.70 | 0.2921 | 0.5921 | 0.3998 | 94 |
| 1.00 | 0.3709 | 0.6709 | 0.3145 | 107 |
| 2.00 | 0.5217 | 0.8217 | 0.1413 | 128 |

Removed cover is strictly increasing and soil is strictly decreasing in severity. Recovery time is
non-decreasing. The monotonicity is exact (`severity_removed_monotonic=1`,
`severity_soil_monotonic=1`).

### Retained versus reduced litter

Same cover, nutrients and `S=0.20`, same pulse `D=0.5`, differing only in initial litter:

| Initial `L` | Litter after | Recovery to `cover ≥ 0.80` |
|---:|---:|---:|
| 0.60 | 0.8265 | **79 s** |
| 0.05 | 0.2765 | **87 s** |

The site that retains more dead organic matter has a higher effective legacy and recovers sooner.
This is the "vegetation loss with retained litter" versus "vegetation loss with reduced litter"
comparison; the difference comes from retained state, not from a severity timer.

### Resource limitation

At the same severity `D=1.0` but `N=0.02`, recovery to `cover ≥ 0.80` takes **240 s** instead of
**107 s** (about 2.24×). Establishment is nutrient-gated, so retained soil cannot compensate for a
missing nutrient budget.

### Hostile context

After the same `D=1.0` pulse, a desert context (`T=0.95`, `M=0.05`, `Q=0.25`, `W=0.02`) reaches only
`cover=0.0126` after 600 s. Recovery is suppressed, not forced. The disturbance does not create a
recovery obligation.

## 6. Coexistence and dominance after disturbance

Audit B and S4 show that recovery is not a universal return to one climax state:

- fertile recovery moves toward tree dominance (`V=0.821` at 2000 s);
- temperate recovery remains grass-dominated (`G=0.670`, `V=0.005`);
- barren/polar/mountain recovery remains sparse and pioneer/grass-dominated;
- desert remains effectively inactive.

The same disturbance model therefore produces different secondary trajectories depending on context
and retained resources.

## 7. Accounting

Audit D (200 s, fertile, mixed state):

| Quantity | Value |
|---|---:|
| cover residual (start + establishment + growth − mortality − disturbance) | `7.77e-16` |
| nutrient residual | `6.11e-16` |
| replacement cover residual | `0.0` |
| disturbance cover residual | `1.11e-16` |
| disturbance litter residual | `0.0` |

Cover removed by disturbance exactly equals the litter added (before overflow), and replacement is a
pure transfer. These are process-level accounting identities; the variables are normalized indices,
not conserved physical mass.

## 8. Persistence of the legacy

`S` is stored in the existing succession NBT compound under key `soil`. AWE-2-era compounds without
that key load with `S=0` and all other fields preserved (S10). A disturbed site saved and reloaded
therefore resumes with the same legacy and the same trajectory: post-reload 100-step drift is
exactly `0.0` in the headless test.

Live world-save reload is **NOT EXERCISED**.

## 9. Verdict

| Criterion | Verdict |
|---|---|
| Disturbed established site retains legacy | **PASS** (S3) |
| Secondary trajectory distinct from primary | **PASS** (S3, audit B) |
| Durable state variable is necessary and non-redundant | **PASS** (audit B) |
| Disturbance severity and retained resources control recovery | **PASS** (S7) |
| Recovery fails/suppressed under hostile conditions | **PASS** (S7) |
| Disturbance does not erase memory by default | **PASS** (S3, S7) |
| Accounting consistent with AWE-2 | **PASS** (audit D) |
| Live Minecraft behaviour | **NOT EXERCISED** |
