# ORACLE V2 — Pre-B6 Dwell-Then-Rest Feasibility Diagnostic: Closeout Report

**Stage:** 4 (analysis) · **Date:** 2026-12-13T00:21:40Z · **Kind:** feasibility test (no training, no env/reward change)

**Governing spec:** `ORACLE_V2_EXPERIMENT_SPEC.md` / `.json` (Stage 1, frozen).

---

## Outcome: O0 — Trace not viable

Trace not viable. No T_dwell in the registered grid meets the §5 criterion: no dwell value yields >=4 radius-3 cells with A<0.01 and M>=0.5 at any t_ready<=500 in >=7/8 configurations. Receiver arms are not run. Under production parameters a dwell-then-rest sender cannot make recovery pay more than harvest.

**B6 justified:** NO (under the existing configuration). **Bottleneck:** trace viability — the M magnitude over a radius-3 footprint vs. the 0.5 recovery-visibility threshold.

---

## 1. Why v2 exists

v1 failed at Outcome 5 because its sender kept harvesting (activation A high), so the recovery gate `[A<0.01 ∧ M>0.1]` never opened. v2 tests a sender that **fills a target with M then stops (REST)**, letting A decay, so a receiver could in principle collect the M-linked recovery reward. v2 asks a feasibility question only: does a dwell-then-rest trace become viable, and can any receiver strategy earn more total return than ordinary local harvesting?

## 2. Stage 2.5 calibration result (decisive)

Sender alone on IC-0 (blank substrate), receiver pinned to REST, across the 8 frozen configurations and T_dwell ∈ [100, 200, 300, 400]. Criterion: a dwell value is viable if at some `t_ready ≤ 500` at least **4** radius-3 cells satisfy `A < 0.01` and `M ≥ 0.5` in **≥7/8** configurations.

| T_dwell | max cells eligible (any config) | viable configs | viable? | M_field_max (any config) |
|---|---|---|---|---|
| 100 | 0 | 0/8 | False | 0.080443 |
| 200 | 0 | 0/8 | False | 0.257761 |
| 300 | 1 | 0/8 | False | 0.472742 |
| 400 | 1 | 0/8 | False | 0.708342 |

**`T_dwell_star` = None** (no viable dwell). The single largest eligible-cell count reached anywhere is **1** vs. the required **4**.

**Structural reading.** The sender's impulse (`impulse_magnitude=0.12`) concentrates M at the deposit cell and its immediate neighbours; the recovery-visibility threshold `M ≥ 0.5` is reached only at (essentially) the target itself. As dwell grows the peak M still rises (≈0.08 → 0.26 → 0.47 → 0.70 across T_dwell 100→400), but the eligible **footprint** never widens to the required 4 cells within radius 3. Increasing dwell cannot fix a footprint that is governed by diffusion/decay, not by dwell duration — so no grid value is viable.

Because the trace is not viable, the trace-reading proposition V1 fails and, per the registered selection rule, the receiver arms (R1-R3) and their controls were **not run**.

## 3. Fidelity (Stage 2) — PASS

| Check | Result |
|---|---|
| IC-0 genuinely blank (A=M=D=B=0, S=0.5, resource=100) | True |
| Dwell-then-rest sender bit-identical to production `ScriptedSender` | True |
| R0 reproduces v1 arm A exactly (R2=80.0, hashes equal) | True |
| Scramble is observation-only (substrate bit-identical) | True |
| No-sender removes the M footprint (sum 0.0) | True |

## 4. Propositions (registered)

* **V1_trace_viability**: NOT SATISFIED
* **V2_reader_feasibility**: NOT TESTED (gated off by O0)
* **V3_economic_ceiling**: NOT TESTED (gated off by O0)
* **V4_attribution**: NOT TESTED (gated off by O0)

## 5. Integrity

* Protected sources unchanged vs. Stage 0: **True**.
* Production files modified: **False**.
* All new code and artifacts live in `multi_agent/pre_b6_oracle_v2/`.
* No reward, yield, threshold, diffusion or coupling parameter was altered; no receiver arm was run after the O0 stop.

## 6. What O0 does and does not say

* **Does:** under production parameters, a dwell-then-rest sender cannot build a recovery-eligible trace, so stigmergy cannot be made profitable by this strategy class.
* **Does not:** prove that no strategy could ever exploit the substrate. Changing the trace interface (e.g. the recovery threshold or footprint), or the resource economics (scarcity), requires a **new registration** — not a retune of this one.

## 7. Next step (separate milestone)

The B6 Continuation design audit (check.txt prompt 2) is the next, separate milestone. It must decide Outcome A/B/C on the *existing* B6 design and only execute B6 if Outcome A. O0 does not itself authorize B6.

## 8. Artifacts

* `ORACLE_V2_CALIBRATION.json` — Stage 2.5 raw calibration (per config × dwell).
* `ORACLE_V2_FIDELITY.json` — Stage 2 fidelity.
* `ORACLE_V2_RESULTS.json` — Stage 4 results.
* `ORACLE_V2_DECISION.json` — Stage 4 decision.
* `ORACLE_V2_INTEGRITY_REPORT.json` — Stage 4 integrity (protected-hash comparison).
