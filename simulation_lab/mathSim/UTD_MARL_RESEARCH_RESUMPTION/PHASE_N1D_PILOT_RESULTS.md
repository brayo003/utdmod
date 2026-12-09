# PHASE N1-D — Pilot Results
## P-only feasibility pilot — RESULTS

> ## STATUS: **PILOT COMPLETE — FEASIBILITY CONSTRAINED — CONFIRMATORY N1-D NOT YET AUTHORIZED**
> This is a **new, additive artifact**. It records the results of the separately authorized, **P-only
> feasibility pilot** described in `PHASE_N1D_REDESIGN_REPORT_v2.md` (Part 3) and gated by
> `PHASE_N1D_PART14_DECISION_SIGNOFF.md`. It **preserves unchanged**:
> `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2), `PHASE_N1D_REDESIGN_REPORT.md` (v1),
> `PHASE_N1D_REDESIGN_REPORT_v2.md`, `PHASE_N1D_PART14_DECISION_REVIEW.md` (register), and
> `PHASE_N1D_PART14_DECISION_SIGNOFF.md` (sign-off). It **makes no scientific decision**, modifies
> **no source**, changes **no Git state**, and **implies no further experiment**. The frozen substrate
> `scripts/java_faithful_substrate.py` was imported **unmodified**.

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Date:** 2026-12-08
**Artifact type:** RESULTS (pilot). Feasibility evidence only.
**Executed by:** `scripts/run_n1d_pilot.py` (imports the frozen substrate; matcher reads `P` only).
**Raw evidence (preserved):** `scripts/n1d_pilot.json`, `scripts/n1d_pilot.log`, `scripts/n1d_pilot_pairs.npz`, `scripts/n1d_pilot_console.txt`.
**Evidence classes:** `RAW` (as written by the pilot) · `DERIVED` (aggregated from raw) · `INTERPRETATION` (reasoned, pilot-scale) · `LIMITATION` (design bounds) · `OPEN` (not decided).

---

## 1. Scope and frozen apparatus

| Item | Value | Source |
|---|---|---|
| Grid / interior mask | 16×16 / 14×14 (Chebyshev ≥1 from boundary) | frozen apparatus |
| Horizon `T_TOTAL` | 400 steps | frozen apparatus |
| Tail grid `L` | {50, 100, 150, 200, 250, 300, 350} (multiples of DW=25) | pilot design |
| Body `D = T − L` | 350 → 50 | pilot design |
| Impulse / extent deposit | 0.037 / 1.0 per active step | frozen apparatus (`run_n1_observer.py`) |
| `P` (matched, 6 fields) | activation, memory, fieldDepth, baseline, structuralResistance, transport | `D-02` |
| `X` (accumulators, 6 fields) | memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE | N1 protocol |
| Families | F1 recency, F2 interruption, F3 source-order, F4 concurrency | report v2 Part 3 |
| Instantiations (pool) | **2 per (family, L)** | pilot design |
| Generated pairs | 4 families × 7 tails × 2 = **56** | — |
| Compute | 56 pairs / 4 worker processes; total 727.6 s; peak RSS 45 MB | `RAW` |
| Determinism | byte-identical digest re-run: **IDENTICAL** | `RAW` |
| Matcher-blindness guard | `matcher_blind_to_X=True`, `x_fields_permuted_no_effect=True` | `RAW` |

**Provisional rule (explicitly NOT frozen).** A pair is accepted iff, for every `P` field:
normalized cellwise Chebyshev `≤ 0.10`, peak displacement `≤ 1 cell`, spatial correlation `≥ 0.95`,
unless the field is quiescent (`interior magnitude < EPS_Q = 1e-6`), in which case the `ρ`/peak checks
are skipped and absolute convergence (`max|dP| ≤ EPS_ABS = 1e-9`) is required instead; and the joint
distance `≤ 0.10`. `q_target = 0.30` (provisional). Per-field reference scale `s_f` = median over all
pilot pairs of `max|dP|` (Part 4 of report v2), floored at `1e-6`:
`activation=1.492e-4, memory=1.796e-3, fieldDepth=7.599e-4, baseline=2.206e-3, structuralResistance=1e-6, transport=1e-6` (`DERIVED`).

---

## 2. Headline finding — present-state convergence and historical retention are in conflict

**This is the primary scientific result of the pilot, and it is more significant than any matching
yield.** Consistent with the concession pre-declared in report v2 (Part 3), the pilot shows a
**structural opposition observed under the tested experimental design** between the two requirements
the experiment needs jointly:

1. **P-convergence is achieved only by lengthening the tail `L`.** As `L` grows, the present
   non-accumulator fields of the two histories become progressively more similar.
2. **But the same lengthening tail erases the historical distinction carried by the accumulators.**
   The accumulator fields decay toward their relaxed values, and the timing fields reset, over exactly
   the interval that produces convergence.

The pilot makes this visible as two opposing monotone curves over the *same* tail grid:

| `L` | median `activation` normalized P-difference (F1) | absolute `burstEwma` difference (F1) |
|--|--|--|
| 50 | 40.632 | 2.8e-3 |
| 200 | 1.086 | 1.3e-6 |
| 300 | 0.088 | **6.5e-9** |
| 350 | 0.014 | **3.1e-10** |

Convergence rises (the left column falls) while retention collapses (the right column falls by ~6–7
orders). At the tail lengths where matching first becomes **valid** (`L = 300–350`), the retained
accumulator signal is, in the best case, a single EWMA field — and at `L = 350` it is **absent for
every family**.

**Interpretation (`INTERPRETATION`, pilot-scale):** under the tested experimental design, the fields
that carry history (`memory`, `fieldDepth`, `baseline`, and the `X` accumulators) are *the same
fields that must converge for a valid match*. A valid matched pair therefore tends to be a pair whose
history has already decayed. This opposition is **observed under the tested experimental design**; it
is **not** asserted here as an intrinsic substrate property.

> **Qualification (required wording).** This document does **not** call the structural opposition an
> intrinsic property of the substrate. The opposition is established **only** under the following
> tested conditions:
> - horizon **400 steps**;
> - the **four history families** (F1 recency, F2 interruption, F3 source-order, F4 concurrency);
> - the **selected input schedules** (shared source set, shared per-source total input, single
>   pre-registered difference per family);
> - the **convergence-tail grid** `L ∈ {50, 100, …, 350}`;
> - the **provisional matching criterion** (§1), which is explicitly not frozen.
>
> It is **not** established that every possible history schedule or experimental construction must
> exhibit the same limitation. The correct phrase throughout is *"structural opposition observed under
> the tested experimental design."*

---

## 3. Matching yield vs tail length (`RAW` → `DERIVED`)

Fraction of generated pairs passing the provisional rule:

| `L` | body `D` | F1 | F2 | F3 | F4 |
|--|--|--|--|--|--|
| 50 | 350 | 0.00 (0/2) | 0.00 | 0.00 | 0.00 |
| 100 | 300 | 0.00 (0/2) | 0.00 | 0.00 | 0.00 |
| 150 | 250 | 0.00 (0/2) | 0.00 | 0.00 | 0.00 |
| 200 | 200 | 0.00 (0/2) | 0.00 | 0.00 | 0.00 |
| 250 | 150 | 0.00 (0/2) | 0.00 | 0.00 | 0.00 |
| 300 | 100 | **0.50 (1/2)** | 0.00 (0/2) | 0.00 (0/2) | 0.00 (0/2) |
| 350 | 50 | 1.00 (2/2) | 1.00 (2/2) | 0.00 (0/2) | 1.00 (2/2) |

**Selection `L*` = smallest `L` with yield `≥ q_target`:** `{F1: 300, F2: 350, F3: none, F4: 350}` (`DERIVED`).
Valid matching requires the tail to consume **300–350 of the 400 steps**, leaving a **50–100-step**
history body.

---

## 4. Per-field convergence decay — the tolerance evidence (`DERIVED`)

Median normalized cellwise Chebyshev distance vs `L` (binding field = largest median):

| family | L=50 | L=150 | L=250 | L=300 | L=350 | binding @ L* |
|--|--|--|--|--|--|--|
| F1 | 40.632 | 3.286 | 0.338 | 0.088 | 0.014 | activation |
| F2 | 36.386 | 2.557 | 0.228 | 0.055 | 0.007 | memory (L≤300), fieldDepth (L=350) |
| F3 | 43.611 | 3.727 | 0.379 | 0.099 | 0.015 | activation |
| F4 | 43.609 | 3.730 | 0.380 | 0.100 | 0.015 | activation |

`structuralResistance` is **exactly identical** between members at every `L` (diff `= 0`; quiescent
guard applies). `transport` is quiescent (normalized cell `≤ 0.08`, magnitude below `EPS_Q`). These
curves are the per-field tolerance evidence the sign-off identified as pilot-gated.

> **F3 vs F4 at L=350 (`RAW`, reconciles a naive reading).** Their per-field *medians* look
> identical, but the pair-level spatial criteria differ: F3 `activation` has `ρ = 0.789 / 0.812`
> (`< 0.95`) and peak displacement `9 / 13 cells` (`> 1`) — it **fails**; F4 `activation` has
> `ρ = 0.950 / 0.954` and peak displacement `0` — it **passes**. F3 therefore produces **no valid
> matched pair at any tested `L`**.

---

## 5. Accumulator retention decay — raw observation (`RAW`)

Median absolute interior `max|dX|` vs `L` (F1 shown; F3/F4 numerically near-identical for the shared fields):

| `L` | memoryTimer | stabilityTimer | burstEwma | activationExposure | flowExposure | extentE | retained (generated) |
|--|--|--|--|--|--|--|--|
| 50 | 0.0 | 0.0 | 2.8e-3 | 2.2e-2 | 4.0e-5 | 0.0 | 2/2 |
| 150 | 0.0 | 0.0 | 1.7e-5 | 7.3e-3 | 7.2e-6 | 0.0 | 2/2 |
| 250 | 0.0 | 0.0 | 9.6e-8 | 1.7e-3 | 9.0e-7 | 0.0 | 2/2 |
| 300 | 0.0 | 0.0 | 6.5e-9 | 5.9e-4 | 2.3e-7 | 0.0 | 2/2 |
| 350 | 0.0 | 0.0 | 3.1e-10 | 1.2e-4 | 2.8e-8 | 0.0 | **0/2** |

Retention criterion: absolute magnitude `> 1e-6` **and** relative difference `> 0.20` (magnitude floor
required so that two near-zero residuals are not mistaken for retention).

- `memoryTimerSeconds`, `stabilityTimerSeconds`, `extentE`: **zero contrast at every `L`** (both members
  rest through the tail and share the same total input → timers reset, extentE equal).
- `burstEwma`: full-strength at short `L`, decays ~6 orders, **gone by `L ≥ 300`**.
- The **only** accumulator with any surviving absolute contrast at the matching-valid tail is
  `activationExposure`, and only up to `L = 300`.

> These rows are **raw observations over all generated pairs**, including pairs that do **not** qualify
> as valid matches. They are **not** matched-pair results. See §7.

---

## 6. Four family outcomes (valid-matched-pair basis)

| Family | Pilot outcome | Interpretation |
|---|---|---|
| **F1** recency | **Marginal X-retention** | **One surviving matched pair** (at `L*=300`, pool 2 → 1 valid). That valid pair retains `activationExposure`; `burstEwma` has already decayed. Marginal, not robust. |
| **F2** interruption | **No X-retention** | Its valid matched pairs (`L*=350`) retain **zero** accumulator signals. |
| **F3** source-order | **No valid matching tail** | **No valid matched pair at any tested `L`** (fails the spatial criteria, §4). Hypothesis **not tested** → **inconclusive**, **not** a valid negative. |
| **F4** concurrency | **No X-retention** | Its valid matched pairs (`L*=350`) retain **zero** accumulator signals. |

**Outcome class per Part 3.2** (`DERIVED`): F1 → *#3 valid / X-present* (marginal); F2 → *#1 valid /
X-absent* (valid negative); F4 → *#1 valid / X-absent* (valid negative); F3 → *no admissible tail*
(not classifiable).

> **Qualification — F1 is NOT ready for confirmatory inference.** F1's outcome rests on **one valid
> matched pair**, which is insufficient for any meaningful population-level `D2` conclusion. The fact
> that `activationExposure` survives matching does **not** establish that it carries historical
> information beyond `P`: it may simply retain **residual present-state activation information** that
> the `P`-only matching procedure did not eliminate. That distinction — incremental historical
> information beyond `P`, versus residual present-state information — is precisely what `D2`
> (`P∪X` vs `P`) must resolve, and it is **not** resolved by this pilot.

---

## 7. Reconciliation of the two reporting inconsistencies

Both are reconciled against `n1d_pilot.json` (per-pair flags) and `n1d_pilot_pairs.npz`
(endpoint fields), not inferred.

**(a) F1 "yield 0.50" vs "2/2".** With pool 2, yield 0.50 means **exactly one** valid matched pair
(`inst=1`) at `L*=300`; `inst=0` **failed** matching. The earlier "2/2" was a count over **generated**
pairs. Corrected:
- **among valid matched pairs: 1/1** — the single valid F1 pair retains `activationExposure`;
- **among generated pairs (raw): 2/2** — both generated pairs show `activationExposure` contrast, but
  only one is a valid match.

Hence F1's outcome is stated on the **valid-pair** basis: **one surviving pair, `activationExposure`
dominating.** The raw `2/2` is retained only in §5 for description.

**(b) "zero retention at `L=350` for all four families" vs F3 having no valid tail.** The `L=350`
retention row is `0/2` for every family, but the *kind* of observation differs by family:
- **F1, F2, F4:** at `L=350` **both** pairs pass matching (`2/2`), so `0/2` retention is measured **on
  valid matched pairs** → legitimate **valid negatives**.
- **F3:** at `L=350` **zero** pairs pass (`0/2`), and F3 has no valid pair at **any** `L`. Its `0/2`
  retention is therefore a **raw observation over unmatched pairs only**, which carries no
  matched-pair meaning.

Corrected statement: **F1, F2 and F4 exhibit zero accumulator retention among their valid matched
pairs at `L=350`; F3 exhibits zero retention only as a raw, unmatched observation and has no valid
matched pair anywhere.** F3 is **inconclusive**, not a valid negative.

---

## 8. Limitations (prominent)

1. **Pool size = 2 is insufficient for a stable estimate of matching yield.** Yield is quantized to
   {0, 0.5, 1}; F1's `0.50` is literally one pair of two. No `q` reported here should be read as an
   estimate of the true matching yield.
2. **`L*` depends on the tested tail grid and on the pilot-derived normalization.** `s_f` is defined as
   the median over *this* pilot's pairs; because acceptance requires being a fixed factor below that
   median, `L*` is pushed toward the top of whatever grid is used. `L*` is a grid-relative quantity,
   not an absolute substrate constant.
3. **F1's result is marginal, not robust evidence of historical information.** It rests on a single
   valid matched pair, at the extreme of the admissible range, with one surviving accumulator field.
4. **The 50–100-step remaining history body is a substantial design limitation.** At the only tails
   that produce valid matches, the "history" being contrasted is short (≈12.5–25 s of simulated time),
   which weakens the interpretation of any retained signal.
5. **These are feasibility outcomes, not adequately powered confirmatory findings.** No hypothesis test
   (`D1`/`D2`/`D3`), no `N_min`, no power calculation, and no multiplicity control have been applied;
   the provisional rule and `q_target` are explicitly not frozen.

---

## 9. Evidence classification

| Claim | Class |
|---|---|
| 56 pairs generated; determinism IDENTICAL; blindness guard passes; 45 MB peak | `VERIFIED` (`RAW`) |
| Yields, `L*`, per-field and retention decay curves | `VERIFIED` (`DERIVED`) |
| Structural opposition observed under the tested experimental design | `SUPPORTED` (pilot-scale, under the tested conditions of §2 only) |
| F1 retains `activationExposure` at `L*=300` (1 valid pair) | `NOT OBSERVED` beyond a single pair; `UNRESOLVED` as a population claim |
| F2, F4 valid negative (no `X` retention among valid pairs) | `SUPPORTED` (pilot-scale) |
| F3 historical distinguishability | `UNRESOLVED` (hypothesis not tested — no valid matching tail) |
| Any confirmed historical information beyond `P` | `UNRESOLVED` (requires `D2`) |

---

## 10. Decision status

**No scientific decision is made in this artifact.** The pilot report does **not** close the N1-D
historical-information pathway and does **not** authorize a full confirmatory experiment on the present
evidence.

Stated position (carried, not enacted here):
- **F1 deserves examination** because it is the only family with a surviving signal.
- **But `activationExposure` is an EWMA of `activation`.** This raises a fundamental question: is its
  residual contrast **genuinely historical information beyond `P`**, or **merely residual
  present-state information** that the `P`-only match did not fully remove? That distinction is exactly
  what **`D2` (incremental historical information, `P∪X` vs `P`)** must establish. Until `D2` is run on
  a valid F1 matched set, F1's signal cannot be called historical.
- **F1 is not ready for confirmatory inference.** One valid matched pair is insufficient for a
  meaningful population-level `D2` conclusion. A surviving `activationExposure` does not establish that
  it contains historical information beyond `P`; it may retain residual activation information the
  matching procedure did not eliminate. This is resolved only by the later `D2` test, not by the pilot.
- Consequently: neither closure nor confirmatory authorization is warranted on the present, pilot-scale,
  feasibility-constrained evidence.

A separate, explicit authorization would be required for any further experiment (e.g. a denser
`L`-grid / larger-pool feasibility refinement targeted at F1, or a `D2` design for the F1 valid set).
Writing this report implies none of these.

---

## 11. Conclusion

**PILOT COMPLETE — FEASIBILITY CONSTRAINED — CONFIRMATORY N1-D NOT YET AUTHORIZED.**

No further experiment or source modification is implied by writing this report.
