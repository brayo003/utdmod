# Stage 2b-B — Opportunity-Validated PPO Discovery: result

**Status: INCONCLUSIVE — the registered campaign did not complete within the execution ceiling.**
This is an **execution failure** (deadline), not a learning verdict. Frozen sources untouched
(`java_faithful_substrate.py` `52bacdac…`, `faithful_marl_env.py` `e06d3878…`); no Git operations;
no coefficient or hyperparameter changes. Partial records preserved; **no seed was rerun and no
failure was excluded**.

Artifacts: `stage2b_b_ppo.py`, `stage2b_b_runs/{seed}_{arm}.json` (atomic), `stage2b_b_ppo.json`,
`stage2b_b_ppo_validation.json`, this report.

---

## 1. Execution and run accounting

| | value |
|---|---|
| Seeds × arms × episodes | 3 × 4 × 16 (=12 runs) |
| Benchmark (one arm-B run) | **127.7 s** |
| Projected campaign `bench × (1 + ceil(11/4))` | **516 s** (gate 560 s → **passed**, launch authorized) |
| Actual campaign wall | **601.6 s** (ceiling 600 s; internal run deadline 595 s) |
| **Completed runs** | **8 / 12** |
| **Partial runs** | **4 / 12** |
| Errors | 0 |
| Excluded runs | 0 |

Per run:

| seed | A | B | C | D |
|---|---|---|---|---|
| 0 | completed | completed | completed | completed |
| 1 | completed | **partial** (16/16 train, 2/3 eval, 1 skipped) | completed | completed |
| 2 | completed | **partial** (0/16 train, 0/3 eval) | **partial** (1/16 train) | **partial** (0/16 train) |

Partial runs are a direct consequence of the global deadline: the final scheduled wave began after
the deadline had passed, so those jobs skipped all remaining episodes at the first checkpoint.

## 2. Why the benchmark gate did not prevent the overrun (observed)

The single-worker benchmark ran at 127.7 s. During the parallel campaign, each worker run took
**≈215–240 s** (factor ≈1.7 slower) because four memory-bound substrate integrations contend for
the 4 available CPUs. The preregistered projection assumed linear scaling from the single-worker
benchmark, so it predicted 516 s and passed the 560 s gate. The campaign then exceeded the 600 s
ceiling. The gate was applied correctly; the projection model was the failing component.

Because any incomplete run invalidates the L1–L5 adjudication, the **entire campaign is
INCONCLUSIVE** under the preregistered labels. It is **not** "no evidence": the opportunity was
valid, but the learning test was not completed.

## 3. Validation and controls (where assessable)

Pre-PPO harness validation **passed** (`stage2b_b_ppo_validation.json`):

- initial physical state identical across A/B/C/D (`3956ae7bbfd35b6a`, same start);
- actor-init hash identical across arms within seed (`834ad88f…` for seed 0);
- policy init reproducible for the same seed and different across seeds;
- action-invariant physics confirmed (identical final state hash across arms for a fixed
  move/rest sequence);
- zero HARVEST actions;
- sham marginals exact; M-ablation zero; resource-only substrate fields zero.

Campaign controls:

- snapshot hash `5889ebc7e3ee20b5` identical in parent and all 12 runs;
- actor-init hash matched across arms for **all three seeds** (`834ad88f…`, `508a7c11…`,
  `5ae30325…`);
- `harvest_actions_total = 0`;
- per-run integrity: A substrate-zero, D memory-zero, C exact-marginal sham — all true;
- divergence: for seed 0 (all four arms complete) initial state, training-final and eval-final
  state+resource hashes are **identical across arms** ⇒ divergence exactly 0. Seeds 1/2 could not
  be fully assessed because not all arms completed.

## 4. Random-policy baseline (non-PPO, action-independent field, 100 reps/start)

| scope | recovery mean | discovery rate |
|---|---|---|
| eval starts [N,E,S] | 0.3759 | 0.4367 |
| all 8 compass starts | 0.3818 | 0.4925 |

The all-start discovery (0.49) broadly reproduces the Stage 2b-A calibration (0.54) within
sampling; the eval-start subset is somewhat lower (0.44).

## 5. Observed results — completed runs only (descriptive, NOT an L1–L5 verdict)

### 5.1 Seed 0 — the only complete four-arm set

| arm | eval recovery | discovery | eligible steps | steps on patch | occupancy (elig/patch) | eval action dist (R,N,S,E,W) | train entropy first→last |
|---|---|---|---|---|---|---|---|
| A | 23.24 | 0.33 | 265.3 | 265.3 | 1.000 | 0.00, 0.65, 0.00, 0.00, 0.35 | 1.507→1.470 |
| B | 0.00 | 0.00 | 0.0 | 0.0 | 0.000 | 1.00, 0.00, 0.00, 0.00, 0.00 | 1.452→1.391 |
| C | 0.00 | 0.00 | 0.0 | 0.0 | 0.000 | 1.00, 0.00, 0.00, 0.00, 0.00 | 1.453→1.514 |
| D | 19.12 | 0.33 | 265.3 | 265.3 | 1.000 | 0.00, 1.00, 0.00, 0.00, 0.00 | 1.452→1.529 |

B's untrained initial-policy baseline on seed 0 was 0.00 recovery / 0.00 discovery.

Per start (recovery; discovery):

| arm | N (16,10) | E (22,16) | S (16,22) |
|---|---|---|---|
| A | 0.00; no | 69.71; yes | 0.00; no |
| B | 0.00; no | 0.00; no | 0.00; no |
| C | 0.00; no | 0.00; no | 0.00; no |
| D | 0.00; no | 0.00; no | 57.36; yes |

### 5.2 Seed 1 — A, C, D complete; B partial (2/3 eval)

| arm | eval recovery | discovery | eligible | patch | eval action dist | note |
|---|---|---|---|---|---|---|
| A | 19.12 | 0.33 | 265.3 | 265.3 | 0.00, 1.00, 0.00, 0.00, 0.00 | reached S |
| C | 19.12 | 0.33 | 265.3 | 265.3 | 0.00, 1.00, 0.00, 0.00, 0.00 | reached S |
| D | 19.12 | 0.33 | 265.3 | 265.3 | 0.00, 1.00, 0.00, 0.00, 0.00 | reached S |
| B | (0.00 on 2 eval) | (0.00 on 2 eval) | — | — | — | partial: N,E only both 0 |

B's untrained initial baseline on seed 1 was 19.12 (one of three eval starts reached S).

### 5.3 Seed 2 — only A complete

A: eval recovery 0.00, discovery 0.00, eval collapsed to constant REST (action dist 1,0,0,0,0).
B, C, D partial (≤1 training episode); no eval.

## 6. L1–L5 adjudication

| criterion | verdict |
|---|---|
| L1 Discovery (B ≥0.50 in ≥2/3 seeds) | **NOT ADJUDICABLE** — B complete only for seed 0 (0.00 discovery) |
| L2 Recovery > A,C,D (paired ≥2/3) | **NOT ADJUDICABLE** — only seed 0 has all four arms |
| L3 > initial and random baselines | **NOT ADJUDICABLE** — B eval missing/partial for seeds 1–2 |
| L4 Patch occupancy > controls and initial | **NOT ADJUDICABLE** — incomplete |
| L5 Consistency / no seed below all controls | **NOT ADJUDICABLE** — incomplete |

**Registered label: INCONCLUSIVE** (`inconclusive_reason`: not all runs completed). The criteria
were not reinterpreted or relaxed, and the incomplete runs were not excluded to manufacture a
verdict.

## 7. Mechanistic observations (hypotheses; not results)

Clearly separated from the verdict, and strictly bounded to the completed seed-0 four-arm set:

- On seed 0, arm B's greedy evaluation policy became **constant REST**, so it never moved and
  captured no recovery. On seeds 1/2 B could not be evaluated.
- On seed 0, the resource-only (A) and M-ablation (D) policies reached an arm cell on exactly one
  eval start each by **directional movement** (A: E start with N/W actions; D: S start with
  constant N), where the farmer at (16,16) blocks further motion and the agent parks on the arm
  cell. This is a geometry-driven occupancy effect, **not** evidence of memory-guided behaviour.
- The sham (C) and full (B) arms on seed 0 did not reach the patch. These single-seed observations
  do not support any claim about genuine spatial memory; they are consistent with degenerate
  policy collapse and start-geometry effects.

No mechanism is asserted. The data are insufficient for any substrate-level interpretation.

## 8. Untested claims

A completed positive would still have established only bounded learned exploitation under this
task. Nothing here establishes general UTD validity, universal memory utility, quantum/gravitational
validity, MARL superiority, live Minecraft functionality, or real-agent Minecraft integration.

## 9. Integrity and provenance

- Frozen hashes verified unchanged before and after: `52bacdac…`, `e06d3878…`.
- No Git operations; no frozen-source, coefficient, or hyperparameter modification.
- Atomic per-run writes; 12 run files present (8 completed, 4 partial), none corrupted.
- All thresholds and labels applied as preregistered. The execution ceiling was the binding gate;
  the result is recorded as **INCONCLUSIVE** and the partial campaign was **not** rerun or patched.
