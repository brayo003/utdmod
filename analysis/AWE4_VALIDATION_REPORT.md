# AWE-4 Validation Report

Stage: AWE-4 spatial transport and ecological connectivity.

Baseline HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (no commits, resets, cleans or stashes
were performed).

Evidence root: `analysis/AWE4_VALIDATION/`.

Verdicts used: `PASS`, `FAIL`, `INCONCLUSIVE`, `NOT EXERCISED`, `NOT IMPLEMENTED`,
`RUNTIME DISABLED`. Engineering evidence and live gameplay are reported separately.

## 1. Method

- All numerical operations are performed by production classes:
  `SpatialEcologyTransport`, `SuccessionProcess`, `EnvironmentalProcess`,
  `RegionEcologyManager`, `EcologicalEndogenousCoupling`, `EndogenousCoupling`.
- The harness (`simulation_lab/reference/java/com/utdmod/ecology/Awe4Evidence.java`) only seeds
  state, drives the production seams, samples results and writes CSV. It does not reimplement an
  equation.
- No Minecraft client or server was launched. The fake `ServerWorld` is a constructor-bypassed
  adapter used only to supply `isChunkLoaded`, `getRegistryKey` and `getSeed`.
- `RegionManager.regions` is set reflectively for the harness and restored afterwards.
- Each run writes `analysis/AWE4_VALIDATION/` and exits non-zero if a required check fails.

Reproduce:

```bash
./gradlew runAwe4Validation
```

Latest result:

```text
checks=59 failures=0
experiments=53
controls=6
trajectory_rows=113
flux_rows=1
conservation_rows=8
performance_rows=5
not_implemented_rows=16
verdict=PASS
```

## 2. SP1–SP18

All required criteria were exercised and passed. Each row is a separate criterion; no aggregate
result hides an individual failure.

| ID | Criterion | Key evidence | Verdict |
| --- | --- | --- | --- |
| SP1 | Zero fixed point: no spatial source from an empty field | max litter `0`, pairs `0`, pressure `0` | PASS |
| SP2 | Uniform field: equal neighbours exchange nothing and total is unchanged | max change `0`, pairs `0`, total `2.0 → 2.0` | PASS |
| SP3 | Two-location flux matches the derived equation | expected/applied `0.0285487745892`; error `-2.78e-17`; total `1.0 → 1.0` | PASS |
| SP4 | Conservation over a heterogeneous lattice | 200 rounds, 3×3; max absolute total error `8.88e-16` | PASS |
| SP5 | Spatial differentiation: exchange changes trajectories and reduces range | max spatial-vs-local difference `0.0911337614874`; range `0.800 → 0.733127038485` | PASS |
| SP6 | Symmetry: equal left/right neighbours keep the outer units equal | `|left-right| = 0`; centre matches two equal fluxes to `0` | PASS |
| SP7 | Processing-order independence | forward/reverse digests equal (`7eadeaef3e56dfdc…`); pair count difference `0` | PASS |
| SP8 | Determinism | repeated-run digests equal (`bc60537138df68ab…`) | PASS |
| SP9 | Boundary and unavailable-neighbour policies | all five cases pass (unowned, absent, unloaded, uninitialized, available) | PASS |
| SP10 | Neighbour-driven establishment | cumulative establishment `0.254137104815 → 0.275025502204`; cover increases by `0.0208883973894`; pressure `0.0919698602929` | PASS |
| SP11 | AWE-2 regression | 100 production steps bounded/valid; repeat delta `0` | PASS |
| SP12 | AWE-2.5 regression | zero-pressure bit-identical delta `0`; 100 steps bounded | PASS |
| SP13 | AWE-3 regression | signal bounded; `NONE` gives zero; memory/depth attribution errors `≈1e-17` | PASS |
| SP14 | Long-term stability | 20,000 exchange rounds finite/bounded, conservation error `0`; 5,000 coupled rounds finite/bounded | PASS |
| SP15 | Time-step stability | exchange partition difference `2.22e-16`; succession partition difference `0` | PASS |
| SP16 | Persistence | NBT round-trip `0`; legacy load, copy/reset, resumed continuity, no duplicate flux all pass | PASS |
| SP17 | Lifecycle and exactly-once application | 4 planned pairs, 4 commits, 0 duplicate-pass pairs, snapshot immutability | PASS |
| SP18 | Performance and scaling | 2/16/256/1024/10,000 locations; bounded per-location work; no global scan | PASS |

### 2.1 SP3 detail

`k = 0.005 s⁻¹`, `Δt = 10 s`, `L_i = 0.2`, `L_j = 0.8`:

```text
f = ½(1 - exp(-2·0.005·10)) = 0.0475812937977…
J = f · 0.6                 = 0.0285487745892…
L_i' = 0.228548774589…
L_j' = 0.771451225411…
```

An earlier draft used `f = 1 - exp(-kΔt)`. SP15 detected that this made the operator
partition-dependent because the pair difference relaxes at `2k`. The corrected coefficient is
`½(1 - exp(-2kΔt))`; unit tests and the equations document were updated. This is recorded here
because it is a real correction found by validation, not a cosmetic change.

### 2.2 SP5 detail

The spatial run and the local-only run start from the same four litter values
`{0.10, 0.20, 0.80, 0.90}`. After 50 exchange rounds the spatial run differs from the local-only
run by at most `0.0911337614874`, while the local-only run retains the initial range. The spatial
range shrinks from `0.8` to `0.733127038485`, which is the expected consequence of conservative
mixing, not a forced gradient.

### 2.3 SP6 detail

For `L = (0.2, 0.5, 0.2)`, the centre loses equal amounts to both sides. The expected centre value
is computed from the observed outer transfer (`0.5 - 2·(L_left' - 0.2)`), not assumed to stay
fixed. This avoids a false expectation: a centre between two poorer neighbours must lose litter.
The outer units remain exactly equal.

### 2.4 SP9 detail

| Case | Result |
| --- | --- |
| Unowned neighbour | no influence, pressure `0`, no exchange, neighbour state unchanged |
| Owned, absent state | condition default `severity 0 / vegetation 1`; pressure `0`; no exchange |
| Owned, unloaded | condition default only; pressure `0`; no exchange; retained state unchanged |
| Owned, uninitialized | pressure `0`; no exchange |
| Owned, loaded, initialized | pressure `> 0`; one planned pair; origin gains litter |

This pins the central boundary rule: a condition default is not a material source.

### 2.5 SP14 detail

- Exchange-only: 20,000 rounds on a 3×3 lattice; every sampled litter value finite and in
  `[0,1]`; total `4.05 → 4.05`; absolute error `0`.
- Coupled: 5,000 rounds of exchange plus production `EnvironmentalProcess` and
  `SuccessionProcess`; all environment values finite and in `[0,1]`; `totalCover ≤ 1 + 1e-9`.

### 2.6 SP16 detail

Five checks:

1. NBT round-trip preserves environment, succession, soil, disturbance and environment tick.
2. A pre-AWE empty compound loads as an uninitialized healthy default.
3. `copy()` preserves state; `reset()` clears it.
4. 10 steps + serialize + restore + 10 steps equals 20 uninterrupted steps.
5. A restored snapshot applies the same single exchange, not a second one.

## 3. Controls A–E

| Control | Purpose | Result | Verdict |
| --- | --- | --- | --- |
| A | Local-only baseline (no spatial exchange) | digest `38c10a25f590a760…`; finite, no spatial terms | PASS |
| B | Uniform spatial field | net redistribution `0`; zero plan entries | PASS |
| C | Heterogeneous spatial field | max spatial-vs-local difference `0.0445057137797` | PASS |
| D | Spatial disabled / zero pressure | equals AWE-2.5 exactly, delta `0` | PASS |
| E | AWE-3 integration | identical ecology gives identical source; a committed exchange changes the next sampled source | PASS |

Control A is a negative control, not a required spatial effect: it confirms that the local-only
trajectory remains available and distinct. Control C is the positive counterpart.

## 4. AWE-2 / AWE-2.5 / AWE-3 regression

| Suite | Result |
| --- | --- |
| `./gradlew test` | **1095 tests, 0 failures, 0 errors, 0 skipped** |
| `verifyReference` | **16/16 PASS**, including `no_minecraft_runtime_startup` and `no_production_source_modification` |
| `verifyPhase2Arithmetic` | **14/14 PASS** |
| `verifyProductionParity` | **28/28 fixtures PASS**; contract `entries=35`, SHA `08d93ecf…` |
| AWE-2 production process | SP11: 100 steps bounded, deterministic |
| AWE-2.5 succession | SP12: zero-pressure path bit-identical, bounded |
| AWE-3 coupling | SP13: bounded signal, zero-source control, memory/depth attribution |

The `verifyReference` run initially flagged the AWE-4 harness as a forbidden Minecraft-runtime
adapter. This was not a runtime launch; it was a type reference in a constructor-bypassed test
adapter. The harness was added to the documented adapter allowlist, the unused `MinecraftServer`
override was removed, and the check now passes with the launch-token scan intact. This is an
engineering correction, not a relaxation of the no-Minecraft rule.

## 5. Rejected mechanisms

Every entry is `NOT IMPLEMENTED`, not a silent omission and not a fabricated pass. Full text is in
`analysis/AWE4_VALIDATION/not_implemented.csv`.

| Mechanism | Verdict | Reason (abridged) |
| --- | --- | --- |
| Nutrient `N` diffusion | NOT IMPLEMENTED | availability index, no conserved mass or hydrology |
| Cover `P/G/Hs/V` diffusion | NOT IMPLEMENTED | occupancy partition; would bypass AWE-2.5 establishment/competition |
| Soil maturity transport | NOT IMPLEMENTED | durable site legacy; would erase primary/secondary distinction |
| Habitat complexity `C` transport | NOT IMPLEMENTED | derived from cover, not independent state |
| Diagonal/corner adjacency | NOT IMPLEMENTED | no shared edge; unjustified kernel |
| Multi-chunk / unbounded dispersal | NOT IMPLEMENTED | needs unbounded search or force-loading |
| Anisotropic wind/water transport | NOT IMPLEMENTED | no justified direction field |
| Global mean-field diffusion | NOT IMPLEMENTED | violates local ownership and no-full-scan rule |
| Duplicate disturbance/recovery propagation | NOT IMPLEMENTED | `SpatialEcology` already owns it |
| Reuse of UTD substrate transport | NOT IMPLEMENTED | different state, units and ownership |
| Player-dependent connectivity | NOT IMPLEMENTED | forbidden by the directive |
| Forced chunk loading | NOT IMPLEMENTED | forbidden; unloaded neighbours are skipped |
| Cross-world transport | NOT IMPLEMENTED | keys are world-scoped |
| Species-specific seed bank | NOT IMPLEMENTED | pressure only modifies the existing gate |
| AWE-6 dormant catch-up | NOT IMPLEMENTED | out of scope |
| Live gameplay validation | NOT IMPLEMENTED / NOT EXERCISED | no Minecraft launch performed |

## 6. Engineering versus live gameplay

| Claim | Status |
| --- | --- |
| Operators are bounded, conservative, deterministic | PASS (headless engineering) |
| Production integration preserves AWE-1/2/2.5/3 | PASS (unit + regression + parity) |
| Boundaries are no-flux / no-source by policy | PASS (engineering) |
| Runtime is enabled in production code | PASS (code inspection + tests) |
| In-game ecological appearance / TPS | NOT EXERCISED |
| Multi-player or long-running world behaviour | NOT EXERCISED |
| AWE-6 dormant catch-up | NOT IMPLEMENTED |
| Optional transport mechanisms | NOT IMPLEMENTED |

No claim is made that AWE-4 improves or degrades live gameplay. That requires a separate live
campaign, which was explicitly out of scope and would have required launching Minecraft.

## 7. Manifest and preserved-campaign checks

Historical manifests were verified, not refreshed.

| Artifact | Result | Expected mismatches |
| --- | --- | --- |
| `analysis/AWE3_MANIFEST.sha256` | 35/39 OK | `AWE_PROGRAM_STATUS.md`, `RegionEcologyManager.java`, `ReferenceSelfTest.java`, `build.gradle` |
| `analysis/AWE25_MANIFEST.sha256` | 24/28 OK | `AWE_PROGRAM_STATUS.md`, `SuccessionProcess.java`, `RegionEcologyManager.java`, `build.gradle` |
| `analysis/AWE2_MANIFEST.sha256` | 18/22 OK | `AWE_PROGRAM_STATUS.md`, `LocalEcologyState.java`, `RegionEcologyManager.java`, `build.gradle` |
| Pinned reference contract | 35/35 OK | none; SHA `08d93ecf…` |
| `validation/UTD_ROAD_ECOLOGY_CLOSURE` | 125/125 OK | none |
| `validation/UTD_ROAD_ECOLOGY_RESIDUALS_20261118` | 18/18 OK | none |
| `validation/UTD_ECOLOGICAL_VISUAL_20261117` | 98/99 OK | pre-existing `tools/logs/latest.log` only |

Why the AWE-3 manifest has new mismatches: the shared status file was updated for AWE-4,
`ReferenceSelfTest.java` gained one allowlist entry for the AWE-4 evidence adapter, and
`build.gradle` gained the `runAwe4Validation` task. The AWE-3 evidence directory itself was not
rewritten. AWE-2.5 additionally lists `SuccessionProcess.java`
because AWE-4 added the propagule overload. AWE-2 lists `LocalEcologyState.java` from earlier AWE
stages. None of these are silent refreshes; the historical manifests and their mismatches are
preserved exactly as the directive requires.

## 8. Incomplete criteria and limitations

- **Live gameplay:** NOT EXERCISED. No visual, TPS, player-perception or long-session evidence.
- **Multi-region concurrency:** the production path services one region per 4-tick gate; the
  harness exercises one region containing up to 10,000 units. It does not run several regions in
  one tick because production does not do so either.
- **Cross-world:** keys are world-scoped by construction; no cross-world test was run because the
  mechanism forbids it.
- **Performance:** headless operator benchmark only; run-to-run variance is large (see
  `AWE4_PERFORMANCE_REPORT.md`). No server TPS measurement exists.
- **Parameter calibration:** `k`, `w` and the decay are bounded model choices, not empirically
  fitted constants. No claim of ecological realism beyond the stated mechanisms.
- **Diagonal and multi-chunk dispersal:** deliberately absent, not partially implemented.

## 9. Final engineering verdict

**PASS** for the implemented AWE-4 mechanisms and their integration, with the following separate
statuses:

- Required SP1–SP18: **PASS**.
- Controls A–E: **PASS**.
- AWE-2/2.5/3 regression: **PASS**.
- Rejected/optional mechanisms: **NOT IMPLEMENTED** (16 documented entries).
- Live gameplay: **NOT EXERCISED**.
- AWE-6: **NOT IMPLEMENTED** / out of scope.
