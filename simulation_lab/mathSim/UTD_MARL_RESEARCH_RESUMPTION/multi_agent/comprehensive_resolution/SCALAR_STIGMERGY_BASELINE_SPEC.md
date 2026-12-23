# Matched Scalar-Stigmergy Baseline Specification

**Status:** `DESIGN PROPOSAL` with an `INDEPENDENT REPRODUCTION` sender-only calibration
already performed. The scalar baseline has **not** been executed against any receiver policy
or receiver outcome.

**Purpose:** provide a fair conventional stigmergy baseline for testing whether UTD's
multi-field substrate confers an economic, discovery, or learned-policy advantage over a
conventional single scalar pheromone channel.

**Evidence labels used in this document:**

- `VERIFIED FROM SOURCE` — production environment/reward/observation facts.
- `INDEPENDENT REPRODUCTION` — sender-only profile and scalar fit produced in this workstream.
- `DESIGN PROPOSAL` — frozen calibration objective, matching rules, stopping criteria.
- `HYPOTHESIS` — UTD-vs-scalar advantage, not tested here.
- `NOT TESTED` — any receiver comparison, discovery comparison, or learned-policy comparison.

---

## 1. Scalar field definition

One scalar field `P(x,y)`, defined on the production 32×32 grid, initialised to zero at
episode start (IC-0 analogue). The update per environment step is:

```
P_next = decay * ((1 - 4d) * P + d * (P_N + P_S + P_E + P_W))
P_next[target] += delta    if the active agent chooses HARVEST
```

Boundary rule: out-of-bounds neighbours contribute zero (same zero-padding convention as the
production 5-cell observation boundary). `HARVEST` deposits `delta` regardless of yield, matching
the production UTD deposition rule (deposition is unconditional on harvest yield). Movement and
REST deposit nothing. The scalar field does not diffuse or interact with A, M, D, B, S, resource,
or reward; it is a separate matched channel.

The scalar field is not a replacement for the production substrate. It is an isolated wrapper
channel used only in the comparative baseline arms.

---

## 2. Frozen parameters and calibration result

Candidate starting values were supplied as design values, not immutable facts:

- `delta` (deposition magnitude): initial guess `0.0035`
- `d` (four-neighbour diffusion coefficient): initial guess `0.002`
- `decay`: candidate `0.9998`

**Calibration was performed on sender-only data only.** No receiver action, receiver reward,
or receiver performance result entered the objective. Source: `scripts/scalar_pheromone_calibration.py`;
output: `results/scalar_pheromone_calibration.json` (`INDEPENDENT REPRODUCTION`).

Target profile: the production UTD `M` field of the vacated D=400 single-cell trace at the first
recovery-eligible step (`A < 0.01 ∧ M > 0.1`, `t_ready = 485`) from the sender-only schedule
(HARVEST 400 steps at `(16,16)`, move east 8 steps, then REST). Fit region: all cells within
Manhattan radius 6 of `(16,16)` (85 cells). Objective: unweighted least squares on raw `M`.

Fitted values (`INDEPENDENT REPRODUCTION`):

| Parameter | Fitted value |
|---|---:|
| `delta` | `0.004497752612825716` |
| `d` | `0.0006723946508132617` |
| `decay` | `0.9998` (fixed candidate) |

Fit quality:

| Metric | Value |
|---|---:|
| RMSE (radius 6) | `0.0049386644` |
| R² (radius 6) | `0.9975739501` |
| Pearson r | `0.9988277040` |
| Max absolute residual | `0.0196902301` |
| Optimizer success | `true` |

Radial means (Manhattan radius; `n` cells):

| r | n | UTD `M` mean | Scalar `P` mean |
|---:|---:|---:|---:|
| 0 | 1 | `0.8957233` | `0.8926166` |
| 1 | 4 | `0.1394288` | `0.1486560` |
| 2 | 8 | `0.0350254` | `0.0221422` |
| 3 | 12 | `0.0034395` | `0.0025913` |
| 4 | 16 | `7.2739e-05` | `2.5507e-04` |
| 5 | 20 | `1.0353e-06` | `2.1795e-05` |
| 6 | 24 | `1.1934e-08` | `1.6481e-06` |

**Interpretation (`INDEPENDENT REPRODUCTION`):** the scalar field matches the UTD center and
near-field profile well (r ≤ 3) and achieves high R² overall. Beyond radius 3 the scalar tail is
broader than UTD `M` (at r=6, `P` mean is ~138× `M` mean). This is a real mismatch, not hidden.
It cannot be corrected against receiver outcomes; if the experiment requires a stricter tail
match, the correction must be pre-registered as a change to the scalar model (for example an
additional decay or a different observation cutoff) before any receiver run. It must not be
tuned after seeing UTD receiver results.

---

## 3. What "matched" means

The scalar baseline need not reproduce UTD's internal physics. It must provide a fair
conventional stigmergy channel on the following seven dimensions:

| # | Matching dimension | Frozen requirement |
|---:|---|---|
| 1 | Spatial-profile similarity | Sender-only D=400 profile at `t_ready=485` compared over radius 6; RMSE, R², radial means reported. Near-field r≤3 must be close; far-tail difference disclosed. |
| 2 | Persistence similarity | Same decay candidate `0.9998`; sender-only time series at target compared over the wait window. Scalar must be similarly persistent over the 800-step horizon. |
| 3 | Receiver detectability | Same observation block geometry (self + N/S/W/E), same scaling transforms (`RAW` and `LOG`), same noise-free deterministic channel. Detectability is tested on sender-only profiles before receiver outcomes. |
| 4 | Information access | Same five-cell spatial access and same temporal access; scalar observation exposes one channel `P` in place of the five UTD fields. No privileged target, sender position, or global field map. |
| 5 | Deposition opportunity and cost | Deposit only on `HARVEST`, same `delta`-style unconditional deposition (even at zero yield), same action cost and opportunity cost as UTD deposition. No extra action. |
| 6 | Spatial reach | Four-neighbour diffusion and zero-padded boundary; reach governed by fitted `d`. Scalar tail difference at r≥4 explicitly reported. |
| 7 | Training and evaluation budgets | Same horizon, same number of configurations, same observation wrapper budget, same reward function, same seed/configuration unit rules, same evaluation protocol. |

The UTD comparator must use the **same receiver interface budget**: if the scalar arm gets a
single-channel observation block, the UTD arm must not get an unfair extra global map or extra
sensory access. The primary UTD-vs-scalar comparison is therefore a channel-content comparison
under identical access, reward, action, horizon, and training budgets.

---

## 4. Calibration protocol and stopping criteria

Frozen procedure (`DESIGN PROPOSAL`):

1. Generate the sender-only D=400 trace on the production environment (sender only; receiver
   forced REST at a far cell, never used in the objective).
2. Record the UTD `M` field at first recovery-eligible step (`t_ready=485`) and the radial
   profile within radius 6.
3. Fit `(delta, d)` by deterministic least squares with `decay=0.9998` fixed. Initial guesses
   `(0.0035, 0.002)`; bounds `delta ∈ [0,1]`, `d ∈ [0,0.25]`.
4. Stopping rule: accept the fit only if the optimizer converges, R² ≥ 0.95, RMSE ≤ 0.02, and
   the radial ordering at r=0..3 is preserved. No receiver result may be inspected before
   freezing `(delta, d)`.
5. Freeze the accepted scalar parameters in `manifests/scalar_stigmergy_baseline.json` and in
   `results/scalar_pheromone_calibration.json`. Any later change requires a versioned amendment
   and re-calibration from sender-only data.

The current fit satisfies these criteria (`INDEPENDENT REPRODUCTION`): R² = 0.99757,
RMSE = 0.00494, radial ordering preserved. **Stopping criterion met; scalar parameters are
frozen for future comparison.**

---

## 5. Validation tests

Implemented in `scripts/validate_stage2_and_design.py` (`results/validation_results.json`):

| Test | Requirement | Current status |
|---|---|---|
| Sender-only provenance | Calibration input is explicitly sender-only; no receiver actions/rewards in objective | PASS |
| No receiver-performance leakage | Calibration script uses receiver action forced `REST` in sender-only profile; JSON records sender-only source | PASS |
| Fit success and quality | Optimizer success, R² ≥ 0.95, RMSE ≤ 0.02, positive parameters | PASS |
| Boundary rule | Out-of-bounds neighbours contribute zero; scalar boundary consistent with observation boundary | Implemented in `scalar_field`; validated by construction and wrapper boundary test |
| Same observation access | Scalar wrapper must expose same five-cell block and no privileged inputs | `DESIGN PROPOSAL`; wrapper to be implemented with same signature checks as `observation_wrappers.py` before Stage 4 execution |
| Persistence comparison | Sender-only target time series UTD vs scalar over wait window | `NOT TESTED` beyond single-time radial profile; must be run and reported before receiver comparison |

No receiver performance data have entered scalar calibration.

---

## 6. Experimental use and interpretation rules

- The scalar baseline is included in Protocol A (single-cell attribution), Protocol B
  (four-generation inheritance), and the learned-receiver / discovery stages.
- Scalar arms use the **same** sender schedule, receiver start, horizon, resource condition,
  reward, and observation wrapper as the corresponding UTD arms.
- The scalar channel is not assigned biological, cognitive, or semantic meaning. It is a
  conventional single-field stigmergy control.
- **UTD advantage over conventional stigmergy is `HYPOTHESIS` and `NOT TESTED`** until the
  comparative arms are executed. Calibration of the scalar profile alone does not establish
  any advantage.
- If the scalar baseline matches or exceeds UTD on receiver return, discovery, or learned
  retention, that is a valid negative result for the UTD multi-field novelty claim and must be
  reported as such.
