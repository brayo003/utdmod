# PHASE_AGENT_INVESTIGATION_SPEC — Rev 5 Review Defect Annex

**Project:** SXC-IGC / UTD
**Workstream:** UTD Agent Investigation — Stage C (Behavioural Effect)
**Annex status:** DEFECT ANNEX — READ-ONLY REVIEW RECORD
**Subject:** [PHASE_AGENT_INVESTIGATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md) **Rev 5** (SHA-256 `b76dc0c7df271ca3b3727919062a986c76912d1e3da0f54bec48fc1c988c013c`, 804 lines)
**Execution authorization:** NOT AUTHORIZED

> **This annex edits nothing and runs nothing.** It records four review findings against Rev 5 and the
> corrected formulations each requires. The Rev 5 specification is left **unmodified**. It does not
> authorize a Rev 6 rewrite, training, execution, or any source change. Rev 6 scope and timing remain an
> owner decision.

---

## 0. Purpose and authorization boundary

The Rev 5 specification corrected a degenerate Rev 4 procedure and completed the statistical design,
but an owner review found four remaining problems. Three are **defects** (an internal contradiction, a
mislabeled test, an accounting error); one **strengthens an existing freeze blocker** into an
operational criterion. This annex preserves them as a formal record so that a future Rev 6 can be
scoped without losing the lineage.

**Authorized by this annex:** recording findings and corrected formulations (documentation only).
**Not authorized:** editing `PHASE_AGENT_INVESTIGATION_SPEC.md`; training; agent/environment execution;
substrate trajectories; source-code changes; Git operations; freezing anything; starting Rev 6.

---

## 1. Findings summary

| ID | Rev 5 location | Type | Feeds blocker |
|---|---|---|---|
| **A** | §7.2, §8.5, §8.1 (H3 rows), §8.8 SC-4 | **Defect** — internal contradiction | FB-2 |
| **B** | §8.4 | **Defect** — mislabeled test + incomplete justification | (none new) |
| **C** | §8.7 (element 10), §5 (seed set) | **Defect** — arm/run accounting | FB-1, FB-2, FB-3 |
| **D** | §7.3 | **Blocker-strengthening** — no acceptance criterion | FB-4 |

---

## 2. Defect A — equivalence procedure is internally inconsistent

**Rev 5 as written.** [§7.2](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md#L461-L499) and [§8.5](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md#L614-L623)
define

```text
H0: T_shift(X,Y) ≥ δ        (not equivalent)
H1: T_shift(X,Y) < δ        (equivalent)
```

which is a **one-sided** upper-bound test, yet then prescribe a **two-sided** `(1 − 2α)` confidence
interval contained in `(−δ, δ)` — i.e. TOST — "using the same sign-flip machinery."

**Why it is a defect.** `T_shift` is a total-variation distance between two six-category action
distributions, hence `T_shift ∈ [0, 1]`. The estimand is **nonnegative**, so:

1. The lower interval boundary `−δ` is **trivially satisfied** (any estimate is `≥ 0 > −δ`). The
   two-sided "contained in `(−δ, δ)`" requirement therefore degenerates: one of the two TOST
   one-sided tests is vacuous.
2. The stated one-sided null/hypothesis and the prescribed two-sided procedure **contradict each
   other** — a leftover from a sign-free *difference* estimand template, which does not apply to a
   `[0, 1]`-bounded magnitude.
3. The H1 sign-flip permutation tests a **systematic shift**; it is not a valid construction for an
   **upper-bound** equivalence claim.

**Corrected formulation (required change for Rev 6).** Use a **one-sided upper-bound equivalence
test**:

- Estimate `T_shift(X,Y)` at the run level and construct an upper `(1 − α)` confidence bound `U`
  (e.g. a percentile bootstrap upper bound over the **independent-run** index, `≥ 10,000` resamples;
  runs are the unit, never cells/steps/episodes).
- **Reject** `H0: T_shift ≥ δ` in favour of `H1: T_shift < δ` **iff `U < δ`** (equivalently, the
  one-sided interval `[0, U]` lies within `[0, δ)`).
- The bound's construction must be **specified independently of the H1 statistic**; it must **not**
  reuse the sign-flip null as if that tested an upper bound.
- Report outcomes **Equivalent / Not equivalent / Inconclusive**; `U` overlapping `δ` is
  **Inconclusive**, never "collapse".

**Affected anchors:** §7.2 ("Equivalence procedure"), §8.5 (decision rule), §8.1 (H3a/H3b table
"Accept if" column), §8.8 **SC-4**.

**Dependencies:** margins `δ_a, δ_b` (**FB-2**) are required inputs. The requirement can be *specified*
now but not *instantiated* until FB-2 is resolved.

---

## 3. Defect B — sign-flip test: labeling and exchangeability justification

**Rev 5 as written.** [§8.4](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md#L586-L612)
calls the test "two-sided via the symmetric `|·|` statistic," and states the sign-symmetry "holds when
the paired A/B assignment is exchangeable within seed."

**B1 — Mislabeled test.** The statistic `T_shift = ½·Σ_a |Δ̄(a)|` is a **nonnegative norm**, and the
p-value is `p = (1 + #{b : T*_b ≥ T_obs}) / (1 + M)` — an **upper-tail** comparison. A test whose
statistic cannot go negative and whose p-value is one-tailed is a **one-sided (omnibus) test on a
norm**, not a two-sided test. The label and the computation disagree.

*Corrected wording:* describe it as a **one-sided upper-tail test on the nonnegative norm statistic**.
If a directional (signed) claim is ever wanted, that is a *different estimand* and must be defined
separately — it must not be obtained by relabeling this test.

**B2 — Incomplete exchangeability justification.** Pairing (matching by seed) holds nuisance variation
constant; it does **not**, by itself, make `Δ_s` symmetric about zero. Sign-flip validity requires that
**`Δ_s` and `−Δ_s` be exchangeable**, i.e. the per-seed difference distribution is symmetric about 0.

*Corrected justification:* the symmetry must be derived from the **design**, not from pairing. Under
`H0`, the two arms differ **only** in `obs_mode` (Stage C §2.1); nothing else about a seed's trajectory,
reward, or configuration is arm-specific. Therefore, under `H0`, swapping the A/B label within a seed
yields an equally probable dataset, which implies `Δ_s` is symmetric about 0. This is an
**arm-exchangeability-under-H0** argument, and its precondition ("only `obs_mode` differs") is exactly
what **SC-1** verifies (byte-identical configuration except `obs_mode`). The specification must state
this explicitly and condition the validity of the test on SC-1 holding.

**Affected anchors:** §8.4 ("Null hypothesis", "Exchangeability / sign-symmetry assumption",
"Alternative", "p-value convention").

**Dependencies:** none new; it is a correctness/labeling fix.

---

## 4. Defect C — power and feasibility undercount the confirmatory design

**Rev 5 as written.** [§8.7](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md#L640-L665)
element 10 computes feasibility as `100,000 × 2 arms × N runs`, and §5 pins a single seed set `{0..7}`
(8 runs per arm).

**Why it is a defect.** The confirmatory family is `{H1, H3a, H3b}`:

- **H1** = A vs B (arms A, B)
- **H3a** = B vs M-ablation (adds arm M-ablation)
- **H3b** = B vs sham (adds arm sham)

This is a **star design over four arms**: `{A, B, M-ablation, sham}` (B is shared, but each contrast
introduces its own arm). The feasibility budget must therefore cover `≈ 4N` training runs, not `2N`.
Further, the family has **two distinct power requirements**:

1. **Superiority power** for H1, driven by the effect `m_TV` and the dispersion of `Δ_s`.
2. **Equivalence power** for H3a/H3b, driven instead by the **precision of the upper bound `U`**
   against the margins `δ_a, δ_b` — a different quantity from the H1 power.

The final `N` must satisfy **all three hypotheses** at the Holm-adjusted family-wise `α`.

**Corrected formulation (required change for Rev 6).**

- Run accounting: `runs = N_A + N_B + N_{M-ab} + N_sham = 4N` (paired by seed across arms).
- Power: compute `N` as the **maximum** of the per-hypothesis required sample sizes, for both the
  superiority requirement (H1 @ `m_TV`) and the equivalence requirements (H3a @ `δ_a`, H3b @ `δ_b`),
  under Holm–Bonferroni over the family.
- Feasibility: `100,000 steps/run × 4 arms × N runs` on CPU; if the required `N` exceeds feasible
  compute, the study is **not ready** — power must not be quietly reduced and thresholds must not be
  changed.
- The uncertainty of the equivalence bound vs the superiority statistic must be estimated separately
  from the run-level bootstrap.

**Affected anchors:** §8.7 (elements 6–10), §5 ("Training seed set", "Independent repetitions"),
§8.8 SC-9.

**Dependencies:** **FB-1** (`m_TV`), **FB-2** (`δ_a, δ_b`), **FB-3** (variability source). Cannot be
instantiated until these are resolved.

---

## 5. Finding D — sham disruption requires a pre-registered acceptance criterion

**Rev 5 as written.** [§7.3](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md#L501-L527)
specifies a joint single-permutation `π` and says to verify spatial autocorrelation "is destroyed,"
but fixes **no threshold**.

**Why it matters.** Preserving the per-field value multiset (and the map-level joint distribution)
guarantees **marginal invariance** only. It does **not** guarantee any particular **degree** of spatial
disruption — a permutation could leave substantial spatial structure intact. Without a predefined
criterion, "disruption verified" is unfalsifiable and H3b could be run on a sham that is not
meaningfully disrupted.

**Correction (operationalise FB-4).** Pre-register a quantitative **spatial-disruption acceptance
criterion**, evaluated before the sham arm is used, comprising at least:

1. **Marginal preservation (must hold exactly):** the per-field value CDFs/histograms are identical
   pre/post `π`.
2. **Disruption (must exceed a pre-registered threshold):** a spatial autocorrelation statistic
   (e.g. Moran's I) for **each** permuted field must drop to below a pre-registered fraction of its
   un-permuted value; and/or the fraction of in-grid cells whose local neighbourhood composition
   changes must exceed a pre-registered minimum.
3. **No OOD:** the `32`-dim layout and all value ranges are unchanged; residual joint-structure OOD
   risk is reported explicitly.

If the criterion is not met, the sham arm is **withheld** and **H3b is not run** (not downgraded to a
weaker test). Thresholds are fixed before execution and are not tuned to the data.

**Affected anchors:** §7.3, §8.8 SC-12, and the **FB-4** entry in §12.

**Dependencies:** none beyond an owner decision on the criterion values.

---

## 6. Relationship to the existing freeze blockers (Rev 5 §12)

| Blocker | Status after this annex |
|---|---|
| **FB-1** `m_TV` | Unchanged (open) — still an input to Defect C's power accounting. |
| **FB-2** `δ_a, δ_b` | Unchanged (open) — **also required by Defect A** (upper-bound margin). |
| **FB-3** variability source | Unchanged (open) — **also required by Defect C**. |
| **FB-4** sham criterion | **Refined** into the operational acceptance test of Finding D (§5 above). |

**Reconciliation note.** These findings do **not** add new owner-decision blockers; they sharpen three
existing ones and add two correctness fixes (B) and one procedure fix (A). Because A, C, and the
already-open FB-1/FB-2/FB-3 are mutually dependent, **a Rev 6 written before those owner/evidence
decisions would still be DRAFT and still non-freezable.** This is the basis for not starting Rev 6 yet.

---

## 7. Rev 6 punch list (for later scoping — not authorized here)

1. **§7.2 / §8.5 / §8.1 / SC-4** — replace TOST/`(−δ,δ)` with the **one-sided upper-bound** equivalence
   test and its own interval construction. (Defect A)
2. **§8.4** — relabel as a one-sided upper-tail norm test; replace the pairing-based symmetry claim with
   the explicit **arm-exchangeability-under-H0** argument conditioned on SC-1. (Defect B)
3. **§8.7 / §5 / SC-9** — account for **four arms** and the **two power requirements** (superiority vs
   equivalence); feasibility over `4N`. (Defect C)
4. **§7.3 / SC-12 / §12 FB-4** — add the **pre-registered spatial-disruption acceptance criterion**; make
   H3b conditional on it. (Finding D)
5. Re-verify all source hashes and cross-references after any future edit.

---

## 8. Compliance confirmation

**No** experiments, training, agent/environment execution, substrate trajectory generation, source-code
changes, or Git operations occurred in producing this annex. `PHASE_AGENT_INVESTIGATION_SPEC.md` remains
byte-identical to Rev 5 (SHA-256 `b76dc0c7df271ca3b3727919062a986c76912d1e3da0f54bec48fc1c988c013c`,
804 lines). No specification was frozen; no Stage C work is authorized.

**End of defect annex (against Rev 5).**
