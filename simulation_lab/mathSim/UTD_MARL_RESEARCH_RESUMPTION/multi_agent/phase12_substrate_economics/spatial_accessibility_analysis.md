# Phase 12 — Spatial Accessibility Analysis (Deliverable 3)

**Phase:** 12 — Substrate Interaction Economics and Viability Audit
**Scope:** Decompose *accessibility* into its distinct physical stages and identify which one binds.
Read-only w.r.t. all frozen production code.
**Evidence files:** `results/phase12_results.json` → `phase_B`, `phase_D2`;
`results/phase12_selfcondition_control.json`; `results/phase12_joint_deposition.json`.

---

## 1. Why distance alone is not a mechanism

The prior audit observed that a receiver placed at distance 4 or 7 from the sender received an
effect indistinguishable from the sender-suppressed control. Per the Phase-12 spec (§3) this must
**not** be read as "sender-created substrate effects do not exist". Distance is a *composite* of
eight separable stages:

1. sender→trace deposition location,
2. trace persistence after sender departure,
3. receiver starting position,
4. receiver movement trajectory,
5. receiver arrival at the trace location,
6. memory remaining on arrival,
7. recovery eligibility on arrival (`A<0.01 ∧ M>0.1`),
8. actual recovery reward accumulated afterwards.

This document quantifies each. No new coefficient or equation is introduced; all quantities are read
from the frozen env.

---

## 2. Deposition location and the distance profile

`phase_B` downgrades a single sender (HARVEST at `CENTER = (16,16)` for `t_dwell = 150`, then vacate
to `(16,12)`), recording the memory field along the column `(16,16)…(16,23)` = distances `0,1,2,3,4,7`.

| distance | peak M | M at t_dwell | M final | peak A |
|---|---|---|---|---|
| **0** | **0.2648646601** | 0.2414142405 | 0.1620366726 | 0.2652385848 |
| 1 | 0.031695885 | 0.0208587649 | 0.0307526943 | 0.0670175337 |
| 2 | 0.0023598334 | 0.0001211173 | 0.0023598334 | 0.0166430776 |
| 3 | 0.0001038995 | 2.815e-07 | 0.0001038995 | 0.0043410059 |
| 4 | 3.1085e-06 | 7e-10 | 3.1085e-06 | 0.0012023347 |
| 7 | 6.811e-07 | 0.0 | 6.811e-07 | 0.000932026 |

**Finding (accessibility is deposition-location-bound).** The trace decays by roughly one order of
magnitude per cell of distance (diffusion + anti-diffusion + forgetting). Only the **deposition cell
itself (d = 0)** reaches `M > gate_M = 0.1`. Every neighbouring cell (`d ≥ 1`) peaks **below** the
`M > 0.1` recovery gate, so a receiver parked at distance ≥ 1 accumulates **zero** recovery reward
regardless of the sender. `phase_B.distance_profile` and `test_phase12_analysis.test_spatial_distance_decay`
assert this monotone decay and the `d≥1 below gate_M` fact.

This is a **geometric-access** limitation, *not* a memory-decay or activation-eligibility limitation
in isolation: the trace exists, but its amplitude at `d ≥ 1` never reaches the reward gate.

---

## 3. Trace persistence and the arrival window

At the deposition cell (`d = 0`):

- `center_peak_M = 0.2648646601` (dwell 150)
- `center_M_at_leave = 0.2414142405` (when the sender vacates at `t=150`)
- `center_M_final = 0.1620366726` (at `t = 800`)
- `center_steps_to_drop_below_gate_M = null` → **the trace never falls below `M > 0.1` within the
  800-step horizon.**

**Finding (persistence is not binding).** Memory persistence is *not* the constraint: once the trace
is above the gate it stays above it for the whole horizon. Therefore the previously observed
distance-4/7 null is **not** caused by memory decay during travel; it is caused by geometry
(§2) — the trace never exists at those cells.

### Activation-eligibility delay (`A` decay)

Deposition also raises `A`. The recovery gate needs `A < 0.01`. After the last harvest at `t = 150`:

- `center_first_eligible_offset_after_leave = 80` → the gate first opens **80 steps** after the
  sender stops depositing (time for `A` to decay below 0.01).
- `center_eligible_window_steps_after_leave = 570` → **570** eligible steps remain in the horizon.

**Finding (eligibility imposes a fixed arrival latency, not a distance penalty).** A receiver that
arrives immediately after the sender vacates must wait ~80 steps before recovery can begin. This is a
*temporal* cost (≈80 wasted steps) independent of the sender–receiver distance.

---

## 4. Receiver trajectory and arrival

The crux sweep (`phase_D2`) exercises a **non-idle** receiver: harvest locally at `RCV = (16,20)`
until `t_move = t_dwell + 90`, then relocate to `CENTER` (4 moves) and REST. At `R = 100`, dwell 400:

| quantity | value |
|---|---|
| receiver harvest steps | 490 (yield 49.0) |
| receiver move steps | 4 |
| receiver rest steps | 306 |
| receiver eligible steps | 307 |
| recovery reward | 73.27188159582352 |
| `trace_hrest.total` | 130.26735917662398 |

The receiver spends only **4** steps moving (the geometry is 4 cells apart), so movement overhead is
`0.1 × 4 = 0.4` reward — negligible. Because `t_move = t_dwell + 90 > t_dwell + 80`, the receiver
arrives **after** the activation gate has opened, so it loses no eligibility to travel.

**Finding (arrival timing is controllable).** With a documented schedule the receiver can time
arrival so the gate is already open; the only irreducible cost is the 4-step relocation.

---

## 5. The decisive distinction: "separate trace cell" vs "own cell"

The single most important accessibility result is from `phase12_selfcondition_control.json`, which
adds the missing arm flagged by the preceding audit: does the receiver reproduce the gain by resting
at its **own** cell (self-conditioning) rather than relocating to the sender's trace cell?

| arm (R = 100, dwell = 400, t_move = 490) | total | recovery | eligible steps |
|---|---|---|---|
| `local_stat` (harvest own cell, full horizon) | 87.99535040835393 | 0.0 | 0 |
| `self_own` (harvest own cell, then REST at own cell) | 125.50831654659349 | 68.5128396322068 | 227 |
| `trace_hrest` (harvest own cell, relocate, REST at sender cell) | 130.26735917662398 | 73.27188159582352 | 307 |
| `trace_hrest_suppress` (sender impulse withheld) | 56.99522854339494 | 0.0 | 0 |

Derived (`_derived`):

| quantity | value |
|---|---|
| `trace_hrest − local` | **+42.272008768270055** |
| `self_own − local` | **+37.51296613823956** |
| `trace_hrest − self_own` (sender's separate-cell added value) | **+4.759042630030493** |

**Finding (the sequential-trace advantage is 88.7 % self-generated).** The receiver's `+42.27`
advantage over independent harvesting is **reproducible at 88.7 %** (`37.513 / 42.272`) by resting
at its **own** cell. Relocating to the sender's separate, pre-aged trace cell adds only **`+4.76`**.
This `+4.76` is *identical* at `R = 10` and `R = 1` (structurally an activation-timing residual, not
a resource effect). The `+4.76` residual **is** real sender-attributable influence, but it is small.

**Why the residual is small (structural).** In the sequential geometry the receiver must harvest
while it waits for the sender to vacate (it cannot rest at a cell the sender is actively harvesting,
because the sender's impulses keep `A ≥ 0.01` there). By the time it can rest, the receiver has
already deposited roughly as much `M` at its *own* cell as the sender deposited at `CENTER`. Hence
the two candidate cells carry comparable memory, and the sender's separate cell confers almost no
additional recovery.

---

## 6. When accessibility *does* produce a material inter-agent effect: co-location

The counter-case is `phase12_joint_deposition.json`. Here **both** agents co-harvest the **same**
cell (`CENTER`) for `D = 400` steps, so the shared cell accumulates `M` from two depositors
(`phase_C` two-depositor peak at dwell 400 = `1.4458973746`, vs `0.9306667485` for one).

At `R = 100` (regime A: sender vacates & keeps harvesting; receiver rests on the co-built cell):

| arm | receiver total | receiver recovery | eligible steps |
|---|---|---|---|
| `both_local_baseline` | 87.99534730625949 | 0.0 | 0 |
| `C_suppress_receiver_rests` (sender impulse withheld) | 123.49585271088026 | 75.50029672807236 | 316 |
| `S_receiver_self_conditions` (separate own cell) | 122.84428749187775 | 74.84873595171348 | 313 |
| `A_..._receiver_rests` (joint co-built cell) | 161.46841952085245 | 113.47305846048776 | 301 |

Derived: `receiver_joint_minus_suppress = +37.97256680997219`,
`receiver_joint_minus_self = +38.6241320289747`,
`receiver_joint_minus_local = +73.47307221459296`.

**Finding (co-located deposition is the accessible regime).** When both agents deposit on the *same*
cell, the shared memory (avg `M ≈ 1.26` while eligible) roughly **doubles** the receiver's recovery
reward versus its self-built alternative (`75.5 → 113.5`). The sender-attributable increment grows
from `+4.76` (separate cells) to **`+37.97`** (shared cell). Accessibility therefore depends not on
raw distance but on **whether the sender's deposition lands on the cell the receiver will rest on**.

---

## 7. Summary of accessibility stages

| stage | binding? | measurement |
|---|---|---|
| deposition location | **YES (off-cell)** | trace amplitude < `gate_M` for all `d ≥ 1` |
| trace persistence | no | never drops below gate within 800 steps |
| receiver start position | yes (sets travel length) | 4-cell separation here |
| receiver trajectory | controllable | 4 move steps |
| receiver arrival | controllable | `t_move = t_dwell + 90 > 80` |
| memory on arrival | ≥ gate at `d=0` | `M_at_leave = 0.2414` at dwell 150 |
| recovery eligibility on arrival | fixed 80-step latency | `A` decay |
| accumulated recovery | yes, if co-located | `+4.76` separate vs `+37.97` co-located |

**Mechanism verdict (spatial):** the distance-4/7 null is a **geometric-access** consequence — the
trace never reaches the recovery gate off the deposition cell. It is *not* memory decay during
travel and *not* an activation-eligibility failure. The only way for a sender's deposition to reach a
receiver's usable recovery state is for the receiver to rest **on the deposition cell**, and the
material inter-agent effect requires **both** agents to deposit on that same cell.
