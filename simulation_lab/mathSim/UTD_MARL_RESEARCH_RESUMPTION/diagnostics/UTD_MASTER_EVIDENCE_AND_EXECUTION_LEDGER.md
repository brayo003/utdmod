# UTD Master Evidence and Execution Ledger

**Read-only consolidation audit.** No experiment was rerun; no frozen source, coefficient,
reward, or hyperparameter was modified; no Git operation was performed. This ledger is the
authoritative reference for what is established, what is inconclusive, what was contradicted,
what remains pending, and what must not change.

**Repository root:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Audit date:** 2026-12-10
**Artifacts audited:** reports and JSON under `diagnostics/` (Stage 0 through Stage 2b-B).

---

## 0. Evidence classification taxonomy

Every result carries exactly one of:

| class | meaning |
|---|---|
| **Established within tested scope** | Supported by a completed experiment under the tested conditions; not a general claim. |
| **Positive but preliminary** | Directionally supported, bounded sample/scope; not yet replicated broadly. |
| **Inconclusive** | The experiment did not answer its question (invalid opportunity, execution failure, or confounding). |
| **Negative within tested scope** | A claim contradicted by a valid experiment under the tested conditions. |
| **Untested** | No direct evidence yet. |

---

## 1. Established findings

| # | Finding | Evidence | Scope / caveat | Class |
|---|---|---|---|---|
| E1 | Java-faithful substrate and Python port are bit-identical on tested trajectories (max abs Δ = 0.0) | frozen `java_faithful_substrate.py`; differential validation; dormancy report | tested trajectories/workloads only | Established within tested scope |
| E2 | Accelerated backend (`AccelGrid`) reproduces the frozen reference on validated workloads | `accelerated_substrate.py`; Stage 2a/2b-A equivalence checks; activation hash `3a6033ec…` | broader/new workloads pending | Established within tested scope |
| E3 | Memory forms in the functional regime `impulse≈0.12`, low yield | Stage 0 (154 s, 54 rollouts) | tested parameter range only | Established within tested scope |
| E4 | Memory persistence across the tested horizons | Stage 1b; Stage 2b-A (peak M ≈ 0.381 at H=800) | tested snapshot/centre | Established within tested scope |
| E5 | Formation and recovery are distinct; recovery requires disengaging so `A<0.01` while `M>0.1` | Stage 0 (form-then-rest vs stay) | tested policies | Established within tested scope |
| E6 | A spatially organised memory field can guide a **scripted** seeker to exploit it | Stage 1b: true recovery 16.96 vs sham 0.00 vs blind 0.51, 6/8 pairs, sign-flip p=0.016 | 8 pairs; local-detectability exploitation; scripted policy only | Positive but preliminary |
| E7 | The opportunity-validated task is reachable at D=6, H=800 | Stage 2b-A: random 0.54, blind 0.88, scripted 0.97; 840/840 runs; selection D=6,H=800 | one snapshot/centre; three policies | Established within tested scope |
| E8 | With harvesting disabled, the substrate is action-invariant across arms (physical divergence exactly 0) | Stage 2a; Stage 2b-B seed 0; **Stage 2b-C all 3 seeds** | harvest-disabled configuration | Established within tested scope |
| E9 | A one-seed, four-arm block on 4 single-threaded workers completes in ~266–270 s, safely inside a 600 s session | Stage 2b-C blocks 1–3 (265.6 / 269.9 / 266.9 s) | this 4-CPU machine; no other workload | Established within tested scope |

## 2. Inconclusive findings

| # | Finding | Evidence | Why inconclusive | Class |
|---|---|---|---|---|
| I1 | Original Stage 1 true-vs-sham effect | `STAGE1_TRUE_VS_SHAM_REPORT.md` | confounded design; superseded by Stage 1b | Inconclusive |
| I2 | PPO screen at 500 steps / far start | Stage 2a (277.2 s, 8/8 runs) | opportunity check failed (random/initial never reached patch) | Inconclusive |
| I3 | PPO learned exploitation at D=6,H=800 (Stage 2b-B attempt) | Stage 2b-B (8/12 complete, 4 partial) | campaign exceeded 600 s ceiling; not all runs complete. **Resolved separately by Stage 2b-C → see F7** | Inconclusive (2b-B only) |
| I4 | Broader backend parity under new workloads | — | only previously tested workloads validated | Inconclusive / Untested |

## 3. Failed hypotheses (contradicted within tested scope)

| # | Hypothesis | Contradicting evidence | Class |
|---|---|---|---|
| F1 | Default Stage C settings (`impulse 0.037`, `yield 10`) support functional memory | Stage 0 + dormancy report: memory below functional threshold; null result explained | Negative within tested scope |
| F2 | The B-vs-M evaluation difference reflects a functional memory channel | Dormancy report: sub-threshold training-time perturbation; observations byte-identical at evaluation | Negative within tested scope |
| F3 | Recovery can be collected while continuously harvesting | Stage 0: activation stays high (`A≥0.01`), so recovery never fires | Negative within tested scope |
| F4 | `resource_regen_rate` is a useful lever in these policy families | Stage 0: rows identical across regen values | Negative within tested scope |
| F5 | A 500-step horizon from a ~20-cell start gives PPO a realistic learning opportunity | Stage 2a opportunity check failed | Negative within tested scope |
| F6 | A single-worker benchmark linearly extrapolates to a 4-worker campaign under 600 s | Stage 2b-B: 127.7 s bench → 516 s projected; actual 601.6 s; ~1.7× per-run contention | Negative within tested scope |
| F7 | PPO learns to exploit spatially organised UTD memory under the registered budget (D=6, H=800, 16 episodes, this PPO config) | **Stage 2b-C**: 12/12 complete, all controls valid, block gate passed; B eval recovery 0.00/19.12/0.00 vs controls, B never exceeds any control in any seed, L1–L5 all fail | Negative within tested scope (NO EVIDENCE) |

## 4. Pending milestones

| milestone | purpose | status | blocking dependency |
|---|---|---|---|
| **Stage 2b-C — Reliable PPO completion** | Complete the learned-agent test with the unchanged design and L1–L5, using a contention-safe execution budget | **Complete — NO EVIDENCE** (12/12 runs; L1–L5 fail; labelled in `STAGE2B_C_REPORT.md`) | — |
| Stage 3 — Learned-agent mechanism verification | Establish that any learned behaviour depends on genuine spatial memory (correspondence, ablation, sham, recovery, policy stability, varied starts) | **Cannot run as designed** — no positive learned behaviour exists to verify. A future positive would require a newly preregistered learning variant | a positive Stage 2b-C (not obtained) |
| Stage 4 — Minecraft integration | Parity of substrate/coordinate/resource/memory/recovery/interfaces/persistence between simulation and game | Pending | programme decision after Stage 2b-C (Stage 3 not applicable without a positive learned result) |
| Stage 5 — Actual in-game experiments | Controlled sessions: substrate-disabled, enabled, ablation, sham; behaviour/outcomes/persistence | Pending | Stage 4 |
| Stage 6 — Independent scientific audit | Mathematical consistency, dynamical stability, sensitivity, reproducibility, alternative explanations; physical vs computational claims separated | Future | Stages 4–5 |
| Broader runtime parity | Re-validate backend parity under new workloads | Pending | any new workload |

**Untested claims:** generalisation to unseen farmer paths/starts/seeds; whether any different
learning budget/architecture could learn exploitation; Minecraft functionality; any general
UTD/quantum/gravitational/MARL-superiority claim. (PPO learned exploitation under the registered
budget is no longer untested — it is a bounded negative, F7.)

## 5. Frozen invariants

### 5.1 Frozen source files (SHA-256, verified)

| file | SHA-256 |
|---|---|
| `UTD_STAGE_C_CALIBRATION/scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |

Accelerated backend activation hash observed: `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13`.

### 5.2 Reward and recovery coefficients (unchanged)

`reward_resource=1.0`, `reward_degradation=-0.5`, `reward_recovery=0.3`, `reward_survival=0.01`,
`initial_resource=100.0`; recovery gate `A<0.01 ∧ M>0.1`; economic-rest gate `M>0.333`.

### 5.3 Task substrate parameters (unchanged for the learned-agent test)

`impulse_magnitude=0.12`, `harvest_yield=0.1`, `resource_regen_rate=0.02`; farmer dwell 140/cell +
cooldown 160; centre (16,16); start distance D=6; horizon 800; harvesting structurally disabled;
5-action map `0→REST,1→N,2→S,3→E,4→W`.

### 5.4 PPO configuration (unchanged)

`obs_dim=32`, `hidden=64`, 5 actions, `lr=3e-4`, `gamma=0.99`, `lam=0.95`, `clip=0.2`,
`entropy_coeff=0.01`, `value_coeff=0.5`, `grad_clip=0.5`, 4 epochs, minibatch 128.

### 5.5 Experimental protocol invariants

- Seeds 0,1,2; arms A resource-only, B full, C sham, D M-ablation.
- 16 training episodes × 800 steps; cyclic 8-compass training starts; eval starts N,E,S.
- Matched per-seed actor initialisation across arms; isolated RNG streams; independent sham
  permutations; atomic per-run writes; all runs (including failures) preserved.
- L1–L5 criteria fixed; no post-hoc threshold changes, no seed exclusion, no selective rerun.
- No Git operations; no frozen-source edits; no coefficient/hyperparameter tuning.

## 6. Artifact inventory and reproducibility from preserved data

All JSON files parse successfully. "Re-aggregation" means the published summary can be recomputed
from the preserved records without new execution; it does not mean a full re-run was performed here.

| artifact | size | role | re-aggregation possible |
|---|---|---|---|
| `diagnostics/MEMORY_DORMANCY_RESOLUTION_REPORT.md` + `memory_dormancy_diagnostic.json` | 10 KB / 3 KB | dormancy contradiction resolution | yes |
| `diagnostics/STAGE0_REGIME_SCAN_REPORT.md` + `stage0_regime_scan.json` | 6.5 KB / 66 KB | regime identification (54 rollouts) | yes |
| `diagnostics/STAGE1_TRUE_VS_SHAM_REPORT.md` + `stage1_true_vs_sham.json` | 5.3 KB / 41 KB | confounded Stage 1 (not evidence) | yes |
| `diagnostics/STAGE1B_FARMER_SEEKER_REPORT.md` + `stage1b_farmer_seeker.json` | 9.2 KB / 1.2 MB | scripted spatial exploitation | yes |
| `diagnostics/STAGE2A_PPO_SCREEN_REPORT.md` + `stage2a_ppo_screen.json` + `stage2a_runs/` (8) | 6.1 KB / 18.6 MB | 500-step PPO screen (inconclusive) | yes |
| `diagnostics/STAGE2B_A_REPORT.md` + `stage2b_a_opportunity.json` | 5.4 KB / 31 KB | opportunity calibration (840 runs) | yes |
| `diagnostics/STAGE2B_B_PPO_REPORT.md` + `stage2b_b_ppo.json` + `stage2b_b_runs/` (12: 8 complete, 4 partial) | 8.3 KB / 151 KB | learned-agent test (inconclusive) | yes |
| `diagnostics/stage2b_b_ppo_validation.json` | 1.4 KB | pre-PPO harness validation | yes |
| `diagnostics/STAGE2B_C_REPORT.md` + `stage2b_c_ppo.json` + `stage2b_c_runs/` (12) | ~10 KB / ~150 KB | reliable completion campaign (12/12 complete, NO EVIDENCE) | yes |
| `diagnostics/stage2b_c_block{0,1,2}.json` + `stage2b_c_ppo_validation.json` | small | block timings/gates and pre-PPO validation | yes |

**Preservation rule:** `diagnostics/stage2b_b_runs/` (12 files) and `stage2b_b_ppo.json` are
archived evidence for the inconclusive Stage 2b-B. They must not be overwritten, edited, deleted,
or combined with any other campaign to manufacture a complete dataset. Stage 2b-C
(`stage2b_c_runs/`, `stage2b_c_ppo.json`) is a **separate, independent** 12-run dataset and must
likewise never be merged with Stage 2b-B.

**Key recorded numbers (verified against reports):**
- Stage 0: 154 s; 54 rollouts; regime `impulse 0.12`, `yield 0.1`, `regen 0.02`.
- Stage 1b: 154.2 s; 8 pairs; true 16.96 / sham 0.00 / blind 0.51 recovery; p=0.016; reach 267–858 steps.
- Stage 2a: 277.2 s; 8/8 runs; divergence 0; INCONCLUSIVE (opportunity false); peak M ≈0.381.
- Stage 2b-A: 13.9 s; 840/840 runs; selected D=6,H=800; random 0.54 / blind 0.88 / scripted 0.97.
- Stage 2b-B: 127.7 s bench; 516 s projected; 601.6 s actual; 8 complete / 4 partial; INCONCLUSIVE;
  4-worker contention ≈1.7×; seed-0 descriptive: B 0.00, A 23.24, C 0.00, D 19.12 eval recovery.
- Stage 2b-C: blocks 265.6 / 269.9 / 266.9 s (all ≤420 s gate); 12/12 complete; controls valid;
  eval recovery A 14.12, **B 6.37**, C 12.25, D 12.75; B discovery 0.00/0.33/0.00; L1–L5 fail;
  label **NO EVIDENCE**. All recoveries were axis-aligned approach + farmer parking (796/800 steps).

## 7. Audit conclusions

1. The evidence base is internally consistent and its preserved data are sufficient to re-derive
   the published summaries.
2. Stage 2a failed on opportunity and Stage 2b-B failed on execution; neither is evidence about UTD
   memory utility.
3. Stage 2b-C resolved the learned-agent question under the registered scope: 12/12 runs completed
   with valid controls, and **B never exceeded any control in any seed** (L1–L5 fail). The
   registered label is **NO EVIDENCE**, classified here as **Negative within tested scope** for the
   specific claim (F7). This is a bounded negative, not proof that no learning is possible under a
   different budget or architecture.
4. Because no positive learned behaviour exists, **Stage 3 mechanism verification cannot run as
   designed**. The programme must now choose between proceeding to Stage 4 (Minecraft integration)
   and preregistering a *different* learning experiment; neither should be started implicitly.
5. No broader UTD, Minecraft, or physical claim is advanced by Stage 2b-C. The ledger entry for
   learned exploitation is now explicit: bounded negative, not "untested" and not "positive".
