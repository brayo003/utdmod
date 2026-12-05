# SOURCE_AND_ENVIRONMENT — COMPREHENSIVE_CAMPAIGN_CONTINUATION

Provenance for the bounded checkpoint batch (2026-12-05). Constrained to the
`new_world` project root; no files moved outside it.

## Repository
- Path: `/home/lenovo/Git/new_world`
- Branch: `defect-correction-baseline`
- HEAD: `a63713efcdd286e643ed9a331043da7b9556f75f`
- Working tree: **DIRTY** (owner work-in-progress). Preserved as-is; **no**
  `git reset` / `git clean` / revert performed.
- Modified sources present (owner S3-B correction WIP — do not touch):
  `RegionManager.java`, `RegionPersistentState.java`, `TensionServerTick.java`,
  `LocalEcologyState.java`, `RegionEcologyManager.java`, `SuccessionModel.java`,
  `SuccessionState.java`, `EcologicalVegetationActuator.java`,
  `VegetationEstablishment.java`, `RegionalWeatherCoordinator.java`,
  `HarnessInterventionClient.java`, `ClientLinkedHarnessInterventionRunner.java`,
  `ServerConsoleTestCommands.java`.
- Deleted in working tree by the authorized disk-cleanup pass (heavy data file;
  tracked in git so recoverable; `.md` reports retained):
  `simulation_lab/output/hybrid_relaxation/energy_audit.csv`.

## Build artifact
| Artifact | SHA-256 |
|---|---|
| `build/libs/utdmod-1.4.0-road-ecology.jar` | `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` |
| Deployed server jar `runtime/server/mods/…` | `c62004a8…276cd7605` (identical) |
| Deployed client jar `runtime/client_utd/mods/…` | `c62004a8…276cd7605` (identical) |

NOTE: this build hash differs from the previously recorded target
`6e90f1f1…6afa`; the jar was rebuilt 2026-12-05 06:05. The build jar and both
deployed copies are byte-identical.

## Runtime
- Java: OpenJDK `17.0.17`
- Minecraft `1.20.4`, Fabric Loader `0.18.1`, Fabric API `0.97.3`
- Server mods: `architectury-11.1.17`, `fabric-api-0.97.3`, `Jade-13.3.1`,
  `JustQuests-0.5.3`, `scriptor-1.2.1`, `utdmod-1.4.0-road-ecology`
- Client mods: same set + `baritone-api-fabric-1.10.4`
- Server: `level-name=world_run1_s3b`, `level-seed=20261205`, `-Xmx3G`,
  RCON enabled on port `25575`
- Persistence file: `runtime/server/world_run1_s3b/data/utd_region_state.dat`
  (1350 bytes, SHA-256 `a94554a947b45a1bdd5fe90c3f5a3f30f4f7346b9bea599cbcdd0c5b2096be15`)

## Disk cleanup performed (pre-batch)
Freed ~25 GB (`58G → 83G`) by removing heavy raw datasets while retaining all
`.md` reports (per owner instruction). Removed: `utd_logs`, `data/minerl_minimal`,
`INNA_EVIDENCE_STAGE`, `test_server`, `logs/utd_experiments`, `run/{logs,utd_logs,saves}`,
`tmp/utdmod_root_isolated`, `tmp/utdmod_isolated`, `simulation_lab/mathSim/.venv-utd-marl`,
large non-`.md` files under `simulation_lab/` and `analysis/…` run folders.
