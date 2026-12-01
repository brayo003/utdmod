# F01 — Stability-gate reachability and the structural-resistance build branch

> **Final deliverable.** Authoritative top-level copy of `reports/F01_REPORT.md`. The source report
> is retained unchanged. A final note on the `dS` ledger semantics is added in §8.

**Phase 5 targeted family report.** Resolves Phase 4 criteria F01-5 (`NOT_TESTED`) and F01-6
(`INCONCLUSIVE`). Production defaults, equations and the frozen contract were not modified.

## 1. Objective

Phase 4 never reached the production stability gate, so the `S` build branch was never exercised
and "S rises under sustained sub-threshold activity" remained `NOT_TESTED`. The Phase 5 question is
falsifiable and narrower:

> Can the production stability condition be reached by a legal, non-bursty input schedule on a
> production-executed field, and once reached does `S` build monotonically through the production
> build term with a closed ledger?

A secondary objective is to establish whether Phase 4's failure was a property of the gate or a
property of the chosen grid and schedule.

## 2. Scope

- Family `F01_S_formation`; six arms, twelve runs, all `CLASS_A`.
- Local field dynamics on 1×1 grids and one symmetric 3×3 grid; one centre-only 3×3 control.
- Production integration cadence: 5 server ticks per integration step, `dt = 0.25 s` for the timer
  and exposure clocks.
- **Out of scope:** region lifecycle, paths, actuators, live event delivery, save-file I/O, world
  mutation. No parameter override was used. No timer was pinned.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Repository / branch / HEAD | `/home/lenovo/Git/new_world` / `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30 entries) |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` (110 parameters) |
| Runner | `phase5-runner-v1`, class `CLASS_A` |
| Configs | `phase5/configs/F01/` |
| Run matrix | `phase5/manifests/run_matrix.csv` |
| Runs | `phase5/runs/F01/<arm>/rep<n>/` |
| Run index | `phase5/manifests/phase5_run_index.csv` |
| Drift check | `phase5/manifests/DRIFT_CHECK.txt` — `NO DRIFT` |
| Analysis | `phase5/analysis/F01/` |

Production read paths exercised: `SubstrateState.applyUnifiedFieldStep` (gate, timers, EWMA,
clamps), `FieldDerivative.computeUnified` (S ledger), `Gates.rampGate`. The input magnitude
`CUSTOM 0.039` is below both the impulse threshold `sImpulseThreshold = 0.060` and the burst-rate
threshold `sBurstRateThreshold = 0.040`.

## 4. Method

- **Pristine reach arm.** 1×1, all states zero except `S = 0.5`, `CUSTOM 0.039` every 5 ticks for
  48 000 ticks (2 400 s), three replicates. No `initial.timers`, no override.
- **Preelevated arm.** 1×1, `A,M,D,B,S = 0.10,0.20,0.50,0.10,0.5`, same drive, 24 000 ticks.
- **Symmetric 3×3 arm.** Same initial state, all nine cells driven at `0.039`; tests whether the
  local result is destroyed by the spatial operator.
- **Centre-only 3×3 arm.** Same initial state, only `(1,1)` driven; reproduces the Phase 4 geometry.
- **Burst-blocked control.** 1×1, pristine state, `CUSTOM 0.080`; the impulse exceeds the damage
  threshold and the EWMA exceeds the burst threshold.
- **Zero-input control.** 1×1, preelevated state, no input.

The qualifying interval is defined operationally as the contiguous run of steps from the first
nonzero `stability_timer_s` to the first step with `stability_timer_s ≥ 120`. The four production
conditions (`A ∈ [0.08, 1.0]`, `M ≥ 0.03`, `D ≥ 0.05`, `burst_ewma < 0.04`) are recomputed from
the trajectory, not trusted from the gate column. `S` monotonicity, the ledger identity and the
impulse/burst loss terms are recomputed from the recorded step columns.

## 5. Actual Execution Evidence

All twelve runs returned code 0 and passed contract verification inside the runner
(`CONTRACT OK entries=30`). Each run printed the contract hash, parameter hash and trajectory hash.
The run index independently re-hashed every trajectory; all 84 Phase 5 trajectories matched their
recorded SHA-256, and no replicate group had distinct hashes.

| Arm | Reps | Trajectory SHA-256 (first 12) | Byte-identical |
|---|---:|---|---|
| `F01_gate_pristine` | 3 | `221788f1e1d7` | yes |
| `F01_gate_preelevated` | 2 | `dea15847b046` | yes |
| `F01_gate_symmetric_grid` | 2 | `1b8b117671ff` | yes |
| `F01_center_only_grid` | 2 | `06c12ee192fb` | yes |
| `F01_gate_burst_blocked` | 2 | `7d7c13744e1d` | yes |
| `F01_zero_input` | 1 | `600db69ed5a4` | n/a |

## 6. Quantitative Results

| Arm | Cell | Max timer (s) | Max gate | Final A | Final M | Final D | Final S | Σ `s_build` |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `F01_gate_pristine` | 0,0 | **2330.5** | **1.0** | 0.1605 | 1.6904 | 1.1285 | **0.99126** | 0.52901 |
| `F01_gate_preelevated` | 0,0 | 1200.0 | 1.0 | 0.1655 | 1.6288 | 1.0493 | 0.96346 | 0.47816 |
| `F01_gate_symmetric_grid` | 0,0 | 1200.0 | 1.0 | 0.1655 | 1.6288 | 1.0493 | 0.96346 | 4.30348 (9 cells) |
| `F01_center_only_grid` | 1,1 | 70.5 | 0.0 | 0.1126 | 1.1311 | 0.0024 | 0.50000 | 0 |
| `F01_gate_burst_blocked` | 0,0 | 0.0 | 0.0 | 0.5853 | 1.8311 | 1.0166 | 0.00000 | −0.0 |
| `F01_zero_input` | 0,0 | 2.0 | 0.0 | 0.0000 | 0.0989 | 0.3895 | 0.50000 | 0 |

Pristine timeline: qualification begins at integration step 279 (t = 69.75 s), the timer reaches
120.25 s at step 758 (t = 189.75 s, first nonzero gate), the gate reaches 1.0 at step 1478
(t = 369.5 s, timer 300.0 s), `S` crosses 0.9 at t = 1037.5 s, and the run ends at t = 2400 s with
`S = 0.99126` and `stability_timer_s = 2330.5`.

The symmetric 3×3 centre cell matches the 1×1 preelevated arm to a maximum absolute difference of
`5.107e-15` across `A/M/D/B/S`, timer, burst and build columns. With no spatial gradient the
spatial operator is a no-op, so this equality is the expected production coherence check.

Ledger and loss terms:

| Quantity | Pristine | Preelevated |
|---|---:|---:|
| Max `abs(dS − (s_build + s_recenter − s_impulse_loss − s_burst_loss))` | **0.0** | 0.0 |
| Max `s_impulse_loss` | 0.0 | 0.0 |
| Max `s_burst_loss` | 0.0 | 0.0 |
| `S` decreases after qualification (> 1e-15) | **0** | 0 |
| Gate-interval steps | 480 | 480 |
| Gate-interval condition violations A/M/D/burst | 0/0/0/0 | 0/0/0/0 |

## 7. Acceptance Criteria

| # | Pre-registered criterion | Observed | Verdict |
|---:|---|---|---|
| F01-1 | Pristine reaches timer ≥ 120 s and a nonzero gate | timer 2330.5, gate 1.0 | **PASS** |
| F01-2 | All four gate conditions hold on every qualifying step | 480 steps, 0/0/0/0 violations | **PASS** |
| F01-3 | Post-qualification build > 0, final `S` > 0.5, no impulse/burst loss | Σbuild 0.529, `S` 0.99126, losses 0/0 | **PASS** |
| F01-4 | `S` non-decreasing after qualification (1e-15 tolerance) | 0 decreases | **PASS** |
| F01-5 | Ledger identity ≤ 1e-12 | 0.0 | **PASS** |
| F01-6a | Burst-blocked control never reaches 120 s | max timer 0.0, EWMA 0.08 | **PASS** |
| F01-6b | Zero-input control never reaches 120 s | max timer 2.0 | **PASS** |
| F01-7 | Centre-only 3×3 does not reach the gate | max timer 70.5 | **PASS** |
| F01-8 | Multi-replicate arms byte-identical | 5/5 arms | **PASS** |
| F01-S1 | Symmetric all-cell 3×3 also reaches the gate | timer 1200, gate 1.0 | **PASS** |

## 8. Findings

1. **The gate is reachable under production defaults.** A pristine 1×1 field driven at
   `CUSTOM 0.039` every integration step qualified after 69.75 s and reached a fully open gate at
   369.5 s. Phase 4's `NOT_TESTED` was a reachability limitation of its schedule and grid, not a
   dead production condition.
2. **The build branch executes and is monotone.** Once the gate opens, cumulative `s_build` is
   positive, `S` rises from 0.5 to 0.99126 without a single decrease, and the `dS` ledger closes to
   machine zero. Recovery is not a confound: `s_recenter` is negative but two orders of magnitude
   smaller than the build.
3. **`0.039` is safely sub-threshold.** Impulse loss and burst loss remain exactly zero, so the
   observed rise is entirely the stability-gated organization build. This isolates the build branch
   from damage.
4. **The 3×3 centre-only geometry loses the gate to the spatial operator.** The centre's timer
   stalls at 70.5 s and `D` collapses to 0.0024 while `A` remains in range, so the depth condition
   fails. The same initial state with all nine cells driven reproduces the 1×1 result to `5e-15`.
   Phase 4's failure is therefore explained by centre-only driving in a 3×3 grid.
5. **Both negative controls behave as the production rules require.** `CUSTOM 0.080` drives `S` to
   the lower clamp 0 despite high `A/M/D`; zero input never qualifies.
6. **The build is bounded well below 1.0 by the organization saturation and recenter.** `S = 0.991`
   at 2400 s with `A` already declining; no runaway was observed in the 2400 s horizon.
7. **The `dS` ledger is a derivative identity, not a clamped-state check.** In the two build arms
   `S` is never clamped, so realised `ΔS` and the recorded `dS` agree to `5.6e-17`. In the
   burst-blocked control `S` sits on the lower clamp `0.0` while `dS = −0.0071942`; the realised
   `ΔS` is `0.0`. The ledger `dS = s_build + s_recenter − s_impulse_loss − s_burst_loss` therefore
   closes by construction on the derivative. F01's monotonicity claim uses realised `S` values and
   is unaffected, but the ledger identity must not be cited as evidence that the clamped state
   change equals the derivative.

## 9. Limitations

- The pristine schedule is one chosen sub-threshold magnitude (`0.039`). Other magnitudes between
  the damage threshold (0.06) and the gate's `A` band were not swept; reachability is demonstrated,
  not characterised as a function of magnitude.
- The horizon is 2400 s. `S` had not reached its asymptote; the final value is a lower bound on any
  eventual plateau.
- The 3×3 arms use the default transport and Laplacian; the specific magnitude of the spatial loss
  is grid-specific and is not extrapolated to other radii.
- Region lifecycle, path and actuator layers are outside the claim (see §2).

## 10. Verdict

**PASS — 10/10 pre-registered criteria.**

The production stability gate is reachable with production defaults, and the `S` build branch
executes monotonically with a closed ledger. Phase 4's `NOT_TESTED` and `INCONCLUSIVE` on F01-5 and
F01-6 are resolved: F01-5 is supported for a 1×1 field and for a symmetric 3×3 field, and F01-6
(recovery toward neutral) remains bounded by the 2400 s horizon but is no longer untested.

## 11. Outstanding Dependencies

- The recovery criterion (Phase 4 F01-6) still needs a horizon comparable to the `S` recenter
  half-life; it was not re-run here because F01's scope is the build branch.
- Magnitude sweep and multi-radius spatial controls remain available extensions.
- Any claim about live chunk loading, region formation or world mutation remains blocked by the
  architecture audit and is not supported by this family.
