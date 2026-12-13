# ORACLE V2 EXPERIMENT SPEC — Pre-B6 Dwell-Then-Rest Feasibility Diagnostic

**Status:** REGISTERED (binding as of this commit; committed before any v2 run).
**Supersedes:** nothing. Oracle v1 (Outcome 5) stands as registered. v2 tests a strategy class v1 could not express.
**Isolation:** new code and artifacts only in `multi_agent/pre_b6_oracle_v2/`. No production env, reward, substrate, B5/B5.1/2b-D artifact or checkpoint is modified.

---

## 0. Registration record

* Governing input: `check.txt` prompt 1 (this spec) + sequencing meta-rule.
* Stage 0 source check: [`ORACLE_V2_SOURCE_CHECK.md`](ORACLE_V2_SOURCE_CHECK.md) / [`ORACLE_V2_SOURCE_CHECK.json`](ORACLE_V2_SOURCE_CHECK.json).
* **§4.3 resolved (decision):** the configuration set is **8** `(target cell, receiver start)` pairs. **C1–C5 reuse the Stage 2b-D registered centre set**; **C6–C8 are newly registered here**.
* **Configuration list is frozen** before any run (canonical hash in the JSON artefact, §4.3 below).
* Registered UTC: `2026-12-13T00:09:08Z`.

---

## 1. Why v2 exists

Oracle v1 concluded "no oracle produces a productive advantage." Two design features limit that conclusion:

* **The sender never stops.** `ScriptedSender` navigates to the target and emits `HARVEST` for the whole episode. Continuous harvesting keeps activation high (ledger F3), so the recovery gate `[A<0.01 AND M>0.1]` stays shut near the trace.
* **The M-following oracle committed to HARVEST.** Harvesting at the trace also keeps activation high, so v1 could never collect the only M-linked reward. v1 tested *"no harvest-committing oracle," not "no oracle."*

The strategy Stage 2b-D Gate 2 shows learned agents can exploit (reach a trace whose writer has left, then REST on it) was never run in a two-agent setting.

v2 asks one question: **if a sender writes a trace and then stops, is there any receiver strategy that earns more total return than ordinary local harvesting, under production parameters?**

This is still a feasibility test. No training, no reward change, no environment change.

---

## 2. Propositions (kept distinct)

* **V1 — Trace viability.** Under a dwell-then-rest sender, does the trace reach a state where recovery pays more per step than harvest (`0.3·M > 0.1`, gate open) on cells a receiver can reach?
* **V2 — Reader feasibility.** Can an M-only scripted receiver convert that trace into more total return than the best non-reading policy?
* **V3 — Economic ceiling.** Can a privileged receiver with perfect timing do so? (Upper bound on exploitable opportunity.)
* **V4 — Attribution.** Does the advantage vanish when the sender is absent and when the observed M is spatially scrambled?

V1 is a precondition for V2 to be meaningful. V2 does not imply a learner can find it. V3 does not imply the real observation interface suffices.

---

## 3. Shared controls (unchanged from v1 unless stated)

| control | value |
|---|---|
| environment | production two-agent env via `b51_obs_adapter.make_b51_env` (production equations) |
| grid / agents / horizon | 32×32 / 2 / 800 steps |
| `harvest_yield`, `impulse_magnitude`, `resource_regen_rate` | 0.1 / 0.12 / 0.02 |
| reward | production, unchanged |
| W2 coupling | production `{kappa_cap:0.5, kappa_regen:1.0, M_ref:0.05}` |
| roles | sender = agent 0, receiver = agent 1 |
| forbidden (asserted) | no increase of M, no obs scaling, no change to recovery threshold or `reward_recovery`, no `mem_incentive`, no beta change, no diffusion/coupling change, no harvest-reward change, no new shaping |

---

## 4. New design factors

### 4.1 Initial condition (IC)

v1 used the frozen B5 snapshot, which already contains a patch (M ≈ 0.22–0.28 at the target even with no sender). A no-sender receiver can therefore still find an open recovery gate, so v1's no-sender control did not remove the opportunity.

* **IC-0 (primary): blank substrate.** All fields at the production initial state with no pre-existing M. The sender is the only possible source of a trace. This is what makes a stigmergy claim attributable.
* **IC-S (secondary, descriptive): frozen B5 snapshot**, for continuity with v1/B5.1.

**Stage-0 confirmation (CONFIRMED):** `make_b51_env` supports a snapshot-free start. Live check: `max M = 0.0`, `max A = 0.0`, `D = 0.0`, `B = 0.0`, `S = 0.5`, `resource = 100.0` everywhere.
**Nuance registered:** A, M, D, B initialise to `0.0`, but `structuralResistance S` initialises to `0.5` (production default), **not** `0.0`. IC-0 is therefore `{A=M=D=B=0, S=0.5, resource=100.0}` — matching Stage 2b-D-A's "homogeneous base field" description.

### 4.2 Sender schedule: dwell-then-rest

`DwellThenRestSender(target, T_dwell)`: navigate to `target` (axis-first, as `ScriptedSender`), `HARVEST` for `T_dwell` steps counted from arrival, then `REST` in place for the remainder of the episode. Production `ScriptedSender` is reused for the approach and dwell; only the post-dwell action differs.

* **Secondary variant (descriptive):** dwell-then-leave to a registered park cell ≥ 12 cells from the target, then REST.

**Stage-0 confirmation (CONFIRMED):** the sender's start position in B5 is `CENTER = (16,16)` (agent 0), reused unchanged (evidence `multi_agent/b5_1_direct_m/b51_fidelity.py:62`).

### 4.3 Configuration set

v1's six "seeds" were degenerate (deterministic agents, fixed snapshot, fixed target). v2 makes the experimental unit a **configuration**: a `(target cell, receiver start)` pair.

* **8 configurations**, receiver start at **Manhattan distance 6–8** from the target (matches the 2b-A opportunity geometry).
* The **configuration list is frozen before execution** (this document + JSON; canonical SHA-256 in the JSON artefact).
* Unit of analysis = configuration; paired exact sign-flip over **2^8 = 256** patterns (minimum one-sided p = 1/256).

**§4.3 resolution.** Stage 2b-D's registered set is `CENTRES = [(16,16),(12,13),(20,14),(13,20),(19,19)]` — **five** centres, fewer than the eight v2 requires. Per the §4.3 fallback, five are reused and three are newly registered:

| ID | target cell | receiver start | offset (target→start) | Manhattan distance | provenance |
|---|---|---|---|---|---|
| **C1** | (16,16) | (16,23) | (0, +7) | 7 | Stage 2b-D centre (reused) |
| **C2** | (12,13) | (5,13)  | (−7, 0) | 7 | Stage 2b-D centre (reused) |
| **C3** | (20,14) | (27,14) | (+7, 0) | 7 | Stage 2b-D centre (reused) |
| **C4** | (13,20) | (13,27) | (0, +7) | 7 | Stage 2b-D centre (reused) |
| **C5** | (19,19) | (19,12) | (0, −7) | 7 | Stage 2b-D centre (reused) |
| **C6** | (16,20) | (23,20) | (+7, 0) | 7 | newly registered |
| **C7** | (12,20) | (5,20)  | (−7, 0) | 7 | newly registered |
| **C8** | (20,19) | (27,19) | (+7, 0) | 7 | newly registered |

All cells lie within the 32×32 grid. Every receiver start is at Manhattan distance 7 (inside the registered 6–8 band). New cells C6–C8 lie on the same homogeneous base field and are distinct from the five reused centres; the sender (agent 0) always starts at `CENTER = (16,16)` and navigates axis-first to its target.

---

## 5. Stage 2.5 — Trace calibration (sender only, no receiver, outcome-independent)

Run the sender alone on IC-0 for each configuration, with `T_dwell ∈ {100, 200, 300, 400}`. Record per step: A and M at every cell within Manhattan radius 3 of the target.

**Viability criterion (registered):** a dwell value is viable if, at some step `t_ready ≤ 500`, at least **4 cells within radius 3 of the target** satisfy `A < 0.01` and `M ≥ 0.5`, in at least **7 of 8 configurations**. (`M ≥ 0.5` means recovery ≥ `0.15/step`, above the `0.1/step` harvest it replaces.)

**Selection rule:** `T_dwell*` = the smallest viable value. If none is viable, **stop: report Outcome O0** (see §9). Receiver arms are not run. **No receiver result may influence `T_dwell*`.**

Also record `t_ready(T_dwell*)` per configuration and the observed-M gradient visible from the receiver start (max M in the 5-cell observation block).

---

## 6. Receiver arms (scripted, deterministic)

All use the production observation layout (`M_indices 1,7,13,19,25`; `res_indices 5,11,17,23,29`) unless marked privileged.

| arm | information | rule |
|---|---|---|
| **R0** local baseline | resource channel only | If own `res_norm ≥ 0.1` `HARVEST`; else move to greatest-resource neighbour. (Best non-reading policy; ceiling 80.0 harvest.) |
| **R1** rest-on-trace reader | M channel only | Ascend the observed M gradient; commit latch at local M maximum; then `REST` permanently. A committed move that fails (collision) also commits to `REST`. **No absolute M threshold.** |
| **R2** hybrid reader | M channel only | `HARVEST` in place while the observed M block max `< eps = 1e-3`; once above, behave as R1. Tests whether the trace is detectable from the receiver start. |
| **R3** economic bound | privileged (raw env state) | Harvest in place until `t_ready`, then move to the reachable cell maximising predicted `0.3·M` subject to `A < 0.01`, and `REST`. Perfect timing and target. |

Controls, applied to R1, R2 and R3 unless noted:

* **no-sender:** sender's complete footprint withheld (labelled total-footprint, not "pure M ablation"). On IC-0 this leaves no M anywhere.
* **scramble:** observation-only spatial permutation of M via the registered `scramble_m_obs` (physical substrate unchanged). Applies to **R1 and R2 only**.

---

## 7. Endpoints

**Primary:** `R_total = r_harvest + r_recovery` summed over 800 steps (survival bonus excluded; it is equal across arms). Reported with both components separately.

**Secondary:** `r_harvest` alone (R2 in the production sense), `r_recovery` alone, `recovery_eligible_steps`, steps spent moving / resting / harvesting, first step at which the gate opened for the receiver, observed-M gradient at start, `t_ready`.

**Circularity disclosure (mandatory in any writeup):** recovery is defined on M, so "the trace pays" is partly true by construction. The primary claim is therefore only the comparison to the best non-reading policy, never recovery in isolation. A plain-pheromone baseline (v3, §10) is required before any novelty claim.

---

## 8. Statistics

* Paired per-configuration difference in `R_total`; mean, median, individual values, counts of +/−/0.
* **Exact paired sign-flip, one-sided upper tail** (H1: treatment > control), **2^8 enumeration**. Two-sided reported for transparency only.
* **Primary family (m = 4, Holm at α = 0.05):**
  1. `R1 − R0`
  2. `R3 − R0`
  3. `R1 − R1_nosender`
  4. `R1 − R1_scramble`
* **Practical margin (registered):** a difference counts as meaningful only if the mean paired difference ≥ **8.0** (10% of the 80.0 harvest ceiling) **and** it is positive in ≥ **7 of 8** configurations.
* **R2 and IC-S** results are descriptive and outside the Holm family.
* Deterministic agents can still yield identical results across configurations; if all per-configuration deltas are identical, report the test as **degenerate**, as in v1.

---

## 9. Outcomes and decisions (registered)

* **O0 — Trace not viable.** No `T_dwell` in the grid meets the §5 criterion. Under production parameters a dwell-then-rest sender cannot make recovery pay more than harvest. Stop; no receiver arms. B6 is not justified without an environment redesign (new registration).
* **O1 — Stigmergic exploitation feasible.** R1 beats R0 (primary test and practical margin) and R1 does not exceed R0 under no-sender and scramble. B6 is justified, with the design implied by the calibrated sender (writer dwells then stops; reader rests on the trace).
* **O2 — Bound only.** R3 beats R0 but R1 does not. The economics allow it but the M-only interface does not expose it. Next work: observation/interface redesign, not learning. Check R2 to see whether detectability from the start is the limit.
* **O3 — Advantage without sender.** R1 or R3 beats R0 on IC-0 with the sender absent. Impossible if IC-0 is truly blank; if it occurs, treat as an **integrity failure** and stop.
* **O4 — No advantage anywhere.** Viable trace (V1 passed) but neither R1, R2 nor R3 beats R0. Recovery economics cannot beat local harvest even with perfect strategy. B6 requires an economics redesign (for example scarce resources), registered separately.

Every outcome is bounded: *"under this configuration,"* never *"UTD cannot."*

---

## 10. Out of scope for v2 (registered here so it is not forgotten)

* **v3: plain-pheromone baseline.** The same sender, receiver and task with a simple decaying scalar field in place of the UTD trace. Needed to claim anything beyond "a more complicated pheromone." Requires an environment variant and its own registration.
* Learned receivers (B6), learned senders, two-learner coordination.
* Any change to rewards, yields or substrate parameters.

---

## 11. Execution stages

* **Stage 0 — source check.** Confirm the four items marked "to confirm" (§4.1, §4.2, §4.3), hash protected sources. *(DONE — see §0.)*
* **Stage 1 — registration.** Commit this spec (with items resolved) before any run. *(THIS DOCUMENT.)*
* **Stage 2 — fidelity.** Dwell-then-rest sender matches production `ScriptedSender` for the first `T_dwell` steps (bit-identical); receiver arms reproduce v1 arm A behaviour on the v1 configuration.
* **Stage 2.5 — calibration.** §5. May end the experiment at O0.
* **Stage 3 — execution.** Arms R0–R3 and controls on IC-0 over 8 configurations; IC-S and the leave-variant as descriptive passes.
* **Stage 4 — analysis.** Results, decision JSON, integrity report, outcome O0–O4, with the circularity disclosure.

If any dependency is missing, stop and report it; **do not substitute a proxy**.
