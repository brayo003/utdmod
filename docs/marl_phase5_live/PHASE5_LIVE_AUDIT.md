# Phase 5 Live Validation Audit

**Audit timestamp (UTC):** 2026-12-30T09:46:12Z  
**Repository:** `/home/lenovo/Git/new_world`  
**Branch:** `defect-correction-baseline`  
**HEAD:** `541e884238c18cfcd396ae6df5f836440382a7b4` (`2026-12-29 13:49:54 +0300`, `Reorganize Milestone 2/3 files into UTD-MARL and add Stage 5e validation results`)  
**Phase 5 final status:** **`BLOCKED`**  
**Minecraft launched:** **No**  
**Live world modified:** **No**  
**Live trials executed:** **0**

## 1. Scope and mandatory gate

Phase 5 was required to determine whether the corrected Phase 4 Task D environmental
relay-placement mechanism can be validly instantiated through live production
Java/Minecraft pathways: producer → relay location/mechanism → independent receiver
observation → consequential decision → collective outcome, with matched controls differing
only in relay location.

The mandatory pre-launch audit had to verify repository state, protocol, live infrastructure,
production Java substrate/entity/mob/command/config paths, and corrected Task D
specification before any Minecraft launch or world modification. The critical gate required
stopping and reporting a dependency if existing Minecraft mob architecture cannot instantiate
Task D without new experimental mechanics or production changes.

The audit found that no valid live Task D mapping currently exists. This report records the
pre-launch evidence; no server/client was started and no live world, mod deployment,
configuration, or production source was modified.

## 2. Repository preservation audit

At Phase 5 start (snapshot also stored in
`simulation_lab/marl_phase5_live/results/baseline_working_tree_status.txt`):

- Working tree contained 9 pre-existing tracked modifications:
  `build.gradle`, `UTDMod.java`, `TensionHostileEscalationGoal.java`,
  `FieldActuatorRegistry.java`, `MobConditioningService.java`,
  `SpeciesConditioning.java`, `utd-mod-config.properties`,
  `FieldActuatorRegistryTest.java`, `SpeciesConditioningTest.java`
  (`git diff --stat`: 9 files, 138 insertions, 34 deletions).
- Untracked pre-existing Phase 1/2/3/4/corrective docs, simulation-lab evidence,
  `src/main/java/com/utdmod/marl/`, zombie contribution classes,
  `src/main/resources/com/`, and related tests.
- No commit, push, merge, reset, checkout, deletion, or rewrite was performed.
- No production UTD equation, coefficient, integration order, default, or semantics was
  changed by Phase 5.

## 3. Protocols and specifications read

- Full `gameplay_protocol.md` (522 lines), including §10 dedicated-server mode, §11
  resume/recovery, and §12 world-spawn baseline.
- `analysis/AWE_LIVE_VALIDATION/CONSOLIDATED_READINESS_AUDIT/INTEGRATED_LIVE_CAMPAIGN_PLAN.md`
  and related live-validation readiness/evidence documents.
- Corrected Phase 4 Task D reports and protocol:
  `docs/marl_phase4_corrective/TASK_D_CONTROL_REDESIGN.md`,
  `CORRECTIVE_IMPLEMENTATION_REPORT.md`, `CORRECTIVE_EXPERIMENT_PROTOCOL.md`,
  `CORRECTIVE_EVALUATION_REPORT.md`, `CORRECTIVE_CAUSAL_ANALYSIS.md`,
  `CORRECTIVE_DECISION_REPORT.md`, and `simulation_lab/marl_phase4_corrective/`.
- Corrective Task D/E source:
  `src/test/java/com/utdmod/marl/phase4corrective/CorrectiveTaskEnvironment.java`,
  `CorrectiveSubstrateHarness.java`, `CorrectiveContracts.java`,
  `CorrectiveCausalPathwayTest.java`, `CorrectiveBridgeCli.java`.
- Production Java paths: `UTDMod`, `TensionServerTick`, `ChunkTensionData`,
  `ProductionEpochScheduler`, `InterpretationService`, `BoundedInterpretationScheduler`,
  `FieldActuatorRegistry`, `MobBehaviorActuator`, `MobConditioningService`,
  `MobConditioningEngine`, `SpeciesConditioning`, `ZombieSubstrateContributionService`,
  `ZombieSubstrateActuator`, `MarlSkeletonService`, `MarlSkeletonController`,
  `VanillaSkeletonActionExecutor`, `MinecraftObservationAdapter`,
  `MinecraftObservationContract`, `phase2/Phase2ObservationAdapter`,
  `phase2/Phase2ObservationContract`, `ServerConsoleTestCommands`, `HeadlessTestCommands`.

## 4. Historical evidence integrity

Re-verified unchanged before Phase 5 work:

| Artifact | SHA-256 |
|---|---|
| Phase 4 frozen protocol | `38a1a8277b0fa165d0dbb5d96aa380c0b1b37434bbcbf44c4fdb7a635e417d08` |
| Phase 4 frozen models manifest | `dfc535c6f8306e23bd97d3b0fa161e47f2b6582790f465e22978ec0129acf186` |
| Phase 4 analysis summary | `26f0ad8d823f1099f25c37473af06f603b5f97ea930235e3d520b9b36fdb3f01` |
| Phase 4 provenance | `76006e4bbe516326e06d47bd9cfffb6a6622e0a8a848abc9c342c30d3e32e586` |
| Phase 4 parity fixtures | `c4b6f009627d44ba0a94014245ebea32fc28271a915340b6015be21b30d7f05c` |
| Phase 4 normalization | `8a184cb294929903a66a71393bcdda7ffa889e85ab2096f2bfcc774d685bbe1b` |
| Phase 2 provenance | `10a3cb5f229a3387c6590d7d3a521d4a539be490d75f04b2da648afa0b8a6e90` |
| Phase 2 corpus | `f06037b166673322018faa57622f505547f881b584352533593937fc11762673` |
| Phase 2 model | `cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e` |
| Phase 1 provenance | `eaed09b99eb7c177d3e1e77a2a255b981016ba62c74c0713875c38d0741a72a2` |
| Phase 1 corpus | `c5ba85029c427cbe75e136168d725a6fc823331a3aaa56a0de6bd6000728517b` |
| Phase 1 model | `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a` |
| Phase 4 corrective provenance (file SHA-256) | `678d1b4c3551423bac38614fc1bd25cc1c572f16e85d6bed0b566493e4a14165` |

Corrective provenance validation executed:
`python3 simulation_lab/marl_phase4_corrective/scripts/generate_provenance.py --validate`
→ `valid: true`, 607 files checked, 0 errors, exit 0.

No historical Phase 1/2/3, original Phase 4, corrective Phase 4, Stage 5E, frozen model,
report, result, or provenance artifact was overwritten, regenerated, retrained, or deleted.

## 5. Live runtime and world audit

- **Minecraft server/client:** no running `FabricServerLauncher`, `KnotClient`, or
  Minecraft process; no Minecraft window found on `DISPLAY=:0`.
- **Runtime environment evidence from latest server log**
  (`analysis/AWE_LIVE_VALIDATION/runtime/server/logs/latest.log`, SHA-256
  `80c2e5a2b6edb4edd3e28ad4a5544afdcf2f8f3bcde94eecf4d2dcd513aa1b5c`):
  Minecraft 1.20.4, Fabric Loader 0.18.1, Java 17, 48 mods including
  `fabric-api 0.97.3+1.20.4`, `jade 13.3.1`, `justquests 0.5.3`,
  `scriptor 1.2.1-1.20.4`, and `utdmod 1.4.0-road-ecology`.
- **Active server properties**
  (`analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties`, SHA-256
  `cfb4120d2a47c28d25354c28f530fdc194eed4723ba391bf06a2bf5517d4dcbb`):
  `level-name=world_rc_s3g_d1_corrected_20261219_r2`, `level-seed=20261205`,
  `server-port=25565`, `rcon.port=25575`, `enable-rcon=true`, `online-mode=false`,
  `difficulty=easy`.
- **Active world:** `analysis/AWE_LIVE_VALIDATION/runtime/server/world_rc_s3g_d1_corrected_20261219_r2`
  last saved 2026-12-20 06:16; contains `level.dat` and
  `data/chunk_tension_data.dat` (5,034 bytes) plus prior region state, player data, and
  telemetry. It is already modified/contaminated by prior S3-G/D1 live work and is not a
  clean Phase 5 world.
- **Active deployment JARs:** server and client
  `analysis/AWE_LIVE_VALIDATION/runtime/{server,client_utd}/mods/utdmod-1.4.0-road-ecology.jar`
  both have SHA-256
  `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`.
- **Local build JAR:** `build/libs/utdmod-1.4.0-road-ecology.jar` has SHA-256
  `bc31c9f54a7fcee56bc1a83395a0ab67a650344e985f09d2800a03ab5459bba2`;
  it is not deployed to the live server/client directories and contains uncommitted
  Phase 1/2 skeleton and zombie-contribution classes only.
- **Runtime config snapshot** (latest experiment metadata
  `analysis/AWE_LIVE_VALIDATION/runtime/server/logs/utd_experiments/2026-12-20T05-31-06/metadata.json`):
  `substrate_transport_gain=0.08`, `substrate_activation_decay=0.45`,
  `substrate_memory_gain=0.02`, `substrate_memory_decay=0.0002`,
  `substrate_memory_influence=2.0`, `substrate_field_depth_radius=0.0`,
  `substrate_field_depth_effect_k=0.1`, `configured_substrate_clamp_max=1.5`,
  `effective_v2_clamp_max=4.0`, `substrate_gameplay_tuning_enabled=false`;
  log shows `modalEnabled = false`.

## 6. Audit conclusion

The audit did not authorize launch. The live artifact lacks all MARL/zombie-contribution
classes and Task D config keys, and the current source only provides unrelated Phase 1/2
skeleton policies plus per-chunk zombie impulse conditioning. Neither path can instantiate the
corrected Task D producer/relay/receiver mechanism with live mobs. The critical gate therefore
fails and Phase 5 is **`BLOCKED`** before implementation, deployment, world creation, or live
execution. Detailed mapping and dependencies are in `PHASE5_ARCHITECTURE_MAPPING.md`.
