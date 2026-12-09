# PHASE 10 — Structure-Coupled Readout Validation (SCFR-B) Report

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Registered spec:** [PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md)
**Harness:** [phase10_scfr_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase10_scfr_env.py) (isolated, default-OFF; `λ=0` ≡ frozen Stage-3)
**Runner:** [run_phase10_scfr.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase10_scfr.py) (`PHASE10_MODE=primary`)
**Artifacts (preserved, unmodified):** [phase10_scfr.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase10_scfr.json) (final write `2026-12-08 17:33:58`), [phase10_primary.log](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase10_primary.log)
**Evidence class:** LIVE OBSERVED (one deterministic run per condition; frozen substrate; byte-identical hand-off across conditions).
**Nature:** additive. No substrate equation, coefficient, gate, threshold, reward term, or observation interface was changed. No Minecraft, no PPO, no commit. The registered Phase-10 process (`PID 551057`) ran to natural completion; it was not signalled or modified.

---

## 0. Determination

> **Negative for SCFR-B at λ = 1.0** under the two policies that completed the primary contrast first (**`random`**, **`resource_greedy`**). The gradient-dependent term produced no receiver-detectable benefit: the paired `intact_B − pablation_B` difference is indistinguishable from zero in both.
>
> **`myopic_dwell` is supplementary, not part of the decision set.** It ran to completion (all 10 conditions) because the runner has no partial checkpoint, so excluding it would have discarded the entire structured artifact. Its result is reported separately and is *consistent* with (indeed, the strongest instance of) the null — but it is not used to define the primary verdict.
>
> **Scope qualification (do not over-read):**
> - **SCFR-B** (this specific aggregate-neutral gradient readout, λ=1.0): *no detectable receiver benefit in the two primary policies.*
> - **Local-gradient interpretation of N1** (`h_c = min(1,|∇M|_c)`): *currently unsupported at the tested setting.*
> - **N1 spatial information generally:** *unresolved.* One operator on one trace geometry was tested, not all spatial operators.
> - **N2 (joint-field) and N3 (history) channels:** *not tested by this experiment.*

---

## 1. Design (as registered)

- **Grid:** 16×16 (primary resolution).
- **Producer:** `patrol_dwell10`, coupling OFF, **500 steps** → one deep hand-off snapshot (substrate states + resource depletion), **identical across every receiver condition**.
- **Receiver:** frozen scripted memoryless policy, **250 steps**, from a fixed pre-registered set of **16 start cells** (4×4 lattice spanning the grid). No training.
- **Policies:** `random`, `resource_greedy`, `myopic_dwell`.
- **Conditions per policy:** `intact_B`, `pablation_B`, `pnull_s1…s8` (10 total).
- **Readouts:**
  - `intact_B`  — `G_B(c) = g(M_c)·(1 + λ(h_c − h̄_g))`, `h_c = min(1,|∇M|_c)`, `h̄_g = Σg·h/Σg`
  - `pablation_B` — structure term removed ⇒ `G = g(M_c)` (frozen separable MAG), **same M, same locations**
  - `pnull_sX` — fixed spatial permutation of the *same* M multiset (layout destroyed)
- **Pre-registered parameters:** `λ = 1.0`, `κ_cap = κ_regen = 1.0`, `M_ref = 0.05`.
- **Registered duration and start protocol met; NOT run:** λ-sweep `{0.25,0.5,1.0}`, auxiliary controls (`uniform_B`, `zero_B`, `intact_A`, `lam0_B`, `fresh`), PPO training.

---

## 2. Preconditions — all PASS (Evidence class: VERIFIED)

| Check | Result |
|---|---|
| AC-0 `scfr_active=False` ≡ `FaithfulMARLEnv` (bit-identical) | **True** (Δfield=Δreward=Δresource=0.0) |
| AC-0 `λ=0, B` ≡ frozen Stage-3 coupling (bit-identical) | **True** (0.0) |
| AC-0 `λ=0, A` ≡ frozen Stage-3 coupling (bit-identical) | **True** (0.0) |
| AC-1 aggregate neutrality of B (incl. pnull) | **True** (`max|ΣG − Σg| = 4.44e-16`) |
| AC-1 SCFR-A carries aggregate change (reported) | `ΣG_A − Σg = +0.024161` |
| AC-2 readout does not perturb the substrate | **True** (`max|Δfield| = 0.0`, `max|Δresource| = 0.0`) |
| AC-3 structural witness present at hand-off | **True** (`Σg_h = 0.024161 > 0`, `n_h>0 = 70`) |
| 30/30 condition-passes written | **True** (10 per policy × 3) |

**Producer / structure at hand-off:** `peak_M = 0.02546` (hotspot `(0,8)`), `n_M>0 = 54`, `Σg = 1.184449`, `h̄_g = 0.020398`, `h_max = 0.024737`, `n_h>0 = 70`.

---

## 3. Primary contrast — `intact_B − pablation_B` (paired, per-start, n = 16 per policy)

Differences computed **within** each policy (same hand-off, same 16 start cells, same `seed=0` action stream), so each start cell is a matched pair. 95% CI = mean ± 1.96·SE.

| policy | mean | std | 95% CI | n_pos / n_neg / n_zero | excludes 0 | scope |
|---|---:|---:|---|---:|---|---|
| **random** | **+0.000046** | 0.000235 | [−0.000069, +0.000161] | 1 / 1 / 14 | **No** | **primary** |
| **resource_greedy** | **−0.000198** | 0.002433 | [−0.001390, +0.000994] | 6 / 2 / 8 | **No** | **primary** |
| myopic_dwell | +0.000000 | 0.000000 | [+0.000000, +0.000000] | 0 / 0 / 16 | No | supplementary |
| **pooled (48)** | **−0.000051** | 0.001385 | [−0.000443, +0.000341] | — | **No** | 2 primary + dwell |

- In **both primary policies** the effect is at the 1e-4–1e-3 level against per-start noise of 1e-3–1e-2, and the CI straddles zero.
- Under **`myopic_dwell`** the readout difference is **exactly zero at every one of the 16 start cells** (`std = 0`, 16/16 zero-differences): the gradient modulation never altered a receiver action.
- AC-4 `structure_effect_present_pooled = False`.

**Conclusion:** no reproducible, receiver-detectable benefit from the N1 gradient term in the tested primary setting. **VERIFIED (negative).**

---

## 4. Arrangement control — `intact_B − pnull_sX`

| policy | per-seed paired means (s1…s8) | sign-stable |
|---|---|---|
| random | +0.0324 ×8 | **Yes** |
| resource_greedy | +11.64, +7.67, +1.27, +5.12, +5.99, +4.33, +19.62, +3.23 | **Yes** |
| myopic_dwell | +191.25, +1.88, +1.88, +80.00, +5.63, +81.25, +33.13, +18.75 | **Yes** |

The arrangement contrast is large and sign-stable, whereas the gradient ablation (§3) is null. **This is NOT evidence of spatial information.** The permutation control is known to be **confounded by the resource-cap**: the regen step is nonlinear (`min(cap, r + rate·inh·boost)`), so relocating the same `ΣG` changes cap-saturation and hence *total regeneration inflow* (pilot: 32.07 → 43.36, a ~35% shift). The observed `intact − pnull` differences therefore reflect **amount/location effects on aggregate resource dynamics**, not a recovered spatial-information channel. Reported for completeness only; **not** to be interpreted as proof that the substrate's spatial structure is information-bearing.

---

## 5. Mechanistic explanation for the near-zero (why it was structurally expected)

Computed directly on the final hand-off `M` field:

| quantity | value |
|---|---:|
| `Spearman(M, h)` | **0.9996** |
| `R²` of `h ~ rank(M)` | **0.9993** |
| `Pearson(M, h)` | 0.6753 |

`h_c` is a **near-perfect monotone function of the local `M_c`** (99.93% of its rank-variance explained by `M` alone). Because `g(M)` is also monotone in `M`, the readout `G_B(c) = g(M_c)·(1 + λ(h_c − h̄_g))` collapses to **a monotone function of `M_c` — i.e. a separable per-cell readout** — on this field. That is exactly the readout class the Phase-9 *Readout-Redundancy Theorem* excludes. Three consequences observed exactly:

1. `intact_B ≈ pablation_B ≈ λ=0` (all are monotone rescalings of the same local-M fertility) → §3 null.
2. The per-cell modulation is tiny: `h_max = 0.0247`, `h̄_g = 0.0204` ⇒ positive factor ≤ **+0.43 %**, negative ≤ **−2.04 %**, confined to ≤70/256 cells, entering only `regen_rate = 0.02` → a ~sub-1e-4 behavioural lever.
3. `G_max` intact `0.33886` vs pablation `0.33740` → Δ `0.00146` (0.43%); `cap_bound_max` Δ 0.11%.

**Interpretation:** the N1 gradient term is *mathematically active but informationally redundant* on a **single smooth monotone trace**. The producer emits one dense blob whose `|∇M|` is the local decay slope, which is a function of distance-to-hotspot, which is a function of `M`. Non-locality degenerates into a relabeling of locality.

---

## 6. Coverage and replication

- **30/30** condition-passes present and verified (10 per policy × 3).
- **random**, **resource_greedy**: complete, part of the primary decision set.
- **myopic_dwell**: complete; **supplementary** (ran because the runner has only a single end-of-run write; excluding it would have discarded the entire structured artifact).
- **Eight permutation seeds** are **transformations of one frozen hand-off** (`RandomState(s).permutation` of the same `M`), **not independent environmental realizations**. Their spread is a *transformation* variance, not replication variance; it is not a valid estimate of run-to-run variability.

---

## 7. What the result does and does not establish

| Claim | Class |
|---|---|
| SCFR-B (λ=1.0) shows no detectable receiver benefit under random & resource_greedy | **VERIFIED (negative)** |
| `myopic_dwell` shows the same null (16/16 exact-zero per-start) | **VERIFIED (supplementary)** |
| Local-gradient interpretation of N1 is unsupported at the tested setting | **SUPPORTED** |
| N1 spatial information *generally* is unsupported | **NOT ESTABLISHED** (one operator, one trace geometry) |
| N2 (joint-field) / N3 (history) channels ineffective | **NOT TESTED** |
| `pnull` differences demonstrate usable spatial information | **NOT ESTABLISHED — confounded** (resource-cap) |
| Reduction to frozen substrate / aggregate neutrality / substrate invariance | **VERIFIED** |

---

## 8. Pre-registered decision gate — outcome

Anticipated branch **"Null effect"** was met (pooled CI straddles zero; both primary policies fail to exclude zero):

- **Do not** proceed to the full matrix (λ-sweep, auxiliary controls) to accumulate more nulls.
- **Do not** tune λ to reverse the sign.
- Record the **local-gradient interpretation of SCFR-B as unsupported at the tested primary setting**.
- **N1 spatial information as a class remains open**; a future probe would require a producer that generates **non-monotone / multi-source** structure (so `|∇M|` is no longer a function of local `M`) before any spatial operator can be non-redundant.

Not launched (per instruction): λ-sweep, auxiliary controls, PPO training.

---

## 9. Reproduction / artifact integrity

- Process: `PHASE10_MODE=primary nohup python3 -u run_phase10_scfr.py` (completed, exit 0).
- Final JSON written once at termination (`17:33:58`); log retains all 30 condition lines + the console summary.
- Neither `phase10_scfr.json` nor `phase10_primary.log` was modified during or after the run; the report is additive.
