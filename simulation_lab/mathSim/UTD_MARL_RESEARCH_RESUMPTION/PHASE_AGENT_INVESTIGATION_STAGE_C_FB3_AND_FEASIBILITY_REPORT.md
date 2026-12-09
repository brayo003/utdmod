# Stage C — FB-3 Evidence Assessment and Computational Feasibility Report

**Project:** SXC-IGC / UTD · **Workstream:** UTD Agent Investigation — Stage C
**Status:** BLOCKER REPORT — for owner decision. Produced under the Stage C execution directive §5, §7, §13.
**Companion:** [PHASE_AGENT_INVESTIGATION_STAGE_C_CLOSURE_DECISION_MEMO_REV2.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_STAGE_C_CLOSURE_DECISION_MEMO_REV2.md)

> This report establishes **two facts** and stops at the point the directive requires a blocker to be
> reported: (i) **no existing artifact can supply** the FB-3 variability estimates; (ii) a **calibration and
> confirmatory study at the frozen 32×32 / 100,000-step configuration is computationally infeasible** in the
> available compute. No estimate is fabricated, no threshold is relaxed, and no result is invented.

---

## 1. What FB-3 requires (precise quantities)

Two **distinct run-level** quantities, estimated over **independent training runs** (the run is the unit;
episodes/steps/cells are never treated as independent):

1. **`Σ_Δ`** — dispersion/covariance of the per-seed signed vector `Δ_s = P_s^B − P_s^A ∈ ℝ⁶`, governing the
   sharp-null randomization scale of `T_shift` → drives **H1 (superiority)** power with `m_TV`.
2. **`σ_d`** — run-level dispersion of the per-run displacement `d_s(X,Y) = TV(P_s^X, P_s^Y)` for the ablation
   pairs → drives **H3a/H3b (equivalence)** power with `δ_a, δ_b`.

Both require, per run, the **learned policy's action distribution `P_run(a)` over 6 actions** from a PPO run at
the frozen configuration.

---

## 2. Existing-artifact survey (FB-3)

| Artifact | Design | Stored data | Supplies `Σ_Δ` / `σ_d`? |
|---|---|---|---|
| `phase4_results.json` | 4×4, 2 agents, seed=**1**, 150 eps | **single-run** aggregates (`eval_return`, `m_sensitivity_TV`, …) | **No** — 1 run/cond; no per-run action distributions |
| `phase5_results*.json` (6 files) | 4×4 incentive variants | single-run aggregates | **No** |
| `phase6_stage*.json`, `phase7_*`, `phase8/stage3*` | substrate probes / single-condition | probe metrics | **No** |
| `n1d_pilot.json`, `n1d_*` | P-only substrate feasibility, **16×16**, no learner | substrate-state probes | **No** |
| `milestone_6_substrate_mechanism/seed_results_b.json` | substrate step test, per (seed,field) | field deltas | **No** — not a learned policy |
| `milestone_6/.../stage_e_results.json` | substrate init states | state dumps | **No** |
| `E1_CAMPAIGN/campaign_summary.json` | 2 conditions × 10 seeds, V0_PRODUCTION | **summary ranges only**; `"seeds": {}` empty | **No** — no per-run action distributions; different contrast/config |

**Representativeness against the frozen Stage C design** (grid 32×32, `n_agents=2`, `max_steps=500`,
budget 100,000, PPO actor/critic, paired seeds, run-level independence): **no artifact matches on all
required axes**; none stores run-level action distributions. Per the directive, individual episodes/steps
were **not** treated as independent runs.

### Verdict (FB-3)
**Existing evidence is not representative and cannot estimate `Σ_Δ` or `σ_d`.** FB-3 is **OPEN**. The
remaining permissible route is a **new, bounded, non-confirmatory calibration study**, which is authorized —
but see §3.

---

## 3. Computational feasibility (measured)

**Measurement** (this session, CPU, `numpy 1.26.4`, `torch 2.9.1`, 4 logical cores):

| Quantity | Measured |
|---|---|
| 32×32 environment step | **134.5 ms/step** (300 steps / 40.34 s) |
| 100,000-step training run (env only) | **13,448 s ≈ 3.74 h / run** |
| PPO update (2000 transitions, 4 epochs) | 3.2 s (minor vs env) |

**Study costs at the frozen configuration** (env-bound; `≈ runs × 3.74 h`):

| Study | Runs | CPU-hours | Wall-clock /4 cores |
|---|---|---|---|
| Calibration, 4 arms × 3 seeds | 12 | **≈ 44.8 h** | ≈ 11.2 h |
| Calibration, 4 arms × 4 seeds | 16 | ≈ 59.8 h | ≈ 15.0 h |
| Confirmatory, 4 arms × 8 seeds (Rev 5 "feasible" N) | 32 | **≈ 119.5 h** | ≈ 29.9 h |
| Confirmatory, 4 arms × 10 seeds (Rev 5 "preferred" N) | 40 | **≈ 149.4 h** | ≈ 37.4 h |

- The substrate step is **single-threaded pure Python**; realistic parallelism is **multiprocessing across the
  4 available cores** (the figures above already apply `/4`).
- The final powered `N` is **unknown** (FB-3 open) and may **exceed** 8–10 per arm, increasing cost further.
- These figures **exclude** calibration and evaluation roll-outs.

### Verdict (compute)
**Neither the calibration study (≥ 44.8 CPU-h) nor the minimum 8-seed confirmatory study (≥ 119.5 CPU-h) is
executable within an interactive session.** The binding constraint is the **substrate step cost** at 32×32,
which **cannot be reduced without modifying the frozen substrate** — a prohibited action.

---

## 4. Exact blocker and minimum actions to resolve

**Blocker.** FB-3 variability (`Σ_Δ`, `σ_d`) can only be estimated by new multi-seed PPO runs at the frozen
32×32 / 100k-step configuration. Measured cost makes both calibration and confirmatory execution exceed
available compute. Consequently: **final `N` cannot be set, power cannot be computed, Rev 6 cannot be
validly completed, and the confirmatory study cannot run.**

**Minimum actions (owner chooses one):**

1. **Provision compute.** Allocate **≈ 45–75 CPU-h** for calibration and **≈ 120–150+ CPU-h** for the
   minimum confirmatory study (plus margin for the eventual powered `N`), e.g. a batch/cluster run. This
   leaves the frozen design (32×32, 100k, `m_TV = δ = 0.05`) intact.
2. **Authorize a scope change (owner decision).** e.g. adopt the frozen **secondary** 16×16 grid for
   calibration only (≈ 64× cheaper per step → calibration in ≈ 1–2 CPU-h), with an explicit, pre-registered
   representativeness argument for extrapolating `Σ_Δ`/`σ_d` to 32×32. **Not** an implicit substitution.
3. **Accept a bounded, disclosed calibration** at a reduced step budget with an explicit caveat that the
   estimates are indicative only and that final `N` remains provisional.

Substrate optimisation (the only way to speed the step itself) is **prohibited** and is not offered.

---

## 5. Status ledger

| Component | Status |
|---|---|
| Defects 1–3 (statistical procedures) | **Corrected** (Memo Rev 2 §A–§C) |
| `m_TV`, `δ_a`, `δ_b`, `α`, power, family | **Adopted provisional** (normative; no empirical basis) |
| FB-3 variability `Σ_Δ`, `σ_d` | **OPEN — blocker** |
| Power analysis / final `N` | **Blocked** (needs FB-3) |
| Rev 6 | **Not produced; cannot be frozen** (needs FB-3) |
| Sham construction (§C) | Criterion corrected; numeric gate owner-approved; not yet applied |
| Confirmatory Stage C execution | **Not run** (compute + FB-3) |

No carve-out of this report modifies Rev 5, any source file, or any experimental result.
