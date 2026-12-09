# PHASE_AGENT_INVESTIGATION — Stage C Closure Decision Memo (REV 2)

**Project:** SXC-IGC / UTD
**Workstream:** UTD Agent Investigation — Stage C (Behavioural Effect)
**Document status:** DECISION MEMO **REV 2** — supersedes Rev 1. For owner review; **NOT** execution authority.
**Supersedes (preserved unchanged):** [PHASE_AGENT_INVESTIGATION_STAGE_C_CLOSURE_DECISION_MEMO.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_STAGE_C_CLOSURE_DECISION_MEMO.md) (SHA-256 `e4672a56b60ce96e13b075822b49d006825f82cd75be959529a0167dcfee3b37`)
**Subject:** [PHASE_AGENT_INVESTIGATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md) **Rev 5** (SHA-256 `b76dc0c7df271ca3b3727919062a986c76912d1e3da0f54bec48fc1c988c013c` — DRAFT)
**Related:** [PHASE_AGENT_INVESTIGATION_SPEC_REV5_DEFECT_ANNEX.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC_REV5_DEFECT_ANNEX.md) (SHA-256 `e0133738…a43d737`)

> **Rev 2 scope.** This revision corrects exactly three technical defects identified in owner review of
> Rev 1 — (1) joint exchangeability of the paired A/B design, (2) an internally contradictory H1 test
> specification, (3) an invalid Moran's I sham criterion — and records the owner decisions adopted by the
> execution directive. Rev 5 is **not** edited. No source, experiment, or trajectory is touched by this
> memo. Rev 2 is **still not** execution authority.

---

## 0. Standing and adopted provisional decisions

Per the execution directive, the following are adopted as **owner-approved provisional design commitments**.
They are **normative**, not empirically established, and must never be described as validated.

| Item | Adopted value | Nature |
|---|---|---|
| FB-1 minimum meaningful effect | `m_TV = 0.05` | normative owner decision |
| FB-2 M-ablation equivalence margin | `δ_a = 0.05` | normative owner decision |
| FB-2 sham equivalence margin | `δ_b = 0.05` | normative owner decision |
| Family-wise error rate | `α = 0.05` | normative owner decision |
| Target statistical power | `0.80` | normative owner decision |
| Confirmatory family | `{H1, H3a, H3b}` | design |
| Power design | four-arm star `{A, B, M-ablation, sham}` | design |

The **final power analysis must test whether these are feasible under actual run-level variability.** If not,
the shortfall is reported — thresholds are **not** silently relaxed, power is **not** quietly lowered, and
the multiplicity correction is **not** reduced.

---

## Part A — Correction of Defect 1: joint exchangeability of the A/B sign-flip

### A.1 The error in Rev 1

Rev 1 argued that, because SC-1 makes the two runs of a seed pair identical except for `obs_mode`, the pair
is exchangeable and `Δ_s` is symmetric about `0`. **This is insufficient.** Exchangeability of the *sign*
`Δ_s ↦ −Δ_s` requires the **joint** law to be swap-invariant:

```
(P_s^A, P_s^B)  =d  (P_s^B, P_s^A)        which implies        Δ_s =d −Δ_s
```

Identical **marginal** distributions of `P_s^A` and `P_s^B` do **not** imply joint exchangeability of the
ordered pair. SC-1 establishes configuration identity; it does **not** by itself establish the joint symmetry.

### A.2 The correction: randomized within-pair A/B assignment ⇒ a genuine randomization test

Adopt **randomized within-pair assignment of the observation condition**:

- For each training-seed pair `s` (independent across `s`), flip a fair coin `Z_s ∈ {+1, −1}` **independently**
  to decide which of the two runs receives the `full` condition (B) and which receives `resource_only` (A).
- Record the assignment mechanism and the **randomization seed**; persist `Z_s` for every pair.
- Everything else stays frozen (matched seed, identical config, identical budget, same architecture).

**Why this makes the test valid (exactness now demonstrated, not asserted).** Under the **sharp null**
`H1_0` — *the observation condition has no effect on a run's behavioural distribution* — the outcome of a run
is invariant to its assignment. The pair `(run₁, run₂)` is therefore exchangeable **by design of the
randomization**, so every one of the `2^N` sign vectors `{+1,−1}^N` is (conditionally on the sharp null)
equally probable. The sign-flip permutation enumerates precisely this randomization distribution; its
`p`-value is exact for the sharp null. The randomization mechanism and the sign-flip are, by construction,
the **same** operation — which is what Rev 1 lacked.

**Recorded consequences.**
- Calling the sign-flip **"exact"** is now licensed **only** because (a) assignment is randomized within pairs,
  (b) the tested null is the **sharp** null, (c) all non-`obs_mode` factors are byte-identical (SC-1). If any
  of (a)–(c) is absent, the test must **not** be called exact.
- The tested null is the **sharp** null; rejecting it establishes *"some effect of `obs_mode` exists."*
  Practical significance is a **separate** requirement (§B.4). This is the honest scope of H1.
- **Implementability check.** This is implementable **without** touching the frozen experiment: the A/B
  assignment is a per-pair RNG coin that selects which run gets which `obs_mode`; grid, budget, architecture,
  reward, and action space are unchanged. No prohibited file is modified. If, in the eventual harness,
  independent per-pair randomization cannot be realized (e.g. a fixed condition↔run map is hard-wired), that
  is a **design blocker** to be reported, not worked around.
- **Fallback (only if randomization cannot be implemented):** replace the H1 procedure with a **run-level
  cluster-bootstrap** interval (BCa/studentized) on `T_shift`, and **do not** call the result exact. Because
  `T_shift ≥ 0`, the point null sits on the boundary; the boundary condition must be reported.

---

## Part B — Correction of Defect 2: one consistent H1 specification

Rev 1 described H1 three ways (§1 "two-sided", §2 "one-sided upper-tail", §7 "two-sided"). **Removed.** H1 is
specified **once**, as follows, and all other descriptions are superseded.

### B.1 Estimand

```
T_shift(A,B) = ½ · Σ_a | Δ̄(a) | ,   Δ̄(a) = (1/N) Σ_s Δ_s(a) ,   Δ_s(a) = P_s^B(a) − P_s^A(a)
```

`T_shift ∈ [0, 1]` — **nonnegative**.

### B.2 Hypotheses

| | Statement |
|---|---|
| **Null** `H1_0` | **Sharp null:** the observation condition has no effect on a run's behavioural distribution. |
| **Alternative** `H1_1` | A departure from the sharp null, in the preregistered direction of the **nonnegative** statistic, i.e. `T_shift` exceeds its sharp-null randomization distribution. |

### B.3 Test and construction

| Property | Specification |
|---|---|
| Test statistic | `T_shift` (nonnegative) |
| Tail direction | **One-sided upper tail** |
| Procedure | **Sign-flip randomization test** (valid under §A.2): enumerate/sample sign vectors `ε ∈ {+1,−1}^N`, form `Δ_s^ε = ε_s·Δ_s`, recompute `T_shift^ε`, set `p = Pr(T_shift^ε ≥ T_shift^obs)` |
| Exactness | Exact for the **sharp null**; licensed only under §A.2 conditions (a)–(c) |
| Family placement | Member of Holm–Bonferroni family `{H1, H3a, H3b}` |

> **A "two-sided" H1 does not exist in this design.** A symmetric two-sided test on a nonnegative norm is
> incoherent; the only coherent test is upper-tail. Every reference to a two-sided H1 is deleted.

### B.4 Practical significance — kept separate from statistical detection

- **Statistical detection:** `p < α₁` (Holm-adjusted).
- **Practical significance:** separately require `T_shift^obs ≥ m_TV = 0.05`.
- **A statistically detected effect below `m_TV` is reported as `Detected but below meaningful threshold`** —
  it is **not** a practically meaningful behavioural effect. The two verdict dimensions are never merged.

---

## Part C — Correction of Defect 3: a valid Moran's I sham criterion

### C.1 The error in Rev 1

The ratio `I_after ≤ 0.10 · I_before` is **not valid** when `I_before ≤ 0`: for negative autocorrelation,
`0.10·I_before` is *closer to zero*, so the inequality can **reject a genuinely disrupted field**; for
`I_before = 0` the ratio is undefined. The "flat-field caveat" does not fix negative autocorrelation.

### C.2 The correction: normalized disruption of *signed excess* autocorrelation toward the randomization null

Let `n` = number of in-grid cells and `I_null = E[I]` under random permutation `= −1/(n−1)`
(for `32×32`, `n = 1024` ⇒ `I_null ≈ −0.000977`). Define, per field `f`, the **signed excess**:

```
e_before = I_before − I_null        e_after = I_after − I_null
disruption fraction  D_f = (e_before − e_after) / e_before = (I_before − I_after) / (I_before − I_null)
```

`D_f` is the fraction of the field's spatial structure removed, and is **well-defined for positive, ~zero,
and negative autocorrelation** (the denominator is signed). It degenerates only in the trivial case
`I_before = I_null`, which the significance gate below excludes.

**Pre-registered acceptance criterion (per field `f`, evaluated before any sham outcome is examined):**

| Regime | Test on `I_before` | Required outcome |
|---|---|---|
| **Structure present** | `e_before` significantly ≠ 0 (two-sided permutation test, `p < α_sham`) | **`D_f ≥ D_min`** and residual `e_after` **not** significantly ≠ 0 |
| **No demonstrable structure** (flat / `e_before ≈ 0` not significant) | not significant | **Exempt** — reported explicitly as *"no spatial structure to disrupt"*; disruption is **not** manufactured |
| **Negative autocorrelation** | `e_before < 0` significantly | handled by the same `D_f ≥ D_min` formula (structure = signed excess) |

**Proposed thresholds (owner approval):** `D_min = 0.90`, `α_sham = 0.05`.

**Retained, unchanged from Rev 1:**
- **P1 — exact marginal preservation** (each of the five fields: sorted value vector identical pre/post-`π`);
- **P3 — local-composition change** ≥ 0.90 of in-grid cells;
- **P4 — dimension/range exact**, residual cross-field dependence reported;
- one **shared** permutation `π` applied jointly to `A, M, D, B, S`; a single pre-registered `π` seed.

**Gate:** the sham arm is eligible **iff** P1 ∧ P3 ∧ P4 pass **and** every field either meets `D_f ≥ D_min`
with non-significant residual, **or** is reported as having no structure. If a field has **no** demonstrable
structure, that limitation is **reported** — a successful disruption result is never fabricated. If the gate
fails, the sham arm is **withheld** and H3b is **not** run (not downgraded).

---

## Part D — Four-arm accounting, power, and the open empirical prerequisite

### D.1 Four-arm family

Confirmatory contrasts form a **star over four arms** `{A, B, M-ablation, sham}` (B shared) ⇒ the budget must
cover **`≈ 4N`** runs. §8.7's `2×N` accounting is **superseded**.

### D.2 Two separate power requirements

- **Superiority (H1):** `m_TV` and `Σ_Δ` (dispersion of the per-seed signed vector `Δ_s`).
- **Equivalence (H3a, H3b):** **one-sided upper-bound** precision (from `σ_d`, the run-level dispersion of the
  per-run displacement `d_s(X,Y) = TV(P_s^X, P_s^Y)`) against `δ_a, δ_b`.

`N = max(N_H1, N_H3a, N_H3b)` under Holm–Bonferroni; feasibility computed over `4N` runs.

### D.3 FB-3 remains the open empirical prerequisite — and Rev 2 cannot close it

`Σ_Δ` and `σ_d` are still **unavailable**. `m_TV`, `δ_a`, `δ_b` retain **no empirical basis**. Rev 2 corrects
*procedures*; it does **not** supply variability estimates. Until FB-3 is closed, **no sample size can be
finalized** and Rev 6 **cannot be frozen**. (A separate feasibility study — its own deliverable — reports the
empirical status of FB-3.)

---

## Part E — Consolidated status after Rev 2

| Item | Status after Rev 2 |
|---|---|
| Defect 1 (exchangeability) | **Corrected** — randomized within-pair assignment ⇒ valid sharp-null randomization test (exactness licensed, not asserted) |
| Defect 2 (H1 consistency) | **Corrected** — single upper-tail specification; two-sided description deleted; detection ≠ significance |
| Defect 3 (Moran's I) | **Corrected** — signed-excess disruption fraction with regime handling; invalid ratio removed |
| FB-1, FB-2 | Adopted provisional (`m_TV = δ_a = δ_b = 0.05`); **no empirical basis** |
| FB-3 | **OPEN** — `Σ_Δ`, `σ_d` unavailable ⇒ final `N` blocked |
| FB-4 | Criterion corrected (§C); numeric thresholds proposed, owner-approved |
| Four-arm accounting | **Corrected** (§D.1) |
| Rev 5 | **unchanged** |
| Rev 6 | **not** produced; **cannot be frozen** until FB-3 closes |

---

## Part F — Governance

- This memo edits **no** specification; Rev 5 and Rev 1 are byte-identical to their recorded hashes.
- No source, environment, or substrate file is modified; no training, no environment execution, no new
  trajectories, no confirmatory run, no Git state change.
- Approving `m_TV`, `δ_a`, `δ_b`, and the sham thresholds is an **owner decision**; the **statistical validity**
  of the procedures (§A, §B, §C) is a **separate technical question**. Both must be satisfied before Rev 6 can
  be frozen.

**Status:** Stage B — PASS. Stage C — NOT AUTHORIZED. Rev 5 — DRAFT. This memo (Rev 2) — for owner review.

**End of Stage C closure decision memo (Rev 2).**
