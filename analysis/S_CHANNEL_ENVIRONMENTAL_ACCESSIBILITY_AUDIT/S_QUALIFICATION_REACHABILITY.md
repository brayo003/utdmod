# S_QUALIFICATION_REACHABILITY

**Deliverable §5 / §10.3** — the joint simultaneous-qualification analysis over ≥120
continuous seconds of game time.

Method: the **verbatim Java single-cell step** (from the prior reference harness) is driven by
candidate impulse sequences. No production equation, coefficient, threshold, timer or gate is
modified. Machine output: `results/joint_qualification.json`.

The stability predicate (Java `SubstrateState.update`):
`prevA ∈ [0.08, 1.0] AND prevM ≥ 0.03 AND prevD ≥ 0.05 AND burst < 0.04`;
`stabilityTimer += dt` when true else **reset to 0**;
`stabilityFormationGate = rampGate(stabilityTimer, 120, 180)` → 0 until **120 s** of *unbroken*
stability, then a linear ramp to 1.0 at 180 s.

S then builds as:
`dS = sBuildGain·min(M/(1+M), D/(1+D))·stabilityGate·coherenceGate·(1−S) + recenter − impulseLoss − rateLoss`.

---

## 1. Constant-input sweep — the qualifying band

Sweeping a **constant per-step impulse** (the idealised "perfectly steady disturbance"):

| per-step impulse | A (steady) | M | D | burst | stable? |
|---|---|---|---|---|---|
| 0.0050 | 0.0347 | 0.07 | 0.24 | 0.0050 | no (A<0.08) |
| 0.0100 | 0.0757 | – | – | 0.0100 | no (A<0.08) |
| **0.0114** | **≈0.0800** | ≥0.03 | ≥0.05 | 0.0114 | **yes (lower edge)** |
| 0.0200 | ≈0.088 | ≥0.03 | ≥0.05 | 0.0200 | yes |
| 0.0300 | ≈0.133 | ≥0.03 | ≥0.05 | 0.0300 | yes |
| **0.0397** | 0.1707 | ≥0.03 | ≥0.05 | 0.0397 | **yes (upper edge)** |
| 0.0402 | 0.2802 | – | – | 0.0402 | **no (burst ≥ 0.04)** |

**Qualifying band: per-step impulse ∈ ≈ [0.0114, 0.0397].** Below it A never reaches 0.08;
at/above 0.04 the burst ceiling is breached and the conjunction fails permanently.

*(Note the A discontinuity at the ceiling: inside the band S forms and self-attenuates
`effectiveExternal = external·(1−0.6·S)`, pulling A down toward the 0.08 floor; above the band
no S forms, so A is un-attenuated and settles higher. The band is self-stabilising at its
lower edge — the system locks A to the 0.08 gate.)*

---

## 2. Does the conjunction actually form S? (120 s + continuous test)

Mid-band run (per-step impulse = 0.0255, 700 s):

| event | step | game time |
|---|---|---|
| first conjunction true | 362 | 90.5 s |
| stability gate first > 0 (120 s unbroken) | 842 | **210.5 s** |
| stability gate reaches 1.0 | 1561 | 390.0 s |
| S first above neutral (0.5) | 842 | 210.5 s |
| **S maximum** | — | **0.7288** |
| max continuous stability timer | — | **609.5 s** |

**Finding: YES.** A sustained per-step impulse inside the band produces full formation —
S rises from 0.5 to **0.729** and the stability gate saturates. The mechanism is *reachable*;
the question is whether existing environmental mechanics can feed the band for 120 s unbroken.

---

## 3. Environmental-magnitude candidates

Constant per-step impulses at the real action magnitudes (`results/joint_qualification.json`
→ `environmental_constant_inputs`):

| source (constant) | per-step impulse | in band? | stable? |
|---|---|---|---|
| movement **per-event** | 0.0030 | no (below) | no |
| movement **5-tick accumulated** (walk) | ≈0.0150 | **yes** | **yes** |
| movement **5-tick accumulated** (sprint) | ≈0.0220 | **yes** | **yes** |
| deep mining | 0.0015 | no | no |
| exploration | 0.0010 | no | no |
| forestry mature | 0.0250 | **yes** | **yes** (but sparse) |
| portal | 0.0500 | no (above) | no (burst) |
| bulk build / enchant | 0.0100 | no (just below) | no |
| mining stone **base, un-amplified** | 0.0420 | no (above) | no (burst) |

---

## 4. Realistic mining sequences (rate-multiplier included)

| sequence | burst max | max stability timer | stable fraction | S max |
|---|---|---|---|---|
| fast mining (1 break/step) | 0.2890 | 3.00 s | 0.0050 | 0.500 (no formation) |
| mining 1 per 2 steps | 0.0842 | 7.25 s | 0.0121 | 0.500 |
| mining 1 per 8 steps | 0.0105 | 0.25 s | 0.0071 | 0.500 |

**Finding:** mining **never** forms S. Even the slowest mining rhythm fails — because either
the rate-amplified impulse pushes burst over 0.04 (fast) or A/M/D fall out of their windows
between breaks (slow). The rate multiplier is the binding antagonist: the impulse that would
raise A also saturates the burst EWMA.

---

## 5. Joint-qualification verdict

| question | answer | tier |
|---|---|---|
| Is the conjunction mathematically reachable? | **Yes** (band [0.0114, 0.0397]) | UNIT/REFERENCE-tested |
| Can a *constant* environmental input reach it? | **Yes** — only if the per-step input is a sustained movement accumulation (≈0.015–0.022) or dense forestry | BOUNDED INFERENCE |
| Can mining reach it? | **No** — base 0.042 ≥ ceiling; rate multiplier worsens it | REFERENCE-tested |
| Can it persist ≥120 s? | **Yes, in principle** — but requires *unbroken* sustained locomotion; the 120 s timer resets on any lapse | REFERENCE-tested |
| Was it demonstrated in the archived campaign? | **No** — 0 qualifying snapshots, stability timer never advanced | RECONSTRUCTED (§`S_EXISTING_CAMPAIGN_RECONSTRUCTION.md`) |

**Restrictive condition identified:** formation requires the environment to hold a
**per-integration-step** impulse in **0.0114–0.0397** for **≥120 s without lapse**. The
existing mechanic that can produce this — *continuous same-chunk locomotion* — is not a
mechanic the substrate is designed around, and no action in the archived campaign sustained it.
