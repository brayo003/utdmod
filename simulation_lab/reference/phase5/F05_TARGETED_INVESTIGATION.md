# F05 — Regional coupling at a loaded boundary

**Phase 5 targeted family report.** Resolves the Phase 4 `NOT_TESTED` boundary-attenuation
criterion: every Phase 4 arm loaded the full 5×5 grid, so a truncated loaded neighbourhood was
never exercised. Production defaults, equations and the frozen contract were not modified.

## 1. Objective

The production `RegionalBaseline.mooreNeighborhoodTarget` averages the **persistent** contributions
of the Moore neighbourhood, skips missing neighbours (it does not zero-fill them), and falls back
to the centre's own contribution when the neighbourhood is empty. The Phase 5 questions are:

> Does a truncated loaded neighbourhood weaken the induced baseline/regional response? Is a
> persisted-but-unloaded ring equivalent to a fully loaded ring in the regional target? Does
> baseline alone move the regional target?

The first question has a pre-registered direction ("weaker at the boundary"); the report must give
the observed direction even if it contradicts the hypothesis.

## 2. Scope

- Family `F05_regional_coupling`; six arms, ten runs, all `CLASS_A`.
- 5×5 grids; the loaded set is varied while the seed at `(2,2)` is held fixed.
- Only the **local Moore target** is tested. Region formation, merge/split, lifecycle and region
  identity are `PARTIAL` in the fidelity matrix and are explicitly excluded.
- **Out of scope:** region lifecycle, paths, actuators, live events, save-file I/O, world
  mutation. No parameter override was used.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Repository / branch / HEAD | `/home/lenovo/Git/new_world` / `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30 entries) |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Runner / class | `phase5-runner-v1` / `CLASS_A` |
| Configs / runs / analysis | `phase5/configs/F05/`, `phase5/runs/F05/`, `phase5/analysis/F05/` |
| Drift check | `NO DRIFT` (84/84 trajectories re-hashed) |

Production read paths exercised: `RegionalBaseline.mooreNeighborhoodTarget`,
`RegionalBaseline.persistentContribution`, `SubstrateTransport` neighbour lookup,
`FieldDerivative` baseline pull (`dB`).

## 4. Method

- `F05_full_center`: 5×5 all loaded; centre `(2,2)` seeded `A=0, M=0.5, D=0.3, B=0, S=0.5`;
  zero input; 2 000 ticks (100 s); 3 reps.
- `F05_ring_center`: 5×5, only the central 3×3 loaded and materialized; same centre seed; outer
  ring absent; zero input; 2 000 ticks; 3 reps.
- `F05_ring_persisted`: same loaded set as `ring_center`, but all 25 cells materialized (outer ring
  persisted but unloaded); centre seed; zero input; 2 000 ticks; 1 rep.
- `F05_b_only`: 5×5 all loaded, `B=0.1` everywhere, centre `B=0.6`, all else zero; 1 rep.
- `F05_zero_control`: 5×5 all loaded, zeros; 1 rep.
- `F05_single_cell`: only `(2,2)` loaded and materialized with the centre seed; 1 rep.

Criteria: F1 B-only exclusion `< 1e-12`; F2 centre/cardinal `B` rise; F3 `corner < cardinal <
centre`; F4 boundary contrast (PASS if `ring < 0.99 × full`, NOT_SUPPORTED if `ring > 1.01 × full`);
F5 persisted-unloaded ring equals full grid in regional target `< 1e-9`; F6 single-cell fallback
`< 1e-12`; F7 determinism.

## 5. Actual Execution Evidence

All ten runs returned code 0 and passed the internal contract check. The three-replicate arms are
byte-identical.

| Arm | Reps | Deterministic |
|---|---:|---|
| `F05_full_center` | 3 | yes |
| `F05_ring_center` | 3 | yes |
| `F05_ring_persisted` | 1 | n/a |
| `F05_b_only` | 1 | n/a |
| `F05_zero_control` | 1 | n/a |
| `F05_single_cell` | 1 | n/a |

## 6. Quantitative Results

### 6.1 Local mechanism

| Quantity | Value |
|---|---:|
| F1 max `|Δ regional_target|` (B-only vs zero control) | `0.000e+00` |
| F2 centre `B` at end | 0.198783 |
| F2 cardinal mean `B` at end | 0.012515 |
| F3 corner mean `B` at end | 0.002292 |
| F3 ordering | corner 0.002292 < cardinal 0.012515 < centre 0.198783 |
| F6 single-cell target residual | `2.776e-17` |

### 6.2 Boundary contrast at `(1,2)`

| Quantity | Full 5×5 | Truncated ring | Ring / full |
|---|---:|---:|---:|
| `Δ regional_target` | `−9.380310e-03` | `−1.295460e-02` | **1.3810** |
| `Δ B` | `1.251505e-02` | `1.711160e-02` | **1.3673** |

The truncated loaded neighbourhood produces a **stronger** induced response, the opposite of the
pre-registered "weaker at the boundary" hypothesis.

### 6.3 Persisted-unloaded ring versus full grid

| Quantity | Value |
|---|---:|
| Step-0 max target difference | `0.000e+00` |
| Max target difference over the run | **`4.764465e-05`** |
| Location | step 400, cell `(3,3)` |
| Cell `(3,3)` target, full | 0.011265109585945617 |
| Cell `(3,3)` target, persisted ring | 0.011217464935033844 |

### 6.4 Acceptance criteria (literal)

| # | Pre-registered criterion | Observed | Verdict |
|---|---|---|---|
| F1 | B alone does not move the regional target | max `|Δ| = 0.0` | **PASS** |
| F2 | Centre and cardinal neighbours rise in B | 0.198783 / 0.012515 | **PASS** |
| F3 | Response ordered corner < cardinal < centre | 0.002292 < 0.012515 < 0.198783 | **PASS** |
| F4 | Truncated neighbourhood weakens the response at `(1,2)` | ring/full = 1.3810 (target), 1.3673 (B) | **NOT_SUPPORTED** |
| F5 | Persisted-unloaded ring equals full grid (`< 1e-9`) | max `4.764e-05` at step 400, `(3,3)` | **FAIL** |
| F6 | Single-cell target equals own persistent contribution | `2.776e-17` | **PASS** |
| F7 | Multi-replicate arms byte-identical | full and ring 3/3 | **PASS** |

## 7. Findings

1. **The local Moore mechanism is confirmed.** Baseline alone does not move the regional target
   (F1); the centre and cardinals rise in `B` (F2); the induced response decays with distance
   (F3); and an empty neighbourhood falls back to the centre's own contribution (F6). These follow
   the production source: `persistentContribution` uses `M`, `D` and fragility `(0.5 − S)+` and
   excludes transient `A`.
2. **Missing neighbours are omitted, not zero-filled.** The source skips `null` lookups and
   divides by the number of valid samples. The `single_cell` residual of `2.8e-17` confirms the
   fallback arithmetic.
3. **The boundary hypothesis is reversed.** At `(1,2)` the truncated ring responds **38 % more**
   strongly than the full grid. The mechanism is the denominator: in the ring arm the outer cells
   are absent, so the centre's persistent contribution carries more weight in the Moore mean;
   in the full grid the additional loaded cells dilute it. This is a production-correct
   consequence of omission semantics, not a defect.
4. **Persisted-unloaded is not dynamically equivalent to loaded.** The persisted ring is visible to
   the lookup but is never integrated, so its persistent state stays frozen while the full-grid
   ring evolves. The resulting regional-target gap is `4.76e-05` at step 400, above the
   pre-registered `1e-9`. This is a genuine stale-state effect: "visible to the mean" is not the
   same as "evolves with the mean".
5. **The F5 failure does not invalidate F1–F3/F6.** The local target formula is exact; the failure
   is about the dynamic equivalence of a frozen ring, which the design assumed rather than tested.
6. **Determinism holds.** Both three-replicate arms are byte-identical.

## 8. Limitations

- Only the local Moore target is tested; region identity, merge/split and lifecycle are `PARTIAL`
  and outside the claim.
- The horizon is 100 s; longer baseline relaxation or transport effects are not covered.
- A single 5×5 geometry and a single centre seed were used; the `38 %` reversal is geometry- and
  seed-specific and is not extrapolated.
- The persisted-unloaded arm is a 1-rep diagnostic; its `4.76e-05` gap is not a distribution.
- `F05_ring_persisted` materializes the ring at the neutral `S=0.5`, `M=D=0`; a different ring
  state would change the frozen contribution.

## 9. Verdict

**CONDITIONALLY_SUPPORTED.**

- **Local Moore regional coupling:** SUPPORTED (F1, F2, F3, F6, F7).
- **Boundary attenuation hypothesis:** NOT_SUPPORTED; the observed direction is a `38 %`
  **strengthening**, with a documented denominator/omission mechanism (F4).
- **Persisted-unloaded ring equivalence:** NOT_SUPPORTED; the `4.76e-05` gap is a real stale-state
  effect (F5).
- The F05 result is a local-target result. It says nothing about region lifecycle or live chunk
  loading.

## 10. Outstanding Dependencies

- A region-lifecycle composition would need `RegionManager.refresh`, which the runner does not
  execute; any such claim remains `PARTIAL`/BLOCKED.
- A multi-geometry, multi-seed sweep is needed before generalising the boundary direction.
- The persisted-unloaded gap should be characterised as a function of ring state and horizon.
