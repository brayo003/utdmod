# ECONOMIC VIABILITY AUDIT
## Sender Benefit and Economic Viability Audit (follow-up to Phase 7)

| Field | Value |
|---|---|
| Artifact | `ECONOMIC_VIABILITY_AUDIT.md` |
| Driver | `sce_audit.py` → `results/audit_economic_viability.json` |
| Predecessor | `FINAL_EXPERIMENT_REPORT.md` (Phase 7, verdict `PARTIALLY_SUPPORTED`) |
| Scope | `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment/` |
| Git commit | `e85124f4f4a00077bba9a9f4eee0b6326952835c` (branch `defect-correction-baseline`) |
| Production files modified | **None** (all 10 frozen sources re-verified byte-identical; `all_ok = true`) |
| Backend | Accelerated substrate (`accel_sha256 = 3a6033ec…`), parity-proven to the Java reference |
| Nature of this audit | **Read-only analysis + new instrumented episodes.** No production coefficient, reward, equation or observation interface was changed. |
| Primary statistical unit | Configuration (frozen geometry), N = 8; timesteps are NOT independent |
| Reference geometry | `C1`: target/sender cell `(16,16)`, receiver start `(16,23)` |
| Runtime | 218.7 s |

> The reviewer raised two issues (A: statistical scope; B: causal interpretation) and asked for a
> five-item next investigation. This report discharges both, using **only** observed, reproducible
> measurements.

---

## 1. Executive Summary

Three findings, in order of importance:

1. **Issue A — the p-value is at its resolution floor and is *not* a population-level inference.**
   Nothing was randomized. The eight geometries are **fixed** and the episodes are **deterministic**.
   The exact sign-flip permutation returns `p = 0.00390625 = 2^-8`, which is simply the smallest
   attainable value for 8 units (all eight effects lie on the same side of the threshold). It certifies
   *"8/8 geometries exceed 2.0"* and nothing about a wider population. The defensible summary interval
   is the descriptive **min–max `[34.853, 35.243]`**, not the t- or bootstrap-CI (which presume random
   sampling). The *qualitative* conclusion is robust within scope (the smallest effect still exceeds
   2.0 by **+32.85**).

2. **Issue B — for the tested receiver the +34.969 is a *memory* effect, but it must still be
   described as a *sender-impulse-attributable* effect.** The recovery functional depends on
   `(M_here, A_here)` only. Decomposing the `+35.245` recovery delta: the **M-magnitude channel is
   `+38.339` (Shapley)** and the **A-gate channel is `−3.094`**; the resource/W2 pathway contributes
   **exactly 0** (a coupling-off ablation reproduces the delta to the last digit, and the receiver
   never harvests, so `delta_harvest = 0.0`). The correct primary description is therefore the
   reviewer's: *"the total sender-impulse-attributable difference in receiver recovery reward under
   the tested matched-action conditions."* Within this receiver's scope we *can* attribute it to M —
   but that attribution is **conditional on the receiver not harvesting** (which would open the
   resource channel) and on the sender's impulse also perturbing A.

3. **The economic bottleneck is structural, not a navigation accident.** `LOCAL` earns `88.00`
   (80.00 harvest + 8.00 survival); `TRACE` earns `43.24`. The gap (`44.75`) is `+80.00` of forgone
   harvest and `−35.245` of gained recovery. `TRACE` (a) pays a fixed **153-step** approach/delay
   overhead (≈15.3 harvest-equivalents forgone), (b) never harvests (`harvest_steps = 0`), and
   (c) earns recovery at **`0.0618` per eligible step** — below the **`0.1`/step** harvest rate — with
   only **570/800** steps eligible. Because harvest and recovery are **mutually exclusive at a cell in
   a step**, and `0.3·M_max` (≈0.08) < `0.1`, trace-exploitation is **dominated by construction** in
   the full-resource regime.

**New nuance that resolves an apparent contradiction.** The Phase-4 result (sender marginal
contribution `+0.0028` "when the receiver self-conditions") is dominated by **spatial inaccessibility**,
not by self-conditioning: when the receiver never occupies the sender's cell (distance 7), the sender's
contribution is exactly **`0.0`**; when sender and receiver share the cell, it is **`+35.245`**
(no self-harvest) to **`+37.045`** (after 200 self-harvest steps). Self-conditioning does **not** crowd
out the sender when they share a cell; the `+0.0028` is the diffusion tail at distance 4 (identical to
Phase 5 Probe D, `+0.0028253`).

**Bottom line.** The sender-attributable *recovery* effect is real, reproducible and (for the tested
receiver) memory-mediated — but it is a **within-scope measurement**, not a population inference; and
it is **not economically viable** against local harvesting under the current reward structure, for
structural reasons (payout rate + mutual exclusion + navigation overhead), not merely because of the
deposition confound.

---

## 2. Issue A — Independent Statistical Audit

Raw source of the effects: `results/phase3_economic_feasibility.json["individual_paired_effects"]`,
recopied into `results/audit_economic_viability.json["issue_A_statistical"]` and independently
re-processed.

### 2.1 What was randomized? — **Nothing.**

| Question | Answer |
|---|---|
| Randomized units | **0**. There is no draw from a population of geometries. |
| Design | 8 **fixed**, pre-registered geometries C1–C8; **deterministic** episodes (fixed seeds). |
| Unit of analysis | The **configuration** (geometry), not the timestep. |

The eight effects are:

| i | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| `delta_sender` | 35.2429 | 34.9017 | 34.9506 | 34.9017 | 34.9506 | 35.0482 | 34.8528 | 34.9017 |

`mean = 34.968766`, `median = 34.926139`, `sd = 0.124806`, `min = 34.852820`, `max = 35.242879`,
`range = 0.390059`.

### 2.2 Exchangeability assumption justifying sign flipping

A sign-flip permutation test is a **randomization** test: it is exact only when the *sign* of each
paired deviation is itself randomized by design. Here it is not. The test is therefore valid only under
an **assumed sharp null** that the signed deviations `d_i − 2.0` are **sign-symmetric (exchangeable)**
about the null. That is a modelling assumption, not a design fact.

Because **all eight** deviations are positive and tightly clustered, **every** sign pattern other than
the all-positive one yields a smaller mean, so the permutation p-value hits the **resolution floor**:

```
sign-flip  p = 0.00390625  =  1 / 256  =  2^-8     (== resolution floor: TRUE)
sign-test  p = 0.00390625  (all eight on the same side of 2.0)
```

So the test certifies exactly one thing: **"all eight geometries are on the same side of 2.0."** It
does **not** provide evidence about a population of geometries, because no such population was sampled.

### 2.3 Does the test support a *mean effect* or a different quantity?

The realized statistic is `mean(delta_sender − 2.0) = 32.968766`. But with only 8 fixed units at the
resolution floor, the honest reading is a **qualitative, within-scope** statement:

> In **every** tested geometry, the sender's impulse raises receiver recovery by far more than the
> practical margin of 2.0.

A **quantitative** mean-effect estimate (`34.969`) is a legitimate *descriptive* summary of these eight
measurements; it is **not** a population mean estimate.

### 2.4 Confidence-interval sampling model

| Interval | Value | Sampling model | Defensible here? |
|---|---|---|---|
| t-model CI95 | `[34.8644, 35.0731]` | i.i.d. Normal draws | **No** — presumes a random sample |
| bootstrap percentile CI95 | `[34.9017, 35.0602]` | resampling the 8 as a sample | **No** — same presumption |
| descriptive min–max | `[34.8528, 35.2429]` | none | **Yes** — pure description |

With no randomization, the **only** defensible uncertainty statement is the descriptive range of the
eight observed effects (or, conservatively, the single worst case). The t- and bootstrap intervals are
reported for completeness but should not be quoted as population intervals.

### 2.5 Conservative analysis limited to the eight tested configurations

| Conservative quantity | Value |
|---|---|
| worst-case (smallest) geometry effect | **`+34.852820`** |
| worst-case effect vs threshold 2.0 | **`+32.852820`** |
| smallest leave-one-out mean | **`+34.929607`** |
| all eight above threshold? | **`true`** |

**Verdict (Issue A).** The **qualitative** conclusion — *sender-attributable recovery is positive and
far above 2.0 in every tested geometry* — **survives** the conservative analysis. The **quantitative**
p-value and CI do **not** support a population-level significance claim and must be read as
*within-scope measurements*. This is the reviewer's requested qualification, now adopted.

---

## 3. Issue B — Recovery Mechanism Decomposition

The implemented recovery term is

```
r_recovery = 0.3 · M · [A < 0.01] · [M > 0.1]
```

a function of `(M_here, A_here)` **only**. Matched ARM A (sender deposits) vs ARM B (same sender
movement/actions/timing, **impulse withheld**) at the reference geometry C1, TRACE receiver
(`harvest_after = 0`). **Internal check:** `delta_total = +35.242879` matches Phase 3 C1
`delta_sender_total = 35.24287879364198` **exactly**.

### 3.1 Split of the `+35.245` recovery delta

| Channel | Value | Meaning |
|---|---|---|
| M-magnitude (Shapley) | **`+38.338900`** | recovery created by the sender's added **M** |
| A-gate (Shapley) | **`−3.093879`** | perturbation of the eligibility gate by the sender's added **A** |
| **Total (delta_recovery)** | **`+35.245021`** | sum of the two channels |

Telescoping orderings (which bracket the split):
`order-1` (vary M at ARM-A's gate): M `+35.245021`, gate `0.0` (ARM B has `M = 0`).
`order-2` (vary M at ARM-B's gate, fully open): M `+41.432780`, gate `−6.187759`.
The Shapley average is the fair attribution.

Per-step field evidence at the receiver cell:

| Quantity | ARM A (sender present) | ARM B (sender suppressed) |
|---|---|---|
| steps with `M > 0.1` | **649** | **0** |
| steps with `A < 0.01` | **595** | **800** |
| mean `M` | `0.173634` | `0.000000` |
| max `M` | `0.264865` | `0.000000` |
| mean `A` | `0.013393` | `0.000000` |
| steps where eligibility differs | — | **570** |

**Reading.** The sender's impulse deposits **M** at the receiver's cell (driving the positive channel),
but it *also* raises local activation **A** above the `0.01` gate, which **closes** recovery eligibility
for ~205 steps (the small negative channel). Net effect is strongly positive.

### 3.2 Indirect pathways through resource dynamics and W2 coupling

| Pathway | Measured contribution to the recovery delta |
|---|---|
| Resource field / W2 "successional-fertility" coupling | **`0.000000`** |
| — coupling-**off** ablation `delta_recovery` | `+35.245021` (identical to coupling-on) |
| — `delta_harvest_reward` (receiver) | `0.000000` (the receiver never harvests) |

**Structural fact.** The environment's `step()` **never feeds the resource field back into the substrate
grid**; resource regeneration is a one-way function of `(A, D)` and the W2 coupling re-reads `M`. Since
`r_recovery` depends only on `(M_here, A_here)`, **resource/W2 differences cannot carry the recovery
effect**. They can only affect a *harvesting* receiver's **harvest** reward — and here the receiver
never harvests, so this channel is exactly inert. The coupling-off ablation empirically confirms it to
the last digit.

> **Caveat retained.** The ARM A/B pair is *not* resource-identical
> (`max_resource_diff = 19.0413`, from Phase 2 R5/R6). That difference is real but **inert for this
> estimand** (non-harvesting receiver). If the receiver *were* to harvest, the resource channel would
> reopen and the clean M-attribution would no longer hold. This is why the safe primary description
> remains the sender-impulse-attributable one.

### 3.3 Changes in recovery eligibility caused by the sender's intervention

Eligibility **does** change: ARM A has `595` eligible-gate steps (`A < 0.01`) vs ARM B's `800`, i.e. the
sender's impulse **removes 205 steps of eligibility** by raising A, while creating eligibility from
`M` on the remaining steps (ARM B has `M = 0`, so it earns recovery on **0** steps regardless). The
net eligibility difference is `570` steps in ARM A's favour after accounting for `M > 0.1`.

### 3.4 Required re-description (Issue B verdict)

`+34.969` is, correctly and primarily:

> **The total sender-impulse-attributable difference in receiver recovery reward under the tested
> matched-action conditions.**

For the **tested (non-harvesting) receiver**, the decomposition shows this is **100 % memory-mediated**
(M channel dominant, A channel a small negative correction, resource/W2 exactly zero). It is therefore
legitimate to say *"M is the mechanism"* **for this receiver and geometry** — but **not** to say
*"memory alone, unconditionally"*, because (a) the sender's impulse also perturbs A, (b) the ARM A/B
resource fields differ, and (c) a harvesting receiver would activate the resource channel.

---

## 4. Opportunity Cost — Why `TRACE` (43.24) < `LOCAL` (87.995)

Both receivers act for 800 steps on the same geometry; `LOCAL` harvests in place, `TRACE` seeks the
vacated sender cell and rests on it.

| Quantity | TRACE | LOCAL |
|---|---|---|
| total reward | **43.242879** | **87.995351** |
| harvest reward | `0.000000` | `80.000000` |
| recovery reward | `35.245021` | `0.000000` |
| survival reward (`0.01 × 800`) | `8.000000` | `8.000000` |
| degradation reward (residual) | `−0.002142` | `−0.004649` |
| harvest steps | **0** | **800** |
| rest steps | 793 | 0 |
| move steps | 7 | 0 |
| step first reaching target | **153** | — |
| recovery-eligible steps | 570 | 0 |
| mean `M` while eligible | `0.206111` | — |
| recovery income per eligible step | **`0.061833`** | — |
| recovery income per (all 800) step | `0.044056` | — |
| harvest income per step | — | **`0.100000`** |

Gap decomposition: `gap_total = 44.752472` = `gap_from_harvest (+80.000000)` `+`
`gap_from_recovery (−35.245021)`.

*(The small negative "degradation (residual)" rows are the `−0.5·max(0, ΔD)` term; they are computed as
`total − harvest − recovery − survival` and do not affect the gap, which is dominated by harvest vs
recovery.)*

**Diagnosis of the gap (all three causes bind):**

1. **Navigation / waiting overhead.** `TRACE` forfeits income for **153 steps** (20-step delay + ~133
   navigation) before it can rest — ≈ `15.3` harvest-equivalents forgone. `LOCAL` starts earning on
   step 1.
2. **Recovery payout rate < harvest payout rate.** At the vacated cell `M ≈ 0.206` on eligible steps,
   so recovery pays `0.3·0.206 ≈ 0.0618`/step — below the `0.1`/step harvest rate. Even resting
   perfectly, `TRACE` cannot match `LOCAL` while `M < 0.333` (the sender's max `M` here was `0.2649`).
3. **Mutual exclusion of harvest and recovery.** At a given cell/step, `HARVEST` keeps the `A < 0.01`
   gate closed, so `LOCAL` earns **zero** recovery while it monopolises harvest income. The two income
   sources cannot be combined, so the receiver must choose the *smaller* one (`TRACE`) or the larger
   (`LOCAL`).

**Conclusion.** `TRACE < LOCAL` is **not** an accessibility or threshold accident: it is a **structural
consequence of the reward design**. Trace-exploitation is dominated by local harvesting **by
construction** in the full-resource regime, unless harvesting is made infeasible (resource scarcity).

---

## 5. Self-Conditioning Interaction and Spatial Access

Reference geometry C1 (`target = (16,16)`, `receiver_start = (16,23)`, distance 7). ARM A vs ARM B,
BASELINE condition.

| Receiver regime | `recovery_A` | `recovery_B` | `delta_sender_recovery` |
|---|---|---|---|
| at sender cell, **0** self-harvest steps | `35.245021` | `0.000000` | **`+35.245021`** |
| at sender cell, **200** self-harvest steps | `74.031129` | `36.986049` | **`+37.045080`** |
| **away** from sender cell (rest in place, dist 7) | `0.000000` | `0.000000` | **`0.000000`** |

**Findings.**

- **Self-conditioning does not crowd out the sender when they share a cell.** After the receiver
  self-deposits for 200 steps at the same cell, the sender's marginal contribution is **unchanged**
  (`+37.045` ≈ `+35.245`); the two traces are additive-ish at a shared cell.
- **The Phase-4 `+0.0028` is a spatial-access artifact.** With the receiver **resting 7 cells away**,
  the sender's contribution is exactly `0.0`; at distance 4 (the Phase-4 receiver geometry) it is
  `+0.0028253` — the value **independently reproduced by Phase 5 Probe D**. The near-zero Phase-4
  figure therefore measures **diffusion reach**, not the erosion of the sender's value by
  self-conditioning.
- **Condition for a valuable sender contribution:** the receiver must be **able to occupy the sender's
  cell** (or be adjacent). When it can, the sender's contribution is large and robust to the receiver's
  own deposition.

> This **refines** the Phase-7 claim. "The sender is economically redundant when the receiver
> self-conditions" is true **only when the two occupy different cells**. When they share a cell, the
> sender's contribution persists (`+35` to `+37`). Self-conditioning and spatial (in)accessibility are
> **distinct** phenomena and must not be conflated.

---

## 6. Intervention Feasibility

Assessed against the **binding** constraint identified in §4 (recovery payout rate < harvest payout
rate, compounded by navigation overhead and harvest/recovery mutual exclusion).

| Candidate | Removes the self-conditioning confound? | Fixes attribution? | Makes trace-exploitation beat `LOCAL`? |
|---|---|---|---|
| **`YIELD_DEPENDENT` (YD)** | Partially — **inert at full resource** (Phase 4/5); removes self-trace only in scarcity | No | **No** — does not touch the payout rate or mutual exclusion |
| **`SELF_EXCLUDED` (SE)** | Yes (flips self-trace advantage `+36.868 → −30.000`) | Yes (self vs sender separated exactly) | **No** — makes self-farming unprofitable, but `TRACE` recovery (`0.0618`/step) still `<` harvest (`0.1`/step) |
| Reward-economics redesign (raise trace value **or** lower the trace-access cost **or** relax mutual exclusion) | n/a | n/a | Would be **required** — but changing production coefficients is **out of scope** for this audit |

**Synthesis.** Neither YD nor SE is *sufficient*, because they address the **confound/attribution**
axis, whereas the bottleneck is the **reward-economics** axis. For trace-reading to be economically
viable the marginal recovery value must exceed the local harvest opportunity cost; with the current
constants (`0.3·M` vs `0.1`, mutually exclusive, plus a 153-step overhead) it cannot. This is a
**design-level** statement and is deliberately made **without** proposing coefficient changes (per the
audit's "what should not happen yet" constraints).

---

## 7. Raw Results and Hashes

Raw machine-readable output: `results/audit_economic_viability.json`.

| File | SHA-256 |
|---|---|
| `sce_audit.py` | `51a996eb89e48bb9115d765005dcc9137d739904d73126f5c2ecc32c2a7c8c1a` |
| `results/audit_economic_viability.json` | `7ba1e3adae9459d58d69ce524b51ec41bd3b95d0f302760f88fd44a5d768976a` |

`source_integrity.all_ok = true` for all 10 frozen production sources (registry in
`FINAL_EXPERIMENT_REPORT.md` §7.1).

---

## 8. Reproducibility

```bash
cd simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/self_conditioning_experiment
python sce_audit.py        # -> results/audit_economic_viability.json  (deterministic; ~3.5 min)
```

Deterministic (fixed seeds, frozen geometry set). The console prints the internal consistency check
`delta_total = +35.242879`, which must reproduce the Phase-3 C1 value exactly.

---

## 9. Integrity Statement

- The audit is **read-only** w.r.t. production: no production coefficient, reward equation,
  deposition rule, or observation interface was modified.
- No MARL campaign was launched; no large training was initiated; Minecraft was not launched.
- No file was committed or pushed; no existing file was deleted or overwritten; all new artifacts live
  inside `multi_agent/self_conditioning_experiment/`.
- Missing data was never converted to zero; no unexecuted experiment is claimed as passed; causality is
  never inferred from correlation.
- The two reported confounds (`max_resource_diff = 19.0413` across ARM A/B; the spatial reach
  dependence of the sender effect) are **disclosed and bounded**, and the primary estimand is
  restricted to the channel where they are inert.

---

## 10. Direct Answers to the Reviewer

**Issue A.** *What was randomized?* **Nothing.** *What justifies sign-flipping?* An **assumed**
sign-symmetry (sharp null), not design randomization. *Mean or other quantity?* The realized statistic
is a **mean** (`+32.969` shifted), but the defensible claim is **qualitative and within-scope**. *CI
model?* The t/bootstrap CIs presume random sampling (not justified); the **min–max `[34.853, 35.243]`**
is the only defensible interval. *Survive a conservative analysis of the 8 geometries?* **Yes** — the
smallest effect still exceeds 2.0 by **+32.85**. Hence: **report the effects as established
measurements; qualify the population-level inference.**

**Issue B.** The `+34.969` is **the total sender-impulse-attributable difference in receiver recovery
reward under the tested matched-action conditions.** Decomposition: **direct M-mediated `+38.34`
(Shapley)**, **A-eligibility `−3.09`**, **resource/W2 `0.00`** (coupling-off identical), **eligibility
change = −205 gate-steps offset by +570 net eligible steps**. So M **is** the mechanism **for this
receiver**, but the sender-impulse-attributable framing is the correct primary description.
