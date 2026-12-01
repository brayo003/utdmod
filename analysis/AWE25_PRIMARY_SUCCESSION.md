# AWE-2.5 Primary Succession

**Evidence:** `analysis/AWE25_VALIDATION/experiments.csv`, `trajectories.csv`
**Experiments:** S1, S2, S4, S6 (with audit A as the hostile control)
**Verdict:** engineering **PASS**; live gameplay **NOT EXERCISED**

---

## 1. Definition and state signature

Primary succession is development from an environment with **no established ecological community and
no developed soil**. In the model this is represented by:

\[
P=G=H_s=V=0,\qquad S=0,\qquad L \approx 0
\]

and a context that is not necessarily hostile. The distinguishing feature is the absence of prior
organic/soil legacy, not a label. A site is primary when `S` and `legacy` are both near zero and no
class has established.

AWE-2 alone cannot leave this state: its growth term is proportional to existing cover. AWE-2.5 adds
the primary propagule pressure `Π` (see `AWE25_SUCCESSION_MODEL.md` §3.3), which is nonzero whenever
the context is suitable and nutrients are available. This is the mathematically necessary source
term for primary succession.

## 2. How establishment starts without prior cover

For a class `i` with zero cover, the first substep adds

\[
r_i = h\,\bigl(1-e^{-k_i g_i dt}\bigr)
\]

where `h = K − cover` is headroom. For pioneer, `g_P = Π`, so establishment needs only:

- positive environmental suitability (`E_suit > 0`),
- some available nutrient (`N > 0`, through `n_sat`),
- positive moisture factor.

It does **not** need an existing vegetation class, a player, a random seed, or a timer. Nutrient cost
is deducted in the same step, so the new cover is paid for.

Later classes become possible only when `S_eff` crosses their soil ramp. `S_eff` is fed by actual
litter and cover through the soil integrator, so the sequence of establishment is a consequence of
organic accumulation, not elapsed time.

## 3. Observed fertile primary trajectory (S1/S2)

Initial state: `P=G=Hs=V=0`, `N=0.50`, `L=0`, `S=0`, context `fertile`.
AWE-2 and AWE-2.5 are both stepped at 1 s for 2000 s.

| t (s) | P | G | Hs | V | N | L | C | S |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 60 | 0.2296 | 0.0550 | 0.0000 | 0.0000 | 0.3853 | 0.0242 | 0.0110 | 0.1070 |
| 120 | 0.2099 | 0.3374 | 0.0065 | 0.0000 | 0.2781 | 0.0813 | 0.0694 | 0.3728 |
| 180 | 0.1092 | 0.5958 | 0.0209 | 0.0022 | 0.2019 | 0.1518 | 0.1266 | 0.6506 |
| 240 | 0.0542 | 0.7114 | 0.0281 | 0.0068 | 0.1634 | 0.2184 | 0.1541 | 0.8327 |
| 300 | 0.0340 | 0.7261 | 0.0351 | 0.0305 | 0.1481 | 0.2729 | 0.1710 | 0.9257 |
| 420 | 0.0223 | 0.5372 | 0.0391 | 0.2432 | 0.1512 | 0.3328 | 0.2408 | 0.9844 |
| 540 | 0.0195 | 0.1762 | 0.0376 | 0.6257 | 0.1705 | 0.3244 | 0.3594 | 0.9940 |
| 600 | 0.0183 | 0.0841 | 0.0362 | 0.7288 | 0.1795 | 0.3074 | 0.3921 | 0.9951 |
| 1000 | 0.0154 | 0.0163 | 0.0287 | 0.8241 | 0.1920 | 0.2443 | 0.4239 | 0.9962 |
| 2000 | 0.0156 | 0.0165 | 0.0273 | 0.8209 | 0.1728 | 0.2368 | 0.4220 | 0.9960 |

Quantitative observations:

- Pioneer establishes immediately: `P=0.2296` after 60 s, `cover=0.2846`.
- Litter rises from 0 to a maximum of `0.3365`; soil rises from 0 to `0.995`.
- Decomposition and recycling are active: cumulative decomposed `2.508`, recycled `1.379` over 2000 s.
- Complexity rises from 0 to `0.424`; final cover `0.880`, final tree cover `0.821`.
- Nutrients are consumed during establishment but remain bounded and positive (`N=0.173`).

**There is no shrub stage.** Shrub cover never exceeds `0.039`. The fertile trajectory is an early
pioneer pulse, a grass maximum, and then direct transfer to tree dominance while shrubs remain a minor
component. This is direct evidence that the model is not executing a scripted
`P → G → Hs → V` sequence: the `Hs` stage does not occur, even though shrubs are present and can
receive transfers.

The sequence that does occur is driven by two conditions: (a) each class has a different soil ramp,
and (b) competition transfers cover to whichever class currently has the highest local advantage.
Neither is a timer.

## 4. Arrested primary succession (audit A / S4)

Not every suitable-looking site develops. Under hostile or nutrient-poor conditions, establishment
stays near zero and soil cannot form.

| Context | Cover after 2000 s | Tree | Soil | Outcome |
|---|---:|---:|---:|---|
| fertile | 0.8803 | 0.8209 | 0.9960 | closed woodland |
| temperate | 0.7234 | 0.0049 | 0.9869 | grass-dominated |
| mountain | 0.0813 | 0.0012 | 0.6913 | sparse pioneer/grass |
| polar | 0.0717 | 0.0015 | 0.6903 | sparse pioneer/grass |
| barren | 0.0216 | 0.00002 | 0.4075 | arrested |
| desert | 0.0017 | 0.0000 | 0.0837 | effectively inactive |

Hostile controls:

- `HOSTILE_ZERO` (`T=0`, `M=0`, `Q=0`, `W=0`) from an all-zero state for 5000 steps: maximum absolute
  state or flux is exactly `0.0`.
- Zero nutrients in a fertile context for 2000 steps: cover `0.0`, soil `0.0`. Establishment cannot
  be paid for, so it does not occur.
- Barren after 20 000 s: cover `0.0174`, soil `0.3405`, still sparse. Soil accumulation alone does
  not manufacture vegetation because the propagule pressure and nutrient gate remain limiting.

This is the required "persistent environments where development remains limited" behaviour. The
succession model does not invent vegetation in an environment that should remain ecologically
inactive.

## 5. Resource dependence (S6)

From zero cover under the same fertile context, after 300 s:

| Initial `N` | Cover | Interpretation |
|---:|---:|---|
| 0.50 | 0.8834 | rapid establishment |
| 0.02 | 0.1160 | strongly limited |
| 0.00 | 0.0000 | no establishment |

Over 1000 s at `N=0.50`, cumulative recycled nutrients reach `0.795` and establishment cost is
`0.210`; nutrients remain positive (`0.184`). Establishment and growth therefore respond to scarcity,
and recycling feeds later establishment without creating an independent nutrient pool.

## 6. Time and determinism

- Identical inputs produce bit-identical outputs (S9: max delta `0.0`).
- Forward and reverse chunk processing produce bit-identical outputs (S9/E: max delta `0.0`).
- A single 30 s step versus sixty 0.5 s steps differs by at most `1.47e-3` cover and `2.29e-3` soil
  (audit C).
- Primary establishment is deterministic and independent of player presence; the process has no
  player input and no random source.

## 7. Verdict

| Criterion | Verdict |
|---|---|
| Establishment from zero cover in a suitable environment | **PASS** (S1) |
| Organic matter / nutrient / structure development | **PASS** (S2) |
| Primary succession possible without an existing class | **PASS** (S1, S2) |
| No fixed timer or universal stage sequence | **PASS** (no shrub stage; context-dependent endpoints) |
| Arrest under hostile / nutrient-poor conditions | **PASS** (audit A, S4, S6) |
| Deterministic and order-independent | **PASS** (S9, E) |
| Live Minecraft behaviour | **NOT EXERCISED** |
