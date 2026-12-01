# PHASE 6 REGRESSION REPORT

**Scope:** verify that the Phase 6 corrections did not change field dynamics, parity contracts,
determinism or existing behaviour, and document every expected output difference.

All commands were run with `--offline` (no network dependency). Minecraft was not launched.

---

## 1. Unit / integration test suite

Command: `./gradlew test --offline -q`

| Metric | Result |
|---|---|
| Test classes | 91 |
| Tests | 622 |
| Failures | 0 |
| Errors | 0 |
| Skipped | 0 |

Focused tests added by Phase 6 were run first and passed, then the full suite passed:

- `com.utdmod.core.RegionIdentityTest` — 2/2
- `com.utdmod.experiment.ExperimentLoggerAccountingTest` — 3/3
- `com.utdmod.tension.ParameterConnectivityTest` — 2/2

**Verdict:** no regression in the existing suite.

---

## 2. Reference contract verification

After the explicit contract refresh, every harness reported the new manifest:

`CONTRACT OK entries=30 manifestSha256=60e71da50148e3ed6faf26e2716890551d7d0d1d542c03deac5f355829a32d99`

| Harness | Result |
|---|---|
| `verifyPhase3Regions` | fixtures=13, refreshes=21, comparisons=441, failures=0 |
| `verifyPhase3Paths` | fixtures=16, comparisons=631, failures=0 |
| `verifyPhase3Actuators` | fixtures=4, comparisons=71, failures=0, catalog_entries=9 |
| `verifyReference` | passed=16, failed=0 |
| `verifyPhase2Arithmetic` | passed=14, failed=0 |
| `verifyProductionParity` | 28/28 fixtures, max relative error ≤ `8.2e-15` |

The region harness still enforces the ephemeral `id` 1..N contract, which is exactly the point of
making `identityId` additive rather than replacing `id`.

**Verdict:** parity preserved.

---

## 3. Determinism

Two runs were repeated into `runs/determinism/` and compared byte-for-byte with the originals:

| Run | Original SHA-256 | Repeat SHA-256 | Match |
|---|---|---|---|
| `P6_growth_long_3x3` | `753da76c359f150f14bf1dece615a4ab19e5729b12329d6e2b7510c1d18a55e7` | `753da76c…` | byte-identical |
| `P6_mixed_all_cells` | `720d40ad9f3db082b9df9db334079361634bb14710f8904e4054e8b6d69ba671` | `720d40ad…` | byte-identical |

Additional run hashes:

| Run | Trajectory SHA-256 |
|---|---|
| `P6_growth_continuous_3x3` | `30c7693d252994b525d8033e3751b92989d760d15ef4d3d0e79bbbacab5e70f0` |
| `P6_saturation_strong_3x3` | `4acc8307f1b724431f1b3d5e19f03183715dbaa55095263882f1c55b0e1c1e0e` |
| `P6_erosion_long_3x3` | `245f8e19aacad33d2eb02601dee925c6fcc614b001fcdf56b6e6ec24284cc873` |
| `P6_custom_0p042_3x3` | `541b419be7de97f5084cbe062d2a89923b22b0440aa291ad2e68e8cd892c174d` |
| `P6_F01_walk_live` | `f7743c3f530183134e4a3724e7a0211922b75b5ff09172ddcc8affc81c6b0109` |
| `P6_F01_walk_dense` | `291e8139970ed4bf4e9c3247ec3b16bda9c7e6768c3e0a0e5f968fe583ddd54b` |
| `P6_F01_mining_live` | `13b09f1b38afc31c4e22e15f6dbcaa723ce8a599e4a9b810aa6b77f3916c37a9` |
| `P6_F01_forestry_live` | `f61523ad5a47a303a322feacac96bd997ecab503016a3f1fb4623d710f88cdd9` |
| `P6_F01_mixed_live` | `28a474e00a25f3042bb4e7cd2b84d72b12a85d0c1a81fa85a48b3fc32d805afb` |
| `P6_F01_stable_band_math` | `bdd7b6396c10190e4fa122b26b1a28f0e3cf08c7fdc67478a8916053c8a308dd` |
| `P6_F01_stable_band_all_cells` | `c4632946327aeb9101d4c879d12e24e8337b3c41b945ea2ded62dad926516b6d` |
| `P6_F01_walk_all_cells` | `fab0841179a65196f374a4f67e9fb374f91453fe1e0130c4bcbf2d1c30017bcc` |
| `P6_F01_mining_all_cells` | `937d88831420406542fcebfb37dad9700449868b83e97a627517b4157f5b8215` |
| `P6_F01_forestry_all_cells` | `62a0bdc112fac401eab894d39da6a4ac3eb3e7cb236733b7a5d486fb9984bc1b` |
| `P6_F01_mixed_all_cells` | `720d40ad9f3db082b9df9db334079361634bb14710f8904e4054e8b6d69ba671` |

To regenerate the full hash list:

```
grep -h "trajectory.sha256" simulation_lab/reference/phase6/runs/F01/*/summary.txt \
  simulation_lab/reference/phase6/runs/F04/*/summary.txt
```

**Verdict:** deterministic.

---

## 4. Behaviour comparison with Phase 5

### 4.1 Field equations

No equation file was modified (`FieldDerivative`, `SubstrateState`, `SpatialStencil`,
`SubstrateTransport`, `RegionalBaseline`, `TensionThresholds` untouched). Consequently the
production-parity trajectories are unchanged; the 28/28 parity result with max relative error
`8.2e-15` confirms it.

### 4.2 Expected differences introduced by Phase 6

| Surface | Before | After | Why expected |
|---|---|---|---|
| `field_summary` region entry | `region_id` only | adds `region_identity` | P1-1; additive |
| `region_summary.csv` | header without identity | adds `region_identity` column | P1-1; additive |
| Lifecycle diagnostics | report ephemeral id | report stable identity | P1-1; prevents false create/destroy |
| Player enter/exit diagnostics | ephemeral id | stable identity | P1-1 |
| Ecology history keys | ephemeral id | stable identity | P1-1 |
| Actuator invocation/success counts | double-counted per chunk decision | counted once per invocation | P1-3 |
| `run_start.git_commit`, `build.txt`, `manifest.txt` | `unknown`/`dev` | manifest commit/version | P1-4 |
| Cover sheet | "Regions formed" = live count; "Peak" = final snapshot | cumulative / active-at-end / session peaks / final mean | P1-5 |
| Config `substrateMemoryGain/Decay` | wrote inert fields | also writes live fields | P1-2; defaults identical |

These are **measurement and orchestration** differences, not field-dynamics differences.

### 4.3 Historical telemetry interpretation

- Historical actuator `total_actuator_successes` for the affected session must be read as
  double-counted (76 records → 152 reported). Raw `actuator_decision` rows remain valid.
- Historical cover-sheet "peak activation 0.0060" was a final-snapshot value, not the session peak
  `0.272052`.
- Historical region IDs are ephemeral; the raw `corrected_region_timeline.jsonl` cannot be re-keyed
  retroactively. No historical file was rewritten.

---

## 5. Corrected F04 experiment (experiment-design fix, no production change)

Pre-registered 3×3 all-loaded geometry, 48,000 ticks unless stated.

| Arm | max D | final D | max D / dynamic capacity | max M | max A | max S |
|---|---|---|---|---|---|---|
| `P6_growth_long_3x3` | 0.016396 | 0.007132 | 0.0077 | 2.2890 | 0.9376 | 0.5 |
| `P6_growth_continuous_3x3` | 0.011009 | 0.003513 | 0.0055 | 1.1791 | 0.1221 | 0.5 |
| `P6_saturation_strong_3x3` | 0.011009 | 0.003513 | 0.0055 | 1.1791 | 0.1221 | 0.5 |
| `P6_custom_0p042_3x3` | 0.011205 | 0.003571 | 0.0056 | 1.3179 | 0.1383 | 0.5 |
| `P6_erosion_long_3x3` (240k ticks) | 1.900000 (initial) | 0.005985 | 0.9500 | 0.0000 | 0.0000 | 0.5 |

- Every arm satisfies `D ≤ depthMaximum (2.0)` and `D ≤ v2ClampMax (4.0)`: no invariant violation.
- Phase 5 G1 failure (`D=2.042594 > 2.0`) occurred on the **1×1** arm; the pre-registered 3×3
  geometry shows strong spatial dilution, so the two results are not directly comparable. This
  difference is expected and is the reason the arm is re-run.
- Erosion fit on the centre cell: 48,001 points, `k = 4.80029e-4 s⁻¹`, half-life **1443.97 s**,
  `r² = 1.000000000`, final `D = 0.005985`. The production erosion law is validated; Phase 5's
  earlier half-life figure came from a different geometry/horizon.

---

## 6. Realistic-input F01 arms (no production change)

Historical live rates compressed onto a 3×3 all-loaded grid; 60,000 ticks.

| Arm | max S | max A | max M | max D | max stability timer |
|---|---|---|---|---|---|
| `P6_walk_live` | 0.5 | 0.0018 | 0 | 0.0098 | 0 |
| `P6_walk_dense` | 0.5 | 0.0126 | 0 | 0.0233 | 0 |
| `P6_mining_live` | 0.5 | 0.0085 | 0 | 0.0184 | 0 |
| `P6_forestry_live` | 0.5 | 0.0028 | 0 | 0.0125 | 0 |
| `P6_mixed_live` | 0.5 | 0.0143 | 0 | 0.0233 | 0 |
| `P6_walk_all_cells` | 0.5 | 0.0006 | 0 | 0.0063 | 0 |
| `P6_mining_all_cells` | 0.5 | 0.0038 | 0 | 0.0157 | 0 |
| `P6_forestry_all_cells` | 0.5 | 0.0049 | 0 | 0.0041 | 0 |
| `P6_mixed_all_cells` | 0.5 | 0.0085 | 0 | 0.0128 | 0 |
| `P6_stable_band_math` (one cell) | 0.5 | 0.0834 | 0.7638 | 0.0121 | 0 |
| `P6_stable_band_all_cells` | **0.991889** | 0.1702 | 1.5010 | 1.0073 | **2914.25 s** |

- No live-like arm raised `S` above neutral `0.5`; this reproduces the live session (max `S=0.5`,
  timer 0).
- The all-cell sub-burst arm proves the gate still works and reaches `S=0.991889` after the
  qualification delay. This is mathematical reachability only, not a gameplay claim.
- The single-cell `CUSTOM 0.0834`/`0.028` arm loses depth (`D=0.0121 < 0.05`), matching Phase 5's
  centre-only 3×3 finding. Expected.

---

## 7. Environment incident (not a source change)

Two Gradle invocations were briefly run in parallel during verification; this raced Loom's cache and
corrupted `minecraft-client.jar` / removed `minecraft-server.jar`. The files were restored from
checksum-verified copies already on disk:

- client SHA-1 `fd19469fed4a4b4c15b2d5133985f0e3e7816a8a`
- server SHA-1 `8dd1a28015f51b1803213892b50b7b4fc76e594d`

After restoration, `verifyReference` and `verifyProductionParity` passed. No repository file was
altered by this repair. Going forward, Gradle tasks are run sequentially.

---

## 8. Regression verdict

| Area | Verdict |
|---|---|
| Unit/integration suite | PASS (622/622) |
| Region parity + id contract | PASS (441/441) |
| Path parity | PASS (631/631) |
| Actuator parity | PASS (71/71) |
| Reference self-tests | PASS (16/16) |
| Phase 2 arithmetic | PASS (14/14) |
| Production parity | PASS (28/28, ≤ `8.2e-15`) |
| Determinism | PASS (byte-identical repeats) |
| Field equations/defaults | UNCHANGED |
| Expected measurement differences | DOCUMENTED |

No blocking regression was found. Live-runtime confirmation of the measurement/orchestration changes
remains pending authorization; see `PHASE_6_RUNTIME_VALIDATION_PLAN.md`.
