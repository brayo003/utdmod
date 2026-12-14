# Phase 12 — Sender / Receiver Economic Accounting (Deliverable 5)

**Phase:** 12 — Substrate Interaction Economics and Viability Audit
**Scope:** Phase E. Determine whether the sender has an incentive to create useful traces, and
whether any existing regime supports a **mutually** beneficial substrate-mediated interaction.
**Evidence files:** `results/phase12_sender_accounting.json`, `results/phase12_joint_deposition.json`,
`results/phase12_selfcondition_control.json`, `results/phase12_results.json` (`phase_E`).

---

## 1. The four distinct conditions (kept separate per spec §6)

| condition | definition | measured under test |
|---|---|---|
| **1. positive receiver benefit** | receiver total (trace) > receiver total (no trace) | YES (sequential & joint) |
| **2. positive sender benefit** | sender total (trace world) > sender total (baseline) | ≈ 0 (neutral) |
| **3. positive combined benefit** | (sender+receiver) > (sender+receiver baseline) | YES (both regimes) |
| **4. simultaneous benefit for both** | conditions 1 **and** 2 | **NO** |

Conditions 1–3 are **not** interchangeable. A positive combined benefit can coexist with a
**zero** sender benefit (one-sided externality), which is exactly what the data show.

---

## 2. Sender accounting (sequential regime, `phase12_sender_accounting.json`)

The two sender schedules differ **only after the sender vacates the trace cell** — this isolates the
sender's post-vacate behaviour.

| quantity (R = 100) | `sender_rest` | `sender_continue` |
|---|---|---|
| sender return | 47.99529478899204 | 87.59139731914017 |
| receiver trace return | 130.26735917662398 | 130.29759819464263 |
| receiver local return | 87.99535040835393 | 87.9953503760805 |
| `receiver_gain_vs_local` | **+42.272008768270055** | +42.30224781856214 |
| `sender_gain_vs_local` | **+4.986087205338663e-07** | **−7.455014383594971e-09** |
| `combined_trace` | 178.26265396561604 | 217.8889955137828 |
| `combined_gain_vs_both_local` | **+2.2719593530970315** | **+41.89830090126378** |
| `sender_marginal_recovery` | 73.27188159582352 | 73.302120613969 |

### Findings

1. **The sender pays no deposition cost.** Deposition (`M` build-up) is an unconditional by-product
   of `HARVEST`, which the sender would perform anyway. There is no reward term that debits the
   sender for creating memory. `sender_gain_vs_local ≈ 4.99e-7 ≈ 0`.
2. **The sender's own return is neutral.** Whether the receiver exploits the trace or not, the
   sender's total is essentially identical (`≈ 0` difference). The sender is neither helped nor
   harmed by being exploited.
3. **Combined benefit depends on the sender's post-vacate choice:**
   - if the sender **rests** (idle) → combined +2.27 (the receiver's gain is almost entirely offset
     by the sender's forgone harvesting);
   - if the sender **continues** harvesting elsewhere → combined **+41.90**.
   The distinction matters: "combined" is only strongly positive when the sender keeps contributing.

At `R = 1` the same structure holds but magnitudes grow (`sender_rest` combined
`+53.66084686274396`; `sender_continue` combined `+65.18191405486061`), because the harvest baseline
depletes while recovery does not.

---

## 3. Receiver accounting and the self-conditioning confound

The receiver's gross recovery must be decomposed into (a) what it could obtain alone and (b) the
sender-attributable increment.

`phase12_selfcondition_control.json` (R = 100, dwell 400):

| arm | total | recovery | eligible steps |
|---|---|---|---|
| `local_stat` | 87.99535040835393 | 0.0 | 0 |
| `self_own` | 125.50831654659349 | 68.5128396322068 | 227 |
| `trace_hrest` | 130.26735917662398 | 73.27188159582352 | 307 |
| `trace_hrest_suppress` | 56.99522854339494 | 0.0 | 0 |

- Receiver **gross** benefit vs LOCAL: `+42.272008768270055`
- Receiver **self-generated** benefit vs LOCAL: `+37.51296613823956` (88.7 %)
- Receiver **sender-attributable** benefit (vs self): `+4.759042630030493`

**Interpretation:** the receiver's *additional* recovery reward is `+42.27` vs an independent
harvester, but `+37.51` of that would accrue even without any sender (self-conditioning). Only
`+4.76` is attributable to the sender's separate trace. This is the boundary the spec draws between
"gross recovery reward" and "net economic benefit".

---

## 4. Joint co-located regime: a material inter-agent increment

`phase12_joint_deposition.json` (both co-harvest `CENTER` for 400 steps, then regime A: sender
vacates & continues, receiver rests on the co-built cell). R = 100:

| agent | return | harvest | recovery | eligible steps | move steps |
|---|---|---|---|---|---|
| sender | 87.59150792744673 | 79.59999999999975 | 0.0 | 0 | 4 |
| receiver | 161.46841952085245 | 40.0000000000003 | 113.47305846048776 | 301 | 0 |
| **combined** | **249.05992744829916** | | | | |

vs `both_local_baseline` combined `175.990694612519` → **combined `+73.06923283578016`**.

Receiver-arm comparison (R = 100):

| arm | receiver total |
|---|---|
| `C_suppress_receiver_rests` (receiver builds the cell alone; sender impulse withheld) | 123.49585271088026 |
| `S_receiver_self_conditions` (receiver on its own separate cell) | 122.84428749187775 |
| `A_..._receiver_rests` (joint co-built cell) | 161.46841952085245 |

- `receiver_joint_minus_suppress = +37.97256680997219` ← **sender-attributable** under co-location
- `receiver_joint_minus_self = +38.6241320289747`
- combined `+73.07` over both-local.

**This is the one regime where the sender-attributable increment is economically material (~8× the
sequential `+4.76`).** It arises because two deposits add on a cell far below saturation
(`M ≈ 1.45` vs `0.93` single), roughly doubling the receiver's recovery.

### But is the sender better off? (condition 2 again)

Sender return: joint regime A `87.59150792744673` vs both-local `87.9953473062595` → the sender is
**−0.40** (it spent 4 move steps). So even here:
- receiver benefit: **strongly positive**;
- sender benefit: **≈ 0 / slightly negative**;
- combined benefit: **positive (+73.07)**;
- **simultaneous benefit for both: NO** (the sender captures none of the increment).

---

## 5. Sender cost of deposition (explicit)

| cost channel | present? | evidence |
|---|---|---|
| explicit deposition reward penalty | **no** | no reward term depends on creating `M` |
| forgone harvesting to deposit | **no** (deposition is incremental to normal harvesting) | `sender_gain_vs_local ≈ 0` |
| structural degradation from harvesting | negligible | `degradation ≈ −0.0047` over 800 steps |
| opportunity cost of vacating | small (4 move steps ≈ 0.4 reward) | joint A sender `−0.40` vs both-local |
| sender's own recovery benefit | none (never rests on its own trace in these schedules) | `sender.recovery = 0` |

**The sender has no positive incentive to create a useful trace**, because it cannot appropriate any
of the value (creator-agnostic, cell-local reward), while it *can* marginally lose by diverting
steps to vacate a cell for a receiver.

---

## 6. Answer: does any existing regime support *mutually* beneficial interaction?

**No.** Across every tested regime:

| regime | receiver benefit (vs self) | sender benefit | both positive? |
|---|---|---|---|
| sequential, dwell 400 | +4.76 | ≈ 0 | no |
| joint co-located, dwell 400 | +38.62 | ≈ 0 / −0.40 | no |

The substrate supports a **one-sided externality**: a receiver can gain materially by resting on a
co-located, jointly-deposited cell, but the sender gains nothing. Because no reward term ties sender
payoff to receiver payoff, the interaction is **not mutually beneficial** and **not self-sustaining**:
absent an exogenous reason to co-locate, the sender has no incentive to deposit where the receiver
will rest.

This distinction (conditions 1–4 above) is the crux of the Phase-12 verdict.
