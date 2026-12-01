# Targeted Experiment Designs — Phase 5 (pre-registered)

**Status:** written before any Phase 5 experiment is executed.
**Rule:** criteria in this document are binding. Results are reported against them without
post-hoc relaxation. A family that misses a criterion receives the pre-declared verdict mapping,
not a new criterion.

## 1. Objective

Define, for each targeted family, the exact arms, schedules, observables and acceptance criteria
that will resolve the Phase 4 issue. The designs use only production equations, production
defaults, production input magnitudes and the verified field-dynamics mechanisms. No parameter is
changed except in declared CLASS B arms.

## 2. Scope

Seven families in the mandated execution order:

`F01 → F12 → F14 → F11 → F13 → F05 → F04`.

All arms use the Phase 5 runner (`phase5-runner-v1`), a 5-tick integration cadence, dt = 0.25 s,
and the frozen production contract. No arm executes region refresh, paths, actuators, live events
or world mutation.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30 entries) |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Integration dt | 0.25 s |
| Integration cadence | every 5 ticks |
| Runner | `phase5-runner-v1` |
| Configs | `phase5/configs/<FAMILY>/` |
| Runs | `phase5/runs/<FAMILY>/<ARM>/rep<n>/` |
| Analysis | `phase5/analysis/<FAMILY>/` |
| Dependency assessment | `phase5/analysis/DEPENDENCY_ASSESSMENT.md` |
| Fidelity matrix | `phase5/architecture_audit/FIDELITY_MATRIX.md` |

## 4. Method

Each family specifies:

- the exact Phase 4 issue and the question restated as a falsifiable statement;
- arms with class, grid, initial state, schedule, horizon and replicate count;
- observables and their source columns;
- binding acceptance criteria;
- the verdict mapping used after execution.

Replicate policy: determinism is established by running the same config in independent JVMs and
comparing trajectory hashes byte-for-byte. Three replicates are used for primary arms, two for
secondary arms, one for long-horizon or control arms where cost is high. A single-run arm is
never described as a determinism result.

## 5. Actual Execution Evidence

Not applicable at pre-registration time. Execution logs will be written to
`phase5/logs/<FAMILY>_<ARM>_rep<n>.log` and hashed into
`phase5/manifests/phase5_run_index.csv`.

## 6. Quantitative Results

Not applicable at pre-registration time. The expected quantities are named per family below.

## 7. Acceptance Criteria

### F01 — stability-gate reachability and the build branch

**Phase 4 issue.** The stability gate never qualified (`NOT_TESTED`), so the `S` build branch was
never exercised. Phase 4 drove only the centre of a 3×3 grid.

**Question.** Can the production stability condition be reached by a legal, non-bursty input
schedule, and once reached, does `S` build monotonically through the production build term?

| Arm | Class | Grid | Initial (A,M,D,B,S) | Schedule | Ticks | Reps |
|---|---|---|---|---|---:|---:|
| `F01_gate_pristine` | CLASS_A | 1×1 | 0,0,0,0,0.5 | `CUSTOM 0.039` every 5 ticks | 48000 | 3 |
| `F01_gate_preelevated` | CLASS_A | 1×1 | 0.10,0.20,0.50,0.10,0.5 | `CUSTOM 0.039` every 5 ticks | 24000 | 2 |
| `F01_gate_symmetric_grid` | CLASS_A | 3×3 | 0.10,0.20,0.50,0.10,0.5 | `CUSTOM 0.039` every 5 ticks, all 9 cells | 24000 | 2 |
| `F01_center_only_grid` | CLASS_A | 3×3 | 0.10,0.20,0.50,0.10,0.5 | `CUSTOM 0.039` every 5 ticks, centre only | 24000 | 2 |
| `F01_gate_burst_blocked` | CLASS_A | 1×1 | 0,0,0,0,0.5 | `CUSTOM 0.080` every 5 ticks | 12000 | 2 |
| `F01_zero_input` | CLASS_A | 1×1 | 0.10,0.20,0.50,0.10,0.5 | none | 12000 | 1 |

Binding criteria:

- **F01-1 Reach.** `F01_gate_pristine` reaches `stability_timer_s ≥ 120.0` and a non-zero
  `stability_gate` on at least one record, with no `initial.timers` line and no CLASS B override.
- **F01-2 Continuity.** On every integration step of the qualifying interval, the recorded values
  satisfy `A ∈ [0.08, 1.0]`, `M ≥ 0.03`, `D ≥ 0.05`, `burst_ewma < 0.04` (recomputed from the
  trajectory, not trusted from the gate column). Continuity must be 100 % of the interval.
- **F01-3 Build.** After qualification, cumulative `s_build > 0` and final `S > 0.5`, with
  `s_impulse_loss = 0` and `s_burst_loss = 0` because `0.039 < 0.060` and `0.039 < 0.040`.
- **F01-4 Monotonicity.** From the first qualifying step to the final step, `S` has zero
  decreases larger than `1e-15` (IEEE round-off allowance).
- **F01-5 Ledger identity.** `max |dS − (s_build + s_recenter − s_impulse_loss − s_burst_loss)| ≤ 1e-12`.
- **F01-6 Negative controls.** `F01_gate_burst_blocked` never reaches `stability_timer_s ≥ 120.0`
  (burst condition fails on ≥ 99 % of steps), and `F01_zero_input` never reaches it (A decays).
- **F01-7 Spatial limitation.** `F01_center_only_grid` does not reach the gate, documenting that
  centre-only drive in a multi-cell grid loses activation to the spatial operator; this must be
  reported as a grid/transport limitation, not as a gate defect.
- **F01-8 Determinism.** Multi-replicate arms are byte-identical.

**Verdict mapping.** PASS if F01-1..F01-6 all hold; CONDITIONAL_RESULT if the gate is reached but
build is non-monotone or the ledger identity fails; NOT_SUPPORTED if no arm reaches the gate;
INCONCLUSIVE if the gate is reached but a criterion cannot be evaluated.

### F12 — bistability versus slow transient

**Phase 4 issue.** The ramp loop existed, but the 4.5 s dwell was `0.00218` of the D half-life.
The loop may be a transient.

**Question.** At a fixed forcing, do two widely separated initial conditions converge to the same
attractor once held for several slow-mode half-lives? Does a long two-level loop collapse to the
same state on the return pass?

| Arm | Class | Grid | Initial (A,M,D,B,S) | Schedule | Ticks | Reps |
|---|---|---|---|---|---:|---:|
| `F12_low_from_zero` | CLASS_A | 1×1 | 0,0,0,0,0.5 | `CUSTOM 0.02` every 10 ticks | 240000 | 3 |
| `F12_low_from_high` | CLASS_A | 1×1 | 0.2,1.5,1.0,0.8,0.5 | `CUSTOM 0.02` every 10 ticks | 240000 | 1 |
| `F12_high_from_zero` | CLASS_A | 1×1 | 0,0,0,0,0.5 | `CUSTOM 0.10` every 10 ticks | 240000 | 3 |
| `F12_high_from_high` | CLASS_A | 1×1 | 0.2,1.5,1.0,0.8,0.5 | `CUSTOM 0.10` every 10 ticks | 240000 | 1 |
| `F12_loop_long` | CLASS_A | 1×1 | 0,0,0,0,0.5 | `0.02` ×120k, `0.10` ×120k, `0.02` ×120k ticks | 360000 | 1 |

Binding criteria:

- **F12-1 Determinism.** Primary arms (3 reps) are byte-identical.
- **F12-2 Quasi-stationarity.** At each hold end, `|x(t_end) − x(t_end − 10000 ticks)| / (|x(t_end)| + 1e-9) < 0.01`
  for A, M, D, B. If any hold fails, the branch comparison is INCONCLUSIVE for that level.
- **F12-3 Attractor convergence.** At each level, the relative difference `d` between the
  zero-start and high-start final states (max over A,M,D,B,S of `|x1−x2| / (max(|x1|,|x2|)+1e-9)`)
  is `< 0.01` → unique attractor (bistability NOT_SUPPORTED); `> 0.10` → multiple attractors
  (bistability SUPPORTED); otherwise INCONCLUSIVE.
- **F12-4 Loop collapse.** In `F12_loop_long`, the relative difference between the first and third
  hold states at `0.02` is `< 0.01` → the loop is transient; report the loop area and the
  separation decay.
- **F12-5 No parameter change.** All arms are CLASS_A.

**Verdict mapping.** PASS if F12-2..F12-4 hold and the result is conclusive; CONDITIONAL_RESULT if
one level is quasi-stationary and the other is not; NOT_SUPPORTED for bistability if F12-3 shows
convergence; INCONCLUSIVE if F12-2 fails.

### F14 — active-parameter sensitivity and interaction

**Phase 4 issue.** `v2ActivationDecay` is dynamically inert and only one factor was declared.

**Question.** Do dynamically active production parameters produce reproducible, sign-consistent
responses, and is there a measurable interaction between memory formation and memory decay?

Factors (source-verified read on the executed path):

| Factor | Read site | Predicted response |
|---|---|---|
| `memoryFormationGain` | `FieldDerivative.computeMemoryFormation` | higher → higher M during formation |
| `memoryDecayRate` | `FieldDerivative.computeMemoryDecayRate` | higher → lower M after decay |
| `v3FieldDepthDecay` | `FieldDerivative.dDepth` decay term | higher → lower D after erosion |

| Arm | Class | Grid | Initial | Schedule | Ticks | Reps |
|---|---|---|---|---|---:|---:|
| `F14_baseline_memform` | CLASS_A_BASELINE | 1×1 | 0.3,0,0.1,0,0.5 | `CUSTOM 0.039` every 5 ticks | 4800 | 3 |
| `F14_memFormationGain_low` | CLASS_B `memoryFormationGain=0.01` | 1×1 | 0.3,0,0.1,0,0.5 | same | 4800 | 2 |
| `F14_memFormationGain_high` | CLASS_B `memoryFormationGain=0.03` | 1×1 | 0.3,0,0.1,0,0.5 | same | 4800 | 2 |
| `F14_baseline_memdecay` | CLASS_A_BASELINE | 1×1 | 0,0.8,0.1,0,0.5 | none | 24000 | 3 |
| `F14_memoryDecayRate_low` | CLASS_B `memoryDecayRate=0.0001` | 1×1 | 0,0.8,0.1,0,0.5 | none | 24000 | 2 |
| `F14_memoryDecayRate_high` | CLASS_B `memoryDecayRate=0.0004` | 1×1 | 0,0.8,0.1,0,0.5 | none | 24000 | 2 |
| `F14_baseline_depthdecay` | CLASS_A_BASELINE | 1×1 | 0,0,0.8,0,0.5 | none | 24000 | 3 |
| `F14_v3FieldDepthDecay_low` | CLASS_B `v3FieldDepthDecay=0.00001` | 1×1 | 0,0,0.8,0,0.5 | none | 24000 | 2 |
| `F14_v3FieldDepthDecay_high` | CLASS_B `v3FieldDepthDecay=0.00004` | 1×1 | 0,0,0.8,0,0.5 | none | 24000 | 2 |
| `F14_fact_lo_lo` | CLASS_B `f=0.01,d=0.0001` | 1×1 | 0.3,0,0.1,0,0.5 | formation schedule | 4800 | 1 |
| `F14_fact_lo_hi` | CLASS_B `f=0.01,d=0.0004` | 1×1 | 0.3,0,0.1,0,0.5 | formation schedule | 4800 | 1 |
| `F14_fact_hi_lo` | CLASS_B `f=0.03,d=0.0001` | 1×1 | 0.3,0,0.1,0,0.5 | formation schedule | 4800 | 1 |
| `F14_fact_hi_hi` | CLASS_B `f=0.03,d=0.0004` | 1×1 | 0.3,0,0.1,0,0.5 | formation schedule | 4800 | 1 |

Binding criteria:

- **F14-1 Read path.** Each declared factor is referenced by an executed derivative on the
  simulation path (source inspection recorded in the report).
- **F14-2 Response.** For each one-factor contrast, `|observable(high) − observable(low)| > 1e-6`
  and the sign matches the table above.
- **F14-3 Ordering.** The baseline lies between the low and high responses, within the contrast
  width, for each factor.
- **F14-4 Reproducibility.** Replicate trajectories are byte-identical.
- **F14-5 Interaction.** Report `I = (hi_hi − hi_lo) − (lo_hi − lo_lo)` on final/peak M; classify
  `|I| < 1e-6` as additive, otherwise as non-additive with sign.
- **F14-6 Class separation.** Baseline arms use the default parameter hash and no override;
  CLASS B arms use a distinct parameter hash and a recorded override string.
- **F14-7 No inert factor.** Any factor that produces exactly zero response is an experiment
  failure (`INVALID` for that factor), not evidence of no sensitivity.

**Verdict mapping.** PASS if F14-1..F14-6 hold for all three factors; CONDITIONAL_RESULT if at
least two factors respond; INVALID if a declared factor is inert; NOT_SUPPORTED if a predicted
sign is reversed.

### F11 — equilibrium and stability

**Phase 4 issue.** No zero-input fixed point within the horizon; the sustained arm was a 20-tick
impulse train, not a constant forcing.

**Question.** Does the zero-input state converge to a fixed point over several slow-mode
half-lives? Do small perturbations in each state direction decay? Is a near-continuous forcing
bounded and convergent?

- `F11_zero_long`: 1×1, initial `0.8,0.7,0.4,0.6,0.5`, zero input, 720000 ticks (36000 s), 1 rep.
- `F11_perturb_base`: 1×1, initial `0.2,0.2,0.1,0.1,0.5`, zero input, 240000 ticks, 1 rep.
- `F11_perturb_A` / `_M` / `_D` / `_B`: same as base with `+1e-4` on the named state, 240000 ticks, 1 rep each.
- `F11_constant_input`: 1×1, initial `0.2,0.2,0.1,0.1,0.5`, `CUSTOM 0.005` every tick, 240000 ticks, 3 reps.
- `F11_sustained_train`: 1×1, same initial, `CUSTOM 0.05` every 20 ticks, 240000 ticks, 1 rep.

Binding criteria:

- **F11-1 Fixed point.** `F11_zero_long` has `max |ΔA,ΔM,ΔD,ΔB,ΔS|` over the last 1000 ticks `< 1e-6`.
- **F11-2 Monotone contraction.** The per-1000-tick change norm is non-increasing from the first
  window to the last (allow ≤ 5 % of windows to violate by `1e-15`).
- **F11-3 Perturbation decay.** Each perturbation difference decays and ends `< 1e-6`; the
  envelope is non-increasing (≤ 1 % tolerance).
- **F11-4 Sustained forcing.** All states remain within `[0, v2ClampMax]` and finite. If the last
  1000-tick change norm `< 1e-6`, classify a fixed point; otherwise test periodicity (peak-to-peak
  amplitude and period over the last 10 % of the horizon) and classify a limit cycle or
  bounded-non-convergent.
- **F11-5 Forcing discretization.** Report the steady difference between the every-tick schedule
  and the 20-tick train; the train is not constant forcing.
- **F11-6 Determinism.** The three `F11_constant_input` reps are byte-identical.

**Verdict mapping.** PASS if F11-1..F11-4 are conclusive; CONDITIONAL_RESULT if contraction holds
but the fixed point is not reached; INCONCLUSIVE if the horizon still dominates.

### F13 — relaxation, non-monotonicity and recovery

**Phase 4 issue.** Memory had 10 and depth 103 monotonicity violations without input; the horizon
covered 4.8 % of the slow mode.

**Question.** What causes the early depth rise, and is full recovery observable over several slow
half-lives?

- `F13_control`: 1×1, initial `0.8,0.7,0.4,0.6,0.5`, zero input, 240000 ticks, 3 reps.
- `F13_prewarmed`: same, with `initial.timers = 0,0,0,0,0,0.8,0.0` (activation exposure pre-set), 240000 ticks, 1 rep.
- `F13_long_recovery`: same as control, 720000 ticks (36000 s), 1 rep.
- `F13_with_input`: same initial, `WALK` every tick, 240000 ticks, 1 rep.
- `F13_neutral`: initial `0,0,0,0,0.5`, zero input, 240000 ticks, 1 rep.

Binding criteria:

- **E1 Tension/activation.** Tension and A decay with zero violations without input.
- **E2 Depth ledger identity.** Recompute `dD` from recorded `activation_exposure`,
  `flow_exposure`, `memory_gate`, `organization`, `regional_target`, `D`, `A`, `B`,
  `depth_laplacian` and the production parameters; `max |dD_recomputed − dD_recorded| ≤ 1e-12`.
- **E3 Cause of the early rise.** Decompose the recomputed `dD` into ledger growth, decay and
  diffusion. Identify the dominant positive term during the rise and report its time course.
  Compare control and prewarmed: report the peak-rise amplitude and peak time for both.
- **E4 Monotonicity.** Count M and D monotonicity violations; report the time window in which
  they occur. If all violations occur during the early exposure transient, classify the failure as
  a transient, not a continuing oscillation.
- **E5 Recovery.** For the long arm, report the fraction of the initial deviation recovered for
  A/M/D/B/S and the fitted slow-mode half-life with `r²`. Recovery is "demonstrated" only if
  ≥ 95 % of the deviation is recovered and `r² ≥ 0.99`.
- **E6 Input residual.** At matched horizon, the with-input residual exceeds the zero-input
  residual for tension.
- **E7 Determinism.** The three control reps are byte-identical.

**Verdict mapping.** PASS if E1, E2, E5, E6 hold; CONDITIONAL_RESULT if the cause is identified
but recovery is horizon-limited; NOT_SUPPORTED if the depth ledger identity fails.

### F05 — regional coupling at a loaded boundary

**Phase 4 issue.** Boundary attenuation was `NOT_TESTED`: every arm loaded the full 5×5 grid.

**Question.** Does a truncated loaded neighbourhood weaken the regional coupling and the induced
baseline response, given production's rule that missing neighbours are omitted rather than
zero-filled? Does an unloaded-but-persisted ring change the result?

- `F05_full_center`: 5×5 all loaded, default `0,0,0,0,0.5`, centre `(2,2)` seeded `A=0,M=0.5,D=0.3,B=0,S=0.5`,
  zero input, 2000 ticks, 3 reps.
- `F05_ring_center`: 5×5, loaded = central 3×3, materialize loaded, same centre seed, ring absent,
  zero input, 2000 ticks, 3 reps.
- `F05_ring_persisted`: 5×5, loaded = central 3×3, all 25 cells materialized (ring persisted but
  unloaded), same centre seed, zero input, 2000 ticks, 1 rep.
- `F05_b_only`: 5×5 all loaded, default `B=0.1` everywhere, centre `B=0.6`, all else zero, zero
  input, 2000 ticks, 1 rep.
- `F05_zero_control`: 5×5 all loaded, zeros, zero input, 2000 ticks, 1 rep.
- `F05_single_cell`: 5×5, only `(2,2)` loaded and materialized with `A=0,M=0.5,D=0.3,B=0,S=0.5`,
  zero input, 2000 ticks, 1 rep.

Binding criteria:

- **F1 B-only exclusion.** `F05_b_only` produces the same regional target as `F05_zero_control`
  at every cell and step (max difference `< 1e-12`).
- **F2 Response sign.** In `F05_full_center`, the centre and cardinal neighbours rise in B above
  their initial value.
- **F3 Distance decay.** The induced baseline/regional response satisfies `corner < cardinal < centre`.
- **F4 Boundary contrast.** Compare the centre-induced change in regional target and B at cell
  `(1,2)` between `F05_full_center` and `F05_ring_center`, at the same simulation time. The
  pre-registered hypothesis is "weaker at the boundary": PASS if `ring < 0.99 × full`;
  NOT_SUPPORTED if `ring > 1.01 × full`; INCONCLUSIVE otherwise. The observed direction and its
  mechanism must be reported even if it contradicts the hypothesis.
- **F5 Persistence invariance.** `F05_ring_persisted` equals `F05_full_center` in regional target
  at every cell and step (max difference `< 1e-9`), because unloaded persisted states are visible
  to the regional mean.
- **F6 Empty-neighbourhood fallback.** In `F05_single_cell`, the regional target equals the
  centre's own persistent contribution to `1e-12`.
- **F7 Determinism.** Multi-replicate arms are byte-identical.

**Verdict mapping.** PASS if F1, F2, F3, F5, F6 hold and F4 is conclusive; CONDITIONAL_RESULT if
the local mechanism holds but the boundary direction is inconclusive; NOT_SUPPORTED for the
boundary-attenuation hypothesis if F4 reverses it.

### F04 — depth overshoot, monotonicity and saturation

**Phase 4 issue.** Sustained exposure produced a reproducible overshoot (`0.00861` peak,
`0.00564` steady, 217 non-monotone steps); saturation was `INCONCLUSIVE`; the canonical range
conflated initial and final depth.

**Question.** Is the overshoot a finite transient that settles, and is the production depth
maximum reachable at all?

- `F04_growth_long`: 3×3 all loaded, initial `0,0,0,0,0.5`, `MINING_STONE` every 5 ticks,
  48000 ticks (2400 s), 3 reps.
- `F04_growth_continuous`: 3×3, initial `0,0,0,0,0.5`, `CUSTOM 0.0078` every tick (≈0.039/step),
  48000 ticks, 1 rep.
- `F04_saturation_strong`: 3×3, initial `0,0,0,0,0.5`, `CUSTOM 0.039` every 5 ticks, 48000 ticks, 2 reps.
- `F04_erosion_long`: 3×3, initial `0,0,1.9,0,0.5`, zero input, 240000 ticks (12000 s), 1 rep.
- `F04_zero_input`: 3×3, initial `0,0,0.2,0,0.5`, zero input, 120000 ticks (6000 s), 2 reps.

Binding criteria:

- **G1 Boundedness.** `D ∈ [0, depthMaximum]` and finite at every record.
- **G2 Overshoot.** In `F04_growth_long`, report peak, steady state (mean over the last 10 % of the
  horizon), overshoot fraction and settling time (first time within 2 % of steady). Settling is
  confirmed only if the final 10 % has no drift larger than 2 %.
- **G3 Post-peak monotonicity.** After the global peak, D is non-increasing (zero increases
  greater than `1e-12`). Report the count and timing of all non-monotone steps. If every
  non-monotone step is before the peak, the Phase 4 "growth" failure is a transient overshoot, not
  a continuing oscillation.
- **G4 Saturation.** Report `maxD / depthMaximum` for the strongest arm. Reachable if ≥ 0.90;
  otherwise report the observed fraction and classify saturation as not reached.
- **G5 Erosion.** Fit the long-arm half-life; require `r² ≥ 0.99` and report the half-life against
  the Phase 4 `1444 s`.
- **G6 Canonical range correction.** Report the corrected Phase 4 final spatial range
  `0.188987–0.193474`, mean `0.192103`, and state that `0.20000` was the initial depth.
- **G7 Determinism.** Multi-replicate arms are byte-identical.

**Verdict mapping.** PASS if G1, G2, G3, G5 hold and saturation is resolved either way;
CONDITIONAL_RESULT if the overshoot is confirmed transient but saturation remains unresolved;
NOT_SUPPORTED if the depth ledger is unbounded.

## 8. Findings

No findings yet; this section is populated after execution in each family report.

## 9. Limitations

- All designs are headless and restricted to the `EXACT` field core.
- Long horizons reduce but do not eliminate horizon dependence; each report states the fraction of
  the slow mode covered.
- A 1×1 grid removes spatial transport by construction; multi-cell arms are included wherever the
  spatial operator is part of the question.
- F05 cannot test region lifecycle, only the local Moore target.
- F14 varies declared parameters only; it does not represent production defaults.

## 10. Verdict

**Pre-registered.** Not a result. Execution is authorized for the seven families in the order
`F01 → F12 → F14 → F11 → F13 → F05 → F04`, subject to the stop conditions in the Phase 5
authorization.

## 11. Outstanding Dependencies

- Stage 6 execution must produce a run index with contract/parameter/trajectory hashes.
- Each family report must cite the criteria above and report the mapping verdict.
- Stage 7 cross-family coherence must reconcile the targeted results with the Phase 4 record.
- Stage 8 final report must re-verify repository, contract and build hashes.
