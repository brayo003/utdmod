# S3-B Reachability Analysis — Exact Accumulation Thresholds

Status: **INDEPENDENT DERIVATION** (read-only; no thresholds lowered, no gate claimed passed)
Recorded: 2026-12-04
Scope: can `SuccessionModel`'s degradation ladder reach `SEVERELY_DEGRADED` (`D≥3`) under the
deployed forestry/mining delivery, and what is the correct break-even rate?

Evidence tags: `[SOURCE]`, `[DERIVATION]`, `[OBSERVATION]`, `[DESIGN]`.

> This document does **not** claim S3-B passed. It shows the pathway is intact but practically
> unreachable at the observed delivery rate, and corrects the prior `1.354 trees/s` statement.

---

## 1. Source constants

`[SOURCE]`

| Quantity | Value | Location |
|---|---:|---|
| `FORESTRY` weight | 1.0 | `DisturbanceInterpreter` |
| `MINING` weight | 0.12 | `DisturbanceInterpreter` |
| `REFERENCE` | 6.0 | `DisturbanceInterpreter` |
| `MAX_PER_STEP` | 2.0 | `DisturbanceInterpreter` |
| `DEGRADATION_RATE` | 1.0 | `SuccessionModel.java:147` |
| `STABILITY_RESISTANCE` | 0.6 | `SuccessionModel.java:149` |
| `MAX_PROGRESS` | 4.0 | `SuccessionModel.java:128` |
| `RECOVERY_RATE` | 0.25 | `SuccessionModel.java:165` |
| `RECOVERY_DEGRADATION_RELIEF` | 0.7 | `SuccessionModel.java:167` |
| `SEVERELY_DEGRADED` threshold | `D≥3.0` | `SuccessionModel` stage table |
| Local step cadence | 15.85 ticks mean / 16 median → `c=1.262 steps/s` | `[OBSERVATION]` session-00 |
| Observed full recovery drain | `d=0.1598` | `[OBSERVATION]` session-00 |
| Observed average per-tree gain | `g=0.1489` | `[OBSERVATION]` session-00 |

`degrade()` (`SuccessionModel.java:391-405`):

```
resistance = 1 − 0.6·S_e
increment  = energy · 1.0 · resistance
```

`recover()` (`SuccessionModel.java:407-435`):

```
increment = 0.25 · support · P
D        -= increment · 0.7
```

---

## 2. Per-event arithmetic

`[DERIVATION]` A tree felling produces one `FORESTRY` event per log. The first log carries weight
1.0, each additional log 0.12 (`DisturbanceInterpreter`), all divided by `REFERENCE=6.0`:

```
energy(L logs) = (1.0 + 0.12·(L−1)) / 6.0
```

At `S_e≈0.5`, `resistance=0.7`:

| Logs `L` | Energy | Gain at `S=0.5` | Gain at `S=1.0` |
|---:|---:|---:|---:|
| 1 | 0.1667 | 0.1167 | 0.0667 |
| 2 | 0.1867 | 0.1307 | 0.0747 |
| 3 | 0.2067 | 0.1447 | 0.0827 |
| 4 | 0.2267 | 0.1587 | 0.0907 |
| 5 | 0.2467 | 0.1727 | 0.0987 |
| 6 | 0.2667 | 0.1867 | 0.1067 |

`[OBSERVATION]` The recorded first log matches exactly: `0.0000 → 0.1167`
(`S3B_DIAGNOSIS_RUN1.md`). The observed average per-tree gain over the run is `g=0.1489`.

The full recovery step drains `0.25·1.0·1.0·0.7 = 0.175` in theory; the recorded mean full drain is
`d=0.1598` (because support/regeneration are not exactly 1). Both are **larger** than the first-log
gain `0.1167`. This is the structural defect: one recovery step undoes more than one tree adds.

---

## 3. Exact recurrence

`[DERIVATION]` Let `D_k` be degradation progress after local step `k`. The deployed local step is

```
D_{k+1} = min(4, D_k + g)      with probability p   (a tree arrives this step)
D_{k+1} = max(0, D_k − d)      with probability 1−p (quiet step)
```

where `g` is the per-event gain and `d` the per-step recovery drain. The mean drift is

```
E[ΔD] = p·g − (1−p)·d
```

Setting `E[ΔD]=0` gives the **per-step** break-even probability and the **per-second** break-even
rate (`R = p·c`):

```
p* = d / (g + d)                                                          (3.1)
R* = c·d / (g + d)                                                        (3.2)
```

With the observed values `g=0.1489`, `d=0.1598`, `c=1.262`:

```
p* = 0.1598 / 0.3087 = 0.51765
R* = 1.262 × 0.51765 = 0.6533 trees/s
```

`[DERIVATION]` This `0.653 trees/s` is the operative mean-field break-even for one-tree-per-step
delivery. The prior `1.354` is **not** this quantity.

---

## 4. Why `1.354` is not a general break-even

`[DERIVATION]` For a burst of `m` trees delivered in one step, the energy is capped at
`MAX_PER_STEP=2.0`. One tree carries `1/6=0.1667`, so the effective burst size is

```
m_eff = min(m, 2.0 / (1/6)) = min(m, 12)
```

The burst step adds `m_eff·g`; quiet steps drain `d`. Repeating (3.1) with `p` per burst step and
rate `R = p·c·m_eff`:

```
R*(m) = m_eff·c·d / (m_eff·g + d)                                          (4.1)
```

| Burst `m` | `m_eff` | `R*(m)` trees/s |
|---:|---:|---:|
| 1 | 1 | 0.653 |
| 2 | 2 | 0.881 |
| 3 | 3 | 0.998 |
| 4 | 4 | 1.068 |
| 6 | 6 | 1.149 |
| 8 | 8 | 1.194 |
| 12 | 12 | 1.243 |
| ∞ | ∞ | **1.354** (`c·d/g`) |

`[DERIVATION]` Therefore `1.354 = c·d/g` is the `m→∞` **asymptote**, not the general threshold.
For one-tree-per-step delivery the threshold is `0.653`; the prior claim overstated it by 2.07×.
Conversely, because the energy cap limits per-step gain, larger bursts do **not** lower the
mean-drift break-even — they raise it toward 1.354. Large bursts can still produce a *peak* crossing
of 3.0 at a lower average rate if several burst steps cluster (a single max burst step adds at most
`2.0·0.7=1.4`), but that is a finite-window peak effect, not sustained accumulation.

---

## 5. Periodic delivery

`[DERIVATION]` If exactly one tree arrives every `T` local steps, the net change per cycle is

```
net(T) = g − (T−1)·d
```

| `T` | Net per cycle | Accumulates? | Steps to `D≥1` | Steps to `D≥3` | Time to `D≥3` |
|---:|---:|---|---:|---:|---:|
| 1 | +0.1489 | yes | 7 | 21 | 16.6 s |
| 2 | −0.0109 | **no** | — | — | — |
| 3 | −0.1707 | no | — | — | — |
| 4 | −0.3305 | no | — | — | — |
| 5 | −0.4903 | no | — | — | — |
| 6 | −0.6501 | no | — | — | — |

`[DERIVATION]` The decisive result: **any periodic one-tree delivery with `T≥2` cannot accumulate at
all**, because `g<d`. The observed `0.14 trees/s` corresponds to `T≈9`, deep in the non-accumulating
regime. This is independent of the finite-window statistics below and is the simplest explanation of
why the ladder stays HEALTHY.

---

## 6. Finite-window reachability

`[DERIVATION]` Even below the mean-field break-even, a finite run can cross `D≥1` or `D≥3` by
clustering. Monte Carlo of the exact recurrence, 30,000 runs, window 15,510 steps ≈ 12,290 s
(the recorded run duration), `g=0.1489`, `d=0.1598`:

| Rate `R` (trees/s) | `p=R/c` | `P(D≥1)` | `P(D≥3)` | Mean first `D≥3` |
|---:|---:|---:|---:|---:|
| 0.10 | 0.079 | 0.0003 | 0.0000 | — |
| **0.14** | **0.111** | **0.0048** | **0.0000** | — |
| 0.15 | 0.119 | 0.0075 | 0.0000 | — |
| 0.20 | 0.158 | 0.0676 | 0.0000 | — |
| 0.30 | 0.238 | 0.7639 | 0.0000 | — |
| 0.40 | 0.317 | 1.0000 | <1e−4 | — |
| 0.50 | 0.396 | 1.0000 | 0.0768 | 7,644 steps |
| 0.55 | 0.436 | 1.0000 | 0.6435 | 6,474 steps |
| 0.60 | 0.475 | 1.0000 | 0.9997 | 1,875 steps |
| **0.653** | **0.517** | **1.0000** | **1.0000** | **414 steps** |
| 0.70 | 0.555 | 1.0000 | 1.0000 | 188 steps |
| 0.80 | 0.634 | 1.0000 | 1.0000 | 77 steps |
| 1.00 | 0.792 | 1.0000 | 1.0000 | 34 steps |

`[DERIVATION]` The practical `P(D≥3)≈0.5` threshold is about **0.55 trees/s** for one-tree-per-step
delivery; `0.60 trees/s` makes it essentially certain within the recorded window. The mean-field
`0.653` is the point where the expected drift is zero, not the point where the first crossing becomes
likely.

`[DERIVATION]` For a fixed rate, the armoured state `S_e→1` reduces `g` to `0.0667` and shifts the
break-even:

```
p* = 0.1598/(0.0667+0.1598) = 0.7055
R* = 1.262×0.7055 = 0.890 trees/s
```

So the deployed stability ratchet raises the required rate by ~36% on top of the already
unreachable baseline.

---

## 7. Observed run comparison

`[OBSERVATION]` Session-00 recorded:
- 26 trees over the disturbance window, observed delivery `≈0.14 trees/s`.
- 9 recovery steps totalling `−0.8931`, mean full-step drain `−0.1598`.
- Final regional succession `stage=HEALTHY degradation=0.0000`, `stability=0.9989`.
- No `SEVERELY_DEGRADED` transition.

`[DERIVATION]` At `0.14 trees/s` the model predicts `P(D≥1)≈0.005` and `P(D≥3)≈0` over 12,290 s.
The observed final `D=0` and `S≈1.0` are consistent with this: the few isolated trees were each
erased by the next recovery step, and the stability ratchet then suppressed even those gains.

`[OBSERVATION]` The full log contains 43,233 `START_RAIN` lines, but these are **not** transition
counts (the coordinator logs unconditionally on every RAIN decision,
`RegionalWeatherCoordinator.java:126-135`). This is unrelated to S3-B but is noted to prevent
mis-citation.

---

## 8. Why the pathway is still "intact"

`[DERIVATION]` The recurrence is a bounded random walk with a reflecting floor. For `p>p*` the mean
drift is positive and `D` reaches 3 in finite expected time; for `p<p*` it does not. There is no
absorbing state and no missing transition: `degradationStageFor` maps `D≥3` to `SEVERELY_DEGRADED`
and the local/regional call sites invoke `SuccessionModel.update` (`RegionEcologyManager.java:1622,
1737`). The defect is **delivery vs drain**, not a broken edge. That is why the redesign in
`ECOLOGICAL_ARCHITECTURE_REDESIGN.md` changes the dynamics (history-gated repair, `g` effectively
exceeding `d` under pressure) rather than lowering the `3.0` threshold.

---

## 9. Conclusion

`[DERIVATION]`
1. The operative one-tree break-even is `0.653 trees/s`, not `1.354`.
2. `1.354` is the `m→∞` burst asymptote `c·d/g`; it is not a general threshold.
3. Any periodic one-tree delivery with `T≥2` cannot accumulate because `g<d`.
4. At the observed `0.14 trees/s`, `P(D≥3)≈0` over the recorded window; `P(D≥1)≈0.005`.
5. `SEVERELY_DEGRADED` is practically reachable only above ~`0.55–0.60 trees/s` for
   one-tree-per-step, or via clustered large bursts (peak effect).
6. The deployed stability ratchet raises the requirement to ~`0.890 trees/s` at `S_e→1`.
7. **S3-B is not claimed passed.** The pathway is intact; the delivery/drain balance is the defect.

---

## 10. References

- `src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java`
- `src/main/java/com/utdmod/ecology/SuccessionModel.java:128,147,149,165,167,314-435`
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java:1622,1737`
- `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/S3B_DIAGNOSIS_RUN1.md`
- `analysis/AWE_LIVE_VALIDATION/S3B_ARCHITECTURAL_REACHABILITY_AUDIT/AUDIT_REPORT.md`
- `/tmp/opencode/s3b_reachability.json` (derivation output; not production evidence)
