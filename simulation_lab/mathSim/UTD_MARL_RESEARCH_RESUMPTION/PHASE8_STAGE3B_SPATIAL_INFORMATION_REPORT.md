# PHASE 8 — STAGE 3B: Spatial Information Specificity and Receiver-Causality Test

**Status:** COMPLETE — **honest NEGATIVE** for the spatial-information hypothesis.
**Evidence class:** SIMULATION-OBSERVED (bit-identical AC-V; single frozen producer hand-off; deterministic scripted receivers over 16 start cells; 8 recorded permutation seeds + 5 dihedral transforms; two receiver policies).
**Substrate:** FROZEN (unchanged). **Impulse model:** preserved (baseline). **Training:** none. **Minecraft:** not launched. **Git:** not committed.

---

## 1. Mission and question

Stage 3 established that W2 *successional fertility* creates a real causal `M → fertility → receiver-reward` channel, but that the benefit was **amount-driven, not content-driven**: a magnitude-matched permutation (sham-M) and a spatially-uniform mean-M surrogate reproduced or exceeded the intact trace (concave `g`). Stage 3B asks the sharp successor question:

> Does the **spatial arrangement / informational content** of the M-field trace give an independent receiver a measurable advantage that **magnitude-matched, spatially-uniform, and information-destroying surrogates cannot reproduce**?

The critical separation (from the registered spec §3):

| Level | Meaning |
|---|---|
| M magnitude | how much M is present |
| M spatial information | where M is located and how it is distributed |
| Receiver utility | whether that spatial information improves the receiver |

A **successful** Stage 3B requires the intact trace to beat controls that **preserve its relevant magnitude and resource effects while destroying its spatial information**. The hypothesis was **not** assumed true; a negative result is acceptable.

Per registered spec §10, this experiment can establish **at most** the fourth interpretation level (*information-specific receiver benefit*). It **cannot** establish *learned stigmergic coordination* (no training is permitted). A negative result here does **not** disprove Phase-3 substrate memory and does **not** prove stigmergy impossible in UTD.

---

## 2. Provenance (exact source and configuration)

| Artifact | Role |
|---|---|
| `scripts/java_faithful_substrate.py` | Zero-divergence Python port of the Java substrate core (authority; max \|Δ\| = 0.0). Read-only this stage. |
| `scripts/faithful_marl_env.py` | `FaithfulMARLEnv` baseline dynamics / reward. Read-only. |
| `scripts/phase8_stage3_env.py` | `Stage3Env` — Stage-3 W2 coupling hook (`g_saturating`; coupling reads `grid.states[*].memory`, never writes it). Reused unchanged. |
| `scripts/run_phase8_stage3_memory_role.py` | Stage-3 driver: `run_producer`, `run_receiver`, `run_condition`, `_agg`, `tv`, constants. Reused unchanged (imported). |
| `scripts/phase8_stage3b_env.py` | **NEW (isolated)** — the only new mechanism: a read-time spatial transform of the coupling input `M_eff`. Defaults to `real` (OFF). |
| `scripts/run_phase8_stage3b_spatial_information.py` | **NEW (isolated)** — Stage-3B driver: reproduction, matrix, F/G comparison, statistics, resource accounting, acceptance. |
| `scripts/stage3_memory_role.json` | Stage-3 reference artifact — **read-only, never overwritten**. |
| `scripts/stage3b_spatial_information.json` | Stage-3B output (raw). |

Registered configuration (unchanged from Stage 3):

- Grid 4×4 = 16 cells; `INTEGRATION_DT_SECONDS = 0.25`.
- Producer `patrol_dwell10`, **500** steps, coupling **OFF**; receiver **250** steps, coupling **ON** (receiver segment only).
- Coupling operating point `κ_M = κ_R = 1.0`, `M_ref = 0.05`; capacity bound `initial·(1+κ_M) = 200/cell`; trace threshold `M ≥ 0.01` (4 cells).
- Primary receiver `resource_greedy`; secondary `myopic_dwell`. Both frozen scripted policies (no training).
- Permutation seeds `1..8` (recorded); dihedral modes `rotate90/180/270`, `reflect_h/v`.

### 2.1 The only new mechanism (isolated, default OFF)

```
g(M_eff)          = M_eff / (M_eff + M_ref)                       # saturating, g(0)=0, bounded by 1
resource_capacity = initial_resource · (1 + κ_M · g(M_eff))
regen             = resource_regen_rate · inh · (1 + κ_R · g(M_eff)),  inh = 1/(1 + A + D)
```

`Stage3BEnv.coupling_M_field()` applies a **read-time** spatial transform to the coupling input only:

```python
def coupling_M_field(self):
    return apply_transform(self.real_M_field(), self.stage3b_input, self.coupling_shuffle_seed)
```

Modes: `real` (intact), `zero` (ablation), `uniform`/`uniform_magnitude`/`resource_matched` (= mean-M fill), `shuffle`/`permute` (seeded permutation), `rotate90/180/270`, `reflect_h/v/d1/d2`. The transform **never writes** `grid.states[*].memory` and is inert unless explicitly enabled. The new file also provides `substrate_snapshot`, `verify_baseline_equivalence_stage3b`, `substrate_invariance_probe`, and `transform_property_check`.

### 2.2 Why permutation/rotation/reflection are clean spatial controls

Every permutation / rotation / reflection is a **bijection on cells**. Therefore it preserves the **exact M-value multiset**, hence `sum(M_eff)` and `sum(g(M_eff))` **exactly** — the total injected fertility is identical to intact. Only the **spatial placement** changes. This isolates *spatial information* from *magnitude*. (A `uniform` fill does **not** preserve `sum(g)` because `g` is concave — Jensen — so it is a *magnitude-changing* control, handled separately.)

---

## 3. Reproduction of the Stage-3 reference (AC-V)

The Stage-3 files were copied to a temporary directory and the **unchanged** Stage-3 driver was executed in a subprocess, then the regenerated JSON was compared field-by-field against the archived `stage3_memory_role.json`. **The reference artifact was not overwritten.**

| Metric | Value |
|---|---|
| Numeric leaves compared | 3513 |
| Max \|Δ\| vs Stage-3 reference | **0.0** |
| Leaves differing > tol | **0** |
| Reproduced exactly | **True** |
| Reference preserved | **True** |

**AC-V reference-validity (in-run, Stage-3B harness):** with all extensions OFF **and** with the coupling ON at κ = 0, `max |Δ| = 0.0` on all state fields, reward and resource — `bit_identical = True` for **every** mode (`real, zero, uniform, uniform_magnitude, resource_matched, shuffle, permute, rotate90/180/270, reflect_h/v/d1/d2`).

**Producer regression-exact:** `peak_M = 0.03102440344941483` (Stage-3/Phase-6 reference 0.031024); hand-off resource total `1201.062179683543` (reference 1201.06); `n_trace_cells_ge_0.01 = 4`; `total_M = 0.112196`; hot-spot cell (0,2). One frozen hand-off is reused by **every** receiver run.

**Substrate invariance:** feeding identical fixed actions under every mode with coupling ON (κ = 1), all **five substrate fields** (`activation, memory, fieldDepth, baseline, structuralResistance`) **plus six integration-state accumulators** (`memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE`) are byte-identical across all modes — the transform mutates **no** substrate state.

---

## 4. Experimental matrix

19 conditions; each run for **2 receivers × 16 start cells** = 32 runs/condition (608 receiver runs). Single controlled variable = the coupling input `M_eff`.

| # | Condition | Mode | Construction |
|---|---|---|---|
| A | `intact` | `real` | original producer-generated M distribution |
| B | `m_ablation` | `zero` | M's ecological contribution removed |
| C | `sham_m` | `permute` (seed 1) | Stage-3 sham (a spatial permutation) |
| D | `permute_s1..s8` | `permute` | seeded permutation; multiset/total/g-sum preserved |
| E | `rotate90/180/270`, `reflect_h/v` | dihedral | spatial transform, g-sum preserved |
| F | `uniform_magnitude` | `uniform` | mean-M fill, no spatial variation |
| G | `resource_matched` | `uniform` | Stage-3 resource-matched control |
| H | `fresh` | `real`, no producer | pristine environment |

**F vs G (owner-requested source-level check):** constructed by the *same* mode; verified numerically **across the complete receiver input**, not by label:

| Check | Value |
|---|---|
| `max |Δ M_eff|` (F vs G) | 0.0 |
| `max |Δ cap_boost|` (F vs G) | 0.0 |
| `max |Δ regen_factor|` (F vs G) | 0.0 |
| `sum_g_uniform` | 1.9679304353673448 |
| `sum_g_resource_matched` | 1.9679304353673448 |
| identical construction | **True** |

F and G are the **same object**. They are retained as two labelled lenses but are reported as one mechanism.

---

## 5. Raw condition-level results

**Primary receiver `resource_greedy` — mean over 16 start cells:**

| Condition | reward | harvest units | moves | window resource | exp M_eff | encounters | sum_g injected |
|---|---|---|---|---|---|---|---|
| intact | **1268.227** | 1265.728 | 58.9 | 26.774 | 0.00485 | 42.2 | 1.509073 |
| m_ablation | 1257.719 | 1255.220 | 58.5 | 26.517 | 0.00000 | 44.6 | 0.000000 |
| sham_m (=permute_s1) | 1270.261 | 1267.762 | 59.1 | 26.925 | 0.00925 | 32.8 | 1.509073 |
| uniform_magnitude | **1282.805** | 1280.307 | 53.2 | 27.283 | 0.00701 | 23.7 | 1.967930 |
| resource_matched | **1282.805** | 1280.307 | 53.2 | 27.283 | 0.00701 | 23.7 | 1.967930 |
| fresh | **1648.246** | 1645.749 | 44.0 | 35.123 | 0.00000 | 0.0 | 0.000000 |
| permute_s2 | 1274.002 | 1271.503 | 53.9 | 27.003 | 0.00797 | 30.1 | 1.509073 |
| permute_s3 | 1270.599 | 1268.100 | 59.0 | 26.879 | 0.00850 | 34.5 | 1.509073 |
| permute_s4 | 1271.240 | 1268.741 | 59.4 | 26.889 | 0.00728 | 38.6 | 1.509073 |
| permute_s5 | 1271.268 | 1268.769 | 58.9 | 26.883 | 0.00702 | 35.9 | 1.509073 |
| permute_s6 | 1270.818 | 1268.320 | 55.8 | 26.957 | 0.00773 | 29.1 | 1.509073 |
| permute_s7 | 1268.496 | 1265.998 | 56.1 | 26.871 | 0.00908 | 25.4 | 1.509073 |
| permute_s8 | 1273.474 | 1270.976 | 59.9 | 26.992 | 0.00767 | 34.8 | 1.509073 |
| rotate90 | 1270.635 | 1268.136 | 57.6 | 26.871 | 0.00826 | 38.3 | 1.509073 |
| rotate180 | 1272.530 | 1270.031 | 53.5 | 26.937 | 0.00960 | 25.9 | 1.509073 |
| rotate270 | 1270.773 | 1268.274 | 58.6 | 26.869 | 0.00771 | 31.2 | 1.509073 |
| reflect_h | 1272.018 | 1269.519 | 55.2 | 26.934 | 0.00963 | 28.0 | 1.509073 |
| reflect_v | 1268.732 | 1266.233 | 59.6 | 26.773 | 0.00468 | 40.1 | 1.509073 |

**Nonlinearity diagnostic (the structural driver):**

| Quantity | Value |
|---|---|
| `sum_g(intact)` | 1.509073 |
| `sum_g(uniform mean M)` | 1.967930 |
| mean M | 0.007012 |
| `g(mean M)` | 0.122996 |
| note | equal mean M ≠ equal total fertility — `g` is concave (Jensen) |

Concentrating the same M on few cells is **strictly worse** for aggregate injected fertility than spreading it. The intact spatial pattern is therefore *sub-optimal* for the fertility channel, by construction.

**Five measurement levels (never conflated):**

- **Production:** peak M 0.03102; total M 0.112196; 4 trace-bearing cells (≥0.01); producer yield 436.576; hot-spot (0,2).
- **Persistence:** end `M_max ≈ 0.02831` after 250 receiver steps; trace survives the hand-off. `sham_m`/`permute` end `M_max` identical multiset-wise.
- **Detection:** receiver encounters with trace-bearing cells and with ecologically-modified cells are recorded per run; `sham_m` shows *fewer* trace-cell encounters (32.8) than intact (42.2) yet a slightly *higher* reward — the receiver is not exploiting trace location.
- **Behaviour:** moves/visits/dwell are nearly flat across intact vs permuted (moves 58.9 vs 53.9–59.9); the altered ecology shifts `window resource`, not the trace-seeking behaviour.
- **Reward:** reported below (reward ≠ harvest units; both given).

---

## 6. Statistical analysis

**Unit of replication.** Substrate + producer are **fully deterministic**, so **no substrate-noise realization axis exists**. Independence is expressed via (i) **permutation/dihedral seeds** (the primary unit) and (ii) **receiver policy** (secondary). The 16 start cells are **paired within-unit subsamples**, **not** 16 independent environment realizations (per registered spec §6).

**Pre-registered comparison hierarchy.** Primary: intact vs spatial permutation. Secondary: intact vs rotation/reflection, uniform-magnitude, sham-M, resource-matched, fresh, M-ablation.

### 6.1 PRIMARY — intact − permute (unit = permutation seed, n = 8)

| Statistic | Value |
|---|---|
| mean | **−3.0426** |
| std | 1.7602 |
| sem | 0.6223 |
| t | −4.889 |
| 95% CI (over seeds) | [−4.225, −1.915] |
| seeds positive / neg | **0 / 8** |

Per-seed means: `−2.03, −5.77, −2.37, −3.01, −3.04, −2.59, −0.27, −5.25`.

**The permuted controls modestly but consistently EXCEED the intact trace.** The 95% CI lies entirely below zero. This is a **negative** result for spatial-information specificity.

### 6.2 Secondary and cell-level contrasts (reward, intact − condition)

| Contrast | mean | 16-cell sign | CI95 | unit |
|---|---|---|---|---|
| intact − permute (pooled, within-cell) | −3.0426 | 1/16 pos | [−4.293, −1.816] | cell |
| intact − dihedral (seed-level, n=5) | −2.7103 | 0/5 pos | [−3.821, −1.543] | seed |
| intact − sham_m | −2.0337 | 3/16 pos | [−3.730, −0.186] | cell |
| intact − uniform_magnitude | **−14.5784** | 0/16 pos | [−16.189, −12.807] | cell |
| intact − resource_matched | **−14.5784** | 0/16 pos | [−16.189, −12.807] | cell |
| intact − fresh | −380.019 | 0/16 pos | [−381.139, −378.877] | cell |
| intact − m_ablation | **+10.5080** | **16/16 pos** | [+9.653, +11.392] | cell |

No favourable-seed selection or negative-outcome discarding was applied; all 8 permutation seeds and all 16 cells are reported.

---

## 7. Resource conservation and ecological accounting

Mass balance per condition: `regenerated = end − start + harvested`. Capacity bound `200/cell`; `initial_resource = 100/cell`; pristine total `1600`. Recorder reports initial/final total mass, harvested, regenerated, capacity changes and max utilization.

| Condition | start total | end total | harvested | regenerated | res_max any | sum_g injected |
|---|---|---|---|---|---|---|
| intact | 1201.062 | 10.610 | 1265.728 | 75.276 | 102.028 | 1.509073 |
| m_ablation | 1201.062 | 9.825 | 1255.220 | 63.983 | 100.000 | 0.000000 |
| sham_m | 1201.062 | 11.071 | 1267.762 | 77.771 | 103.580 | 1.509073 |
| uniform_magnitude | 1201.062 | 9.272 | 1280.307 | 88.517 | 103.036 | 1.967930 |
| resource_matched | 1201.062 | 9.272 | 1280.307 | 88.517 | 103.036 | 1.967930 |
| fresh | **1600.000** | 6.992 | 1645.749 | 52.741 | 100.000 | 0.000000 |
| permute_s1..s8 | 1201.062 (all) | 9.44–11.47 | 1266.00–1271.50 | 76.40–80.15 | ~102.4–104.5 | 1.509073 (all) |
| rotate90/180/270 | 1201.062 | 9.77–10.00 | 1268.14–1270.03 | 77.07–78.74 | ~102.5–103.0 | 1.509073 |
| reflect_h/v | 1201.062 | 10.10–10.29 | 1266.23–1269.52 | 75.27–78.74 | ~102.0–102.5 | 1.509073 |

**Key conservation facts:**

- **Permutation/rotation/reflection do NOT change total M or total injected fertility** (`sum_g` identical to intact to within floating-point summation order — see §8 AC-5). A spatial permutation creates **no** additional environmental resource; only its *placement* differs.
- **`uniform_magnitude`/`resource_matched` DO change `sum_g`** (1.967930 vs 1.509073) — a market **magnitude** change, not a spatial one. F and G being identical confirms the resource-matched control is honestly the same uniform-fill object as the magnitude control.
- The capacity cap (`200/cell`) is **never approached** (max any ≈ 104); the mechanism is bounded/saturating, **not a faucet**; the highest end-total per condition is ≈ 11.5 (≪ 1600).
- The intact-vs-permute reward gap (−3.04) is **not** explainable by resource mass: start total is identical (1201.062); regenerated differs by only ~2 units and *favours the permuted* side.
- The fresh environment's large reward (1648.2) comes from its **pristine** start mass (1600 vs 1201) — a **resource-mass** difference, explicitly reported, never normalized away.

**Distinction made explicit:** resource-**mass** matching (start totals) vs spatial-**distribution** matching (per-cell placement). Permutation matches both mass and distribution *statistics* (same multiset) while destroying only arrangement.

---

## 8. Acceptance-criterion table

| Criterion | Result | Evidence |
|---|---|---|
| **AC-V** Reference validity | **PASS** | Reproduction max \|Δ\| = 0.0 over 3513 leaves; all-mode κ=0 bit-identical; producer peak M 0.031024 / hand-off 1201.06 |
| **AC-1** M-dependent ecological effect | **PASS** | M-ablation removes the effect: intact − ablation = **+10.508**, 16/16 |
| **AC-2** Spatial information specificity | **FAIL** | intact − permute (primary, seed-level) = **−3.043**, 0/8 seeds positive; permuted controls exceed intact |
| **AC-3** Magnitude control | **FAIL** | intact − uniform_magnitude = **−14.578**, 0/16 |
| **AC-4** Surrogate discrimination vs sham | **FAIL** | intact − sham_m = **−2.034**, 3/16 positive |
| **AC-5** Resource accounting | **PASS** | permutation `sum_g` == intact (max \|Δ\| = 2.22e-16, one ULP of summation order); F ≡ G; no mass/regeneration/capacity explanation for any gap |
| **AC-6** Receiver causality | **PASS** | benefit arises during the independent receiver segment (coupling OFF for producer); producer-side accounting kept separate |
| **AC-7** Reproducibility | **FAIL** | effect not consistent in the hypothesized direction; 0/8 seeds and 0/5 dihedral modes favour intact |
| **OVERALL spatial-information established** | **FAIL** | AC-2 ∧ AC-3 ∧ AC-4 fail while AC-1 holds |

**Overall success requires AC-V and all relevant causal/specificity criteria.** AC-V/AC-1/AC-5/AC-6 pass; **AC-2/AC-3/AC-4/AC-7 fail**. The intact trace is **not** superior to spatially permuted, uniform-magnitude, or sham-M surrogates. Per registered spec §9, **a result where intact and permuted perform equivalently is a negative result for the spatial-information hypothesis** — and here the permuted conditions very slightly *win*.

**AC-5 note (integrity).** A first pass flagged AC-5 False because one permutation seed's `sum_g` read `…925` vs intact `…923` (±2 ULP). Investigation confirmed this is a **floating-point summation-order artifact**, not a mass difference — an isometric transform preserves the `g`-multiset exactly. The comparison was corrected to `max |Δ sum_g| ≤ 1e-12` (≫ 1 ULP) and `max |Δ| = 2.22e-16` is reported. No result value changes; no parameter was tuned after observing outcomes.

---

## 9. Limitations

1. **No learning.** Scripted frozen receivers only. This experiment can establish at most *information-specific receiver benefit*, **never** *learned stigmergic coordination*.
2. **Single grid (4×4), single producer trace, single operating point (κ=1).** The permutation/rotation controls are exact within this configuration; generality across grids, κ, and trace shapes is untested here.
3. **No substrate-noise axis.** The substrate is deterministic; independence rests on the recorded permutation/dihedral seeds and receiver policy, and the 16 cells are paired subsamples — not 16 environment-level replications.
4. **Detection is proxy-based.** Encounters/exposure are recorded, but "receiver-relevant information" is inferred from reward/behaviour; M-sensitivity alone is **not** treated as evidence of information use.
5. **Concavity is structural.** The negative result follows from `g` being concave over a bimodal (hot-spot vs near-zero) M field; a trace whose support better matches the receiver's trajectory *could* differ. This is a property of the tested configuration, not proven impossibility.

---

## 10. Final scientific verdict

> **Stage 3B does NOT establish spatial-information specificity. Result: NEGATIVE (honest).**

The M-field trace **does** carry a real, causal, receiver-side ecological effect (**AC-1**: +10.51, 16/16, vanishes under M-ablation; **AC-6**: it occurs during the independent receiver segment). However, that effect is **not specific to the trace's spatial information**:

- A **seeded spatial permutation** that preserves M's exact multiset, total M, and total injected fertility (the cleanest possible information-destroying control) **matches or slightly exceeds** the intact trace (**AC-2 FAIL**: −3.04, 0/8 seeds favour intact).
- A **deterministic rotation/reflection** likewise fails to favour intact (**secondary**: −2.71, 0/5).
- A **uniform-magnitude (mean-M) surrogate** strongly **beats** intact (**AC-3 FAIL**: −14.58), because concentrating the same M on a few cells is strictly worse for aggregate fertility under concave `g` (Jensen).
- The **sham-M** control reproduces the effect (**AC-4 FAIL**: −2.03).

Using the registered interpretation ladder (§10), the highest level this experiment supports is **magnitude-dependent environmental benefit** (level 2). It does **not** support **spatially-structured environmental benefit** (level 3) or **information-specific receiver benefit** (level 4) in this configuration. Independent **resource accounting (AC-5 PASS)** confirms the gap is **not** a resource-mass artifact: permutation is mass- and multiset-preserving, and the fresh-control advantage is a transparent pristine-mass difference, not normalized away.

**Constructive reading (not a rescue):** the receiver never *uses* M's spatial arrangement because there is nothing spatially to exploit — a permuted, uniform, or even absent pattern delivers as much (or more) fertility. The barrier identified in Stages 2–3 (M has no **non-redundant** functional role) is **confirmed, not removed**, by Stage 3B. The scientifically justified next step remains a **non-redundancy design** in which the *arrangement* of M — not merely its aggregate magnitude — carries an effect a constant term cannot reproduce. Training (Stage 5) should **not** be started on this basis.

This result does **not** disprove Phase-3 substrate memory and does **not** prove stigmergy is impossible in UTD. It is a precise negative about the *specificity* of the benefit produced by this trace under this coupling.

---

## 11. Deliverables and integrity statement

| Artifact | Status |
|---|---|
| `PHASE8_STAGE3B_SPATIAL_INFORMATION_REPORT.md` | this file (new) |
| `scripts/stage3b_spatial_information.json` | new raw output |
| `scripts/run_phase8_stage3b_spatial_information.py` | new driver |
| `scripts/phase8_stage3b_env.py` | new isolated harness (default OFF) |
| `RESUMPTION_FINDINGS_REPORT.md` | additive Part 11 appended (Parts 1–10 preserved) |
| `stage3_memory_role.json` | preserved, unmodified, never overwritten |

Substrate frozen and unchanged; AC-V bit-identical (0.0) proven in-run across all modes; impulse model unchanged (no Stage-2 dwell/impulse knob present); one frozen producer hand-off reused by all receiver runs; deterministic receivers over 16 start cells; recorded permutation seeds; no best-seed selection. No Minecraft launch; no commit/push; no Git history change. All Stage-3B artifacts are **additive** — no historical conclusion was rewritten. Missing measurements were **not** treated as zero. Evidence class: **SIMULATION-OBSERVED**.
