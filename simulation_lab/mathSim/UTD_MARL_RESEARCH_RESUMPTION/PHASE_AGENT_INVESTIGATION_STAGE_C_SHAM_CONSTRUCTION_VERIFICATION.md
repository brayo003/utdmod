# Stage C — Sham-Construction Verification

**Project:** SXC-IGC / UTD · **Workstream:** UTD Agent Investigation — Stage C
**Deliverable:** §14.5 of the Stage C execution directive (sham-construction verification).
**Status:** COMPLETE — gate ELIGIBLE at the frozen 32×32 configuration.
**Companion artifacts:** [stagec_sham_verification.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/stagec_sham_verification.json) ·
[stagec_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/stagec_env.py) ·
[stagec_sham_verify.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/stagec_sham_verify.py)

> **What this establishes:** the sham control for H3b preserves every field's marginal
> distribution *exactly* and preserves the joint cross-field distribution *exactly*, while
> demonstrably destroying the spatial organisation of the structured fields. The
> preregistered spatial-disruption gate passes with margin on every evaluated instance, so
> **H3b is eligible to proceed** once FB-3 (variability → sample size) is closed. No
> confirmatory-arm outcome was examined to produce this record.

---

## 1. Sham construction (frozen)

The sham is an **observation-level** control implemented in
[stagec_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/stagec_env.py#L76-L128)
(`ShamMARLEnv`) as a subclass of the frozen `FaithfulMARLEnv`. It does **not** alter the
substrate, reward, action space, or dynamics.

* **One shared cell permutation** `π` is drawn per episode over the `32×32 = 1024` cells.
* The observation block at cell `c` reports the five substrate fields
  **A=activation, M=memory, D=fieldDepth, B=baseline, S=structuralResistance** read through
  the *same* `π`, i.e. the block at `c` shows the fields physically stored at `π(c)`.
* `res_norm` (resource) and the two normalised position values are read at the **unpermuted**
  cell and are therefore untouched.
* The agent's own physical cell, reward and dynamics are unchanged.

Because a single bijection of cells is applied across all five fields **jointly**, the multiset
of 5-tuples `{(A,M,D,B,S)}` over cells is invariant. Marginals and the full joint distribution
— hence all residual cross-field dependence — are preserved by construction; what is destroyed
is the **spatial arrangement** (spatial autocorrelation).

---

## 2. Preregistered gate criterion (§3.3 / closure memo Rev 2 §C)

The invalid ratio `I_after ≤ 0.10 · I_before` (undefined for `I_before ≤ 0`) is replaced by a
**signed-excess disruption fraction**

```
D_f = (I_before − I_after) / (I_before − I_null)        I_null = −1/(n−1),  n = 1024
```

with regime handling:

| Regime of `I_before − I_null` | Handling |
|---|---|
| Positive autocorrelation (structured) | `D_f` must be ≥ `D_min = 0.90` → PASS/FAIL |
| ≈ 0 (within the permutation-null band) | `INCONCLUSIVE_NO_STRUCTURE` → EXEMPT (reported) |
| Negative autocorrelation | Same `D_f` form (denominator negative); PASS/FAIL by the same threshold |
| Field spatially flat (zero variance) | `I` undefined → `INCONCLUSIVE_FLAT` → EXEMPT (reported) |
| `I_before` not distinguishable from the permutation null (`p > 0.05`) | EXEMPT (reported) |

**Aggregate rule (closure memo Rev 2 §C.2):** gate-eligible iff marginals are exact on all
fields **AND** every field is PASS-or-EXEMPT **AND** at least one field is disrupted. A
no-structure / flat field is **reported, never manufactured into a PASS**.

---

## 3. Method

Deterministic verification over independent sham instances (`sham_seed ∈ {0,1,2}`), each driven
150 steps with both agents taking the fixed action `HARVEST` (structure of A/M/D/B is developed by
t≈150; see mechanics gate). Gate evaluated with `n_perm = 500`. Script:
[stagec_sham_verify.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/stagec_sham_verify.py).
Grid = 32×32 (frozen primary geometry).

---

## 4. Results (LIVE OBSERVED)

**Aggregate:** `all_marginals_exact = True`, `all_joint_preserved_exact = True`,
`gate_eligible_all_instances = True` (3 / 3 instances).

| Field | Verdict (all instances) | `D_f` per instance | Interpretation |
|---|---|---|---|
| A activation | **PASS** | 1.004, 1.021, 0.989 | spatial structure disrupted |
| M memory | **PASS** | 1.053, 1.054, 1.032 | spatial structure disrupted |
| D fieldDepth | **PASS** | 1.005, 1.021, 0.990 | spatial structure disrupted |
| B baseline | **PASS** | 1.008, 1.021, 0.991 | spatial structure disrupted |
| S structuralResistance | **INCONCLUSIVE_FLAT** (EXEMPT) | — (undefined) | zero-variance field; no structure to disrupt |

* `D_f ≈ 1.0` for every structured field means `I_after ≈ I_null`: the sham drives each field's
  spatial autocorrelation all the way to the permutation-null expectation — i.e. structure is
  fully removed, not merely reduced. All four structured fields clear `D_min = 0.90` with margin.
* **Exact marginal preservation:** confirmed for all five fields on all instances
  (`marginals_exact_all_fields = True`).
* **Exact joint preservation (residual dependence):** the row-multiset of `(A,M,D,B,S)` is
  identical before/after permutation (`joint_rows_exact = True`), and
  `max |corr_before − corr_after| = 0.0` over all finite field pairs. Residual cross-field
  dependence is therefore provably unchanged.

---

## 5. S (structuralResistance) field — reported limitation, not a manufactured success

`S` is spatially **flat** at the evaluated horizon (zero variance ⇒ Moran's I undefined) and
carries no spatial structure to disrupt. Per the directive and closure memo, this is recorded
as **EXEMPT** rather than failed. It does not weaken the gate: the four structured fields
(A, M, D, B) each demonstrate a full disruption, which is what H3b is designed to test.

---

## 6. Verdict

**Sham-construction gate: ELIGIBLE.** Marginals exact, joint exact, and A/M/D/B spatially
disrupted on every evaluated instance; S exempt as a flat field. H3b may be evaluated once the
sample size is fixed from FB-3. If, in the confirmatory run, a field's structure is not
demonstrable at evaluation time, the same rule applies — the field is reported exempt, not
turned into a PASS.

---

## 7. Provenance (SHA-256)

| Artifact | SHA-256 |
|---|---|
| `scripts/stagec_env.py` (sham implementation + gate) | `6b795dbe3dc7add01624be1174f2ea554a064e9abc7ff22a809803768e8a4840` |
| `scripts/stagec_sham_verify.py` | `75172447250428963ef96816cbeef8d1908192e000e07c59be361398eb872c58` |
| `scripts/java_faithful_substrate.py` (frozen) | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `scripts/faithful_marl_env.py` (frozen) | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `../../MARL_LEARNING/ppo_architecture.py` (frozen) | `24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9` |
| `stagec_sham_verification.json` | `8ff586387fa0af982a721a2b275f579ab1d073ef3499b70a5cc377d683d31356` |

## 8. Limitations

* The gate is verified on a deterministic HARVEST drive at t=150 for three sham seeds. The
  per-episode permutation and the fields' spatial structure are episode-dependent; the
  confirmatory evaluation re-checks the gate on the actual sham instances used.
* `D_f ≈ 1.0` is expected for a full random permutation; the gate tests *removal* of spatial
  structure, not partial degradation.
* This record concerns **sham construction only**; it makes no claim about H3b's eventual
  equivalence outcome.
