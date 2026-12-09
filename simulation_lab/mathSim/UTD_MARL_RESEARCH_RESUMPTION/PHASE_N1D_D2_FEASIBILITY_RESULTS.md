# PHASE N1-D — D2 Feasibility Refinement
## Independent-Schedule Yield, Convergence-vs-Retention, and the Residual-Activation Control — RESULTS

> ## STATUS: **D2 FEASIBILITY RUN COMPLETE — PARTIALLY POSITIVE — CONFOUND NOT CLEARED — N1-D REMAINS UNRESOLVED**
> This is a **new, additive artifact**. It records the results of the separately authorized
> **D2 feasibility refinement** defined in `PHASE_N1D_D2_FEASIBILITY_PREREGISTRATION.md`. It is an
> **EXPERIMENT** (it generates trajectories and runs matching) executed under **explicit execution
> authorization** — it is **not** a read-only task.
>
> It **preserves unchanged**: `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2),
> `PHASE_N1D_REDESIGN_REPORT.md` (v1), `PHASE_N1D_REDESIGN_REPORT_v2.md`,
> `PHASE_N1D_PART14_DECISION_REVIEW.md`, `PHASE_N1D_PART14_DECISION_SIGNOFF.md`,
> `PHASE_N1D_PILOT_RESULTS.md`, `PHASE_N1D_F1_REFINEMENT_RESULTS.md`, and
> `PHASE_N1D_D2_DESIGN_FEASIBILITY_REVIEW.md`. It **modifies no source**, changes **no Git state**,
> and **implies no further experiment**. The frozen substrate `scripts/java_faithful_substrate.py`
> was imported **unmodified**.
>
> **This refinement is NOT the confirmatory N1-D experiment and NOT the D2 interpreter test.** It
> authorizes and implies **no** `D1`/`D2`/`D3`, no `N2`/`N3`, no receiver, no PPO/MARL, no Stage-2
> freeze, no confirmatory execution, and no substrate change.

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Date:** 2026-12-09
**Artifact type:** RESULTS (feasibility refinement). Feasibility evidence only.
**Executed by:** `scripts/run_n1d_d2_feasibility.py` (imports the frozen substrate and the frozen pilot
matcher; the matcher reads `P` only).
**Raw evidence (preserved; nothing overwritten):**
`scripts/n1d_d2_feasibility.json`, `scripts/n1d_d2_feasibility.log`,
`scripts/n1d_d2_feasibility_console.txt`, `scripts/n1d_d2_feasibility_pairs.npz`.
**Evidence classes:** `RAW` · `DERIVED` · `INTERPRETATION` · `LIMITATION` · `OPEN`.

---

## 0. The distinction this report must keep explicit (hypothesis vs. endpoint)

The user required this be stated in the results report, so it is stated here and again in §9.

- The **formal research question** is information-theoretic:
  \[
  H:\; I(X;\text{history}\mid P) > 0 .
  \]
  Asserting it is a claim about **conditional mutual information** — whether the accumulator vector `X`
  retains information about the trajectory's history that is **not already** present in the present-state
  vector `P`.
- The **approved primary D2 endpoint** is an **interpreter-family accuracy gain**:
  \[
  \Delta_{\mathrm{D2}} = \operatorname{Accuracy}(P\cup X) - \operatorname{Accuracy}(P).
  \]
- They are **related but not identical.** A **positive** `Δ_D2` **supports** `H` *within the tested
  conditions* (it is constructive evidence that some permitted interpreter extracts conditional
  information). A **zero** `Δ_D2` does **not prove** `I(X;history|P)=0`; the permitted classifiers may
  simply fail to extract information that is present ("no proof of absence").

**This refinement runs neither the interpreter nor `Δ_D2`.** Everything below is about **feasibility**
(independence, retention, confound, yield) — the raw ingredients a confirmatory D2 would need — **not**
about `H` itself.

---

## 1. Objective and scope

Answer the four pre-registered feasibility questions before investing in confirmatory D2:

| # | Question |
|---|---|
| **F-1** | Can **independent** history schedules generate valid `P`-only-matched pairs? |
| **F-2** | Can accumulator (`X`) differences **survive** after present-state (`P`) convergence? |
| **F-3** | Can the surviving differences be **distinguished from residual activation** (pre-registered control)? |
| **F-4** | Is there sufficient **independent-condition yield** to justify confirmatory D2? |

This is a **feasibility refinement**, not the confirmatory experiment. It does **not** test `D1`/`D2`/`D3`,
does **not** use any readout or agent, and does **not** decide the N1-D historical-information question.

---

## 2. Frozen apparatus and pre-registration (retained)

| Item | Value | Source |
|---|---|---|
| Grid / interior mask | 16×16 / 14×14 (Chebyshev ≥1 from boundary) | frozen apparatus |
| Horizon `T_TOTAL` | 400 steps | frozen apparatus |
| `DW` / impulse / extent deposit | 25 / 0.037 / 1.0 per active step | frozen apparatus |
| Body `D = T − L` | 120 → 50 over the tail grid | refinement design |
| Tail grid `L` | {280, 290, 300, 310, 320, 330, 340, 350} | pre-registration §4 |
| `P` (matched, 6 fields) | activation, memory, fieldDepth, baseline, structuralResistance, transport | `D-02` |
| `X` (accumulators, 6 fields) | memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE | N1 protocol |
| Normalization scales `s_f` | frozen **pilot-derived** `s_f`, reused verbatim | pilot `sources` |
| Provisional rule | cell_norm ≤ 0.10, peak ≤ 1.0, ρ ≥ 0.95, joint_norm ≤ 0.10; `EPS_Q=1e-6`/`EPS_ABS=1e-9` | **unchanged** |
| `X`-retention criterion | magnitude `> 1e-6` **AND** relative `> 0.20` | **unchanged** |
| Matcher blindness guard | `matcher_blind_to_X=True`, `x_fields_permuted_no_effect=True` | raw |

**The independent-condition design (the only new degree of freedom).** Each condition is a **distinct
F1 recency schedule** at a **single canonical source `(8,8)`**: the intake is split early/late at
fraction `h_frac ∈ {0.2,…,0.8}` of the body `D`, at amplitude `a ∈ {0.75,1.0,1.25}` on the frozen
impulse. Members of a pair share the same source and the same total input and differ **only** in timing.
**Site location is not varied**, so the sample is **not** inflated by spatial replicas (the F1
degeneracy). Anchor `h_frac=0.5, a=1.0` reproduces the pilot F1 schedule.
`independence = "distinct (h_frac,amp) schedules at ONE site; location not varied"`.

No threshold was relaxed, no pair was selected after inspecting `X`, and no substrate coefficient,
threshold, update order, or production file was changed.

---

## 3. Integrity, determinism, and verification

**Run scale (`RAW`).** 168 pairs = 7 `h_frac` × 3 `amp` × 8 `L`; 4 workers; wall time **2207 s**; peak
RSS **59 MB**.

**Determinism (`RAW`).** In-process re-integration of `(L=280, h_frac=0.2, a=0.75)` → **IDENTICAL**
(`determinism = true`). No RNG is used anywhere; a pair is fully identified by `(L, h_frac, amp)`.

| Requirement | Evidence | Result |
|---|---|---|
| Deterministic re-run identical | in-process digest re-run | **PASS** |
| Matching blind to `X` | `matcher_blind_to_X = true` | **PASS** |
| Permuting `X` cannot change matching | `x_fields_permuted_no_effect = true` | **PASS** |
| Instrumented pass == frozen `provisional_pass` | runtime `assert` on all 168 rows | **PASS** |
| Substrate implementation unchanged | `java_faithful_substrate.py` sha256 | **PASS** |
| Original pilot artifacts intact | pilot artifact sha256 unchanged | **PASS** |

**Integrity hashes (`RAW`, sha256):**

| Artifact | sha256 |
|---|---|
| `scripts/java_faithful_substrate.py` (frozen) | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `scripts/n1d_pilot.json` (intact) | `819aa7a508f9b6e3bf30b38a1e347c2be17200a9f6888c40f2bc5211cd805069` |
| `scripts/n1d_pilot.log` (intact) | `d2b3410558732d98089f86dd84e2ca7994ad8d563cbc977292c44ab58a21b62a` |
| `scripts/n1d_pilot_pairs.npz` (intact) | `9d98739e3edf2ea8f0ab4e6cdb451d5cb5346dd607d1ca842352c6400f3af1d1` |
| `scripts/n1d_d2_feasibility.json` | `f887487c2269faee31bba08db037d3c45ca2accd7e5608f7cd9af29a2d0731a9` |
| `scripts/n1d_d2_feasibility.log` | `6fa423686494ce7d045493c10ef6f2d2af0620bc4c57b99dc5d9745aa1b61685` |
| `scripts/n1d_d2_feasibility_console.txt` | `6fa423686494ce7d045493c10ef6f2d2af0620bc4c57b99dc5d9745aa1b61685` |
| `scripts/n1d_d2_feasibility_pairs.npz` | `92b1923465eabb53a03912b05f418bdfdac4b7f0be68c33f4537576d7f41a283` |

The three pilot artifacts retain their pilot-recorded hashes → **the pilot artifacts are intact and were
not overwritten.** The substrate hash matches the F1 record → **the substrate is unchanged.**

---

## 4. F-1 — Independent matching yield

Yield vs tail length (`P`-only; **unchanged** provisional rule). `RAW` → `DERIVED`.

| `L` | body `D` | generated | valid | yield | reject (cell/ρ/peak/q-abs/joint) |
|---|---|---|---|---|---|
| 280 | 120 | 21 | 5 | 0.24 | 16 / 0 / 0 / 1 / 0 |
| 290 | 110 | 21 | 10 | 0.48 | 10 / 0 / 0 / 1 / 0 |
| 300 | 100 | 21 | 18 | 0.86 | 3 / 0 / 0 / 0 / 0 |
| 310 | 90 | 21 | 19 | 0.90 | 2 / 0 / 0 / 0 / 0 |
| 320 | 80 | 21 | 20 | 0.95 | 0 / 0 / 0 / 1 / 0 |
| 330 | 70 | 21 | 20 | 0.95 | 0 / 0 / 0 / 1 / 0 |
| 340 | 60 | 21 | 20 | 0.95 | 0 / 0 / 0 / 1 / 0 |
| 350 | 50 | 21 | 21 | 1.00 | 0 / 0 / 0 / 0 / 0 |

**Rejection is again `activation`-cell-dominated** at short tails (`cell` = 16/21 at `L=280`, 3/21 at
`L=300`, 0 at `L≥320`); the spatial criteria (`ρ`, peak) **never** reject; the quiescent-absolute guard
rejects at most one pair per tail. Total valid pairs = **133/168**.

Selection `L*` = smallest `L` with yield ≥ `q_target = 0.30`: **`L* = 290`** (yield 0.48; `L=280` yields
0.24 < 0.30). *(Under the **unfrozen** provisional rule, for reference only.)*

> **F-1 verdict (`RAW`/`DERIVED`): PASS.** Independent `(h_frac, amp)` schedules **do** generate valid
> `P`-only-matched pairs, at high and monotone yield (`0.24 → 1.00`). **The independence obstruction of
> the F1 refinement is resolved.**

**Non-degeneracy check (`RAW`).** `distinct_AE_abs = 21` at **every** tail — the 21 independent
conditions produce **21 distinct** `|dAE|` values at each `L`. (Contrast F1: across 24 *spatial replica*
sites the `|dAE|` spread was ~0.2% — effectively one value replicated.) The `|dAE|` spread here is a
large fraction of the median (`AE_abs_spread` = `4.47e-4` on a median `4.78e-4` at `L=300`). **The
independent-condition design removes the degeneracy.**

---

## 5. F-2 — Convergence-vs-retention window

The sought window is **median `activation` cell_norm ≤ 0.10 AND median `dAE` rel > 0.20**. `DERIVED`:

| `L` | median act cell_norm | ≤ 0.10? | median `|dAE|` | median `dAE` rel | > 0.20? | in F-2 window? |
|---|---|---|---|---|---|---|
| 280 | 0.1137 | ✗ | 7.514e-4 | 0.3918 | ✓ | ✗ (P not converged) |
| **290** | **0.0852** | ✓ | 6.043e-4 | 0.3662 | ✓ | **✓** |
| **300** | **0.0629** | ✓ | 4.782e-4 | 0.3395 | ✓ | **✓** |
| **310** | **0.0457** | ✓ | 3.710e-4 | 0.3117 | ✓ | **✓** |
| **320** | **0.0324** | ✓ | 2.809e-4 | 0.2826 | ✓ | **✓** |
| **330** | **0.0224** | ✓ | 2.062e-4 | 0.2523 | ✓ | **✓** |
| **340** | **0.0148** | ✓ | 1.453e-4 | 0.2206 | ✓ | **✓ (marginal)** |
| 350 | 0.0093 | ✓ | 9.686e-5 | 0.1876 | ✗ | ✗ (retention fails) |

**The window is broad: `L ∈ {290,…,340}` — six grid points**, not the single point `L=300` of the F1
refinement. Both members' `P` converge (median `activation` cell_norm ≤ 0.10) **while** a qualifying
relative `AE` difference survives (median rel > 0.20).

**But only `activationExposure` populates the window.** Counts of conditions retaining each `X` field
(`DERIVED`):

| `L` | memoryTimer | stabilityTimer | burstEwma | **activationExposure** | flowExposure | extentE |
|---|---|---|---|---|---|---|
| 280 | 0 | 0 | 0 | **18** | 6 | 0 |
| 290 | 0 | 0 | 0 | **18** | 4 | 0 |
| 300 | 0 | 0 | 0 | **18** | 2 | 0 |
| 310 | 0 | 0 | 0 | **18** | 1 | 0 |
| 320 | 0 | 0 | 0 | **15** | 0 | 0 |
| 330 | 0 | 0 | 0 | **15** | 0 | 0 |
| 340 | 0 | 0 | 0 | **12** | 0 | 0 |
| 350 | 0 | 0 | 0 | **9** | 0 | 0 |

The two timers, `burstEwma`, and `extentE` are retained in **zero** conditions at every tail (both
members rest through an identical tail and share total input, so these equalize / reset).
`flowExposure` retains only at short, unconverged tails (`L ≤ 310`) and **dies once `P` converges**.

> **F-2 verdict (`RAW`/`DERIVED`): PASS, but CHANNEL-NARROW.** A **broad** convergence-vs-retention
> window exists (`L ∈ {290,…,340}`) — a clear improvement on F1's single point. **However, the window is
> populated by exactly one accumulator, `activationExposure`.** No other `X` field — the ones that would
> carry history *independently of the present activation* — survives at converged tails.

---

## 6. F-3 — Pre-registered residual-activation control

`activationExposure` (`AE`) is an EWMA of `activation` (`τ = 30 s ≈ 120 epochs`). The control was
pre-registered **before** any new data (§7 of the pre-registration): **D-A** "vanish-under-convergence"
(does `AE` retention survive as the `activation` residual → 0?), and **D-B** a tighter-activation subset
(`activation` cell_norm ≤ 0.05).

**D-A — vanish-under-convergence (`DERIVED`):**

| `L` | median act cell_norm | median `dAE` rel | `AE` retained fraction |
|---|---|---|---|
| 280 | 0.1137 | 0.3918 | 0.86 |
| 290 | 0.0852 | 0.3662 | 0.86 |
| 300 | 0.0629 | 0.3395 | 0.86 |
| 310 | 0.0457 | 0.3117 | 0.86 |
| 320 | 0.0324 | 0.2826 | 0.71 |
| 330 | 0.0224 | 0.2523 | 0.71 |
| 340 | 0.0148 | 0.2206 | 0.57 |
| 350 | 0.0093 | 0.1876 | 0.43 |

As the `activation` residual shrinks (median cell_norm `0.114 → 0.009`, a factor ≈ 12), the retained
`AE` **relative** difference shrinks in lockstep (`0.392 → 0.188`, a factor ≈ 2) and the retained
fraction falls (`0.86 → 0.43`).

**Association between the `activation` residual and `|dAE|` (`RAW`):**

| Population | n | Pearson(`dP_act`, `|dAE|`) | Spearman |
|---|---|---|---|
| all conditions | 168 | **0.995** | **0.997** |
| valid (matched) pairs | 133 | **0.991** | **0.995** |

**D-B — tighter-activation subset (`RAW`):** `activation` cell_norm ≤ 0.05 → **n = 102**, of which
**valid = 98**, and the `AE` retained fraction is **0.627**.

> **F-3 verdict: NOT CLEARED.** The pre-registered control does **not** separate the survivor from
> residual activation:
> - The association is near-perfect (Pearson `0.995`, Spearman `0.997`): `|dAE|` is almost a monotone
>   function of the `activation` residual. (Limitation: the two are both driven by the same recency
>   contrast, so a high association is *expected* even if `AE` also carries genuine history — see §9.)
> - Under D-A, retention **decays monotonically with** the residual and the fraction falls `0.86 → 0.43`;
>   it does **not** vanish within the tested range.
> - Under D-B, the relative `AE` difference **persists in 63% of the tightest-convergence pairs**. This is
>   **ambiguous**: the retention criterion is **relative**, and an EWMA of a small *tolerance-bounded*
>   present-state mismatch can still yield a >20% relative `AE` difference — so D-B is equally consistent
>   with (i) a residual-P tolerance artefact and (ii) a genuine small historical component.
>
> **The pre-registered raw controls cannot decide between these two readings.** Deciding requires the
> interpreter that `Δ_D2` defines — i.e. the confirmatory experiment itself.

---

## 7. F-4 — Independent-condition yield

`RAW` → `DERIVED`:

| Quantity | Value |
|---|---|
| Independent conditions `(h_frac, amp)` | **21** |
| Conditions with ≥ 1 valid tail | **21 / 21** |
| Conditions retaining `AE` | **18 / 21** (the 3 non-retaining are `h_frac = 0.8`, all amps) |
| Valid pairs (total) | **133 / 168** |

Per condition, `max_AE_rel` ranges `0.180 (h=0.8) → 0.549 (h=0.2)`; every condition except the three
`h=0.8` conditions retains `AE`.

> **F-4 verdict (`RAW`/`DERIVED`): PASS on sample size / non-degeneracy; NARROW on content.** There are
> **21 genuinely independent** conditions (vs the ≈2 effective units of the F1 sample), all yielding valid
> tails, with 133 valid pairs and 21 distinct `|dAE|` values per tail. **The sample-size obstruction is
> resolved.** The content, however, is concentrated in the single residual-coupled `AE` channel of §5–§6.

---

## 8. Limitations

1. **Single surviving channel.** Only `activationExposure` populates the convergence-vs-retention window;
   the timers, `burstEwma`, and `extentE` never retain, and `flowExposure` dies once `P` converges. A
   confirmatory D2 run on this apparatus would test **one** channel.
2. **The survivor is residual-coupled.** `|dAE|` is near-perfectly rank-associated with the residual
   `activation` mismatch (Spearman `0.997`); the pre-registered controls do not isolate a non-redundant
   component (§6). *(This does not prove `AE ≡ f(P)` — see §9 — but it leaves the confound unresolved.)*
3. **Retention criterion is relative.** A >20% relative `AE` difference can arise from a tiny absolute
   magnitude, so "retained" ≠ "large". D-B's 63% should be read with this in mind.
4. **`L*` and the window are grid- and scale-relative.** The frozen pilot `s_f` is reused verbatim;
   acceptance is a fixed factor below that median. `L ∈ {290,…,340}` is grid-relative, not a substrate
   constant.
5. **Feasibility scale, not confirmatory.** No `N_min`, power, α, or multiplicity control; the provisional
   rule and `q_target` are explicitly **not frozen**. No `D1`/`D2`/`D3` hypothesis test was run.
6. **Single canonical site.** By design (to remove spatial-replica degeneracy), all conditions share site
   `(8,8)`; this is intended, but it means the result speaks to **schedule**-driven independence, not to
   spatial generality.

---

## 9. What this does and does not say about the hypothesis

- **It does not test `H: I(X;history|P) > 0`.** No interpreter was run and no `Δ_D2` was computed.
- **The high `|dAE|`–residual association (`0.995`/`0.997`) is evidence of coupling, not proof of
  redundancy.** Both the present `activation` difference and the historical `AE` difference are driven by
  the *same* recency contrast, so a strong association is **expected** whether or not `AE` also carries
  information beyond `P`. Therefore the association **cannot** by itself establish that `AE` is reducible
  to `P`, and the D-B ambiguity is genuinely open.
- **Consequently, this refinement neither establishes nor refutes `H`.** It establishes the *feasibility
  ingredients*: independence **yes** (F-1), broad window **yes** (F-2), sample size **yes** (F-4), but
  confound separation **no** (F-3).
- The hypothesis/endpoint distinction of §0 stands: only a **positive `Δ_D2`** would *support* `H` within
  the tested conditions; a **zero `Δ_D2`** would **not** prove `I(X;history|P)=0`.

---

## 10. Final feasibility classification

Applying the four-question gate:

| Question | Verdict | Basis |
|---|---|---|
| **F-1** independent schedules → valid pairs | **PASS** | 133/168 valid; yield `0.24→1.00`; 21 distinct `|dAE|` |
| **F-2** `X` survives after `P` converges | **PASS (channel-narrow)** | window `L ∈ {290,…,340}`; but only `AE` |
| **F-3** survivors separable from residual activation | **NOT CLEARED** | Pearson `0.995`; retention decays with residual; D-B ambiguous |
| **F-4** sufficient independent-condition yield | **PASS (content-narrow)** | 21 independent conditions; 21/21 valid; 18 retain `AE` |

> **Overall classification: `PARTIALLY POSITIVE FEASIBILITY — TWO OBSTRUCTIONS RESOLVED, CONFOUND NOT CLEARED`.**
>
> The **independence** obstruction and the **single-window** obstruction of the F1 refinement are
> **resolved**: genuinely independent schedules (`F-1`) yield a broad convergence-vs-retention window
> (`F-2`) with adequate sample size (`F-4`). The **residual-activation confound** obstruction is
> **not resolved** by the pre-registered raw controls (`F-3`): the only surviving channel is `AE`, and
> the controls cannot separate its contribution from residual present-state activation.
>
> This is **not** a clean positive feasibility result, because the gate requires **all four** questions —
> and `F-3` remains open. It is **also not a negative result**: two of the three obstructions named in the
> review are demonstrably removed, and the confound is now **isolated to a single, well-characterized
> channel** rather than spread across a degenerate sample.

**Implementation/scientific separation (`VERIFIED` vs `SUPPORTED`):**

| Property | Class | Basis |
|---|---|---|
| Deterministic; substrate unchanged; pilot artifacts intact; matcher blind to `X` | `VERIFIED` | hashes + blindness guard (§3) |
| 21 independent conditions; 133/168 valid; yield `0.24→1.00`; 21 distinct `|dAE|` | `VERIFIED` | `RAW`/`DERIVED` (§4, §7) |
| Window `L ∈ {290,…,340}`; only `AE` populates it | `VERIFIED` | `RAW`/`DERIVED` (§5) |
| `|dAE|` near-perfectly rank-associated with residual `activation` | `VERIFIED` | `RAW` (§6) |
| "Confound not cleared / survivors not separable by raw controls" | `SUPPORTED` | classification (§6, §10) |
| Any historical information beyond `P` (`H`) | `UNRESOLVED` / **not tested** | requires `D2` (§9) |

**Recommendation (advisory; the decision is the user's).** Because `F-3` is not cleared, a **Stage-2
specification freeze is not yet justified under the stated gate** ("only a positive feasibility result
should lead to a Stage-2 freeze"). The evidence points to **one** focused next action that is *not* a
full confirmatory D2: a **narrowly scoped interpreter feasibility check** whose sole job is to attempt to
separate the `AE` channel's contribution from a present-`activation`-only readout — i.e., to convert the
D-B ambiguity into a `Δ_D2`-style signal on **this single channel** — before any Stage-2 freeze. This is
offered as a recommendation only and is **not authorized** by this artifact.

---

## 11. Explicit statement of what remains untested

- **`D2` (incremental historical information, `P∪X` vs `P`) has NOT been tested.** Nothing here shows
  that `AE` (or any `X`) adds information beyond the present non-accumulator state `P`.
- **`D1` and `D3` have NOT been tested.**
- **No readout, receiver, agent, or interpreter was used.** No claim is made that any retained difference
  is *useful*.
- **`N2`/`N3` are not addressed and are not authorized.**
- **The window and any retention are "observed under the tested experimental design"** (400-step horizon;
  the F1 recency family; the `(h_frac, amp)` schedules; the tail grid `{280…350}`; the single canonical
  site; the unfrozen provisional criterion) — **not** intrinsic substrate properties.
- **`N1-D` remains unresolved.** No Stage-2 freeze, confirmatory execution, D-hypothesis test, receiver
  implementation, PPO/MARL training, substrate change, or Git action is authorized or implied by this
  artifact.

**PARTIALLY POSITIVE FEASIBILITY — CONFOUND NOT CLEARED — N1-D REMAINS UNRESOLVED — CONFIRMATORY N1-D NOT AUTHORIZED.**

No further experiment or source modification is implied by writing this report.
