# Protocol B — Four-Generation Substrate Inheritance

**Status:** `DESIGN PROPOSAL` frozen for Stage 3/7. **Not executed.** No Stage 3 trajectory,
training, or production modification has been performed.

**Question:** Does preserving UTD substrate across successive agent generations produce greater
total return than resetting the substrate between generations?

**Governing role:** This is the primary comparative economic experiment under Addendum v1.1.
It is deliberately separated from Protocol A (single-cell physical/economic attribution). A
positive Protocol A result does not establish turnover inheritance advantage, and a positive
Protocol B result does not by itself establish single-cell receiver attribution or deployable
discovery.

**Evidence labels:** `VERIFIED FROM SOURCE` for production mechanics; `INDEPENDENT REPRODUCTION`
for Stage 2 turnover reconciliation; `DESIGN PROPOSAL` for the frozen protocol; `NOT TESTED` for
every Protocol B outcome.

---

## 1. Design summary

- **Generations:** 4 successive generations, **400 steps each** (total 1600 steps).
- **Arms:** `INHERITANCE` (substrate fields persist across handovers) vs `RESET` (substrate
  fields reset at handover). Everything else is matched.
- **Handover state:** exact specification in `TURNOVER_HANDOVER_STATE_SPEC.md` and
  `manifests/protocol_B_four_generation_inheritance.json`; implemented by
  `scripts/turnover_handover.py`.
- **Only treatment difference:** the substrate grid at handover (`G_g` preserved vs `G_blank`).
  Resource field, agent positions, spawn/park, step budget, reward accounting, RNG treatment,
  and controller are identical in both arms.
- **Primary resource treatment:** **preserve resource in both arms** (no resource reset in
  either arm). An alternative matched resource reset in both arms is pre-registered as a
  sensitivity condition only; it is never applied to one arm alone. (Stage 2 reconciliation
  showed matched resource reset reproduces the supplied 176.0 reset reference, while matched
  resource preserve gives reset 140.927; both are matched treatments. Protocol B primary uses
  preserve to isolate substrate persistence from resource reset.)
- **No production change:** wrappers only; production environment, reward, substrate, and
  protected artifacts remain untouched.

---

## 2. Frozen configurations

Eight configurations are frozen in `manifests/protocol_B_four_generation_inheritance.json`.
They reuse the coordinate/resource structure of Protocol A but all use `D=400` for the primary
turnover comparison; the dwell sweep (`D=300, 500`) is secondary.

| ID | Target | Spawn start | Dist | Primary D | Gen steps × gens | Resource condition | Park |
|---|---|---:|---:|---:|---|---|---|
| B1 | (16,16) | (19,16) | 3 | 400 | 400 × 4 | standard | (16,4) |
| B2 | (12,13) | (15,13) | 3 | 400 | 400 × 4 | standard | (24,13) |
| B3 | (20,14) | (20,17) | 3 | 400 | 400 × 4 | standard | (8,14) |
| B4 | (13,20) | (16,20) | 3 | 400 | 400 × 4 | standard | (13,8) |
| B5 | (19,19) | (19,16) | 3 | 400 | 400 × 4 | target_zero | (19,31) |
| B6 | (16,20) | (22,20) | 6 | 400 | 400 × 4 | standard | (4,20) |
| B7 | (12,20) | (12,14) | 6 | 400 | 400 × 4 | standard | (24,20) |
| B8 | (20,19) | (20,13) | 6 | 400 | 400 × 4 | standard | (8,19) |

- `target_zero` means target initial resource 0.0, all other cells 100.0, applied identically
  in both arms and all generations.
- `park` is Manhattan distance 12 from target; expired agent is parked there and forced REST.
- Unit of analysis for confirmatory inference is the independent matched configuration/seed
  pair (configuration `B1..B8`; for stochastic policies, each independent training seed paired
  across arms). Steps and agents within a generation are not independent units.

---

## 3. Registered scripted controller

The same controller runs in both arms. The primary controller `T1` is a mechanistic scripted
controller with target coordinates (not a deployable-policy claim); secondary `T2` is the
deployable local M reader.

### 3.1 Generation 0 (builder)

- Active agent starts at target, `HARVEST` for 400 steps.
- Expired placeholder agent is parked at `park` and forced REST.

### 3.2 Generations 1–3 (`T1`)

At the start of each generation, the active agent spawns at the registered start in both arms:

1. If target satisfies `A < 0.01 ∧ M > 0.1` (eligible trace), follow the deterministic
   Manhattan shortest path (axis-first) from start to target, then `REST` for the remainder.
2. Else if `M > 0.1` at target (trace present but activation still high), `HARVEST` at start
   while waiting until the target becomes eligible, then follow the route to target and `REST`
   for the remainder.
3. Else (no usable trace), follow the route to target and `HARVEST` every step for the rest of
   the generation.

All movement uses production collision resolution. The expired agent is parked at `park` and
forced REST; it cannot collide with or deposit near target.

### 3.3 Secondary deployable controller (`T2`)

`T2` uses only the five-cell local observation block (no target coordinates): if observed M
block max `< 1e-3`, `HARVEST` in place; otherwise ascend the observed M gradient, latch at a
local maximum, then `REST`. This tests whether a deployable reader can realize turnover
inheritance. It is reported separately and does not replace the primary `T1` mechanistic
comparison.

---

## 4. Handover state and matching

The exact handover table, formal transition, and tests are in
`TURNOVER_HANDOVER_STATE_SPEC.md`. Summary:

| Component | Inheritance | Reset |
|---|---|---|
| All 13 substrate fields (`A,M,D,B,S`, transport, externalInput, timers, burst, exposures, extent) | Preserve | Reset to blank production grid |
| Resource field | Same treatment both arms (primary: preserve) | Same treatment |
| Active/parked positions and spawn | Matched | Matched |
| Agent controller state | Same treatment; fresh generation controller initialized identically | Same treatment |
| Generation budget | 400 steps | 400 steps |
| Reward accounting | Continuous across generations | Continuous across generations |
| RNG state | Matched protocol (seed inert under IC-0) | Matched protocol |
| Step counter / `last_records` | Reset to 0 / cleared at generation start in both arms | Same |

Only the substrate grid differs between arms after handover. Validation tests
(`results/validation_results.json`) confirm inheritance preserves all 13 fields, reset yields
the blank production state, resource/positions/step counters match, and reward accounting is
identical apart from negligible inherited far-field floating-point tails (~1e-16).

---

## 5. Primary turnover estimand

For configuration/seed unit `u`:

```
W_inherit(u) = sum_{g=1}^{4} sum_{i in active generation agents} R_{i,g}(u, INHERITANCE)
W_reset(u)   = sum_{g=1}^{4} sum_{i in active generation agents} R_{i,g}(u, RESET)
ΔW_inherit(u) = W_inherit(u) - W_reset(u)
```

where `R_{i,g}` is the production reward of the active generation agent in generation `g`,
including survival, harvest, degradation, and recovery. The parked placeholder agent is forced
REST; its reward is recorded separately and excluded from the primary `W` because it is an
inert placeholder, not a generation agent. An all-agent total including parked survival is
also reported; it adds the same constant in both arms.

Report for every unit and aggregate:

- Absolute joint-return difference `ΔW_inherit`.
- Relative difference `ΔW_inherit / W_reset` (and relative to `W_inherit` if `W_reset=0`, flagged).
- Per-generation returns for both arms.
- Per-agent-slot returns (active vs parked) and per-generation agent returns.
- Recovery and harvest decomposition per generation and total.
- Substrate state at every handover (target `A,M,D,B,S`, radial profile, eligibility).
- Uncertainty intervals across the 8 independent configuration units (and across training
  seeds for learned policies).
- All unsuccessful/invalid configurations; no silent dropping.

Confirmatory test: exact paired sign-flip permutation test on `{ΔW_inherit(u)}` across the 8
frozen configurations (one-sided upper tail, α=0.05; minimum p = 1/256). Gate B/C and other
primaries are handled by fixed-sequence gatekeeping (see `GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md`).

---

## 6. Experiment D joint-welfare estimand and regime matrix

The integrated Experiment D estimand is:

```
ΔW = W_transfer - W_best_feasible_independent
```

where `W_best_feasible_independent` is the best pre-registered feasible independent baseline
under **equivalent resources, action opportunities, time, movement capability, horizon, and
environmental constraints**. The independent baseline must not be artificially weakened.

Pre-registered regime matrix (all run with matched independent baselines):

| Regime | Manipulation | Transfer arm | Best feasible independent baseline |
|---|---|---|---|
| `R1_short_horizon` | Receiver horizon 200 or 400 steps | One-way transfer with receiver horizon 200/400 | Same resources/horizon/actions; no transfer: harvest-in-place, self-build, or two independent self-conditioners, whichever is feasible and best |
| `R2_late_arrival` | Receiver released 200–300 steps after sender departure (aged trace) | Transfer with delayed receiver release | Same release delay, resources, and action opportunities; no transfer |
| `R3_heterogeneous_capability` | Asymmetric horizon/capability (pre-registered: receiver 400-step horizon, sender 800-step; or wrapper-level action mask) | Transfer under the asymmetric capability | Same asymmetry applied to independent agents; no transfer |
| `R4_site_constrained` | Target initial resource 0.0 or single-site availability | Transfer under resource constraint | Same constrained resource condition; no transfer |

Rules:

- A constrained transfer condition is compared only with an equivalently constrained
  independent condition.
- All feasible independent baselines are run; the best feasible one is chosen by the frozen
  pre-registered rule (maximum total return over the feasible set), not by weakening a single
  baseline.
- `ΔW` is reported per regime and per configuration; negative or zero `ΔW` is a valid result.
- Long-lived shared 800-step transfer is retained as an expected-negative control, not the
  primary economic regime.

---

## 7. Matched scalar-pheromone comparison

Protocol B includes matched scalar-pheromone arms using the calibrated scalar field in
`SCALAR_STIGMERGY_BASELINE_SPEC.md` (`delta=0.0044977526`, `d=0.0006723947`,
`decay=0.9998`, sender-only calibrated; no receiver leakage):

- Same 4 generations × 400 steps, same handover state matching, same resource treatment, same
  controller `T1`/`T2`, same observation access, same reward and budgets.
- Scalar `P` is deposited on `HARVEST`, diffuses four-neighbour, decays, and is reset to zero in
  the scalar-reset arm; UTD inheritance/reset arms are unchanged.
- Report `W_inherit`, `ΔW_inherit`, per-generation returns, receiver return, discovery, and
  sender cost for UTD vs scalar.
- **UTD advantage over conventional stigmergy is `HYPOTHESIS` and `NOT TESTED`** until these
  arms are executed. The scalar baseline is not tuned against UTD receiver outcomes.

---

## 8. Relationship to Stage 2 turnover reproduction

Stage 2 (`STAGE2_ECONOMIC_REPRODUCTION_REPORT.md`) independently reproduced the supplied
turnover reference under a specific scripted setup: generation 0 harvests 400 steps at target;
later generations start at target and follow a state-dependent script; matched resource reset
in both arms gives inheritance 266.093 vs reset 175.982; matched resource preserve gives reset
140.927. Those numbers are `INDEPENDENT REPRODUCTION`, not original-script reproduction.

Protocol B is a new frozen design with registered spawn distance 3/6 and primary resource
preserve; it is **not** a claim that Stage 2's exact 266.3/176.0 numbers will be reproduced.
Stage 2 is used only to motivate the experiment and to document resource-treatment sensitivity.

---

## 9. Execution constraints

- Protocol B is not executed by this task; no training or Stage 3 run is started.
- Any implementation must be separately tested against the production environment before
  execution, including handover matching, reset-only-substrate difference, resource/reward
  accounting identity, and no privileged observation leakage.
- All artifacts remain under `comprehensive_resolution/`; production and protected Stage2b-D
  paths are untouched.
