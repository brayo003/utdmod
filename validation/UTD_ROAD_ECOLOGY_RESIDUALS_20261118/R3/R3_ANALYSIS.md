# R3 — regional succession stage: verified arithmetic and scope

Campaign: `UTD_ROAD_ECOLOGY_RESIDUALS_20261118`
Status: **arithmetic verified; live regional excursion NOT EXERCISED; the original wording needs correction**
Frozen source campaign: `validation/UTD_ROAD_ECOLOGY_CLOSURE/` (manifest
`37f02b257669cfc52138bb06837721cc54fe53772591f97585ad00a58cba703f`, unmodified)

This document re-derives the regional-stage arithmetic from the current source and checks it
against the frozen observations. Numbers are in `R3/r3_verification.json`, reproduced by
`tools/verify_residuals.py`.

---

## 1. The residual

`70_VERDICTS/PROTOCOL_AMENDMENT_02.md` (frozen) says:

> A genuine survival player breaking ~1 block/s therefore cannot lift the regional index to 1.0
> inside one step; the regional line reads HEALTHY after recovery regardless of how much work was
> done. This is a rate-scope property of the model, not a registration defect.
>
> ... A live *regional* stage excursion is recorded as NOT EXERCISED with the quantified reason
> above.

The residual is not that the amendment's verdict is wrong. It is that the **quantification** had
not been independently recomputed, and the phrase "regardless of how much work was done" is too
strong if the work is *sustained*.

---

## 2. Verified constants and rules

| Constant | Source | Value |
|---|---|---|
| mining weight | `DisturbanceInterpreter.EventType.MINING` | 0.12 per block |
| `REFERENCE` | `DisturbanceInterpreter.java:78` | 6.0 |
| `MAX_PER_STEP` | `DisturbanceInterpreter.java:80` | 2.0 |
| `DEGRADATION_RATE` | `SuccessionModel.java:131` | 1.0 |
| `STABILITY_RESISTANCE` | `SuccessionModel.java:133` | 0.6 |
| `DEFAULT_STABILITY` | `SuccessionModel.java` | 0.5 |
| `RECOVERY_RATE` | `SuccessionModel.java:149` | 0.25 |
| `RECOVERY_DEGRADATION_RELIEF` | `SuccessionModel.java:151` | 0.7 |
| first degradation band | `SuccessionModel.java:173` | progress ≥ 1.0 |
| region step | `RegionEcologyManager.java` | 4 ticks = 0.2 s |

Per block:

```
energy_per_block = 0.12 / 6.0 = 0.02
```

Per region step (4 ticks), the model consumes
`clamp(Σ delta × weight / 6.0, 0, 2.0)`, so the **energy cap is 100 blocks per step**.

Degradation increment (`SuccessionModel.degrade`, lines 255–257):

```
increment = energy × 1.0 × (1 − 0.6 × stability)
```

The `1.0` band threshold is a *progress* threshold, not an energy threshold.

---

## 3. One-step excursion

A single step starts from `progress < 1.0` and must add ≥ 1.0. With `stability` fixed during the
step:

| Stability | Resistance factor | Max increment at the 2.0 cap | One step can reach band 1? | Blocks needed | Rate needed (0.2 s step) |
|---|---|---|---|---|---|
| 0.0 | 1.00 | 2.00 | yes | 50 | **250 blocks/s** |
| 0.5 (fresh default) | 0.70 | 1.40 | yes | 71.43 | **357 blocks/s** |
| 1.0 (recovered/healthy) | 0.40 | **0.80** | **no** | — | — |

Two corrections follow.

1. **At full stability a one-step excursion is mathematically impossible**: the 2.0 energy cap
   produces at most `2.0 × 0.4 = 0.8` progress, below the 1.0 band. It takes at least two
   consecutive saturated steps.
2. The amendment's "≥1.43 energy" is the stability-0.5 figure (`1.0 / 0.7 = 1.4286`). The
   persisted healthy state in `logs/D5_pre_stop.json` has `stability=1.0`, where the required
   energy would be 2.5 — above the cap. The amendment's conclusion is therefore conservative,
   not overstated.

An earlier internal note quoted "~50 blocks per 4 ticks (12.5 blocks/s)". That was wrong on both
counts: 50 blocks per step is `50 / 0.2 = 250 blocks/s`, and 50 is the stability-0 case. The
correct fresh-state figure is **71.4 blocks per step = 357 blocks/s**. A survival player breaking
one block per second supplies 0.2 blocks per step — about 357× short, more than two orders of
magnitude.

---

## 4. Sustained mining

A single step cannot move a healthy region, but the state is cumulative. While `energy > 0` in a
step, `SuccessionModel.update` takes the `degrade` branch and does **not** recover. So
*continuous* mining accumulates progress. Stepping the real degrade rule (including the
`STABILITY_LOSS_RATE = 0.10` drain) gives:

| Mining rate | Start stability 0.5 | Start stability 1.0 |
|---|---|---|
| 1 block/s | 338 steps ≈ **67.6 s** | 539 steps ≈ **107.8 s** |
| 5 blocks/s | 68 steps ≈ **13.6 s** | 108 steps ≈ **21.6 s** |
| 20 blocks/s | 17 steps ≈ **3.4 s** | 28 steps ≈ **5.6 s** |

These are *uninterrupted* times. A single idle step recovers
`0.25 × support × regeneration` progress. The amendment measured `0.175` per idle step
(`support × regeneration = 0.7`), which is about 60× the per-step gain of 1 block/s at stability
0.5 (`0.004 energy → 0.0028 increment`). So a mining pattern with gaps of even one or two
regional steps never accumulates: each burst is erased before the next one.

This is the precise reason the observed runs stayed HEALTHY: they mined in short bursts separated
by tens of seconds, which is the normal survival pattern, and recovery erased each burst.

---

## 5. Frozen observations

| Artifact | Regional line | Regional degradation | Local units |
|---|---|---|---|
| `logs/E1b_stage_probe.json` | `HEALTHY` | 0.0 | — (mined 132 → 178 across the probe) |
| `logs/E1c_local_stage.json` | `HEALTHY` | 0.0 | `FRACTURED`, `degrade=4.0` |
| `logs/E1c2_local_stage.json` | `HEALTHY` | 0.0 | `FRACTURED`, `degrade=4.0` |
| `logs/D5_pre_stop.json` | `HEALTHY` | 0.0000 | 4 units `FRACTURED`, `degrade=4.0` |
| `logs/D5_pre_stop.json` (region NBT) | `stage=HEALTHY`, `stability=1.0`, `mined=128` | 0.0 | 4 local units |

The local units reached the maximum severity while the regional line stayed HEALTHY. That is not
a contradiction: local units receive `0.02` per block at break time and are capped at 2.0, while
the regional line consumes the *per-4-tick increment* and recovers every idle step. E1's mining
was bursty, so the regional increment was small and recovery erased it.

`logs/E1_ledger.json` records the baseline and final captures with `[UTD-REGION] total=0` at
baseline and a single region at the final capture; the final regional line is `HEALTHY`,
`degradation=0.0`, `stability=1.0`.

---

## 6. Verdict

### Engineering

| Criterion | Verdict | Basis |
|---|---|---|
| R3-A: the arithmetic is reproduced from the source constants | **PASS** | `R3/r3_verification.json`; 980-test suite unaffected (no source change) |
| R3-B: a healthy region can be lifted one band in a single 4-tick step | **FAIL** | max increment 0.8 < 1.0 at stability 1.0; 250–357 blocks/s at lower stability |
| R3-C: sustained continuous mining can accumulate to band 1 | **PASS (arithmetic prediction)** | 67.6 s at 1 block/s from stability 0.5; 107.8 s from 1.0 |
| R3-D: intermittent mining accumulates across bursts | **FAIL** | one idle step removes ~60× the per-step gain of 1 block/s |

These are engineering/arithmetic results. They are not a gameplay PASS; no live regional
excursion was produced.

### Gameplay

| Criterion | Verdict | Basis |
|---|---|---|
| R3-E: a live regional stage excursion was observed | **NOT EXERCISED** | all frozen captures read `HEALTHY` with `degradation=0.0` |
| R3-F: the regional line reading `HEALTHY` proves no regional degradation occurred | **FAIL** | the line is a rate-scoped increment; local units were `FRACTURED` in the same captures |
| R3-G: the regional line reading `HEALTHY` proves the model is inert | **FAIL** | sustained mining predicts an excursion in ~68 s at 1 block/s; the runs did not sustain it |

---

## 7. Corrected wording for the amendment

The frozen amendment's conclusion (regional excursion NOT EXERCISED) stands. Two phrases should
be corrected in any future restatement:

* "cannot lift the regional index to 1.0 inside one step" — **correct**, and stronger than
  stated: at full stability it is mathematically impossible, because the 2.0 cap yields 0.8.
* "regardless of how much work was done" — **too strong**. It is true for intermittent work and
  for a single step. It is false for *uninterrupted* mining sustained for roughly 68 s at
  1 block/s (stability 0.5), or 108 s from a fully recovered state.

The residual therefore remains **NOT EXERCISED**, but the reason is the *shape* of the observed
mining (bursty), not the impossibility of any regional excursion. A future campaign that wants to
observe one must stage a continuous, uninterrupted mining burst for the required duration and
record the regional line during the burst, not only before and after it.

---

## 8. What was not done

No source coefficient was changed. No server was run for this residual; it is a re-analysis of
frozen evidence plus source arithmetic. The 980-test suite and all frozen artifacts are
untouched.
