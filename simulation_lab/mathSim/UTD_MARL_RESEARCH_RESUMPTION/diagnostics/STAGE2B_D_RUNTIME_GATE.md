# Stage 2b-D — §5 RUNTIME GATE

**Timing only. No science executed. No coefficient, reward, observation, or hyperparameter
changed. No frozen source modified. No Stage 2b-B/2b-C artifact overwritten. No Git operation.**

**Companion:** [STAGE2B_D_PREREGISTRATION.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/STAGE2B_D_PREREGISTRATION.md) §5.
**Measurement script:** [stage2b_d_runtime_gate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/stage2b_d_runtime_gate.py).
**Raw outputs (isolated):** [stage2b_d_runtime_gate.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/stage2b_d_runtime_gate.json)
and `diagnostics/stage2b_d_runtime_gate/` (`armA_gate1.json`, `armB_gate2.json`, `campaign_projection.json`).

---

## Verdict (headline)

> **Single-session schedule: FAIL. Block-scheduled schedule: PASS. Full budget preserved
> (no reduction). Overall per preregistration §5 = PASS, contingent on episode-boundary
> checkpoint/resume.**

| Sub-determination | Result | Basis |
|---|---|---|
| Does one complete 500-episode run fit a 600 s session? | **FAIL** | one run ≈ **3 095 s ≈ 51.6 min** ≈ **5.2×** the 600 s ceiling |
| Can the full preregistered budget run under the 600 s ceiling via pre-declared resumable blocks? | **PASS** | ≈ 96 episodes/session (measured 93); ≈ **55 sessions** at 4 workers |
| Was the episode budget reduced? | **No** | 500 episodes/run retained; 25 runs retained |

This is a *reported failure of the single-session schedule*, not a silent budget reduction. Per
[preregistration §5](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/STAGE2B_D_PREREGISTRATION.md#L124-L133),
block scheduling is the pre-declared fallback when a campaign cannot fit one session; the full
budget is preserved and reported as budget-limited only if blocks are *not* used.

---

## 1. What the gate tests, and the ceiling

- **Session ceiling = 600 s** — the fixed per-process execution budget of this environment; the
  binding gate in every prior stage (Stage 2b-A 277.2 s; Stage 2b-B **601.6 s — exceeded, F6**;
  Stage 2b-C ≤ 269.9 s per block; ledger E9).
- The gate asks: **can the full preregistered Gate-1 + Gate-2 campaign execute without exceeding
  the 600 s per-session ceiling and without reducing the 500-episode budget?**

## 2. What was benchmarked (exactly)

The **preregistered full training loop** (forward → action sample → `env.step` → GAE buffer →
`policy.update(epochs=4, mini_batch_size=128)`), run as **two complete session-window benchmarks**,
each executed as an independent single-threaded worker to the ~600 s deadline:

| # | Gate | Arm | Condition | Window |
|---|---|---|---|---|
| 1 | Gate 1 (learnability) | **A** | `resource_only`, **fixed** centre `(16,16)`, cyclic registered starts | one session |
| 2 | Gate 2 (attribution) | **B** | `full`, **randomised** centre (5 validated centres), position retained, calibrated **d = 4** balanced starts | one session |

> **Transparency note.** Each benchmark is **one full execution session** (≈ 600 s), not a
> full 500-episode run — because *a full run exceeds the very ceiling under test* (that is the
> finding). Episodes completed in-window: **93/500 per arm**. The per-episode cost is constant
> (env step + fixed 24 gradient updates), so the linear projection is exact for this workload; the
> full-run wall inferred below (≈ 3 095 s) was **not** executed end-to-end and can be run on request.

## 3. Measured results

| Benchmark | Arm | obs_mode | Episodes done | Wall (s) | **s/episode** | **ms/step** | steps/s | grad updates | peak RSS |
|---|---|---|---|---|---|---|---|---|---|
| Gate-1 | A | resource_only | 93 / 500 | 570.83 | **6.138** | 7.672 | 130.3 | 2 232 | 724.2 MiB |
| Gate-2 | B | full | 93 / 500 | 575.67 | **6.190** | 7.738 | 129.2 | 2 232 | 725.6 MiB |

- Per-episode cost is stable (SD 0.13 s; min 5.89 s, max 6.67 s) → clean linear scaling.
- A and B are statistically indistinguishable (6.138 vs 6.190 s/ep) → arm identity does not change cost.
- **≈ 96 episodes per 600 s session** (uncontended, single worker).

## 4. Configuration verification (must match the preregistration)

**All checks PASS** (`config_match = true`, 15/15):

| item | value | match |
|---|---|---|
| grid / n_agents | `(32,32)` / 2 | ✔ |
| impulse / yield / regen | 0.12 / 0.1 / 0.02 | ✔ |
| A_low / M_rec / recovery_coef | 0.01 / 0.1 / 0.3 | ✔ |
| steps (H) | 800 | ✔ |
| PPO kwargs | lr 3e-4, γ 0.99, λ 0.95, clip 0.2, ent 0.01, vf 0.5, clip 0.5 | ✔ |
| obs_dim / n_actions | 32 / 5 (HARVEST disabled) | ✔ |
| minibatches · grad-updates / episode | 6 · **24** | ✔ |
| arms used | Gate-1 = A, Gate-2 = B | ✔ |
| base snapshot hash | `5889ebc7e3ee20b5` | ✔ |
| actor-init hash A vs B | `834ad88f25d59da4` (identical) | ✔ |

The harness reused the frozen `stage2b_b_ppo` module unmodified; the only new code is the
translated-centre restore for the Gate-2 (randomised) condition.

## 5. Resource usage

- **CPU:** 4 logical cores; benchmark pinned to **1 thread** (`NUMBA/OMP/MKL/OPENBLAS=1`, `torch=1`).
- **RAM:** peak RSS **≈ 725 MiB per worker** (stable; +17 MiB drift over the window).
- **Memory caveat:** 4 concurrent workers ⇒ ≈ **2.9 GiB**; the machine reported only
  ≈ **1.15–1.24 GiB available** during the benchmark. The campaign **worker count must be set so
  that `N_workers × 725 MiB` fits available RAM**. If memory forces fewer workers, wall time
  increases (see §7). This reproduces the Stage 2b-B `workers<4` guard condition.

## 6. Full-campaign projection

Inputs: measured 6.19 s/episode (slowest arm, conservative); 500 episodes/run; **25 runs**
(5 Gate-1 arm-A + 20 Gate-2 = 4 arms × 5 seeds); contention factor **1.7×** (4-worker contention,
inherited from ledger F6 — *not* re-measured here); 4 workers.

| quantity | value |
|---|---|
| one complete 500-ep run (single worker) | **3 095 s ≈ 51.6 min** |
| single worker, whole campaign | 77 375 s ≈ **21.5 h** |
| **4 workers, whole campaign** | **32 884 s ≈ 9.13 h** (includes 1.7× contention) |
| episodes per 600 s session (1 worker) | 96 |
| **sessions needed (600 s each)** | **55** |

Lower/upper sensitivity: without contention (÷ only by 4) → **5.4 h**; memory-limited to 1 worker
→ **21.5 h**. The 4-worker figure is the preregistration-consistent one.

## 7. Gate decision

**Single-session:** **FAIL** — one 500-episode run (≈ 51.6 min) exceeds the 600 s ceiling by ≈ 5.2×,
so **no** scheduling of a complete run within a single session exists.

**Block-scheduled:** **PASS** — the full preregistered budget is executable as **pre-declared
resumable blocks** of ≤ 600 s (~55 sessions; ~9.1 h wall at 4 workers), **with the 500-episode
budget and all 25 runs preserved**.

**Overall (§5-consistent): PASS (block-scheduled), with the single-session failure reported and
no budget reduction.** This conclusion is **conditional** on:

1. **Episode-boundary checkpoint/resume** — a block must save `actor + critic + optimizers`
   (`PPOAgent.save_checkpoint` exists) **and** the NumPy/PyTorch RNG state at an episode boundary
   and resume bit-identically in the next session. This infrastructure is **required and not yet
   wired into the training loop**; it is an execution task, not a scientific or coefficient change.
2. **Worker/memory validation** — confirm `N_workers` such that `N_workers × 725 MiB` fits free RAM
   at campaign time (Stage 2b-B/2b-C precedent: 4 workers).

**Gate outcome if the operative reading of the ceiling is "the whole campaign must fit one
session": FAIL.** That reading is available and is surfaced deliberately — it is the decision point
below.

---

## 8. Decision point (authorization)

> **RESOLVED (2026-12-10): reading (i) selected — block-scheduled = PASS.** The runtime gate is
> **PASS** under preregistration §5. Stage 2b-D training may be authorized once the §7 condition
> (episode-boundary checkpoint/resume) is in place. The single-session FAIL is retained as a
> recorded fact; the episode budget is **not** reduced.

The gate result is PASS **only** under the §5 block-scheduled reading. Before Stage 2b-D training is
authorized, confirm which reading governs:

- **(i) Block-scheduled (preregistration §5)** → gate **PASS**; requires checkpoint/resume to be
  implemented first; expected ≈ 9.1 h over ≈ 55 sessions at 4 workers.
- **(ii) Single-session campaign** → gate **FAIL**; the campaign is infeasible under this ceiling
  and the budget must **not** be reduced to force a fit (it would be reported budget-limited /
  INCONCLUSIVE instead).

## 9. What this gate does NOT do

No training was executed against the spatial task; no learning or attribution claim is made; the
failure is a *scheduling* fact, not a scientific result. The 16-episode F7 negative and the ledger
qualification are unchanged. Frozen sources remain untouched (hash `52bacdac…` / `e06d3878…`).
