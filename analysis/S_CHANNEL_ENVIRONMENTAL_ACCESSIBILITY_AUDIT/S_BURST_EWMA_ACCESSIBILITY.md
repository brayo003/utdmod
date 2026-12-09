# S_BURST_EWMA_ACCESSIBILITY

**Deliverable §4 / §10.2** — burst-EWMA accessibility with the correct update equation and
the real timestep/impulse sequence.

Frozen constants (verified in
[ParameterSet.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ParameterSet.java#L125-L144)):
`sBurstRateThreshold = 0.04`, `sBurstEwmaTauSeconds = 5.0`, `sImpulseThreshold = 0.060`,
`sImpulseGain = 12.0`, `sBurstGain = 1.5`, `dt = 0.25 s`.

Update equation (Java `SubstrateState.update`, single cell):
`burst ← burst + (impulse − burst) · α`, with **α = dt / τ = 0.25 / 5.0 = 0.05** (half-life
**3.378 s** ≈ 13.5 steps). S applies `rateLoss = sBurstGain · max(0, burst − 0.04)²`.

> **Critical distinction (spec §2/§9):** the *instantaneous impulse* is **not** the same
> quantity as the *burst-EWMA threshold*. A single impulse of magnitude `m` moves the EWMA by
> only `0.05·m`. Comparing a one-off 0.042 stone break directly against the 0.04 EWMA
> threshold is a category error.

All numbers below are machine-produced in `results/burst_ewma_accessibility.json`.

---

## (A) Single impulse from a zero baseline

A lone impulse sets `burst = 0.05·m`. An impulse must exceed **0.80** for a *single event's*
EWMA to touch 0.04.

| impulse | peak burst | exceeds 0.04 | steps to fall below 0.04 |
|---|---|---|---|
| 0.0030 (walk event) | 0.00015 | no | 0 |
| 0.0044 (sprint event) | 0.00022 | no | 0 |
| 0.015 (forestry sapling) | 0.00075 | no | 0 |
| **0.042 (stone break)** | **0.00210** | **no** | 0 |
| 0.078 (deepslate ore) | 0.00390 | no | 0 |
| 0.25 | 0.01250 | no | 0 |
| 0.80 | 0.04000 | **= threshold** | 1 |
| 1.045 (max amplified mining) | 0.05225 | yes | 6 (1.5 s) |

**Finding:** a *single* stone break — even a diamond break — never breaches the burst
threshold on its own. The earlier audit's framing that "the burst threshold (0.04) is lower
than a single stone-break impulse (0.042)" is a definitional error; the correct single-event
EWMA for a stone break is **0.0021**.

---

## (B) Repeated impulses

For a fixed impulse `m` applied **every step**, the EWMA converges to `m` itself. Applied
every `p` steps, the peak is `m·(1−(1−α)^p)/(1−(1−α)^…)`-shaped and smaller. Key cases:

| impulse | every 1 step | every 5 steps (1.25 s) | every 20 steps (5 s) |
|---|---|---|---|
| 0.0036 (movement) | 0.0036 | 0.0008 | 0.0003 |
| 0.015 (forestry) | 0.0150 | 0.0033 | 0.0012 |
| **0.042 (stone)** | **0.0420 ✗** | 0.0093 | 0.0033 |
| 0.078 (deepslate ore) | 0.0780 ✗ | 0.0172 | 0.0061 |
| 0.25 | 0.2500 ✗ | 0.0553 ✗ | 0.0195 |
| 1.045 (amplified) | 1.0450 ✗ | 0.2310 ✗ | 0.0814 ✗ |

(“✗” = exceeds 0.04.)

**Finding:** the *only* action that breaks the ceiling when applied at a steady rhythm is
mining-at-speed / amplified mining; movement and forestry never do.

---

## (C) Sustained per-step impulse — time to cross 0.04

`solve m·(1−(1−α)^n) = 0.04`:

| sustained per-step impulse | steady burst | steps to first exceed 0.04 | seconds |
|---|---|---|---|
| 0.0036 | 0.0036 | never | — |
| 0.0100 | 0.0100 | never | — |
| 0.0180 | 0.0180 | never | — |
| 0.0300 | 0.0300 | never | — |
| 0.0390 | 0.0390 | never | — |
| 0.0400 | 0.0400 | never (asymptote = threshold) | — |
| **0.0420 (stone)** | 0.0420 | **60** | **15.0 s** |
| 0.0780 (ore) | 0.0780 | 15 | 3.75 s |
| 1.0450 (amplified) | 1.0450 | 1 | 0.25 s |

**Finding:** continuous stone mining at 0.042/step crosses the burst ceiling after **15 s** of
*unbroken* mining. Because the campaign's mining is accelerated by the rate multiplier
(§`S_ACTION_TO_IMPULSE_MAPPING` 1.1), real mining crosses in **a few steps**, and drives burst
to 0.1–0.29 — far above the ceiling.

---

## (D) Mixed activity

Movement baseline + a 15 s stone-mining burst (Java reference step, `results/joint_qualification.json`):

| sequence | burst max | max stability timer | stable fraction |
|---|---|---|---|
| movement 0.0036 + stone burst | 0.0437 | **0.00 s** | 0.0000 |
| movement 0.018 + stone burst | 0.0581 | 506 s | 0.8433 |

**Finding:** a low but *sustained* movement baseline (0.018/step) keeps the stability
conjunction alive for long stretches, and a short mining burst only temporarily interrupts it
(burst decays back under 0.04 within ~a second). But an intermittent per-event movement
baseline (0.0036) never qualifies — it is below the A-floor. So mixed activity is only
formation-friendly if the non-mining baseline is itself inside the band.

---

## (E) Recovery windows

After activity stops, the EWMA decays from its peak to <0.04 in:

| peak burst | steps | seconds |
|---|---|---|
| 0.042 | 1 | 0.25 |
| 0.078 | 14 | 3.5 |
| 0.25 | 36 | 9.0 |
| 0.50 | 50 | 12.5 |
| 1.045 | 64 | 16.0 |

**Finding:** burst clears quickly. The operational conflict is **not** that burst stays
poisoned, but that the action required to build activation (mining) **re-injects** the impulse
faster than the EWMA can clear it — because mining is *continuous*, not occasional.

---

## Operational-conflict verdict

- Instantaneous impulse (mining) and the burst-EWMA threshold measure different things.
- The stability predicate needs `burst < 0.04` **and** `A ≥ 0.08` **at the same time**.
- `A ≥ 0.08` requires a per-step impulse ≥ ~0.0114.
- But a *steady* per-step impulse ≥ 0.04 makes burst ≥ 0.04 ⇒ the predicate fails.
- ⇒ A **hard slot [0.0114, 0.0397]** exists for a *sustained* per-step impulse. Every mining
  impulse (0.042, amplified further) lies **above** this slot; every per-event movement /
  forestry / deep-mining / exploration impulse lies **below** it.
- The only way existing environmental mechanics fit into the slot is **accumulation** of
  continuous locomotion over the 5-tick window (walk ≈0.015, sprint ≈0.022). This is
  **BOUNDED INFERENCE** from source, not demonstrated in archived gameplay (§6).
