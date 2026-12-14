# Phase 12 — Economic Break-Even Analysis (Deliverable 4)

**Phase:** 12 — Substrate Interaction Economics and Viability Audit
**Scope:** The central phase. Independently reconstruct the break-even arithmetic, answer the eight
required questions, and produce a break-even table with every input traceable.
**Evidence files:** `results/phase12_results.json` (`phase_C`, `phase_D`, `phase_D2`),
`results/phase12_selfcondition_control.json`, `results/phase12_joint_deposition.json`,
`results/phase12_sender_accounting.json`.

---

## 1. The two income sources (exact arithmetic)

The receiver chooses, per cell/step, between two **mutually exclusive** incomes (§ Phase A):

```
harvest(step)  = 1.0 · min(0.1, res_here)       = 0.1      at a full cell
recovery(step) = 0.3 · M_here                    (when A_here < 0.01 ∧ M_here > 0.1)
```

Break-even (per step, abundant resource):

```
0.3 · M  =  0.1      ⟹      M  =  1/3  ≈  0.3333333
                    ⟹      M > 1/3  ⟹  recovery beats harvest on that step
```

---

## 2. The eight required questions

### Q1 — How much recovery reward is required to compensate forgone harvesting?
`phase_C.question_1_...`: `abundant_res_harvest_rate_per_step = 0.1`,
`required_recovery_rate_per_step = 0.1`, `required_M = 0.33333333333333337`.
→ **`M > 1/3` at the trace cell while resting.** Achieved recovery rate at best M = `0.3 × 2.0926 = 0.62778860625`/step.

### Q2 — How many eligible recovery steps are required to break even?
**None (per-step framing).** Once `M > 1/3` each individual resting step is profitable versus the
forgone harvest step, so no **minimum count** of eligible steps is needed. The legacy full-horizon
frame (`Σ M ≥ 0.1·800/0.3 = 266.67`) is superseded (`question_2_...legacy_full_horizon_frame_sumM = 266.6666666666667`).

### Q3 — What is the maximum tolerable approach overhead?
**Unbounded while `M > 1/3`.** Movement/waiting steps can be spent harvesting at `0.1`/step, so they
add **no** per-step opportunity loss while resource remains elsewhere. Overhead is *not* the binding
constraint; the binding constraint is `M > 1/3` at the trace cell while resting
(`question_3_....binding_constraint`).

### Q4 — How does trace persistence affect the break-even point?
Persistence sets *how many steps* the `M > 1/3` condition remains true. At `d = 0` the trace **never**
falls below the `M>0.1` gate in 800 steps, and stays above `1/3` for dwell ≥ 200 long enough to
cover the remaining horizon. Longer persistence therefore monotonically increases the achievable
margin; it never *raises* the threshold (the threshold `1/3` is coefficient-fixed).

### Q5 — How does initial resource availability affect the opportunity cost?
Larger initial resource ⇒ the harvest alternative stays at its `0.1`/step ceiling longer ⇒ the
opportunity cost of resting is *higher* (you forgo a full-rate harvest). Measured: the
`trace − local` margin is **smallest** at `R = 100` (`+42.27`) and **largest** at `R = 1` (`+53.00`),
because at low R the harvest baseline collapses (resource depletes) while recovery is
resource-independent (`phase_C.numeric_verification_crux_sweep`).

### Q6 — Under what conditions does recovery become competitive with harvesting?
When the cell the receiver rests on carries `M > 1/3` at the moment of resting. This requires a
deposit dwell of **≥ 200 steps** for a single depositor (`single_sender_dwell_first_exceeding_break_even = 200`),
or less wall-clock with two co-located depositors (§5).

### Q7 — Can the existing reward equations ever make trace exploitation competitive without changing coefficients?
**Yes.** `question_7_competitive_without_coefficient_change = true`. `reward_recovery/baseline = 0.3`
and the memory saturation (`≈ 2.0`) exceeds `1/3` by a factor of ~6, so no coefficient change is needed.

### Q8 — Are there existing resource or substrate regimes where this happens naturally?
**Yes, within a clearly identified subset** (co-located joint deposition — §5). Not in the
general/sequential case (self-conditioning dominates — §6).

---

## 3. Break-even table (all inputs traceable)

`R` = initial resource; `M_peak` measured; `rec/step = 0.3·M`; `Δ = rec/step − 0.1`;
`viable` from `phase_C.numeric_verification_crux_sweep`.

### Sequential single-sender regime (`phase_D2`, dwell 400, non-idle receiver)

| R | local best total | trace_hrest total | trace_suppress total | Δ(trace−local) | M_peak | rec/step at M_peak | viable? |
|---|---|---|---|---|---|---|---|
| 100.0 | 87.99534677106438 | 130.26735917662398 | 56.99522854339494 | **+42.27201240555961** | 0.9317842842 | 0.2795 | true |
| 10.0 | 59.92033933915623 | 104.38723894300836 | 31.12168723153890 | **+44.46689960385213** | 0.9317842842 | 0.2795 | true |
| 1.0 | 42.38425220970501 | 95.38723894300838 | 22.12168723153890 | **+53.00298673330337** | 0.9317842842 | 0.2795 | true |

Net of *self-conditioning* (the correctness check — see §6):

| R | trace − local | self_own − local | **trace − self_own (sender-attributable)** |
|---|---|---|---|
| 100.0 | +42.272008768270055 | +37.51296613823956 | **+4.759042630030493** |
| 10.0 | +64.71809513445973 | +59.95905250442939 | **+4.7590426300303506** |
| 1.0 | +64.71809513445976 | +59.9590525044294 | **+4.759042630030365** |

### Joint co-located regime (`p12_joint_deposition`, D = 400)

| R | receiver joint total | receiver suppress | receiver self | receiver local(BC) | joint−suppress | joint−self | joint−local | combined joint−bothlocal |
|---|---|---|---|---|---|---|---|---|
| 100.0 | 161.46841952085245 | 123.49585271088026 | 122.84428749187775 | 87.99534730625949 | **+37.97256680997219** | **+38.6241320289747** | **+73.47307221459296** | **+73.06923283578016** |
| 1.0 | 121.9684195208528 | 83.99585271088054 | 94.44989181713427 | 30.66364559725457 | **+37.97256680997221** | **+27.518527703718533** | **+91.30477392359823** | **+89.6462515743315** |

Combined regime B (both rest after co-harvesting): `combined_jointB_minus_both_local = +34.26481869662808`
(R = 100) / `+78.93772188832207` (R = 1).

---

## 4. Sender vs receiver vs combined (kept separate)

From `phase12_sender_accounting.json` (R = 100, sequential, `sender_rest`):

| quantity | value |
|---|---|
| `receiver_gain_vs_local` | **+42.272008768270055** |
| `sender_gain_vs_local` | **+4.986087205338663e-07** (≈ 0) |
| `combined_gain_vs_local` | +42.2720092668788 |
| `combined_gain_vs_both_local` | **+2.2719593530970315** |
| `sender_marginal_recovery` | 73.27188159582352 |

`sender_continue` (R = 100): `sender_gain_vs_local = −7.455014383594971e-09` (≈ 0),
`combined_gain_vs_both_local = +41.89830090126378`.

**Sender's own return is neutral (≈ 0) in the sequential regime**: the sender vacates the trace cell
and is essentially unaffected by whether the receiver exploits the trace. The combined benefit
therefore depends on what the sender does *after* vacating:
- sender rests (stops working): combined gain only **+2.27**;
- sender continues harvesting elsewhere: combined gain **+41.90**.

No sender benefit is *positive*; the sender is a **passive externality source** (see
`sender_receiver_accounting.md`).

---

## 5. Viability region (analytical)

```
                 ┌────────────────────────────────────────────────────────────┐
                 │  recovery beats harvest  ⟺  M > 1/3  (per step, per cell)   │
                 └────────────────────────────────────────────────────────────┘
   M achievable:  1 depositor, dwell d :  M(d) ≈ rises with d, saturates ≈ 2.0
                  2 depositors, dwell d:  M(d) ≈ ~1.6× the single-depositor curve
   ⟹ single-depositor viability onset : d = 200 steps
   ⟹ co-located (2-depositor) onset   : earlier (M ≈ 0.495 at only d = 150)
```

**The break-even equation the system must satisfy is `M_cell > 1/3`, and the only thing that changes
is how much `M` is deposited on the cell the receiver rests on.** Hence:
- **sender's separate cell** → receiver's own cell substitutes → margin ≈ `+4.76`;
- **shared cell** → deposits add → margin ≈ `+37.97`.

---

## 6. The decisive self-conditioning correction

The naive comparison `trace − local` (§3, top table) is a **false positive** for *inter-agent*
viability, exactly as the Phase-12 spec §5 warns. The receiver can reach `M > 1/3` at its **own**
cell by harvesting there (unconditional deposition). The corrected estimand is `trace − self_own`:

**`+4.759`** (sequential) — i.e. the sender's separate trace adds only ~11 % of the naive `+42.27`.

This correction does **not** invalidate the break-even criterion; it changes *who* satisfies it. The
criterion `M > 1/3` is met in both the sequential and joint regimes. What the correction shows is
that meeting it is **mostly attributable to the receiver's own deposition**, except when the two
agents deposit on the same cell.

---

## 7. Does any tested regime reach break-even?

| regime | reaches `M > 1/3`? | receiver beats self/LOCAL? | sender-attributable material? | verdict |
|---|---|---|---|---|
| sequential, dwell 150 (prior audit) | **no** (`M = 0.2649`) | no | n/a | unviable |
| sequential, dwell ≥ 200 | yes | yes vs LOCAL, but **no** vs self | **no** (`+4.76`) | self-conditioned |
| joint co-located, dwell 400 | yes (`M ≈ 1.45`) | **yes** vs LOCAL **and** self | **yes** (`+37.97`) | **viable subset** |

**Explicit statement:** no *sequential* regime reaches inter-agent break-even (the sender's separate
trace is dominated by self-conditioning). A *co-located joint-deposition* regime **does** reach
break-even and produces a positive net advantage (§5). The limiting factor is therefore **spatial
co-location of deposition**, not the reward coefficients.
