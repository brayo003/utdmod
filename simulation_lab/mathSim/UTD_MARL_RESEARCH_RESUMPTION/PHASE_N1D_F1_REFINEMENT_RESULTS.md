# PHASE N1-D — F1 Targeted Refinement
## Feasibility and Reproducibility Audit — RESULTS

> ## STATUS: **F1 REFINEMENT COMPLETE — MARGINAL FEASIBILITY SIGNAL — N1-D REMAINS UNRESOLVED**
> This is a **new, additive artifact**. It records the results of the separately authorized,
> **F1 targeted feasibility refinement** specified in the task brief and constrained by the
> experimental boundaries therein. It **preserves unchanged**: `PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md`
> (v1.2), `PHASE_N1D_REDESIGN_REPORT.md` (v1), `PHASE_N1D_REDESIGN_REPORT_v2.md`,
> `PHASE_N1D_PART14_DECISION_REVIEW.md` (register), `PHASE_N1D_PART14_DECISION_SIGNOFF.md` (sign-off),
> and `PHASE_N1D_PILOT_RESULTS.md` (pilot results). It **modifies no source**, changes **no Git
> state**, and **implies no further experiment**. The frozen substrate `scripts/java_faithful_substrate.py`
> was imported **unmodified**.
>
> **This refinement is NOT the N1-D confirmatory experiment.** It authorizes and implies **no** `D1`,
> `D2`, `D3`, no `N2`/`N3`, no receiver, no PPO/MARL, no Stage-2 freeze, no confirmatory execution,
> and no substrate change.

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Date:** 2026-12-09
**Artifact type:** RESULTS (feasibility refinement). Feasibility evidence only.
**Executed by:** `scripts/run_n1d_f1_refinement.py` (imports the frozen substrate; matcher reads `P` only).
**Raw evidence (preserved; not overwritten):**
`scripts/n1d_f1_refinement.json`, `scripts/n1d_f1_refinement.log`, `scripts/n1d_f1_refinement_console.txt`,
`scripts/n1d_f1_refinement_pairs.npz` (canonical pool-24 run);
`scripts/n1d_f1_detcheck.json`, `scripts/n1d_f1_detcheck.log`, `scripts/n1d_f1_detcheck_pairs.npz`
(independent-process determinism verification subset).
**Evidence classes:** `RAW` (as written by the run) · `DERIVED` (aggregated from raw) ·
`INTERPRETATION` (reasoned, feasibility-scale) · `LIMITATION` (design bounds) · `OPEN` (not decided).

---

## 1. Objective and scope

Determine whether the F1 (recency-history) accumulator observation of the completed pilot — a possible
surviving `activationExposure` difference after `P`-only present-state matching — is **reproducible
across a larger set of independently generated F1 history pairs** under the **already-approved** matching
rules.

This is a **targeted feasibility refinement**. It is **not** the confirmatory N1-D experiment. It does
**not** test `D1`/`D2`/`D3`, does **not** use any readout or agent, and does **not** decide the N1-D
historical-information question.

**Frozen apparatus and boundaries retained (unchanged):**

| Item | Value | Source |
|---|---|---|
| Grid / interior mask | 16×16 / 14×14 (Chebyshev ≥1 from boundary) | frozen apparatus |
| Horizon `T_TOTAL` | 400 steps | frozen apparatus |
| `DW` / impulse / extent deposit | 25 / 0.037 / 1.0 per active step | frozen apparatus |
| Body `D = T − L` | 350 → 50 over the tail grid | refinement design |
| Tail grid `L` | {50, 100, 150, 200, 250, 300, 350} | preserved pilot design |
| `P` (matched, 6 fields) | activation, memory, fieldDepth, baseline, structuralResistance, transport | `D-02` |
| `X` (accumulators, 6 fields) | memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE | N1 protocol |
| Normalization scales `s_f` | frozen **pilot-derived** `s_f`, reused verbatim (see §3) | pilot `sources` |
| Provisional rule | cell_norm ≤ 0.10, peak ≤ 1.0, ρ ≥ 0.95, joint_norm ≤ 0.10; quiescent `EPS_Q=1e-6`/`EPS_ABS=1e-9` | unchanged |
| `X`-retention criterion | magnitude `> 1e-6` **AND** relative `> 0.20` | unchanged |
| Matcher blindness guard | `matcher_blind_to_X=True`, `x_fields_permuted_no_effect=True` | raw |

No threshold was relaxed, no pair was selected after inspecting `X`, and no substrate coefficient,
threshold, update order, or production file was changed.

---

## 2. Preliminary audit of the original F1 pilot

Performed **before** implementation, from the raw pilot artifacts — `n1d_pilot.json` (per-pair rows),
`n1d_pilot_pairs.npz` (endpoint `P`/`X` arrays), and `n1d_pilot.log` — **not** from the Markdown summary.

**2.1 Exact F1 generation procedure.** Each F1 pair consists of two members that share the **same source
set** and the **same per-source total input**, differing **only** in the pre-registered recency schedule.
The horizon `[0, T)` is split into a divergent *body* `[0, D)` and a common *tail* `[D, T)`, with
`D = T − L`. The tail is applied **byte-identically** to both members (same input, same steps, same
order), so any residual present-state difference is whatever the body leaves behind. The pilot used
**pool = 2** instantiations; its two recorded source sites were `(2, 8)` and `(4, 8)`
(confirmed by the refinement's `pool_rationale.original_pilot_sites = [[2, 8], [4, 8]]`).

**2.2 Why one of the two generated pairs passed matching and the other failed.** At the selected tail
`L* = 300`, the pilot reported yield `0.50 (1/2)`: **`inst=1` (`(4, 8)`) passed; `inst=0` (`(2, 8)`)
failed.** The failure was **not** in the joint distance and **not** in the spatial criteria in a way that
suggested randomness — it was the **cellwise normalized Chebyshev** criterion on the `activation` field.
This is independently corroborated by the refinement (§5–§6): at `L = 300`, the refinement's **six**
rejections are exactly the two **boundary-adjacent columns** `x = 2` and `x = 14` (sites `(2,8), (14,8),
(2,6), (14,6), (2,10), (14,10)`), each rejected on `{'cell': ['activation']}`. The pilot's failing
`(2, 8)` is one of them. **Conclusion (`RAW`):** the pilot's single failure was a **boundary-column
effect**, not a random draw.

**2.3 Which accumulator fields differed in the valid pair.** In the valid pilot pair at `L*=300`, the
interior `max|dX|` values were: `burstEwma = 6.5e-9`, `activationExposure = 5.9e-4`,
`flowExposure = 2.3e-7`; `memoryTimerSeconds = stabilityTimerSeconds = extentE = 0.0`.

**2.4 Was `activationExposure` the only qualifying surviving difference?** **Yes.** Applying the
(magnitude-floored) retention criterion: `burstEwma (6.5e-9)` and `flowExposure (2.3e-7)` both fall
**below** the absolute floor `1e-6` and are not retained; the two timers and `extentE` are exactly zero
(they reset through a shared, identical tail). Only **`activationExposure` (5.9e-4)** exceeded **both**
the absolute floor and the relative threshold — it was the **sole** qualifying survivor.

**2.5 Could that difference simply reflect residual present-state activation not removed by `P`-only
matching?** **Yes — this is a live and, on the refinement's evidence, strongly supported alternative.**
`activationExposure` is an EWMA of `activation`, and the matcher bounds `activation` only to within
tolerance, not to zero. The refinement measures the association between the `activation` mismatch
`dP_activation` and `|dΔactivationExposure|`: over the 42 valid matched pairs, **Pearson = 0.997** and
**Spearman = 0.960** (§8). The residual `activationExposure` difference is therefore close to an affine
echo of the residual `activation` difference. Whether any *part* of it is historical-beyond-`P` is exactly
the `D2` question, which this refinement does **not** test.

**2.6 Can the current implementation generate independent F1 pairs without modifying the substrate?**
It can generate **many** pairs — 24 source sites per tail, 168 total — **without** touching the substrate
or the matching rules. But §7–§9 show those pairs are **not statistically independent observations** of
the accumulator outcome: across sites the `X` differences are **numerically identical** (degenerate). So
the implementation supports *repetition* but **not** *independent replication*. **This is a documented
limitation, not a blocker** — the pilot result was reliably reconstructed, so the refinement proceeded.

---

## 3. Exact generation procedure

1. **Source pool (seed).** `sites` = the ordered list of 24 interior source locations, recorded verbatim
   (§4). The **first two** entries are the original pilot sites `(2, 8)`, `(4, 8)`; the remaining 22 are
   further interior sites (rows `y = 6, 8, 10, 12`). **No RNG is used** (`no_rng = true`); the ordered
   site list *is* the seed.
2. **Family.** `families = ('F1',)` — the recency family only.
3. **Pair construction.** For each `(site, L)`: build the two F1 members (shared source set, shared
   per-source total input, single pre-registered recency difference), integrate the divergent body
   `[0, D)`, then apply the **common** tail `[D, T)` byte-identically to both.
4. **Endpoint extraction.** Read the six `P` fields and six `X` fields at `t = T` on each member.
5. **Blind matching.** Call `p_only_match(Pa, Pb, scales)`, whose source contains **no** `X` symbol, then
   `provisional_pass(m)`. **Matching decisions are finalized here, with `X` never passed to the matcher.**
6. **Post-match readout only.** After the match decision for a pair is final, compute the six `X`
   differences. `X` is never used to accept, reject, rank, or replace a pair.
7. **Determinism.** Re-integrate one designated pair in-process and compare an end-to-end digest; in the
   canonical run the re-run target was `(L=50, site=(2,8))`.

**Frozen normalization reused verbatim** (`scales_source = "pilot"`): `activation=1.491846750790814e-4`,
`memory=1.7961967292475529e-3`, `fieldDepth=7.59910504372489e-4`, `baseline=2.2062692559366498e-3`,
`structuralResistance=1e-6`, `transport=1e-6`. These are the pilot's `s_f` values; they were **not**
re-derived from the refinement (which would have changed `L*`).

**Pool-size rationale (feasibility, NOT a power claim).** `pool = 24` sites. Recorded rationale:
*"pilot F1 yield at L=300 was 1/2 (0.50); 24 sites → ~12 expected valid pairs at L=300, the minimum to
test consistency across independent valid pairs. This is a feasibility rationale, NOT a statistical power
claim."* No `N_min`, no α, no power, and no multiplicity claim is made.

---

## 4. Seed and reproducibility records

**Source sites (seed), in order (`RAW`):**
`[[2,8],[4,8],[6,8],[8,8],[10,8],[12,8],[14,8], [2,6],[4,6],[6,6],[8,6],[10,6],[12,6],[14,6],
[2,10],[4,10],[6,10],[8,10],[10,10],[12,10],[14,10], [4,12],[8,12],[12,12]]` — **24 sites**.
Tail grid `L = [50, 100, 150, 200, 250, 300, 350]`. Generated pairs `n_pairs = 168` (= 24 × 7).

**Determinism (canonical run, `RAW`).** In-process re-run of `(L=50, site=(2,8))` → **IDENTICAL**
(`determinism = true`).

**Independent-process verification (`RAW`).** A **separate** execution
(`scripts/run_n1d_f1_refinement.py --pool 6 --grid 300,350 --out-prefix n1d_f1_detcheck`, fresh process,
4 workers) regenerated 12 pairs. All 12 fresh rows were compared field-by-field against the canonical
pool-24 file on `provisional_pass`, `joint_norm`, `X_abs_diff`, `X_rel_diff`, and `X_retained`:
**ALL 12 ROWS IDENTICAL TO CANONICAL.** This is the strongest available determinism evidence — the
canonical numbers reproduce from a clean process, not merely from an in-process re-check.

**Verification requirements (task §7) — outcome:**

| Requirement | Evidence | Result |
|---|---|---|
| Deterministic re-run identical | in-process re-run + separate-process 12-row diff | **PASS** |
| Matching blind to `X` | `matcher_blind_to_X = true` | **PASS** |
| Permuting `X` cannot change matching | `x_fields_permuted_no_effect = true` | **PASS** |
| Substrate implementation unchanged | `java_faithful_substrate.py` sha256 (§ integrity) | **PASS** |
| Original pilot artifacts intact | pilot artifact sha256 match pilot record | **PASS** |
| Hashes / integrity recorded | table below | **PASS** |

**Integrity hashes (`RAW`, sha256):**

| Artifact | sha256 |
|---|---|
| `scripts/java_faithful_substrate.py` (frozen) | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `scripts/n1d_pilot.json` (original, intact) | `819aa7a508f9b6e3bf30b38a1e347c2be17200a9f6888c40f2bc5211cd805069` |
| `scripts/n1d_pilot.log` (original, intact) | `d2b3410558732d98089f86dd84e2ca7994ad8d563cbc977292c44ab58a21b62a` |
| `scripts/n1d_pilot_pairs.npz` (original, intact) | `9d98739e3edf2ea8f0ab4e6cdb451d5cb5346dd607d1ca842352c6400f3af1d1` |
| `scripts/n1d_f1_refinement.json` (canonical, pool 24) | `b84e644ffd76bf171c76e9bdbc7703bb4718572c7f8772b90f2df029f71e5bc6` |
| `scripts/n1d_f1_refinement.log` (canonical) | `38c06a020ef781d28b7c99ec1a24d1d9a2775648f025cd42b3ca7135640f49a0` |
| `scripts/n1d_f1_refinement_pairs.npz` (canonical) | `d78fbe7e48c66b2d6a26476b4dd7a388c96fd98209547f35108f79483d53275d` |
| `scripts/n1d_f1_detcheck.json` (verification subset) | `fdf126ef14c3a26c3628a52d0254f79c80bd848a1cbf99a556eaea6c0812ac07` |

The three original pilot artifacts retain their pilot-recorded hashes → **the pilot artifacts are intact
and were not overwritten.**

> **Note on quoted figures.** The pool-6 verification subset (`n1d_f1_detcheck`) yields the smaller
> figures `5/6` (L=300), `6/6` (L=350), `5/5` retained-`AE` at L=300, `0/6` at L=350, association
> `Spearman 0.936 / Pearson 0.999`, and jackknife `11/11`. The **canonical pool-24 run** — the authoritative
> refinement result — yields `18/24`, `24/24`, `18/18`, `0/24`, `Spearman 0.960 / Pearson 0.997`, and
> `42/42`. The two agree in **kind and conclusion**; the canonical figures are reported as primary
> throughout, and the subset is cited only as the determinism check.

---

## 5. Matching-yield tables

Yield vs tail length (F1 only; `P` only; **unchanged** provisional rule). `RAW` → `DERIVED`.

| `L` | body `D` | generated | valid | yield | marginal | comfortable | reject pairs (cell/ρ/peak/q-abs/joint) |
|---|---|---|---|---|---|---|---|
| 50 | 350 | 24 | 0 | 0.00 | 0 | 0 | 24 / 24 / 0 / 24 / 24 |
| 100 | 300 | 24 | 0 | 0.00 | 0 | 0 | 24 / 23 / 0 / 24 / 24 |
| 150 | 250 | 24 | 0 | 0.00 | 0 | 0 | 24 / 0 / 0 / 0 / 24 |
| 200 | 200 | 24 | 0 | 0.00 | 0 | 0 | 24 / 0 / 0 / 0 / 24 |
| 250 | 150 | 24 | 0 | 0.00 | 0 | 0 | 24 / 0 / 0 / 0 / 0 |
| 300 | 100 | 24 | **18** | **0.75** | 2 | 16 | 6 / 0 / 0 / 0 / 0 |
| 350 | 50 | 24 | **24** | **1.00** | 2 | 22 | 0 / 0 / 0 / 0 / 0 |

**Which criterion most frequently caused rejection.** The **cellwise normalized Chebyshev** criterion,
binding on the **`activation`** field, is the criterion that rejects throughout: `24/24` at every
`L ≤ 250`, `6/24` at `L = 300`, `0/24` at `L = 350`. The spatial criteria (`ρ`, peak) never reject at
`L ≥ 250`; the quiescent-absolute guard rejects only at short tails (`L ≤ 100`) where fields are still
large; the joint criterion rejects at `L ≤ 200`. **The entire yield curve is governed by the `activation`
cellwise criterion** — the same criterion whose effect the pilot mistook for a random single failure.

Selection `L*` = smallest `L` with yield ≥ `q_target = 0.30`: **`L* = 300`**.

> **Yield is high at length, constrained in the middle.** The refinement's headline matching result is
> that F1's pilot yield of `0.50` was a **small-pool artifact**: at `L = 300` the true yield is
> **`18/24 = 0.75`**, and at `L = 350` it is **`24/24 = 1.00`**. The pilot's lone `0.50` sits inside the
> refinement's `0.75` with the same boundary-column explanation (§6).

---

## 6. Pair-level P matching results

**Per-field normalized convergence (`DERIVED`), median over 24 pairs:**

| `L` | activation | memory | fieldDepth | baseline | structuralResistance | transport | joint_norm | binding |
|---|---|---|---|---|---|---|---|---|
| 50 | 40.312 | 3.294 | 3.543 | 2.493 | 0.000 | 0.059 | 2.464 | activation |
| 150 | 3.102 | 1.308 | 1.377 | 1.269 | 0.000 | 2.2e-4 | 0.419 | activation |
| 250 | 0.303 | 0.251 | 0.232 | 0.292 | 0.000 | 2.5e-6 | 0.057 | activation |
| 300 | 0.0783 | 0.0270 | 0.0169 | 0.0666 | 0.000 | 2.2e-7 | 0.0163 | activation |
| 350 | 0.0121 | 0.000 | 0.0005 | 0.0095 | 0.000 | 1.0e-8 | 0.0027 | activation |

`structuralResistance` is exactly identical between members at every `L` (diff `= 0`; quiescent guard).
`transport` is quiescent throughout. **`activation` is the binding field at every tail length** — the
convergence of the matched state is, at the margin, an `activation`-convergence.

**L = 300 rejected pairs (`RAW`):** six sites — `(2,8), (14,8), (2,6), (14,6), (2,10), (14,10)` — each
`{'cell': ['activation']}`, joint_norm ≈ 0.0140–0.0152. These are precisely the **two boundary-adjacent
columns `x = 2` and `x = 14`**. Every interior-column site passes.

**L = 300 valid pairs (`RAW`), 18:**

| site | joint_norm | marginal | \|dAE\| | dAE rel | dP_activation |
|---|---|---|---|---|---|
| (4,8) | 0.01686 | – | 5.911e-4 | 0.3395 | 1.138e-5 |
| (6,8) | 0.01773 | – | 5.911e-4 | 0.3395 | 1.128e-5 |
| (8,8) | 0.01787 | – | 5.911e-4 | 0.3395 | 1.128e-5 |
| (10,8) | 0.01741 | – | 5.910e-4 | 0.3395 | 1.129e-5 |
| (12,8) | 0.01610 | – | 5.915e-4 | 0.3393 | 1.198e-5 |
| (4,6) | 0.01673 | – | 5.911e-4 | 0.3395 | 1.138e-5 |
| (6,6) | 0.01759 | – | 5.911e-4 | 0.3395 | 1.128e-5 |
| (8,6) | 0.01773 | – | 5.911e-4 | 0.3395 | 1.128e-5 |
| (10,6) | 0.01727 | – | 5.910e-4 | 0.3395 | 1.129e-5 |
| (12,6) | 0.01597 | – | 5.915e-4 | 0.3393 | 1.198e-5 |
| (4,10) | 0.01642 | – | 5.911e-4 | 0.3395 | 1.138e-5 |
| (6,10) | 0.01727 | – | 5.910e-4 | 0.3395 | 1.129e-5 |
| (8,10) | 0.01741 | – | 5.910e-4 | 0.3395 | 1.129e-5 |
| (10,10) | 0.01695 | – | 5.910e-4 | 0.3395 | 1.129e-5 |
| (12,10) | 0.01568 | – | 5.915e-4 | 0.3393 | 1.199e-5 |
| (4,12) | 0.01520 | **marginal** | 5.915e-4 | 0.3392 | 1.209e-5 |
| (8,12) | 0.01610 | – | 5.915e-4 | 0.3393 | 1.198e-5 |
| (12,12) | 0.01452 | **marginal** | 5.920e-4 | 0.3390 | 1.284e-5 |

**L = 350 valid pairs (`RAW`), 24:** `joint_norm` ≈ 0.00236–0.00297; `|dAE|` ≈ 1.200e-4–1.274e-4;
`dAE rel` ≈ 0.1870–0.1876; `dP_activation` ≈ 1.71e-6–2.74e-6. Two pairs `(4,12)`, `(12,12)` are flagged
**marginal** (peak criterion near its bound).

**Peak displacement and spatial correlation.** At `L ≥ 250` the spatial criteria (`ρ ≥ 0.95`,
peak ≤ 1) **never** cause a rejection; the marginal pairs at `L = 300/350` are marginal on the **peak**
flag, not on `ρ`. At `L = 300`, the six non-marginal-failing pairs are rejected on `cell`, not `ρ`/peak;
`ρ` remains ≥ 0.95 for all 18 valid pairs.

---

## 7. Pair-level X accumulator differences

Interior `max|dX|` per valid matched pair is given in §6 for the two informative fields; the full six-field
picture (`DERIVED`, median over pairs, post-match): at `L = 300` the valid-pair medians are
`memoryTimer = 0.0`, `stabilityTimer = 0.0`, `burstEwma = 6.542e-9`, `activationExposure = 5.911e-4`,
`flowExposure = 2.297e-7`, `extentE = 0.0`; at `L = 350`,
`burstEwma = 3.085e-10`, `activationExposure = 1.201e-4`, `flowExposure = 2.804e-8`, others `0.0`.

**Field-by-field verdict on valid matched pairs (retention = mag > 1e-6 AND rel > 0.20):**

- `memoryTimerSeconds`, `stabilityTimerSeconds`, `extentE`: **exactly zero** at every `L` — both members
  rest through the identical tail and share the same total input, so timers reset and `extentE` equalizes.
- `burstEwma`: retains only at short tails; by `L = 300` its valid-pair magnitude is `6.5e-9` →
  **below `1e-6` floor → not retained** (relative 0.923 is large but meaningless at this magnitude).
- `flowExposure`: `2.3e-7` at `L = 300` → **below floor → not retained**.
- `activationExposure`: **the only accumulator that clears the floor at `L = 300`.**

**Crucial degeneracy (`RAW`).** Across **all 18** valid pairs at `L = 300`, `burstEwma`,
`activationExposure`, and `flowExposure` differences are **numerically identical to ~3 significant
figures** (`burstEwma` = 6.542e-9 for every site; `activationExposure` between 5.910e-4 and 5.920e-4;
`flowExposure` = 2.297e-7 for every site). The **max/min spread of `|dAE|` across 24 sites is 0.2%.** The
same holds at `L = 350`. **These pairs are therefore not independent observations of the accumulator
outcome** — they are, in effect, **one** value replicated across sites. This is a property of the design
(every site shares the same F1 recency difference, the same total input, and the same tail dynamics), not
of the matching procedure.

---

## 8. `activationExposure` persistence analysis

`activationExposure` (`AE`) is the one field worth a dedicated read. `DERIVED`:

| `L` | valid pairs | retaining `AE` | median `|dAE|` | median rel |
|---|---|---|---|
| 50–250 | 0 | – | – | – |
| **300** | **18** | **18 (100%)** | **5.910e-4** | **0.3395** |
| **350** | **24** | **0 (0%)** | **1.201e-4** | **0.1876** |
| **all valid** | **42** | **18 (42.9%)** | – | – |

- **Exceeds the absolute threshold (1e-6)?** **Yes, for all 42 valid pairs** (`AE` is the only field whose
  magnitude clears the floor at both tails).
- **Exceeds the relative threshold (0.20)?** **Only at `L = 300`** (median rel `0.3395`; **18/18**).
  At `L = 350` the median rel is **`0.1876` → below 0.20 → 0/24 retained.**
- **Consistent across independent valid pairs?** **Numerically yes, statistically no.** It is present in
  **18/18** valid pairs at `L = 300` — but §7 shows those 18 pairs carry the **same** value to within 0.2%,
  so this is **one measurement**, not 18 independent confirmations.
- **Does it decrease with tail length?** **Yes, sharply**: `2.2e-2 (L=50) → 7.3e-3 (150) → 1.7e-3 (250) →
  5.9e-4 (300) → 1.2e-4 (350)`, ≈5× per +50 tail. The `rel` ratio falls from `0.75` to `0.188`, crossing the
  `0.20` threshold **between `L = 300` and `L = 350`.**
- **Associated with residual differences in `activation` or another `P` field?** **Yes, strongly.**
  Over the 42 valid matched pairs: **Pearson(`dP_activation` magnitude, `|dAE|`) = 0.997**,
  **Spearman = 0.960.** Spearman against other `P` mismatches: `baseline = 0.998`, `transport = 0.953`,
  `memory = 0.798`, `fieldDepth = 0.743`, `structuralResistance = −0.701`. (Pool-6 verification subset,
  n = 11: `Spearman 0.936`, `Pearson 0.999` — same conclusion.)

**Interpretation (`INTERPRETATION`).** The surviving `AE` difference occupies a **narrow window**: it
clears the relative threshold **only** at `L = 300` and dies at the very next tail. Within that window it
is **strongly and almost linearly coupled to the residual present-state `activation` mismatch** — the
pattern one expects if `AE` is carrying mostly **residual present-state information** rather than
information beyond `P`. **This refinement does not and cannot distinguish** the historical component from
the residual-present-state component; that is the `D2` question, which is **not tested here.**

---

## 9. Sensitivity and robustness analysis

- **Single seed?** **No** — no RNG is used; the seed is the fixed 24-site list. (Determinism, `RAW`.)
- **Single generated pair?** **No** — 42 valid pairs across two tails.
- **Single tail length?** The signal is **effectively single-tail**: retention is **`18/18` at `L = 300`
  and `0/24` at `L = 350`.** Mechanically `dependent_on_single_L = false` (valid pairs exist at both
  tails), but the **retained signal** collapses to one tail. This is the dominant fragility.
- **Single site?** **No** (`dependent_on_single_site = false`); and because the pairs are degenerate (§7)
  site choice barely moves the outcome at all.
- **Marginal matches.** At `L = 300`: `2` marginal + `16` comfortable; at `L = 350`: `2` marginal + `22`
  comfortable. The two marginal pairs `(4,12)`, `(12,12)` are flagged on the **peak** criterion; they are
  **not** the pairs that carry or fail the `AE` signal (all 18 valid pairs carry it identically), so the
  marginal/comfortable split **does not** drive the `AE` result.
- **A particular `P` field near its threshold?** **Yes** — the binding field is **`activation`** at every
  `L` (§6), and `AE`'s residual is the `activation` residual's echo (§8). The whole result is
  `activation`-dominated.
- **Jackknife (drop-one-valid-pair).** Base retained fraction = **`18/42 = 0.429`**; dropping **any
  single** valid pair changes the retained fraction (**`42/42` drop-one cases**; pool-6 subset: `11/11`).
  Definition (`RAW`, from the script): `changed := |fraction_after_drop − base| > 1e-9`. The flag being
  `42/42` means **no single pair is dispensable without moving the statistic** — there is **no robust
  plateau**. Combined with the single-tail collapse, this **prevents a robust positive conclusion**: the
  `0.429` headline is really "100% at one tail, 0% at the next," and it is not supported by a stable core.

> **Reading.** The result is **not** seed-sensitive, **not** site-sensitive, and **not** marginal-match
> driven — but it **is** **single-tail** and, within that tail, **degenerate** and **`activation`-coupled**.
> On the task's classification, that is fragility of the kind that blocks a "reproducible feasibility
> signal" verdict.

---

## 10. Limitations

1. **The surviving pairs are not independent observations.** All sites yield numerically identical `X`
   differences (§7); "18/18" is ~one value replicated, not 18 replications. Any "consistency across valid
   pairs" is therefore **structural**, not statistical.
2. **The retained signal is confined to a single tail.** `AE` clears the relative threshold only at
   `L = 300`, and is gone at `L = 350` (rel `0.188 < 0.20`). A one-grid-point window is not robust.
3. **`L*` remains grid- and normalization-relative.** The frozen pilot `s_f` is reused verbatim;
   acceptance is a fixed factor below that median, so `L*` sits near the grid top. `L* = 300` is a
   grid-relative quantity, not a substrate constant.
4. **`AE`'s residual is strongly coupled to residual present-state `activation`** (Pearson 0.997). The
   refinement **cannot separate** historical from residual-present-state content; that requires `D2`.
5. **The remaining history body is short.** At the only admissible tails the contrasted body is
   `50–100` steps (`D = T − L`), which weakens the meaning of any retained signal.
6. **Feasibility scale, not confirmatory.** No `N_min`, power, α, or multiplicity control; the
   provisional rule and `q_target` are explicitly **not frozen**. No hypothesis test (`D1`/`D2`/`D3`) was
   run.
7. **Boundary-column matching failures are systematic, not random.** Six of 24 L=300 sites (the `x = 2`
   and `x = 14` columns) fail on the `activation` cell criterion; yields here are partly a boundary-mask
   effect and should not be read as a substrate property.

---

## 11. Final feasibility classification

Applying the task's interpretation rules:

> **Reproducible feasibility signal** — *not met.* The retained `AE` difference does **not** survive as a
> population across independent valid pairs: the valid pairs are **degenerate** (one value replicated),
> and the retention is **confined to a single tail** (`L = 300`; `0/24` at `L = 350`). This fails the
> independence and multi-tail conditions.
>
> **No retained signal detected** — *not met.* A qualifying `AE` difference **is** retained at `L = 300`
> in all 18 valid pairs, and in 18/42 valid pairs overall.
>
> **Inconclusive** — *not met for the loss of data.* Adequate valid pairs were obtained (`n = 42`) and
> matching yield was stable and explained (boundary-column effect). The generation is reproducible.
>
> **Marginal feasibility signal** — *met.* A qualifying accumulator difference remains **observable**
> (`AE`, at `L = 300`), but it is **inconsistent across tails**, **highly sensitive to the tail-length
> split**, **degenerate across sites**, and **strongly associated with residual `P` mismatch** — i.e. it
> is "observable but concentrated and not robust."

**Classification: `MARGINAL FEASIBILITY SIGNAL`.**

**This is NOT evidence that the UTD substrate has demonstrated historical information beyond its present
state.** The strongest interpretation the evidence supports is the narrower one:

- A **narrow accumulator-difference window exists under the tested conditions** (`L = 300`, `AE` only).
- That difference is **strongly coupled to residual `activation` mismatch** (`Pearson 0.997`).
- Its classification is **highly fragile** (single-tail; `42/42` drop-one moves the statistic).
- **Historical information beyond `P` remains undemonstrated.**

**Implementation/scientific separation (`VERIFIED` vs `SUPPORTED`):**

| Property | Class | Basis |
|---|---|---|
| Deterministic, reproducible; separate-process 12-row diff identical; substrate unchanged; pilot artifacts intact | `VERIFIED` | `RAW` hashes + row diff (§4) |
| Matcher blind to `X`; permuting `X` cannot change matching | `VERIFIED` | blindness guard (§4) |
| L=300 → 18/24; L=350 → 24/24; boundary columns are the failures | `VERIFIED` | `RAW`/`DERIVED` (§5–§6) |
| `AE` retained 18/18 (L=300) but 0/24 (L=350); degenerate across sites | `VERIFIED` | `RAW`/`DERIVED` (§7–§8) |
| `AE` residual ≈ affine echo of `dP_activation` | `SUPPORTED` | association (§8) |
| "Marginal feasibility signal" | `SUPPORTED` | classification (§11) |
| Any historical information beyond `P` | `UNRESOLVED` / **not tested** | requires `D2` (§12) |

---

## 12. Explicit statement of what remains untested

- **`D2` (incremental historical information, `P∪X` vs `P`) has NOT been tested.** Nothing here shows
  that `activationExposure` (or any `X`) adds information beyond the present non-accumulator state `P`.
- **`D1` and `D3` have NOT been tested.**
- **No readout, receiver, or agent was used.** No claim is made that any retained difference is
  *useful* to an agent.
- **`N2` and `N3` are not addressed and are not authorized.**
- **The structural opposition is stated only as "observed under the tested experimental design"**
  (400-step horizon; the F1 recency family; the selected input schedules; the tail grid
  `{50…350}`; the provisional, unfrozen matching criterion) — **not** as an intrinsic substrate property.
- **`N1-D` remains unresolved.** No stage-2 freeze, confirmatory execution, D-hypothesis test, receiver
  implementation, PPO/MARL training, substrate change, or Git action is authorized or implied by this
  artifact.

**MARGINAL FEASIBILITY SIGNAL — N1-D REMAINS UNRESOLVED — CONFIRMATORY N1-D NOT YET AUTHORIZED.**

No further experiment or source modification is implied by writing this report.
