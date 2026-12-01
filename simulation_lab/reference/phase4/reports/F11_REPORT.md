# F11 — Equilibria and stability

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F11` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F11` — Equilibria and stability |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F11_equilibria_stability/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F11/` |
| Runs | `simulation_lab/reference/phase4/runs/F11/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F11/` |
| Family verdict | **CONDITIONAL_RESULT** |
| Failure classification | **INCONCLUSIVE** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

Where are the equilibria of the production substrate dynamics under zero and
sustained inputs, and are they locally stable?

## B. Hypotheses

- **H1.** A zero-input grid converges to the neutral equilibrium.
- **H2.** A sustained constant input converges to a non-zero fixed point.
- **H3.** Small perturbations decay around each fixed point.
- **H4.** Neither state diverges or enters a limit cycle.

## C. Design and controls

All arms are CLASS A production-default runs on a 3×3 fully loaded grid.

- `F11_canonical` — zero input from the canonical disturbed state, 2000 ticks.
- `F11_perturbation` — the same state with `A=0.2001` instead of `0.2` at every cell;
  measures perturbation decay relative to canonical.
- `F11_sustained` — constant mining every 20 ticks, 2000 ticks.
- `F11_long_relax` — zero input extended to 24000 ticks; slow-mode fit.
- `F11_long_sustained` — sustained input extended to 24000 ticks; drift check.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F11_canonical` | 3x3 | 2000 | 5 | 0 | 0 | false |
| `F11_long_relax` | 3x3 | 24000 | 5 | 0 | 0 | false |
| `F11_long_sustained` | 3x3 | 24000 | 5 | 1 | 0 | false |
| `F11_perturbation` | 3x3 | 2000 | 5 | 0 | 0 | false |
| `F11_sustained` | 3x3 | 2000 | 5 | 1 | 0 | false |

## D. Initial conditions and parameters

Canonical/long: `A=0.20, M=0.20, D=0.05, B=0.10, S=0.5`. Perturbation:
`A=0.2001` with all other fields identical. Parameter hash `19c3e762…`; contract
`2f1ce0ed…`. The step-to-step change norm is the Euclidean norm over the full
per-cell `(A,M,D,B,S)` state vector; a "quiet" step is one with zero external input
and zero impulse anywhere on the grid.

## E. Schedules and controls

Canonical, perturbation and sustained: 2000 ticks (100 s), recording every 5 ticks.
Long arms: 24000 ticks (1200 s). Sustained input is `MINING_STONE` every 20 ticks
from 10 to 1990 in the canonical horizon and 10 to 23990 in the long horizon. The
perturbation arm has no input and the same schedule hash as canonical.

## F. Execution and provenance

11 runs: 3 each for canonical, perturbation and sustained; 1 each for the two long
arms. All are `status=OK` with complete provenance. The three replicated arms are
byte-identical. The long arms are single runs and are labelled as such. No fixed
point is asserted from a visually flat curve; every convergence claim is tied to the
change norm and its fit.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F11_canonical` | initial change norm | 0.0174896 | norm |
| `F11_canonical` | mid-horizon change norm | 2.748008e-04 | norm |
| `F11_canonical` | final change norm | 2.307583e-04 | norm |
| `F11_canonical` | monotone fraction | 1 | fraction |
| `F11_canonical` | final norm < 1e-6 | 0 | bool |
| `F11_canonical` | final mean A | 4.174553e-05 | A |
| `F11_canonical` | final mean M | 0.176033 | M |
| `F11_canonical` | final mean D | 0.0629657 | D |
| `F11_canonical` | final mean B | 0.15065 | B |
| `F11_long_relax` | long-relax final change norm | 5.299959e-05 | norm |
| `F11_long_relax` | long-relax fitted half-life (s) | 406.623 | s |
| `F11_long_relax` | long horizon / half-life | 2.95114 | ratio |
| `F11_perturbation_vs_canonical` | initial perturbation A gap | 1.000000e-04 | A |
| `F11_perturbation_vs_canonical` | final perturbation A gap | 1.270135e-08 | A |
| `F11_perturbation_vs_canonical` | final / initial A gap | 1.270135e-04 | ratio |
| `F11_sustained` | sustained final change norm | 0.00547323 | norm |
| `F11_sustained` | sustained non-monotone steps | 99 | steps |
| `F11_long_sustained` | long-sustained final norm | 0.00830129 | norm |
| `F11_long_sustained` | long-sustained non-monotone steps | 1199 | steps |
| `F11_long_sustained` | long-sustained final M | 0.379133 | M |
| `F11_long_sustained` | long-sustained final D | 0.00281211 | D |

## H. Quantitative analysis

**Zero-input decay (H1): monotone, but no fixed point observed.** The canonical
change norm falls from `1.749e-2` to `2.308e-4` with monotone fraction `1.0` and zero
violations. It is still above `1e-6`, so the pre-registered fixed-point criterion is
not met within 100 s. The long-relax arm reaches `5.300e-5` after 1200 s with a fitted
half-life of `406.6 s` and monotone fraction `1.0`. That horizon is `2.95` half-lives,
and the norm is still decaying; a single-exponential extrapolation would need roughly
another `2.5` half-lives to approach `1e-6`. The correct statement is "slowly
decaying, not equilibrated", not "converged to neutral". The final means
(`A=4.17e-5`, `M=0.1760`, `D=0.0630`, `B=0.1506`, `S=0.5`) show that activation has
nearly vanished while memory, depth and baseline are still far from zero; the slow
norm is dominated by those persistent fields.

**Perturbation decay (H3): passed.** A uniform `+1e-4` activation gap decays to
`1.27e-8`, a ratio of `1.27e-4`. The perturbation arm's change norm tracks the
canonical arm almost exactly, so the perturbation is absorbed rather than amplified.

**Sustained input (H2, H4): no fixed point.** The canonical sustained arm has final
change norm `5.473e-3` with 99 non-monotone steps out of 400 (`monotone fraction
0.752`). The long sustained arm has final norm `8.301e-3` with 1199 non-monotone
steps out of 4800 (fraction `0.750`) and a fitted rate of `−3.76e-4 s⁻¹` (the
regression slope is positive over the window). The trajectory is bounded, but it is
not settling: memory rises, depth falls, and activation spikes at each 20-tick input.
The family cannot distinguish a genuine limit cycle from a very slow transient or a
multi-mode forced response. It can only exclude divergence over the observed 1200 s.

**Horizon distinction.** A flat-looking late trajectory is not treated as an
equilibrium. Both zero-input arms still have measurable change at their final step,
and the long-relax fit has a finite half-life. No equilibrium value is reported from
these runs.

## I. Replication and determinism

Canonical, perturbation and sustained arms have three byte-identical replicates.
The two long arms are single runs. Replicate agreement is determinism, not independent
evidence of stability. The perturbation comparison uses aligned steps and cells from
the canonical and perturbation trajectories; both have the same schedule hash and
differ only in the initial-state hash.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Zero-input change norm decreases monotonically | 1.0 | **PASS** |  |
| 2 | Zero-input fixed point reached within the horizon | (0.0, 5.299958767327739e-05) | **INCONCLUSIVE** | INCONCLUSIVE |
| 3 | Small perturbations decay around the fixed point | 0.00012701346094699166 | **PASS** |  |
| 4 | No divergence or limit cycle under sustained input | (0.005473233651623093, 0.005473233651623093) | **INCONCLUSIVE** | INCONCLUSIVE |

Criterion 2 is `INCONCLUSIVE` because neither horizon reaches the `1e-6` floor.
Criterion 4 is `INCONCLUSIVE` because the driven arm is bounded but not classified as
a fixed point or a limit cycle.

## K. Failure and limitation analysis

- No fixed point is reached within either zero-input horizon. The fitted half-life
  (`406.6 s`) is longer than the canonical horizon (`100 s`) and comparable to the long
  horizon (`1200 s`).
- The sustained arm is forced every 20 ticks; it is not a constant continuous input.
  A true constant forcing arm would be needed to test the fixed-point hypothesis
  cleanly.
- The long sustained arm continues to drift; no limit-cycle discrimination (period,
  amplitude stability) was performed.
- The perturbation is a uniform `1e-4` activation shift only; other state directions
  are not perturbed.
- No production equation or default was changed.

Classification: **INCONCLUSIVE**. The monotone-decay and perturbation criteria pass;
the fixed-point and no-limit-cycle criteria are not established.

## L. Scientific verdict

**Verdict: CONDITIONAL_RESULT / INCONCLUSIVE.**

Zero-input change norms decrease monotonically and a small activation perturbation
decays by four orders of magnitude, so the local contraction evidence is strong. But
no zero-input fixed point is reached within 100 s or 1200 s, and the sustained arm is
a bounded forced response that neither settles nor is classified as a limit cycle.
The family therefore supports local perturbation decay, not global convergence or a
located equilibrium.

## M. Remaining questions

1. Run a truly constant continuous input, not a 20-tick impulse train, to test the
   fixed-point hypothesis.
2. Extend zero-input relaxation to several half-lives (hours) and fit multi-exponential
   modes.
3. Perturb each state direction (M, D, B separately) to map local stability.
4. Perform a limit-cycle analysis (period, amplitude, return map) on the sustained arm.
5. Is the slow mode dominated by M, D or B? A state-space decomposition is needed.
