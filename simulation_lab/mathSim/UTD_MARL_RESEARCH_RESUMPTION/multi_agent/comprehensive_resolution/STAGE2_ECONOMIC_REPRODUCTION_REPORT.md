# Stage 2 — Economic Reproduction Report

**Date:** 2026-12-23
**Branch:** `defect-correction-baseline`
**HEAD:** `7faec68b27d06ac9004bdcd6a55afda2580d30da`
**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`

**Evidence classification of this report:** `INDEPENDENT REPRODUCTION` of supplied reference
figures, using the production 32×32 environment. It is **not** `REPRODUCED FROM ORIGINAL
SCRIPT`; the original scripts were not found.

---

## 1. Original-script availability

Searched:

- The full repository tree for `econ1.py`, `econ2.py`, `econ3.py`, `econ4.py`, `gen_vt.py`
  and close variants.
- Git history on all local/remote branches (`git log --all --full-history --name-only`,
  including `defect-correction-baseline`, `main`, `origin/*`).
- Supplied/available locations under `/tmp/opencode` and `/home/lenovo` (limited depth).
- Distinctive reported numeric strings (e.g. `168.8`, `124.9`, `266.3`, `56.6`) across the
  repository.

**Result:** none of the original economic audit scripts or their raw outputs are present.
Therefore all numerical results below are **INDEPENDENT REPRODUCTION**, not reproduction of
the missing original scripts. The missing scripts remain classified as **UNAVAILABLE**.

No production source, reward, substrate, protected Stage2b-D artifact, or prior report was
modified.

---

## 2. Reproduction environment

- Production environment: `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_env.py`,
  `make_ma_env("A", seed=0)`.
- Substrate backend: frozen accelerated backend (`AccelGrid`), activated through
  `stagec_backend.activate("accelerated")`; SHA-256 pin verified at activation:
  `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13`.
- Threads pinned to 1 (`limit_threads(1)`, `torch.set_num_threads(1)`).
- Production parameters verified from source and runtime:
  - grid `32 × 32`, 2 agents, blank substrate IC-0;
  - `harvest_yield = 0.1`, `impulse_magnitude = 0.12`, `resource_regen_rate = 0.02`;
  - `initial_resource = 100.0`;
  - reward: `+0.01` survival, `+1.0·yield` harvest (`yield = min(0.1, resource)`),
    `-0.5·max(0, ΔD)`, `+0.3·M` when `A < 0.01 ∧ M > 0.1`.
- No reward coefficient, substrate equation, or production file was changed for the
  primary reproduction. Recovery-coefficient sensitivity (§4.6) is an analytic rescaling of
  the production-`k=0.3` decomposition, not an altered production reward.
- Scripts:
  - `scripts/stage2_reproduction.py`
  - `results/stage2_reproduction_results.json`
- Validation: `scripts/validate_stage2_and_design.py` → `results/validation_results.json`
  (`ALL_PASS = true`).

---

## 3. Parameters, initial conditions and strategy definitions

All cases start from blank substrate IC-0 (`A=M=D=B=0`, `S=0.5`, `resource=100` everywhere).
Target cell is `(16,16)` unless stated. The environment is deterministic; seeds are inert for
these scripted IC-0 trajectories. Results are single exact trajectories, not multi-seed
estimates.

- **Lone frontier:** agent 0 harvests at `(16,16)` for `T_h` steps, then RESTs; total 800
  steps. Agent 1 is parked at `(31,31)` REST.
- **Vacated concentrated trace:** sender harvests `D` steps at `(16,16)`, moves east 8 steps
  to `(24,16)`, then RESTs. `t_ready` is the first step after `D` where target satisfies
  `A < 0.01 ∧ M > 0.1`. Receiver is then placed on the target and RESTs for 800 steps.
  This is the supplied audit's pre-positioned receiver assumption (no travel).
- **Spread trace:** sender harvests 100 steps on each of five cells, then leaves 8 moves
  east. Because the original five-cell geometry/order is not specified in the supplied
  audit, five candidate geometries were tested; all results are reported.
- **Joint independent:** actual two-agent production simulation: both agents harvest 500
  steps at separate cells `(8,16)` and `(24,16)`, then REST 300 steps. The analytical sum
  `2 × lone best` is reported separately and never labelled as a simulation.
- **Joint one-way transfer:** sender harvests `D` at target, moves 8 east, then harvests at
  the park cell for the rest of the 800-step episode. Receiver harvests at `(31,31)` until
  `t_ready`, then is placed on the target and RESTs for the remainder. This is an actual
  two-agent simulation **with a teleport-on-ready assumption**; travel/collision costs are
  not included in Stage 2.
- **Turnover:** 4 generations × 400 steps, one trace site `(16,16)`. Generation 0 harvests
  400 steps. Later generations follow the same state-dependent scripted rule in both arms:
  eligible trace → REST at target; M > 0.1 but not eligible → harvest at a distant cell until
  eligible, then move to target and REST; no usable M → harvest at target. Reset arm replaces
  the entire substrate grid with the blank production grid at handover. Primary reference
  reconciliation uses matched resource reset in **both** arms; a matched resource-preserve
  variant is also reported.

---

## 4. Reference versus reproduced values

### 4.1 Lone-agent frontier (800 steps)

| `T_h` | Reference total | Reproduced total | Abs. diff | Reproduced recovery | Final M |
|---:|---:|---:|---:|---:|---:|
| 0 | 8.0 | 8.000 | 0.000 | 0.000 | 0.000 |
| 100 | 30.1 | 30.143 | 0.043 | 12.148 | 0.080 |
| 200 | 77.4 | 77.397 | 0.003 | 49.401 | 0.256 |
| 300 | 107.4 | 107.397 | 0.003 | 69.402 | 0.470 |
| 400 | 123.5 | 123.496 | 0.004 | 75.500 | 0.704 |
| 500 | **124.9** | **124.864** | 0.036 | 66.868 | 0.948 |
| 600 | 112.0 | 111.974 | 0.026 | 43.979 | 1.192 |
| 700 | 86.2 | 86.197 | 0.003 | 8.202 | 1.431 |
| 800 | **88.0** | **87.995** | 0.005 | 0.000 | 1.625 |

**Result:** reproduced to rounding precision (all discrepancies ≤ 0.05).

### 4.2 Vacated concentrated single-cell trace (receiver 800 steps from `t_ready`)

| `D` | Reference `t_ready` | Reproduced `t_ready` | Ref M at ready | Reproduced M | Ref receiver total | Reproduced total | Abs. diff |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 200 | 283 | 283 | 0.39 | 0.3893 | 76.8 | 76.751 | 0.049 |
| 300 | 385 | 385 | 0.65 | 0.6523 | 124.0 | 124.036 | 0.036 |
| 400 | 485 | 485 | 0.90 | 0.8957 | **168.8** | **168.748** | 0.052 |
| 500 | 584 | 584 | 1.11 | 1.1098 | 209.1 | 209.112 | 0.012 |
| 600 | 683 | 683 | 1.29 | 1.2929 | 244.6 | 244.634 | 0.034 |
| 800 | 880 | 880 | 1.58 | 1.5773 | 302.3 | 302.323 | 0.023 |

**Result:** exact `t_ready` sequence and receiver totals to rounding precision. At D=400 the
receiver decomposition is survival `8.000`, recovery `160.748`, harvest `0.000`,
degradation `0.000`.

### 4.3 Spread trace

The supplied audit states: five neighbouring cells, 100 harvest steps each, best patch cell
M ≈ 0.12–0.15, receiver resting from `t=578` earns **56.6**. The geometry and harvest order
are not specified. Five independent candidate geometries were run:

| Geometry | `t_ready` | Best cell | M at ready | Receiver total | Recovery | Below harvest-only 88? |
|---|---:|---|---:|---:|---:|---|
| `line_5` | 513 | (15,16) | 0.2319 | 51.669 | 43.669 | yes |
| `plus_center_last` | 579 | (15,16) | 0.2352 | 52.245 | 44.245 | yes |
| `plus_center_second` | 552 | (15,16) | 0.2645 | 57.015 | 49.015 | yes |
| `block_2x2_plus1` | 525 | (15,15) | 0.1638 | 40.662 | 32.662 | yes |
| `checker` | 517 | (15,15) | 0.1143 | 14.062 | 6.062 | yes |

**Result:** qualitative finding reproduced: all spread geometries stay below harvest-only
88.0. The exact reference 56.6 and `t=578` are **not exactly reproduced** because the
supplied five-cell geometry/order is unspecified; `plus_center_second` gives 57.015 and
`plus_center_last` gives `t_ready=579`. This discrepancy is explicitly explained by the
missing geometry, not silently approximated. The M range 0.12–0.15 was obtained only by the
checker geometry (M=0.1143), whose receiver return is much lower; other adjacent geometries
yield M≈0.16–0.26. The supplied audit's exact geometry therefore remains unverified.

### 4.4 Joint welfare

**Actual two-agent simulation, independent self-conditioning:**

| Arrangement | Reproduced joint total | Reference |
|---|---:|---:|
| Both agents harvest 500 then REST 300 at separate cells (actual sim) | 249.727 | 249.7 |
| Analytical sum `2 × lone best` (not a simulation) | 249.727 | 249.7 |

**Actual two-agent simulation, one-way transfer (teleport-on-ready; no travel/collision):**

| `D` | Ref sender | Rep sender | Ref receiver | Rep receiver | Ref joint | Rep joint | Abs. diff |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 300 | 87.2 | 87.191 | 115.7 | 115.702 | 202.9 | 202.893 | 0.007 |
| 400 | 87.2 | 87.191 | 131.7 | 131.727 | 218.9 | 218.918 | 0.018 |
| 500 | 87.2 | 87.191 | 132.9 | 132.930 | 220.1 | 220.121 | 0.021 |

**Result:** reproduced to rounding precision. The supplied audit's joint rows were reported
as analytical combinations; here they are reproduced in an actual two-agent production-env
simulation under the no-travel teleport assumption. The transfer total is still 12–19% below
two independent self-conditioning agents (249.7), matching the supplied Finding 3.

### 4.5 Receiver horizon sweep (partner trace = vacated D=400)

| `L` | Ref harvest-only | Rep harvest-only | Ref partner | Rep partner | Abs. diff |
|---:|---:|---:|---:|---:|---:|
| 100 | 11.0 | 10.996 | 26.9 | 26.875 | 0.025 |
| 200 | 22.0 | 21.996 | 51.9 | 51.847 | 0.053 |
| 300 | 33.0 | 32.996 | 75.1 | 75.046 | 0.054 |
| 400 | 44.0 | 43.996 | 96.6 | 96.603 | 0.003 |
| 600 | 66.0 | 65.995 | 135.3 | 135.273 | 0.027 |

**Lone best at L=600:** reference `77.1` at `T_h=375`. Independent coarse sweep:
`T_h=350 → 77.347`, `T_h=375 → 77.095`, `T_h=400 → 75.854`. The reproduced value at the
reference `T_h=375` is 77.095; the coarse-grid maximum is 77.347 at `T_h=350` (0.25 above
the reference best, <0.4%). The reference's exact `T_h` grid was not supplied.

**L=400 self-build check:** sweep over `T_h ∈ {0,100,200,300,400}` gives maximum 43.996 at
`T_h=400` (harvest-only). Consistent with "self-building does not pay at L≤400".

### 4.6 Recovery-coefficient sensitivity

Computed analytically from the production-`k=0.3` decomposition:
`total(k) = total(0.3) + (k/0.3 − 1)·recovery(0.3)`.

| `k` | Ref lone best | Rep lone best | Ref partner D400 | Rep partner D400 | Ref partner D300 | Rep partner D300 | Rep spread (primary geometry) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.3 | 124.9 | 124.864 | 168.8 | 168.748 | 124.0 | 124.036 | 57.015 |
| 0.5 | 173.8 | 173.829 | 275.9 | 275.913 | 201.4 | 201.393 | 89.692 |
| 1.0 | 299.7 | 299.663 | 543.8 | 543.827 | 394.8 | 394.787 | 171.384 |
| 2.0 | 551.3 | 551.331 | 1079.7 | 1079.653 | 781.6 | 781.573 | 334.768 |

**Result:** lone and concentrated-partner columns reproduced to rounding precision. The
spread column uses `plus_center_second`; reference values (56.6/89.1/170.1/332.2) are close
but not exact for the same missing-geometry reason. Raising `k` lifts spread patches near
break-even around `k≈0.5` but scales lone self-conditioning equally; it does not create
transfer surplus by itself.

### 4.7 Turnover reference (4 generations × 400 steps)

Primary reproduction (matched resource reset at handover in both arms):

| Generation | Ref inheritance | Rep inheritance | Ref reset | Rep reset |
|---:|---:|---:|---:|---:|
| 0 | 44.0 | 43.996 | 44.0 | 43.996 |
| 1 | 87.9 | 87.727 | 44.0 | 43.996 |
| 2 | 76.7 | 76.723 | 44.0 | 43.996 |
| 3 | 57.6 | 57.648 | 44.0 | 43.996 |
| **Total** | **266.3** | **266.093** | **176.0** | **175.982** |

Differences: inheritance total −0.207 (−0.08%); generation 1 −0.173; reset total −0.018.
The small gen-1 discrepancy is consistent with unspecified exact timing of the
eligibility check/teleport in the original script; gens 2–3 match to rounding precision.

**Matched resource-preserve variant (both arms preserve resource):** inheritance total
266.093 (unchanged; later generations rest, no harvest); reset total **140.927** because
repeated harvesting at one site depletes the resource field. This is an important design
finding: the reference 176.0 requires either matched resource reset or fresh harvest sites.
Protocol B must freeze the resource treatment explicitly (see `TURNOVER_HANDOVER_STATE_SPEC.md`).

---

## 5. Reward decomposition

All reproduced decompositions are stored per case in
`results/stage2_reproduction_results.json`. Key D=400 decompositions:

- Lone `T_h=500`: total 124.864 = survival 8.000 + harvest 50.000 + recovery 66.868 +
  degradation −0.0045.
- Vacated D=400 receiver: total 168.748 = survival 8.000 + recovery 160.748 + harvest 0 +
  degradation 0.
- Transfer D=400: sender 87.191 (harvest 79.2, survival 8.0, degradation ~−0.009);
  receiver 131.727 (survival 8.0, harvest 48.5, recovery 75.232); joint 218.918.
- Turnover inheritance: gen totals [43.996, 87.727, 76.723, 57.648]; later-generation
  returns are dominated by recovery; gen 1 also has harvest income from the waiting cell.

---

## 6. Movement and collision inclusion

- Lone, horizon harvest-only, and turnover later-generation rest: no travel.
- Vacated concentrated: sender performs 8 real movement steps; receiver is pre-positioned
  on the target at `t_ready` (supplied audit's stated assumption). No collision between
  sender and receiver because sender is 8 cells away.
- Joint transfer: sender performs 8 real moves; receiver harvests at a distant cell and is
  teleported to the target at `t_ready` (no travel, no collision).
- Joint independent: both agents act simultaneously at separated cells; no collision.
- Spread: sender moves between five cells and leaves 8 moves; receiver is placed on the
  chosen patch cell at `t_ready`.
- **No Stage 2 case tests receiver travel to the trace under the real collision rule.**
  That is Protocol A's job (Stage 3), and is the reason Gate A is not passed by Stage 2.

---

## 7. Whether sender and receiver were simulated together

- Vacated trace: sender build/departure and receiver exploitation are in the same
  production env episode (receiver pinned at far cell until ready).
- Joint transfer: sender and receiver are simulated together in the production env, with the
  teleport-on-ready assumption.
- Joint independent: two agents simulated together.
- Turnover: one active agent per generation with the expired agent parked far and forced
  REST; substrate persists or resets at handover.
- Spread: sender build and receiver rest are in the same env episode.

---

## 8. Determinism and seeds

The substrate and scripted action sequences are deterministic; the environment RNG seed is
inert for IC-0. Each number is one exact trajectory, not an estimate. Validation and
protocol statistics therefore treat the **configuration** (target/start/geometry), not the
seed, as the scripted experimental unit (Addendum A6).

---

## 9. Limitations and unresolved discrepancies

1. **Original scripts unavailable:** results are independent reproduction, not
   `REPRODUCED FROM ORIGINAL SCRIPT`; original provenance remains unavailable.
2. **Spread geometry unspecified:** exact 56.6 / `t=578` / M≈0.12–0.15 not exactly matched;
   multiple candidate geometries tested and all stay below harvest-only 88.0.
3. **Turnover gen-1 87.727 vs 87.9:** small timing/teleport discrepancy; total 266.093 vs
   266.3. Resource treatment ambiguity resolved by reporting both matched-reset (176.0) and
   matched-preserve (140.9) variants.
4. **L600 best:** coarse sweep finds 77.347 at T_h=350 vs reference 77.1 at 375; at 375 we
   reproduce 77.095.
5. **No travel/collision in Stage 2 receiver exploitation:** all Stage 2 receiver windows
   assume arrival at the trace at eligibility. Protocol A removes this assumption.
6. **Analytical vs simulated:** the analytical `2 × lone` sum is labelled separately; the
   joint values reported above come from an actual two-agent simulation (with teleport).

---

## 10. Stage 2 conclusion

Every supplied reference result is either reproduced to rounding precision or its
discrepancy is explicitly explained:

- **Exact/rounding-precision reproduction:** lone frontier, vacated concentrated trace
  (all D, t_ready and M), joint independent and transfer totals, horizon partner sweep,
  k-sensitivity lone/partner columns, turnover reset/inheritance totals under matched
  resource reset.
- **Explained discrepancy:** spread trace exact geometry/order missing; turnover gen-1 small
  timing difference; L600 coarse-grid optimum difference.

**Stage 2 status: PASS (independent reproduction; original scripts unavailable).**
