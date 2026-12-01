# 01 — Repository and source inventory

Root: `/home/lenovo/Git/new_world`. Source inventory is the working-tree content at audit time, not HEAD-only. Production Java count: **289**.

Status definitions: `FULLY INSPECTED` means the whole file was read; `SECTION-INSPECTED` means relevant methods/sections were read; `METADATA ONLY` means path, declarations and imports were enumerated but implementation semantics were not verified; `NOT INSPECTED` means no meaningful content review. This is an honest per-file accounting, not a claim that all 289 files received a semantic audit.

Files receiving section-level semantic review (selected whole files and relevant execution methods):
- `src/main/java/com/utdmod/UTDMod.java`
- `src/main/java/com/utdmod/core/RegionManager.java`
- `src/main/java/com/utdmod/core/RegionPersistentState.java`
- `src/main/java/com/utdmod/core/TensionServerTick.java`
- `src/main/java/com/utdmod/coupling/EndogenousCoupling.java`
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`
- `src/main/java/com/utdmod/ecology/SpatialEcologyTransport.java`
- `src/main/java/com/utdmod/ecology/TensionSpawnEcology.java`
- `src/main/java/com/utdmod/field/FieldActuatorRegistry.java`
- `src/main/java/com/utdmod/interpretation/InterpretationService.java`
- `src/main/java/com/utdmod/tension/ChunkTensionData.java`
- `src/main/java/com/utdmod/tension/FieldDerivative.java`
- `src/main/java/com/utdmod/tension/SubstrateState.java`

## Production Java file register

| Path | Package | Declared types | Lines | SHA-256 | Git status | Inspection status |
|---|---|---|---:|---|---|---|
| `src/main/java/com/utdmod/UTDMod.java` | `com.utdmod` | UTDMod | 141 | `ee798ea33495fa7c83a3c9f362df0bd2e84473805016a0baf08906c94bcdb26d` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/UTDProfiler.java` | `com.utdmod` | UTDProfiler | 23 | `2e4c5de3ecd879c4730919da1758668f6d85a7967929f50bc1bc8ae574627461` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/WorldgenHooks.java` | `com.utdmod` | WorldgenHooks | 13 | `ba033d1ab395ef7656e7fed4b742ad9c7f8b1759bd20db5b99f8df08a60ca44f` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ai/TensionEndermanBehaviorGoal.java` | `com.utdmod.ai` | TensionEndermanBehaviorGoal | 46 | `4e573b594b22fd309e65edd7ba3e37beff93d1349628a81af3656cc462e6a47b` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ai/TensionHostileEscalationGoal.java` | `com.utdmod.ai` | TensionHostileEscalationGoal | 52 | `c97263ae819fa6653ecdc15f1683f4bac323c51c7fae9b7d2331c270a8eccaf1` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ai/WraithAvoidancePenaltyGoal.java` | `com.utdmod.ai` | WraithAvoidancePenaltyGoal | 48 | `afe4247713bd62c454dec8a2abda050ec8d8c7a6648bb417dcd2f81625fbd306` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/api/SubstrateEvent.java` | `com.utdmod.api` | SubstrateEvent | 55 | `0c12401479a432c0d88bed55e33317248ba031184e51ea50e8b43f117075d627` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/api/SubstrateEventSink.java` | `com.utdmod.api` | SubstrateEventSink, ApplyResult | 69 | `7030c6ffb596785ee66f91fe33a12096276b7bfb53b2b397526806781751da11` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/api/SubstrateEventValidator.java` | `com.utdmod.api` | SubstrateEventValidator, RejectReason, Result | 89 | `2afe6c0aa8f9dc19637030b28beb742924acc133328fb4cbdc7f2dcbf171929f` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/api/UTDEnvironmentApi.java` | `com.utdmod.api` | UTDEnvironmentApi, Availability, EnvironmentSnapshot, RegionChangeType, RegionChange, RegionChangeListener | 200 | `484961a05124d5f0b0dd93234b270e6e86fcf2e4f263509601aa5bfe3e477742` | untracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/api/example/CompanionCropGrowthAdapter.java` | `com.utdmod.api.example` | CompanionCropGrowthAdapter | 60 | `10fc97c140e7413f1b078837c730ebcde7bdcd7bf38d150062b950a7117ccecc` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/block/RitualBlock.java` | `com.utdmod.block` | RitualBlock | 65 | `eafcad3df62dc337a8084a08996fe238af6069ed3892d37ce8d4dc5ad6074379` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/block/RitualBlockEntity.java` | `com.utdmod.block` | RitualBlockEntity | 14 | `3ed2a5d3d8fde2c41bc43af2348822efaa8b8173e36b53b143803053d0ccaed4` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/blocks/CustomBlocks.java` | `(default)` | (none detected) | 1 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/ClientFeelingCounters.java` | `com.utdmod.client` | ClientFeelingCounters | 18 | `9e1a4a118a7a9e90ae5cbd920149c2f7d872191373fbe58252dc0c1a1bcb71aa` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/RegionHudConfig.java` | `com.utdmod.client` | RegionHudConfig | 19 | `ab7f1022e53e949a787f478fdff752e1ed5341a15796770d4db9665f3b933c2f` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/TensionKeybind.java` | `com.utdmod.client` | TensionKeybind | 78 | `5a1239c7ae2d209dd59c04c886a72ca536c0101df8711d9745341b2e4a636326` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/TensionSyncState.java` | `com.utdmod.client` | TensionSyncState | 160 | `8f8dae34a6b9c546a59313fcbc6cec181a18cb548c87ac734cd97718489583dd` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/UTDModClient.java` | `com.utdmod.client` | UTDModClient | 76 | `cd633faeef87f3871f8f7582fc2b6a51eeb87d151c8848e081bcd1d5a17740d1` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/client/UTDModClientInitializer.java` | `com.utdmod.client` | UTDModClientInitializer | 16 | `34c6f667e663dbc3e09a8aae89095347618c3bd2377f435bb5afa8c5ad7a43ba` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/client/UTDSoundTickHandler.java` | `com.utdmod.client` | UTDSoundTickHandler | 6 | `d419f6daacf7eb879c6d36119cfb43546a8b3403bf81af9c64f354670c79482c` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/audio/UTDAudioManager.java` | `com.utdmod.client.audio` | UTDAudioManager | 153 | `c4fe8dcae0b39fa8e28c1763d95daa088432888bf5725003f316796d9f790dcc` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/config/TensionOverlayConfig.java` | `com.utdmod.client.config` | TensionOverlayConfig | 27 | `50b8cf0a31e4f9dbf84b421a4d501345d5a5429a2202d5d11e6bffd06dc24294` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/model/TensionSerpentModel.java` | `com.utdmod.client.model` | TensionSerpentModel | 48 | `03423002d5dea6ac98023be80e3e49f5ab4016a7bfcb5e07715eb689480fc298` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/model/TensionWraithModel.java` | `com.utdmod.client.model` | TensionWraithModel | 48 | `fdd4b5556d0dace3f47472d5e2612f357b50475668f85649e6b7ed4dd3b93cde` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/overlay/TensionMeterOverlay.java` | `com.utdmod.client.overlay` | TensionMeterOverlay | 37 | `ec8281f1501bd23555f2028ee88393611c76db34021474f539fa6aa9490d14c2` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/research/BaritoneClientIntegration.java` | `com.utdmod.client.research` | is, at, BaritoneClientIntegration, that, Reason, Availability, must | 136 | `a9720051f98df5b755bb04b133507b2f4ad4e8b5baaaf12d9954ff7210d37783` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/research/ClientBaritoneExecutor.java` | `com.utdmod.client.research` | references, is, ClientBaritoneExecutor, ShelterSchematic | 219 | `72b4d79b8b9f7bacbe2aab4b2f8fcd6a3fd47641e7abba068683fa2214698cef` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/research/ClientResearchExecutor.java` | `com.utdmod.client.research` | is, ClientResearchExecutor | 54 | `ad84f7bb1a1363473a9b98983b168f6865eb801a66bdfd6df4e76947cd079118` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/research/HarnessInterventionClient.java` | `com.utdmod.client.research` | HarnessInterventionClient, ReportSink | 322 | `aa5651b7a4d6784f7540f1c1da980c9d125b3a51e59f7e24477b3870ccfa911a` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/research/NoOpClientResearchExecutor.java` | `com.utdmod.client.research` | NoOpClientResearchExecutor | 77 | `de13b4f6c14f300c3fbe0ad9cc97632bfae121bdd1df954cc0cd56cd516af698` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/research/ResearchClientController.java` | `com.utdmod.client.research` | path, ResearchClientController | 126 | `c45467b846714e94c385ae15726137d8cacd2a82d724aa3246daadd32e52c2de` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/ui/TensionHud.java` | `com.utdmod.client.ui` | TensionHud | 125 | `30ea23f25652bb108a8536e6708745024d7e932e92af505a1cde4c99488b19b3` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java` | `com.utdmod.client.visual` | ClientRegionPresentation | 270 | `c51ee871d9fb8439de8f2c18f45cf60a6081d8617d404dda0d798e05205a6d19` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/visual/ClientRegionalAtmosphere.java` | `com.utdmod.client.visual` | ClientRegionalAtmosphere | 47 | `128bc97855375de92dbaa9756b12d7b3a88e5d7316afebe964e191e357b9ee05` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/visual/RegionPresentationProfile.java` | `com.utdmod.client.visual` | RegionPresentationProfile | 221 | `696e075f6e956fe8118e1e784db570d57b2625121f3cd2bd58688438bbb37cf8` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/visual/SubstrateOverlayRenderer.java` | `com.utdmod.client.visual` | SubstrateOverlayRenderer | 72 | `b14cb3412cc2df35911d19525edf182e1dcda0203369ab6a572aedbaca3c2d30` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/visual/TensionParticleTypes.java` | `com.utdmod.client.visual` | TensionParticleTypes | 23 | `16501082271139dc7fbce5f556cf56e42cd646353d498495ca17c047e4f900ca` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/visual/TensionScreenOverlay.java` | `com.utdmod.client.visual` | TensionScreenOverlay | 106 | `f036b4cb8f7915f2b19c9ae35ab24bafbf7978940fb1c5696715462c892070f7` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/visual/TensionSerpentRenderer.java` | `com.utdmod.client.visual` | TensionSerpentRenderer | 135 | `3594b7a835842e8a84776b246e6261ce13eafe85d225f0dfeeab53995be3ff3d` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/client/visual/TensionWraithVisualEffects.java` | `com.utdmod.client.visual` | TensionWraithVisualEffects | 34 | `a480da4ddc0362a8dbbeddafe2814fbaf78df2e7ef6e32b6a44e16ad06ea9f71` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/command/ExperimentCommands.java` | `com.utdmod.command` | ExperimentCommands | 142 | `b442831e8e64c553896e3da34857a84be46817f28c33fd80fe505ea27f4af4f5` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/command/HarnessCommands.java` | `com.utdmod.command` | HarnessCommands, for | 302 | `e2af9a945caba8d5b034e2e412f6686acb1d0fed6c2cad8225033a4ba626fb35` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/command/HeadlessTestCommands.java` | `com.utdmod.command` | HeadlessTestCommands | 250 | `e0a9a90ccf8daa867fad25cc5e026e30ad8ba19800f20df6e15af4b69b9bda15` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/command/ResearchBotCommands.java` | `com.utdmod.command` | ResearchBotCommands | 548 | `b1f487069254d2ddc3aa61f0ca230b0d26f6d9569f4e8f711431941850af3e21` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/command/ResearchCommands.java` | `com.utdmod.command` | ResearchCommands | 139 | `f5f3f83edbb2ba501cefbc3cc21f04a1bed3efc4896ba7feb372a0c5dd097713` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/command/ServerConsoleTestCommands.java` | `com.utdmod.command` | ServerConsoleTestCommands | 397 | `cf66550a77b3d6e7edfcceaa52d4a412975c5967b2a2e78d90774c71c38aeeb6` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/config/UTDConfig.java` | `com.utdmod.config` | UTDConfig | 59 | `a4f4ef2729fc2913305b1f5dbefb749d5fbea053646feb55c5cc76f44aabbc00` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/core/ActionBarQueue.java` | `com.utdmod.core` | ActionBarQueue, Entry | 99 | `abd52243d4b1a6f3068f5bf7fe7fb197f0ddcc974a48da2d45af849b05f318f5` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/CouplingSplit.java` | `com.utdmod.core` | CouplingSplit | 35 | `67f4a586a95268b2db160c3c9ce433d29e897dd13e5aca024a406eef1a6d846e` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/Region.java` | `com.utdmod.core` | Region | 246 | `f4b5d97fb5d036578c0503b338b274b78bee356998f1e90f134c473f8e2a1ed3` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/RegionDiagnosticsManager.java` | `com.utdmod.core` | RegionDiagnosticsManager, EcoState, RegionSnapshot, Agg | 157 | `67b73dbf43fb8071c40da715db4e80a3f8421e1117cf2ff8dc09abf8e3399e2e` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/RegionManager.java` | `com.utdmod.core` | RegionManager, ChunkKey, IdentityAssignment, that, whose | 697 | `78cf6b178205b9060e8ddeb5bd612ac517a359c61f36beded36125b52bec4a07` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/core/RegionPersistentState.java` | `com.utdmod.core` | existed, whose, RegionPersistentState, contract, RegionRecord, matched, LocalUnitRecord, contract, set, contract, has, does, TensionServerTickHelper | 610 | `17069a4c3b7a00839ff536cdc6816bc8c07d5db99e359db6391057523ab5ab30` | untracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/core/RegionState.java` | `com.utdmod.core` | RegionState | 10 | `11a841f7680e46aa4324ecf6c330b92c651cb1d66da72f510cd875fe29fbcf92` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/TensionActivityLedger.java` | `com.utdmod.core` | TensionActivityLedger | 55 | `9203a049951c18e23469c3f827f83f4022086414ef8e3ac471f96f280ad9e917` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/TensionEvent.java` | `com.utdmod.core` | TensionEvent | 36 | `bfa1b2354aa7776ecf1ca536bb37dc728eb873879c95dd10ff97476244a925d0` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/TensionManager.java` | `com.utdmod.core` | TensionManager | 242 | `a5400c9526678a38bf5634a6fad4e47d056f4a9a8545f3ae551ed7b698991597` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/TensionServerTick.java` | `com.utdmod.core` | TensionServerTick | 512 | `186e2e6b6036a6c558b2b651830bb7a71f5b3f621c3a294449c8e88e7cdb86ab` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/core/TensionTraceClock.java` | `com.utdmod.core` | TensionTraceClock | 20 | `0d270dd47fb36112f0ff4054a6d87260cc972ac97c8d03e5a55b1a0972252afb` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/TensionTraceLogger.java` | `com.utdmod.core` | TensionTraceLogger | 109 | `cf443bfa489005cf617fc3f30e35a2f8d46fed091934d879fa62ba30e4747bab` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/TensionView.java` | `com.utdmod.core` | TensionView, reference, return | 27 | `3436bc42e677314f3d59505ee64562b0209830bb01399f5e303f282b4154754a` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/core/TerrainMutationSafety.java` | `com.utdmod.core` | is, TerrainMutationSafety, GroundMaterial | 194 | `077f7548c3c43fea6cc990842f9eefc6a03d1f603382446e26ee259ae344a0d1` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/coupling/EndogenousCoupling.java` | `com.utdmod.coupling` | EndogenousCoupling | 152 | `013a5a91b746540dfca68c1cc8d60a93b63def3be4dde7e8773de3fc521c1e62` | untracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/coupling/EndogenousProvider.java` | `com.utdmod.coupling` | EndogenousProvider | 23 | `32bc1080da97efc32f2a3b45cdf203e96fa5e1d7fe65f795f0fca57a14f28cea` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/coupling/EndogenousSource.java` | `com.utdmod.coupling` | EndogenousSource | 61 | `06eadb4715e31da283e5be102612d8e924416a20ea8260f91112cdb964ffef68` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/debug/AIDebugLoggerTest.java` | `com.utdmod.debug` | AIDebugLogger | 69 | `91c6538168c5708b69f2b49e71786db4256839ae76af2afb250b9efc34497ea3` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/diag/DiagnosticLogs.java` | `com.utdmod.diag` | DiagnosticLogs, cannot, is | 467 | `510cda111afde58d5fe65f99523139bc1c143b42e69dedbdf97639c232eccca1` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/diag/InvocationProfiler.java` | `com.utdmod.diag` | makes, InvocationProfiler, Snapshot | 141 | `2aca650c4757df2f99e20e75ec77c3ae687f554405d8bb7658c810ed94e7e953` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/diag/TickTimeProfiler.java` | `com.utdmod.diag` | TickTimeProfiler, Snapshot | 163 | `e08453724962bdd8d37631ffb90396600ae555e6996f7188307eae7b1aaee0fa` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java` | `com.utdmod.ecology` | DisturbanceInterpreter, EventType, Breakdown, ordinal | 175 | `c2254f42a6bb68d85fff119f847173efa7743aaad5d7a76a4210d8a1765d81bb` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/DormantEvolution.java` | `com.utdmod.ecology` | is, DormantEvolution, Plan | 181 | `6cc60d66fadec98f1cbc377a1980a55ce4a43effc0a2165a75f7f8fc028b93e7` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/EcologicalEndogenousCoupling.java` | `com.utdmod.ecology` | owns, EcologicalEndogenousCoupling | 59 | `e789bdd33809e85778fa998001e8de725c0f4a0b3f8e08ebf76ad07e0a28cae7` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/EcologyPolicy.java` | `com.utdmod.ecology` | EcologyPolicy | 13 | `ef9602d41b517dab36302b44e94c476a704551a9dc0aa09a6793a9398be0baa9` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/LocalEcologyState.java` | `com.utdmod.ecology` | LocalEcologyState | 268 | `f2d95bd1518b675e943e39cb82576614200393de7e6eda14072ba27af41cf475` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | `com.utdmod.ecology` | RegionEcologyManager, RegionalSubstrateState, SurfaceTreatment, LitterExchange, so, LocalKey, EcologySnapshot, into, still, LocalSnapshot, LocalEcologySnapshot | 2042 | `3a9a362c9cf8ca288039812a80d9a949ff1714dd3b1b653ba249a833e8c10aae` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/ecology/RegionHistory.java` | `com.utdmod.ecology` | RegionHistory | 94 | `509d6102a6a7579af6f3f3b418599c7fe052234667d51d1b8429e55c28c330fe` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/SpatialEcology.java` | `com.utdmod.ecology` | SpatialEcology, Summary, ordinal | 228 | `c757df60bfc9a790670826a7f348b4996f2dd4748e1abc6c33c71a82e8baf06f` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/SpatialEcologyTransport.java` | `com.utdmod.ecology` | can, SpatialEcologyTransport | 230 | `076e03e123fc72086042a374b0c68d1ff4523247f76077889c23c70dd6c895de` | untracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/ecology/SuccessionModel.java` | `com.utdmod.ecology` | deliberately, SuccessionModel, Family, Stage | 331 | `a1be01432c3eaa5773fdd297912b96a3fea196627d8cecd5b5e8a8bbf9b2e4d8` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/SuccessionProcess.java` | `com.utdmod.ecology` | adds, with, growing, or, that, nutrient, is, SuccessionProcess, must, vulnerability, Report, Step | 477 | `3205be098a5205006592b2388d388839bcac11fc595cae011d39b0a532734b96` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/SuccessionState.java` | `com.utdmod.ecology` | written, SuccessionState, written | 287 | `05d0d2de6b9a92950506497ce10705815af420c0ac30302b4c1f22eb35e73c19` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ecology/TensionSpawnEcology.java` | `com.utdmod.ecology` | TensionSpawnEcology, Context | 148 | `b11bf2f46ceb43dfab716ef4c5f1f86b79c2ea6669c46c0856ee9834bd60aa37` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/ecology/VisualPattern.java` | `com.utdmod.ecology` | is, is, VisualPattern, Cover, DegradationPlan, RecoveryPlan | 503 | `70425545817edd3819b2ea4d889f071e40dfd7aaecbbafd6b11b5210714156b9` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/entity/TensionSerpentEntity.java` | `com.utdmod.entity` | TensionSerpentEntity | 111 | `fc7aac04581ecda15e550176d09af44b040e1e4ab3c1cefa003960bf55845e7b` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/entity/TensionWraithEntity.java` | `com.utdmod.entity` | TensionWraithEntity | 96 | `bb1a82b7ed43c2b2fe637bbf55bf1a5457767b2bedfac1cc36aaeca03c5fcc3e` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/environment/DeterministicNoise.java` | `com.utdmod.environment` | DeterministicNoise | 99 | `e4e9d2368ba1cd50dc18f8d2e911883779054e759aa86bd700974e866a6914e8` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/environment/EnvironmentContext.java` | `com.utdmod.environment` | intentionally, EnvironmentContext | 70 | `cb9c133953cb3d5c2b62bf99f4d9651794291cc8b4fcdc81ca1cc130952ff0b4` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/environment/EnvironmentalInitialization.java` | `com.utdmod.environment` | EnvironmentalInitialization | 39 | `a665fcf7982dc5c20497422fa50a9513ebf9730a3c6c80c7a5d9bd511b9d1a7c` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java` | `com.utdmod.environment` | EnvironmentalInitializer | 124 | `d01f755512ddf6ec493eb3d595ab0410f427b184d4285c96c127b6c5ab8b6698` | untracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/environment/EnvironmentalProcess.java` | `com.utdmod.environment` | EnvironmentalProcess, FluxReport, Flux | 291 | `c6c8da0d1e9138f9c2ee3d3bb24e0ed72b6b58e7d1fc1aea749268232315eb92` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java` | `com.utdmod.environment` | is, EnvironmentalScheduler | 52 | `d980bccb0615c0e5d42cb79842da43380b6806491c6f505938d7ebfe96efc045` | untracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/environment/EnvironmentalState.java` | `com.utdmod.environment` | does, EnvironmentalState | 238 | `d4f25c5f66d3fbb143c8e631c565cf8af444cc521593de80e8f376187681bec8` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/environment/MinecraftEnvironmentContextSource.java` | `com.utdmod.environment` | that, MinecraftEnvironmentContextSource | 108 | `ec92c2b89e1573f3c4763cc0e970acf5c79c3ecd7643b44526b8a2e621b2c085` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/event/LivingEntityDamageEvents.java` | `com.utdmod.event` | LivingEntityDamageEvents, AfterDamageCallback | 33 | `4626b96468ddb7a52adbdc2a0fc7657ba778cadee2bc0c10046f8de71a566599` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/event/TensionEvents.java` | `com.utdmod.event` | TensionEvents, PendingPlacement, PendingFire | 418 | `dbcd9f9b82f4e336c3ebb5501728cce56089b9c987fe0678c9ebd09b31c2a200` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/event/TensionMobHooks.java` | `com.utdmod.event` | TensionMobHooks | 62 | `623b93909ca0b9c2d58c9d4e8a80e577cbe047771946f71c9a4634204a8c7d17` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/ActuatorOutcome.java` | `com.utdmod.experiment` | ActuatorOutcome | 23 | `287b5f4cf55a12efb32f391c606e696c8049692c439bfb561691b9b3982bbc92` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/ExperimentLogger.java` | `com.utdmod.experiment` | ExperimentLogger, RegionStats, is | 1449 | `658070ce73ea9afae36fef9e2cbefa850f9d317b9ac72842d1be43a4836d3155` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/ExperimentTelemetry.java` | `com.utdmod.experiment` | ExperimentTelemetry, Test1 | 113 | `0b03f206284b2882b3659c7274d3a8350bc95c0ec49e20002bc4a5932118985f` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/ClientLinkedHarnessInterventionRunner.java` | `com.utdmod.experiment.harness` | ClientLinkedHarnessInterventionRunner, Transport, PlayerTransport | 364 | `76e1c784102f6977c1e67c85493030fad492885fa02d459047dee7a4fa9658aa` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/ConstructionProtocol.java` | `com.utdmod.experiment.harness` | ConstructionProtocol, docs | 74 | `e17814b7b2b808502bd7714086a86881daf776c9a895cdc7fdbe9a23c314febd` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/ExperimentHarness.java` | `com.utdmod.experiment.harness` | ExperimentHarness, flags | 317 | `87e3b9ad98ab2e78317a029f07f4ae458234ea9c00359ddcf3b4053e623cbc6a` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/ExperimentHarnessManager.java` | `com.utdmod.experiment.harness` | plus, ExperimentHarnessManager, artifacts, ArtifactSink | 148 | `84f219fbf9af80ceb93defa55e8f5054cee7a8bd8d3afb284de8cf104ef4ce30` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessAnalysis.java` | `com.utdmod.experiment.harness` | HarnessAnalysis, the, to, ClassificationLabel, ExperimentClassification, has | 516 | `89fa3c0034f00f9e113dbad37b7a5b0488f5f451767a65f8525b463c99a857d6` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessArtifacts.java` | `com.utdmod.experiment.harness` | HarnessArtifacts | 55 | `e3795eb4502c674c68696c79ca45b9597e9e36fb428b70740228395128774774` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessControls.java` | `com.utdmod.experiment.harness` | HarnessControls, Validation | 65 | `96fad4449307ee67a7eae85fabf882a4acde6327181b915198fd0cc69a40ec8c` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessInterventionAction.java` | `com.utdmod.experiment.harness` | HarnessInterventionAction | 29 | `b37ad715ed152ac39022d82697b5c9a5bf5299661ab0ecd6f3e0cc5165a05f58` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessInterventionOutcome.java` | `com.utdmod.experiment.harness` | HarnessInterventionOutcome, Status | 117 | `688af5be5c70d03a22135235373ddfc1b88d63375c7065797d67153e799b29da` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessInterventionRegistry.java` | `com.utdmod.experiment.harness` | HarnessInterventionRegistry, Session | 178 | `d287c43f74d196d2857f44414e2a3b8394b3b8bdca7a2a4f910ac32158ecf36f` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessInterventionRunner.java` | `com.utdmod.experiment.harness` | HarnessInterventionRunner | 51 | `c48cebd5ea7246a2cd1dd515ae3c99c8ed39a80c73f9c0b4d217d0fccf13cfc5` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessInterventionSpec.java` | `com.utdmod.experiment.harness` | HarnessInterventionSpec | 57 | `3eceb064a0f3c2dcc14d954067dc9978dbe3460021dd01810aafca2d2c92f59a` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessInterventionState.java` | `com.utdmod.experiment.harness` | makes, HarnessInterventionState | 64 | `5764ea481eff998f7bfaf1a13a02224903a0be82a1714f22e33cc31564035132` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessJson.java` | `com.utdmod.experiment.harness` | HarnessJson | 115 | `f89d72871fa66cc216d295d7a901a10d128339cf6e7a87949201dca461221ee1` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessLifecycleState.java` | `com.utdmod.experiment.harness` | HarnessLifecycleState | 27 | `5d74514bd1b6ce682c7a3cee4b20a1d540c5e41163e7be50b99355d2474cacdf` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessMetadata.java` | `com.utdmod.experiment.harness` | HarnessMetadata, Builder | 168 | `71b6b36b2531e30593f5a1f79eb6243551f8947e89f496803ce85a719b5c1ebb` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessObservation.java` | `com.utdmod.experiment.harness` | HarnessObservation, Builder | 171 | `37dd9900cac551ed7ff10bf86ae0c68c34254f36c6bf51f3fe5e7e8502efc467` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessObservationSource.java` | `com.utdmod.experiment.harness` | HarnessObservationSource | 26 | `20a1a494b66d60d799a97b2475635ed940c1065541634161d4c5ae79ef9c5a69` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessOperatorFactory.java` | `com.utdmod.experiment.harness` | HarnessOperatorFactory | 42 | `70d669c44ea5b4ab105455c0b55086bc33e58c407b242bee7d3ead75e4665ff2` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessProtocol.java` | `com.utdmod.experiment.harness` | HarnessProtocol | 55 | `2dc2ec6e36c2b0d15839b41c69275b7bc081100329f714511d6327ba9add28bc` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessProtocolType.java` | `com.utdmod.experiment.harness` | HarnessProtocolType | 12 | `7d57b2ed2f6721a0e36127ba7528d695360498c32de1171089a93bd7aff4a3d3` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessProvenance.java` | `com.utdmod.experiment.harness` | HarnessProvenance | 77 | `bc257bb101f3dad74e95b7b3ffd6d9ddd72df62b1e69ec4e407ac40f9dba68cc` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessRecord.java` | `com.utdmod.experiment.harness` | of, HarnessRecord | 101 | `c493df277abae86e566113724577a09ec6194d33d82c3254bf73ef2f614d96cf` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/HarnessReportWriter.java` | `com.utdmod.experiment.harness` | and, HarnessReportWriter | 114 | `a4c95d1726e6c810947bcdc8f7a173bbcbb44cbffbeba0fdacf0b26c3be10b97` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/InterventionBlockLedger.java` | `com.utdmod.experiment.harness` | of, InterventionBlockLedger, Result, Active | 211 | `50438af304a95059365e8f8327236eff42d5cc46346957cc75c6bcfe6346c4f0` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/MiningProtocol.java` | `com.utdmod.experiment.harness` | MiningProtocol | 61 | `a3a50628c8e6d65f6154a6f3b51bb8e1944dd7db9b3b46da617a2d080c18dc59` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/MovementProtocol.java` | `com.utdmod.experiment.harness` | MovementProtocol | 61 | `68435d53aef61ae856f57e17c3f20f4693f4c0190e437d0e8d7763161270cf23` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/NoOpHarnessInterventionRunner.java` | `com.utdmod.experiment.harness` | NoOpHarnessInterventionRunner | 49 | `a83609104c9948377ae4f34515059c9c125a3b06d72f023a95671bf394eec40b` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/ResearchAgentInterventionRunner.java` | `com.utdmod.experiment.harness` | depends, ResearchAgentInterventionRunner | 167 | `2c263f19219899b0e2c47459f5f15f27e5b141ea1b242a2aa876d50bdc987742` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/ServerHarnessObservationSource.java` | `com.utdmod.experiment.harness` | ServerHarnessObservationSource | 105 | `645ec30bbfd238bb28999ae8d0b27b1a80b47442621294b771e434e493248755` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/experiment/harness/ServerSideMiningRunner.java` | `com.utdmod.experiment.harness` | ServerSideMiningRunner | 175 | `d3c95bcfa9fb3c16db4d097b4c097e46286e230fccf44cd359485c8cda0bb171` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java` | `com.utdmod.field` | EcologicalVegetationActuator, to | 408 | `dcb1f8ec0adf45f7f8029a6191392d4dd09a7614237fa39cca495ffb709b16d7` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/field/FieldActuator.java` | `com.utdmod.field` | FieldActuator | 23 | `69149762fab44c7e7dbbb641b059eac86f7a201742225079817837a8eaef4d6b` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/field/FieldActuatorRegistry.java` | `com.utdmod.field` | FieldActuatorRegistry | 83 | `d4c9f8cc983ac602272075997658b8e3ddcf8bb582ed9963b42069a827cd705b` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/field/GrassWearActuator.java` | `com.utdmod.field` | GrassWearActuator, PathWearResult | 401 | `e95386102e13d0e88210face9683833033b2d956a8ba908e053c0a971a8fcdf2` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/field/MobBehaviorActuator.java` | `com.utdmod.field` | is, MobBehaviorActuator | 45 | `d868170926be730c1a97242b4ae37222154d2a3612279afbaba70d50c3335382` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/field/ParticleVisualActuator.java` | `com.utdmod.field` | ParticleVisualActuator | 80 | `791851a4a01df029bde47d025b61cba7e9bb1cef1bd5985f1372522126e2f4ba` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java` | `com.utdmod.field` | ResourceRegenerationActuator, RegenResult, OreGateResult, OrePlacementTrace, derives, for | 787 | `277bd4ad48c0bfaa16186ff0d40dc8c22e0174a40519338972a1228d2afc7056` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/field/RoadWearMetrics.java` | `com.utdmod.field` | RoadWearMetrics | 98 | `40bd7f52eb0ac8be1a921a801a0460ef862b760221ffd558953ed147526a40a9` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/field/RoadWearModel.java` | `com.utdmod.field` | RoadWearModel, RoadStage, Composition | 239 | `658b20667c5a080088aa26595a9dd2ec3817aeaf9f1cda8f7562f28e8cf972ee` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/field/SettlementStructureActuator.java` | `com.utdmod.field` | SettlementStructureActuator, PlacementResult | 280 | `b238c76416b7251ecee3213158706733b480de8b24a60d5bda9df0d3295598c5` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/field/VegetationEstablishment.java` | `com.utdmod.field` | does, VegetationEstablishment, Cover, SiteRejection, State, Decision | 315 | `ded8d08df65d0f18b339388f78b58d61476f54fe3db446b067347a70de63e5ae` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/field/VillageActuator.java` | `com.utdmod.field` | VillageActuator | 119 | `587d67c2951c734760fa016ddcdf2ea98fdf4f83b1509d720064b32edefd8a65` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/field/WeatherActuator.java` | `com.utdmod.field` | WeatherActuator | 23 | `b5915e65d2ff7b80a8c1a598aaaf92409bdfb85d7c2d64ddb68849f7d0490577` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/BehaviorSelector.java` | `com.utdmod.interpretation` | BehaviorSelector, ChunkPosKey | 65 | `a2fe9473a0f4a2e4176f5a8b19b9a0827f0c6e07206afa74e64430deabecad3c` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/ChunkInterpretation.java` | `com.utdmod.interpretation` | ChunkInterpretation | 55 | `844f60ba2d972305b71f38915448b1c1670379d64ff5210e4342ef72a9ca5ee5` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/DepthNormalization.java` | `com.utdmod.interpretation` | DepthNormalization | 48 | `71c0d212806ba7141ad48338f304c2fa1192331b85199b823d9fc3f85116f315` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/GameplayIntent.java` | `com.utdmod.interpretation` | GameplayIntent | 26 | `32ddff49f067f47a7ab48df4d3ddbc43dd63ee9487d35038aebcf4451a5c2dd4` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/IntentType.java` | `com.utdmod.interpretation` | IntentType | 19 | `789f5645594bfafc940120e8ef5b44c25fe6653a36cee849bca25909414af223` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/InterpretationService.java` | `com.utdmod.interpretation` | InterpretationService | 86 | `fd0025e2dae44e62dfbf4df9bf3f42a36ec63f37c558bafeb1b87d03aa9d4608` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/interpretation/InterpretationThresholds.java` | `com.utdmod.interpretation` | InterpretationThresholds | 27 | `463d33f4bf6d49c9064e24258c1400a639347620d1c3f4be89b266411c4b9bb6` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/ModalInterpretationEngine.java` | `com.utdmod.interpretation` | ModalInterpretationEngine | 82 | `a1de7945564691fdc728d45f500dd3e479a4ec9a782dec0c8c50c922e0504443` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/interpretation/ModalSemantics.java` | `com.utdmod.interpretation` | ModalSemantics | 63 | `c71df8ec82e7ce273e5b37761a22c270a17103c5af18ec195b73671e052c7b03` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java` | `com.utdmod.interpretation` | RegionalWeatherCoordinator, WeatherDecision | 152 | `0a986421094dd7ba546dd92dda2eed25153c12efb283fe47df5c5d2b0bfa0a7f` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java` | `com.utdmod.interpretation` | SpatialBehaviorHelper, CorridorDirection, PathWearTrace | 383 | `682fb7266b90e6d6edcfd58a26549662c1eff6309bd3019dd3f7a0dbe2aa7ab2` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/SubstrateInterpretationEngine.java` | `com.utdmod.interpretation` | SubstrateInterpretationEngine | 234 | `76595b8335ee47fd81c4c5d2b47dad4914d1c93a4fb88149118cd31ace1f2358` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/SubstrateSemantics.java` | `com.utdmod.interpretation` | SubstrateSemantics | 114 | `90a4a75828196abb1b48212c1186750f317443878f35ec6655cc1f0bf16ced86` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/interpretation/WorldPresentationState.java` | `com.utdmod.interpretation` | WorldPresentationState | 77 | `26fc1f8e2833633a2256ee43eec70fb7df9e8b9e9203320e710e8415a030e177` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/item/RitualStabilizerItem.java` | `com.utdmod.item` | RitualStabilizerItem | 56 | `9ae541cbac711abc0fd234031e54956ec52cac734e76c05e8768658b9b585ca8` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/item/TensionConsumableItem.java` | `com.utdmod.item` | TensionConsumableItem | 118 | `3de4f3ade670ed40125b4b3d1bb55536c41b9eafc22754b6540e52288532e4c8` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/items/SignalProbeItem.java` | `com.utdmod.items` | SignalProbeItem | 45 | `3dfa2f84698e74f3c67bf75be9148d888f1af51f1fe7134c33f1fee4e78f6f26` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/items/WardingCrystalItem.java` | `com.utdmod.items` | WardingCrystalItem | 25 | `a58fbd248e1cdb8e610d7fcee3c00967772791face47371c40b820126ec44dac` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/mixin/SpawnHelperMixin.java` | `com.utdmod.mixin` | SpawnHelperMixin | 46 | `68c5473c649ee0ade7a73502f547647b331400caa1db8bd9a860625fb377398b` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/mob/ConditioningBand.java` | `com.utdmod.mob` | ConditioningBand | 48 | `8944475883de4a51978c3af2d7b0e5b27a9d3c77299a07ad06eddb196ca87a08` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/mob/MobConditioningConfig.java` | `com.utdmod.mob` | is, MobConditioningConfig | 38 | `2079052c2ee5a91fb116a9f91645e1640972269a4256ee9115af6a7ba908956d` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/mob/MobConditioningEngine.java` | `com.utdmod.mob` | never, MobConditioningEngine | 272 | `167544bc36ef8cb66924c7b0eec925d11fbc7ffbec4739a7e1e6f9cea8b679c9` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/mob/MobConditioningMetrics.java` | `com.utdmod.mob` | MobConditioningMetrics, Snapshot | 101 | `d52c1a6181ead56deec9df751035420e85e6dfc7209d19f3d8419683f6e400ad` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/mob/MobConditioningService.java` | `com.utdmod.mob` | MobConditioningService | 334 | `d48a089c628fef03cd9e03a5869c873e5191c045d33ecb2df6cd188299965b41` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/mob/SpeciesConditioning.java` | `com.utdmod.mob` | SpeciesConditioning, Group, AttributeTarget | 76 | `9c9091a6412ec0339575b181ab2e7007c8bfbdf23952612041f42500d0723549` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/net/Networking.java` | `(default)` | (none detected) | 1 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/network/DebugSpikeTensionPacket.java` | `com.utdmod.network` | DebugSpikeTensionPacket | 42 | `74ef3d3b01b9863d14befe55ca166e4c64fb54ec6f1f819046eca202360ebadb` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/network/ExperimentClientReportPacket.java` | `com.utdmod.network` | ExperimentClientReportPacket | 41 | `d26f1d73ad9d7b444393f4fd22336c7a44d634d3cf62f27a0624559e0d8c694c` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/network/HarnessInterventionReportPacket.java` | `com.utdmod.network` | HarnessInterventionReportPacket | 57 | `335b8d1f7f31af73447542c4ebb7e39c32dcda174a99f37e58929c5c69352773` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/network/HarnessInterventionRequestPacket.java` | `com.utdmod.network` | HarnessInterventionRequestPacket, Handler | 95 | `7186e75869c3335c8745ba013419642b88797628caf9218565c8333205e68d94` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/network/PresentationSyncPacket.java` | `com.utdmod.network` | PresentationSyncPacket | 63 | `7bfcecbfd7a04cb7e740ece1a84bad86b3805bb0776b088cb55af2d1b3e8da90` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/network/ResearchAgentObjectivePacket.java` | `com.utdmod.network` | ResearchAgentObjectivePacket, ResearchAgentObjectiveHandler | 80 | `5d7e810889cc2055b0fc6e760d375e9738664803df7b73d905414a212f04655f` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/network/ResearchAgentRegisterPacket.java` | `com.utdmod.network` | ResearchAgentRegisterPacket | 34 | `f0cd4faffff2c17bd217f964e04db5b571c4604a1b8f3e14ca5f68640b704c12` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/network/ResearchAgentStatusPacket.java` | `com.utdmod.network` | ResearchAgentStatusPacket | 62 | `8edba7e54f100b2f414d06675968f31ed4ab3fd8b85ddc97089638adf4f81b6b` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/network/ResearchSyncPacket.java` | `com.utdmod.network` | ResearchSyncPacket | 73 | `1765d28b888bed055a74246e96aba07e60450cea885630bd8bf811509bcc3985` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java` | `com.utdmod.network` | SubstrateOverlayPacket, bytecode, initialisation | 102 | `8df266adbc3a0f442433c914abd5f765e59595be72f6facbb84e12bb9e5fe855` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/network/TensionSyncPacket.java` | `com.utdmod.network` | TensionSyncPacket, TensionData | 163 | `cbe4af41ca5e27eb7b07b3c25dd0584e99af725e03bf0b7c1c4a1e60750f3641` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/network/UseCrystalPacket.java` | `com.utdmod.network` | UseCrystalPacket | 71 | `73ba96b830725de48a87256ec2b44b020f24973e1b408afc117ffe726f1a1082` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/player/PlayerStateTension.java` | `com.utdmod.player` | PlayerStateTension | 15 | `19511e61b0c1e23d107ef7f0b5730b2b129ce9c98daed0e0641f14fa22fa1fbd` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/provenance/SessionProvenance.java` | `com.utdmod.provenance` | that, answers, bytes, SessionProvenance, itself, for, cannot, from, SHA, is, loader, directories, directories, on | 506 | `7eaebe5ae75da6b5de5b8557e099c529cece32111c8092fdc71d0c95655987cc` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/registry/ModBlockEntities.java` | `com.utdmod.registry` | ModBlockEntities | 23 | `e267e317df7b4d5e3abfc8b8be7d8f54bf845f08315d907967d7ce858f864616` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/registry/ModBlocks.java` | `com.utdmod.registry` | ModBlocks | 26 | `27d76c3f720815db93e3927519836da5d7679ead28aa7d3f88853f1951377404` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/registry/ModEntities.java` | `com.utdmod.registry` | ModEntities | 37 | `8a1c52ad3a1a9c4fa2eb3aab2e52086eadcb9292aef48226bda66f6c7892f1a6` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/registry/ModEntityAttributes.java` | `com.utdmod.registry` | ModEntityAttributes | 31 | `28e1f3cd03a00c5b54f4fb91592d99e4409fb3cf60d9bde946f7bde4ae89dec5` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/registry/ModItemGroups.java` | `com.utdmod.registry` | ModItemGroups | 33 | `43cade00f32c09e32f74db94ff6c2c426807f7e9281748fdba596a9b05afd435` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/registry/ModItems.java` | `com.utdmod.registry` | ModItems, load | 38 | `8e5044074e5a5e636bb297dc6337ce9bb5620bef8825524f0ac7eaaa20ed461d` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/registry/ModModelProvider.java` | `com.utdmod.registry` | ModModelProvider, is | 18 | `2757b35b2f4b98d888c2ffd13558f011fba7c48498c21cd42664cf54b1f0fb17` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/registry/ModSoundEvents.java` | `com.utdmod.registry` | ModSoundEvents | 25 | `7d386901f2ecc940a71f3be3fc788d267877d7e94a746ad461e4a6131ae1729e` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/registry/ModSounds.java` | `com.utdmod.registry` | ModSounds, to | 34 | `8009362a2027dedfd5070048bc5c3cee7d6c5dbfd449acc87ae9de0d3b35e07a` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/renderer/SerpentCamouflageLayer.java` | `com.utdmod.renderer` | SerpentCamouflageLayer | 31 | `4e7a40fcb38e7e25585c7f0fc7b1b93635ebefd665652e8ce425a6c6b8b42acb` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/renderer/TensionWraithRenderer.java` | `com.utdmod.renderer` | TensionWraithRenderer, we | 29 | `15940be8245757df2f199b4fbc9813d68cdf0f95ab9f899d05507c779d6d12fe` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/BehavioralMetrics.java` | `com.utdmod.replay` | BehavioralMetrics | 100 | `738a3793fb41627852adc640ec34b9d3c028a751938b634c68f1d33c954d9809` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/BehavioralPerturbationTransforms.java` | `com.utdmod.replay` | BehavioralPerturbationTransforms | 145 | `c7d92bd98bb57a14a6ab401bf627c15c335276f5afeace20400e2b0e7fa901a2` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/EventProvenance.java` | `com.utdmod.replay` | provenance, EventProvenance | 38 | `82e1008071d8fd05822ae950451cd7e56dc7a7d3ecbd41c3383344176de91374` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/OfflineFieldReplay.java` | `com.utdmod.replay` | OfflineFieldReplay, Mode, Config, Result, EventPartition | 375 | `0d894ef15f13331e20485d0d69dc6eb1eff114d91cf467b9a04feef260df9aaa` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/ScenarioCatalog.java` | `com.utdmod.replay` | ScenarioCatalog, Id | 128 | `4fac6d2e56b3cc693a2f5414f0fb6c5dd2e5d85f22db19d502df837d37754882` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/SemanticFieldSnapshot.java` | `com.utdmod.replay` | SemanticFieldSnapshot | 147 | `12b09955dd99b7b524ef7f87b611945478b5321813e2d39490eacc33abf64fd4` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/SemanticReplayEvent.java` | `com.utdmod.replay` | and, SemanticReplayEvent | 112 | `2bf25729233513f2a78d0d91fbf05c94e8db7918fadd105ba72ca063ed1c1879` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/SemanticReplayFixtureLoader.java` | `com.utdmod.replay` | SemanticReplayFixtureLoader | 157 | `5818809cec476dac8258be7984ad931e567882ee8513c38dce6a781fd6f99436` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/SemanticTelemetry.java` | `com.utdmod.replay` | SemanticTelemetry, has, built, receives, and, of, is, itself, was, of, binds | 384 | `09dd0540f55a7ac5b83bf543ec04b505003eb6f13772d2d6cfbb1c2852cd0785` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/replay/SemanticTelemetrySchema.java` | `com.utdmod.replay` | SemanticTelemetrySchema, is, of | 31 | `06eecaa5bb51b4c83373d0ae53e78d90fded14cc7beec6b4685ff52362108e90` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/AspectContributionTable.java` | `com.utdmod.research` | AspectContributionTable, AspectInputSink | 103 | `a8dcef5b2d33eee0cb279374c5a46e44b5220b7414f33669831d27330026f51a` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/research/PerturbationRecorder.java` | `com.utdmod.research` | PerturbationRecorder | 41 | `f2232c19de29c06009f2b27b77e401e9013780dca82181754ffdcf4a2a3067de` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/PerturbationType.java` | `com.utdmod.research` | PerturbationType | 19 | `84d93c776f0c8a83fe7152ce1e08c4712bfe7f11c91ce92c73bba14a46a5c14f` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/research/ReplayAnalysisSupport.java` | `com.utdmod.research` | ReplayAnalysisSupport | 61 | `44bbbc474a6122e0cdc32d3493acbe74fd55e222837069cc0e9f9c6ba564932f` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/ResearchBotManager.java` | `com.utdmod.research` | ResearchBotManager | 18 | `8d0d31f40b5482cbe0c3bc5bc2050d80972c1332715aead710d8478de664f6e7` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/ResearchConfig.java` | `com.utdmod.research` | ResearchConfig | 100 | `7d3c6638da7f2b0fc879247188dd1b9925d221ef6dcd58a2e5163a68545c32f5` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/ResearchObservationEntry.java` | `com.utdmod.research` | ResearchObservationEntry | 42 | `235b104c32e67cab106b6f872f9edb948f46db70bc256861132212edc996d80d` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/ResearchObserver.java` | `com.utdmod.research` | ResearchObserver | 485 | `7415e524a39903c6ae7daf315529f172411c7929b23ee052cc70575882590230` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java` | `com.utdmod.research` | ResearchPerturbationBridge, selected, for | 358 | `5ea13250dd7f136b4c95531dd4f96442ce9bc6a62380daaa26e4b298dab633fe` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/research/ResearchSnapshot.java` | `com.utdmod.research` | ResearchSnapshot | 48 | `119e35a00ad52a080a84fd762e1530e1b868de1561adf037f94f95e2f5f81a05` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/SubstratePerturbation.java` | `com.utdmod.research` | SubstratePerturbation | 63 | `c4a8eeaf679ba672b80a78dd3d4e41a3656f78c5cd87f535230024c4ecac4cdf` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/agent/RemoteResearchController.java` | `com.utdmod.research.agent` | RemoteResearchController | 201 | `c4ae63f4abd87b8e6b7f5f8a95c11fb4d8f33b5d22f8da2b8c8a75b103c9b141` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/agent/ResearchAgentController.java` | `com.utdmod.research.agent` | ResearchAgentController | 55 | `c374016b1ed6c0b86ddef3b552018a35617321fa379269b3be49e73e22baf3d9` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/agent/ResearchClientAgentManager.java` | `com.utdmod.research.agent` | ResearchClientAgentManager, PendingAgent | 273 | `41ac5182de135aeb94153cb64bad15408d8c00dba0492bbbc2c97fe30b027776` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/agent/ResearchClientAgentStatus.java` | `com.utdmod.research.agent` | ResearchClientAgentStatus | 18 | `336114b7eb59bc7c0227936f4e4abf800e2a2a060953bb725b4be57f951024bd` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/agent/ResearchObjectiveType.java` | `com.utdmod.research.agent` | ResearchObjectiveType | 30 | `e95f33e004c1f88cfec90c8e971e8416af3df6ca8341ccb79a9df1e6b5ed29ed` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/BuilderExperiment.java` | `com.utdmod.research.experiment` | BuilderExperiment | 45 | `6bbdf295fafec9c8cc45fba885c4ff85d3fe3e65a642273817cae18dcfa7a586` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/CombatExperiment.java` | `com.utdmod.research.experiment` | CombatExperiment | 44 | `13bf19b25e31e6c9c260e94c172c21050b78613d30254fe1d43b994fffee1443` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/ExplorationExperiment.java` | `com.utdmod.research.experiment` | ExplorationExperiment | 66 | `460d5bc39dc5d28fd1411604168d7b7f9915c455705d2a47c4a0e3094a6d6148` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/FarmerExperiment.java` | `com.utdmod.research.experiment` | FarmerExperiment | 57 | `301827906fcf853d3590bd61d1c20733df6f89458a828a49cad948644044ba07` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/MiningExperiment.java` | `com.utdmod.research.experiment` | MiningExperiment | 94 | `de29e3c98b9a45178f1839f48642be1da519b8a0eb891110c562bf96083055ac` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/PassiveWanderExperiment.java` | `com.utdmod.research.experiment` | PassiveWanderExperiment | 57 | `c37dec0aa9075c80e537d8b4cdfba2ded332317567fcd9c35d059a7567b7facc` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/ResearchExperiment.java` | `com.utdmod.research.experiment` | ResearchExperiment | 28 | `34b517d70b9e558c380ac50d7aae0784141f71dcb775c99ba214de3005b5d39b` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/ResearchExperimentConfig.java` | `com.utdmod.research.experiment` | ResearchExperimentConfig | 45 | `3cabc6f67ed29feff010b8fc934158b2ad8352bbde0baef15183e4cfc168dda4` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/ResearchExperimentLibrary.java` | `com.utdmod.research.experiment` | ResearchExperimentLibrary | 50 | `765a0ce219dbca54a094ef9adb4327ccfbdb0e7f6418821b539aaf6535216a23` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/ResearchExperimentManager.java` | `com.utdmod.research.experiment` | ResearchExperimentManager | 145 | `ad3bc4159316735475cc04cc17c8fb7cc021aac77d55cf2316a747374300b339` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/ResourceTransportExperiment.java` | `com.utdmod.research.experiment` | ResourceTransportExperiment | 66 | `95dea8de32fb93a640d5239ba1d4d267c432afbd1c5666aa65bc3720aa2e22b3` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/TimedExperiment.java` | `com.utdmod.research.experiment` | TimedExperiment | 19 | `c80c27bea90a89ff113c79b02232411cb018b981df885abcb8a5807583326969` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/experiment/TradeExperiment.java` | `com.utdmod.research.experiment` | TradeExperiment | 59 | `dab22507ffd5611e476b29eebc4de6f1e9fa42028584a6f2b0c3ba1ad9094370` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/DeterministicRandom.java` | `com.utdmod.research.player` | DeterministicRandom | 46 | `b16574a43a6e494593a7feef653bf617ea316526a0940b9cc8856131542b71e8` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchExplorationWaypoints.java` | `com.utdmod.research.player` | ResearchExplorationWaypoints | 32 | `5f3670779ed10ee444a64a1f6ccce84eaa6172c62be00dcbf6875fb0d53fb4ed` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerCombat.java` | `com.utdmod.research.player` | ResearchPlayerCombat | 39 | `29e29b88348e7a3de14b8be0661fa2b4962a57a032a5feeddd1fa753595064a4` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerContext.java` | `com.utdmod.research.player` | ResearchPlayerContext | 46 | `8e247ed58f5e5ea07e8f717c2a3d01fe162aa2df4257ff3b51d20e90a91818bc` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerController.java` | `com.utdmod.research.player` | ResearchPlayerController | 203 | `c99c5bdf5cae0cdf7b406be307278cca6966a036a07724c39f0315a0a98211a3` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerCrafting.java` | `com.utdmod.research.player` | ResearchPlayerCrafting | 116 | `1d9800656d89b917e77f3c09c5fa899e8b8034aac222ebe3b317954254d1201f` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerEntityFactory.java` | `com.utdmod.research.player` | ResearchPlayerEntityFactory | 34 | `a5669277cd5dc533e91a7cb6ca895871ff708e23e272f1b3e2eccab54e382f86` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerFsm.java` | `com.utdmod.research.player` | no, ResearchPlayerFsm | 71 | `b084c712d374736b21c71e2833078734e72c3cf083e3c586407d93fd00a7724a` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerInventoryManager.java` | `com.utdmod.research.player` | ResearchPlayerInventoryManager | 120 | `eac798bd1a24ad1a2d68271a7484763b1b2ac517d58d11686cdb6e14abd479a5` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerLogger.java` | `com.utdmod.research.player` | ResearchPlayerLogger | 216 | `54ccde756b99ecdbac7e1079a374af6e60828466b7973abd1d08896c5badf4aa` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerPersistence.java` | `com.utdmod.research.player` | ResearchPlayerPersistence | 157 | `414d8f8f6e95a8737bd3783d95abbf478f99551f18670a7542db72a2b2cf81bb` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerRegistry.java` | `com.utdmod.research.player` | ResearchPlayerRegistry | 64 | `3589a226eaec8f69a54fb75c0d5b5291dd41397bfff2076477bae7ed175066b6` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerSnapshot.java` | `com.utdmod.research.player` | ResearchPlayerSnapshot | 41 | `efcc211d45a63aadaffb6ee2e89ebbd9add13844e639362d2735b7e494806ac3` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerState.java` | `com.utdmod.research.player` | ResearchPlayerState | 38 | `b14feffeb48b18fb2d4fa21024282b8c360660919acc95b7b0cdd5e16bf45b74` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/ResearchPlayerVision.java` | `com.utdmod.research.player` | ResearchPlayerVision | 113 | `2e9f2057a533e5def9fc408e1f51194010535e60f6ca3531d94df3f763fa4798` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/baritone/BaritoneBuildingAdapter.java` | `com.utdmod.research.player.baritone` | BaritoneBuildingAdapter, ShelterSchematic | 225 | `24f35db00acedb2e42e39f67defb98697aa2a94f9e648d76914c0b22a272f5ec` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/baritone/BaritoneExplorationAdapter.java` | `com.utdmod.research.player.baritone` | BaritoneExplorationAdapter | 83 | `14a691103b592c4bcd7ea55e1233e9a2482511f20e66f8ee3d0afdfe4f8a01b4` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/baritone/BaritoneMiningAdapter.java` | `com.utdmod.research.player.baritone` | BaritoneMiningAdapter | 123 | `d7bd2366b3bae241c2a2c0165e58547ac65d225822984d39561eddf6ffdda7c2` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/baritone/BaritoneNavigationAdapter.java` | `com.utdmod.research.player.baritone` | BaritoneNavigationAdapter | 162 | `f0550c593eec1020188c5252840ebfc55dceb7feb47cc9ac37cc91b94241508c` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/research/player/baritone/BaritoneResearchController.java` | `com.utdmod.research.player.baritone` | in, BaritoneResearchController | 156 | `a04526c4b99e0dc3cc9375a55266e67fb52a5ae9e2e64723a665a1f154fe7c70` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/ritual/RitualHandler.java` | `com.utdmod.ritual` | RitualHandler | 76 | `f96f1f3a7d73c063c8cd1919c79e8544ea17b10014d79a034e79bd61a2096bbb` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/signals/BiomeTensionEffects.java` | `com.utdmod.signals` | BiomeTensionEffects | 13 | `8ab4f08d7820dc37ed896b4fba69c91e60b4ce9cac9d2369352660fcf459761a` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/signals/NoiseSignal.java` | `com.utdmod.signals` | NoiseSignal | 13 | `9ed788497bc0cb95e9768fa7b71c62f407755b7c406ec6cf20b7b265ca36164e` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/signals/PlayerStateIntegrator.java` | `com.utdmod.signals` | PlayerStateIntegrator | 45 | `7ab00177b92d82e3566e87de3f9a08818de7a9e9faa2915e3a643e52f2d6df28` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/signals/SignalSmoother.java` | `com.utdmod.signals` | SignalSmoother | 12 | `e189fad440e483638db33326595dbf2830a106858cdd6e2c65f80fdb8a84a747` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/signals/SmallSignal.java` | `com.utdmod.signals` | SmallSignal | 15 | `62d4cd841ba1b48fca2cd738cfa7e43287a8e931753785b64b34bbf69646ced5` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/signals/TensionHUD.java` | `com.utdmod.signals` | TensionHUD | 11 | `16d39201033ef3bab29b3ac0c397ec607e2d8ef84ee3e64333f7a5b9c6e88165` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/sound/UTDSoundManager.java` | `com.utdmod.sound` | UTDSoundManager | 6 | `0fcef20c75f5dc850271f37fc315cfe8563d0b05a8e048c5907660f467c5cf65` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/spec/DesignRules.java` | `com.utdmod.spec` | DesignRules | 20 | `ec16c735271583d1b7ec20c45abe7dd86b7f798da172922a4ce2ad5d3827c2a2` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/storm/StormManager.java` | `com.utdmod.storm` | StormManager | 131 | `6c5c54144df2aace395ddcbdc72a937941e18ab36f8e09b538607e7ea0f1dc75` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tension/AspectType.java` | `com.utdmod.tension` | AspectType | 83 | `f515aca2919f68a9314385d40c2af47489badf244242c167f26f61b8a9d22feb` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/tension/ChunkTensionData.java` | `com.utdmod.tension` | ChunkTensionData, ChunkState, of, substrate, cannot, values, without, must | 1031 | `bbe7648cc3e61ac94d23eff52520d5b7008b0fc6b7b33b4a01ff9f37d8bb1efc` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/tension/ChunkTensionManager.java` | `com.utdmod.tension` | ChunkTensionManager, containing, containing, AppliedImpulse | 149 | `21a9a4a82e58e566676ee5e6309135814f1e15b14a45637fa0c351f7f29963a9` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/tension/CouplingMatrix.java` | `com.utdmod.tension` | CouplingMatrix | 60 | `e68ed2448ffee176dab4450da8f27e7e8bdf61ff8f54ee3805563839f934a59c` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/tension/FieldAttribution.java` | `com.utdmod.tension` | FieldAttribution | 79 | `9e27b19a8a0e6b1c891365939dd8434329c215aadbd680a5251996bb1e95f2cd` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tension/FieldDerivative.java` | `com.utdmod.tension` | FieldDerivative | 361 | `96d6bfbbe4c2c4d9ccde7bce4b4d6abb278c27c7b589b934f7860521d36eda70` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/tension/FieldStepContext.java` | `com.utdmod.tension` | FieldStepContext | 124 | `3da73b5ed3f7c253b5bd40ddbc3fd6895faf6f228b91b6fe0b466de46d6a41dd` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tension/HarnessFieldMetrics.java` | `com.utdmod.tension` | exists, HarnessFieldMetrics | 40 | `f2d58f742ff3d656df3bde520255038bb75c41a43446a58ab587e751abb314e5` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tension/ModalParams.java` | `com.utdmod.tension` | ModalParams | 47 | `085e9f78f151ab351f3de6aeb4dde972e061ba581a82bb17e4fe5db64298cc68` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/tension/ModalState.java` | `com.utdmod.tension` | ModalState | 164 | `a556132f5fa47f799e1b51702321461ec15296f5767569a1a9477890e6255c05` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/tension/ParameterSet.java` | `com.utdmod.tension` | ParameterSet | 475 | `e63565009d4010c10262d40e81deb4adf9bda39d93b480929e4236dc25d0dc39` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/tension/RegionalBaseline.java` | `com.utdmod.tension` | RegionalBaseline, AspectHistoryLookup | 115 | `351a794b631a320f943e6c6546dbcf00b0a2bb0c8c6a69089524755e7f506ea7` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tension/SpatialStencil.java` | `com.utdmod.tension` | SpatialStencil | 117 | `0c4215e094377204e0eaa353bfc81981e1ae335052187bb7d2ba58e33edbf6fa` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tension/SpatialTrafficLedger.java` | `com.utdmod.tension` | is, SpatialTrafficLedger | 285 | `d2012e0246c401e827daf330d2f8ffc8ca5c6cae0e6730952b5500e45fed3af8` | untracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tension/SubstrateObservationModel.java` | `com.utdmod.tension` | SubstrateObservationModel | 64 | `0f83603c18db0a8d12f2a3dfbbdca9136e69e7406373fbc0c35b5dac29640a87` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tension/SubstrateState.java` | `com.utdmod.tension` | SubstrateState | 462 | `b0c11dc634651514304c8ffe0c0ca7acb6123f4600a6562ed7723d5c0b7c8c00` | tracked | **SECTION-INSPECTED** |
| `src/main/java/com/utdmod/tension/SubstrateTransport.java` | `com.utdmod.tension` | SubstrateTransport, NeighborLookup, traffic | 248 | `1443c8ee39c62218b5d66ca9d93e4800e7df8e303a141e4020ae72357d7e35bd` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tension/TensionThresholds.java` | `com.utdmod.tension` | TensionThresholds | 128 | `7ef960313127469a0d019835ecd239982455d31495e22a9b29815116fa557cd1` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tick/CompositeTickHandler.java` | `com.utdmod.tick` | CompositeTickHandler | 17 | `8cb6f49b910cc9840f1f11f4b0566a322d71b9154e58aea7cc4d66a5ac8ef031` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tick/OptimizedTickHandler.java` | `com.utdmod.tick` | OptimizedTickHandler | 20 | `54b9786f60474c1e8952d36b726d39eade1766e816a4951ae5fb612fcff8df9e` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tick/TensionLogger.java` | `com.utdmod.tick` | TensionLogger | 134 | `9c0dc5eb570651622fa32241d45d6411b1096d1734f8dcf852bbe2f7ebfa676d` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/tick/TickLogger.java` | `com.utdmod.tick` | TickLogger | 6 | `ef4b5bd045bc409bbf1f57687ac340512193786fd9cbd6b0c5e75d0e28bceeb6` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/util/MathTools.java` | `com.utdmod.util` | MathTools | 8 | `c6e3f54217908b954771b525a5fc514d0ade7a715b0207a9bd935e15d0c2ef01` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/util/RandomNoise.java` | `com.utdmod.util` | is, RandomNoise | 35 | `41ab0f965818ef04494dbaf0e9721685c7c7efff200a70b377b4ad331f25dcf0` | tracked | **METADATA ONLY** |
| `src/main/java/com/utdmod/validation/AutoMiningValidator.java` | `com.utdmod.validation` | AutoMiningValidator | 73 | `aabfad2141bf3a9044227bd3dcd7b8e8538781d6494c31f722975b635995cf67` | tracked | **METADATA ONLY** |

## Per-file declaration and method index

This mechanical index is derived from Java source text for every file. Method signatures/imports help locate responsibilities but are not a substitute for semantic inspection.

### `src/main/java/com/utdmod/UTDMod.java`

- Package: `com.utdmod`; types: UTDMod.
- Methods/constructors detected: onInitialize, loadConfig.
- Imports: com.utdmod.command.ExperimentCommands, com.utdmod.command.ResearchBotCommands, com.utdmod.command.ResearchCommands, com.utdmod.config.UTDConfig, com.utdmod.core.RegionManager, com.utdmod.core.TensionServerTick, com.utdmod.ecology.RegionEcologyManager, com.utdmod.ecology.TensionSpawnEcology, com.utdmod.event.TensionEvents, com.utdmod.event.TensionMobHooks, com.utdmod.experiment.ExperimentLogger, com.utdmod.field.FieldActuatorRegistry, com.utdmod.mob.MobConditioningConfig, com.utdmod.mob.MobConditioningService, com.utdmod.network.DebugSpikeTensionPacket, com.utdmod.network.ExperimentClientReportPacket, com.utdmod.network.ResearchAgentRegisterPacket, com.utdmod.network.ResearchAgentStatusPacket; ….
- Content SHA-256: `ee798ea33495fa7c83a3c9f362df0bd2e84473805016a0baf08906c94bcdb26d`.

### `src/main/java/com/utdmod/UTDProfiler.java`

- Package: `com.utdmod`; types: UTDProfiler.
- Methods/constructors detected: start, end.
- Imports: none.
- Content SHA-256: `2e4c5de3ecd879c4730919da1758668f6d85a7967929f50bc1bc8ae574627461`.

### `src/main/java/com/utdmod/WorldgenHooks.java`

- Package: `com.utdmod`; types: WorldgenHooks.
- Methods/constructors detected: register.
- Imports: net.fabricmc.fabric.api.event.lifecycle.v1.ServerWorldEvents.
- Content SHA-256: `ba033d1ab395ef7656e7fed4b742ad9c7f8b1759bd20db5b99f8df08a60ca44f`.

### `src/main/java/com/utdmod/ai/TensionEndermanBehaviorGoal.java`

- Package: `com.utdmod.ai`; types: TensionEndermanBehaviorGoal.
- Methods/constructors detected: TensionEndermanBehaviorGoal, canStart, tick, deterministicFloat.
- Imports: net.minecraft.entity.mob.EndermanEntity, net.minecraft.entity.ai.goal.Goal, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, com.utdmod.core.TensionManager, java.util.EnumSet.
- Content SHA-256: `4e573b594b22fd309e65edd7ba3e37beff93d1349628a81af3656cc462e6a47b`.

### `src/main/java/com/utdmod/ai/TensionHostileEscalationGoal.java`

- Package: `com.utdmod.ai`; types: TensionHostileEscalationGoal.
- Methods/constructors detected: TensionHostileEscalationGoal, canStart, tick.
- Imports: net.minecraft.entity.LivingEntity, net.minecraft.entity.mob.CreeperEntity, net.minecraft.entity.mob.ZombieEntity, net.minecraft.entity.mob.SkeletonEntity, net.minecraft.entity.ai.goal.Goal, net.minecraft.entity.attribute.EntityAttributes, net.minecraft.server.world.ServerWorld, com.utdmod.core.TensionManager, java.util.EnumSet.
- Content SHA-256: `c97263ae819fa6653ecdc15f1683f4bac323c51c7fae9b7d2331c270a8eccaf1`.

### `src/main/java/com/utdmod/ai/WraithAvoidancePenaltyGoal.java`

- Package: `com.utdmod.ai`; types: WraithAvoidancePenaltyGoal.
- Methods/constructors detected: WraithAvoidancePenaltyGoal, canStart, tick, stop.
- Imports: com.utdmod.entity.TensionWraithEntity, net.minecraft.entity.ai.goal.Goal, net.minecraft.entity.attribute.EntityAttributes, net.minecraft.entity.attribute.EntityAttributeInstance, net.minecraft.util.math.Vec3d, java.util.EnumSet.
- Content SHA-256: `afe4247713bd62c454dec8a2abda050ec8d8c7a6648bb417dcd2f81625fbd306`.

### `src/main/java/com/utdmod/api/SubstrateEvent.java`

- Package: `com.utdmod.api`; types: SubstrateEvent.
- Methods/constructors detected: SubstrateEvent.
- Imports: com.utdmod.tension.AspectType, net.minecraft.util.Identifier, net.minecraft.util.math.ChunkPos, java.util.Collections, java.util.EnumMap, java.util.Map.
- Content SHA-256: `0c12401479a432c0d88bed55e33317248ba031184e51ea50e8b43f117075d627`.

### `src/main/java/com/utdmod/api/SubstrateEventSink.java`

- Package: `com.utdmod.api`; types: SubstrateEventSink, ApplyResult.
- Methods/constructors detected: SubstrateEventSink, ApplyResult, ok, rejected, skipped, apply.
- Imports: com.utdmod.config.UTDConfig, com.utdmod.tension.AspectType, com.utdmod.tension.ChunkTensionData, net.minecraft.server.world.ServerWorld.
- Content SHA-256: `7030c6ffb596785ee66f91fe33a12096276b7bfb53b2b397526806781751da11`.

### `src/main/java/com/utdmod/api/SubstrateEventValidator.java`

- Package: `com.utdmod.api`; types: SubstrateEventValidator, RejectReason, Result.
- Methods/constructors detected: SubstrateEventValidator, Result, ok, reject, validate, resolveAspectId.
- Imports: com.utdmod.tension.AspectType.
- Content SHA-256: `2afe6c0aa8f9dc19637030b28beb742924acc133328fb4cbdc7f2dcbf171929f`.

### `src/main/java/com/utdmod/api/UTDEnvironmentApi.java`

- Package: `com.utdmod.api`; types: UTDEnvironmentApi, Availability, EnvironmentSnapshot, RegionChangeType, RegionChange, RegionChangeListener.
- Methods/constructors detected: UTDEnvironmentApi, EnvironmentSnapshot, hasRegion, RegionChange, registerRegionChangeListener, snapshot, historyFor, empty, notifyRegionChange, listenerCount.
- Imports: com.utdmod.core.Region, com.utdmod.core.RegionManager, com.utdmod.ecology.RegionEcologyManager, com.utdmod.ecology.RegionHistory, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.SubstrateObservationModel, com.utdmod.tension.SubstrateState, java.util.List, java.util.Map, java.util.concurrent.CopyOnWriteArrayList, java.util.function.Consumer, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `484961a05124d5f0b0dd93234b270e6e86fcf2e4f263509601aa5bfe3e477742`.

### `src/main/java/com/utdmod/api/example/CompanionCropGrowthAdapter.java`

- Package: `com.utdmod.api.example`; types: CompanionCropGrowthAdapter.
- Methods/constructors detected: CompanionCropGrowthAdapter, growthMultiplier.
- Imports: com.utdmod.api.UTDEnvironmentApi.
- Content SHA-256: `10fc97c140e7413f1b078837c730ebcde7bdcd7bf38d150062b950a7117ccecc`.

### `src/main/java/com/utdmod/block/RitualBlock.java`

- Package: `com.utdmod.block`; types: RitualBlock.
- Methods/constructors detected: RitualBlock, getCodec, appendProperties, createBlockEntity, onUse.
- Imports: com.mojang.serialization.MapCodec, com.utdmod.core.TensionActivityLedger, com.utdmod.research.PerturbationType, com.utdmod.research.ResearchPerturbationBridge, net.minecraft.block.AbstractBlock, net.minecraft.block.BlockState, net.minecraft.block.BlockWithEntity, net.minecraft.block.entity.BlockEntity, net.minecraft.entity.player.PlayerEntity, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.state.StateManager, net.minecraft.state.property.BooleanProperty, net.minecraft.text.Text, net.minecraft.util.ActionResult, net.minecraft.util.Hand, net.minecraft.util.hit.BlockHitResult, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos; ….
- Content SHA-256: `eafcad3df62dc337a8084a08996fe238af6069ed3892d37ce8d4dc5ad6074379`.

### `src/main/java/com/utdmod/block/RitualBlockEntity.java`

- Package: `com.utdmod.block`; types: RitualBlockEntity.
- Methods/constructors detected: RitualBlockEntity.
- Imports: com.utdmod.registry.ModBlockEntities, net.minecraft.block.BlockState, net.minecraft.block.entity.BlockEntity, net.minecraft.util.math.BlockPos.
- Content SHA-256: `3ed2a5d3d8fde2c41bc43af2348822efaa8b8173e36b53b143803053d0ccaed4`.

### `src/main/java/com/utdmod/blocks/CustomBlocks.java`

- Package: `(default)`; types: none detected.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

### `src/main/java/com/utdmod/client/ClientFeelingCounters.java`

- Package: `com.utdmod.client`; types: ClientFeelingCounters.
- Methods/constructors detected: ClientFeelingCounters, resetForReport.
- Imports: none.
- Content SHA-256: `9e1a4a118a7a9e90ae5cbd920149c2f7d872191373fbe58252dc0c1a1bcb71aa`.

### `src/main/java/com/utdmod/client/RegionHudConfig.java`

- Package: `com.utdmod.client`; types: RegionHudConfig.
- Methods/constructors detected: RegionHudConfig.
- Imports: none.
- Content SHA-256: `ab7f1022e53e949a787f478fdff752e1ed5341a15796770d4db9665f3b933c2f`.

### `src/main/java/com/utdmod/client/TensionKeybind.java`

- Package: `com.utdmod.client`; types: TensionKeybind.
- Methods/constructors detected: register, tick.
- Imports: com.utdmod.network.DebugSpikeTensionPacket, net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper, net.minecraft.client.option.KeyBinding, net.minecraft.client.util.InputUtil, org.lwjgl.glfw.GLFW.
- Content SHA-256: `5a1239c7ae2d209dd59c04c886a72ca536c0101df8711d9745341b2e4a636326`.

### `src/main/java/com/utdmod/client/TensionSyncState.java`

- Package: `com.utdmod.client`; types: TensionSyncState.
- Methods/constructors detected: TensionSyncState, perceivedTension, applyPresentationSnapshot, perceivedRegionalFeel, tickSmoothing, applySnapshot, applyResearchSnapshot, applyModalSnapshot.
- Imports: net.fabricmc.api.EnvType, net.fabricmc.api.Environment.
- Content SHA-256: `8f8dae34a6b9c546a59313fcbc6cec181a18cb548c87ac734cd97718489583dd`.

### `src/main/java/com/utdmod/client/UTDModClient.java`

- Package: `com.utdmod.client`; types: UTDModClient.
- Methods/constructors detected: onInitializeClient.
- Imports: com.utdmod.client.audio.UTDAudioManager, com.utdmod.client.research.HarnessInterventionClient, com.utdmod.client.research.ResearchClientController, com.utdmod.client.ui.TensionHud, com.utdmod.client.visual.ClientRegionalAtmosphere, com.utdmod.client.visual.SubstrateOverlayRenderer, com.utdmod.network.ExperimentClientReportPacket, com.utdmod.network.ResearchSyncPacket, com.utdmod.network.SubstrateOverlayPacket, com.utdmod.network.TensionSyncPacket, net.fabricmc.api.ClientModInitializer, net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents, net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents, net.minecraft.entity.mob.HostileEntity.
- Content SHA-256: `cd633faeef87f3871f8f7582fc2b6a51eeb87d151c8848e081bcd1d5a17740d1`.

### `src/main/java/com/utdmod/client/UTDModClientInitializer.java`

- Package: `com.utdmod.client`; types: UTDModClientInitializer.
- Methods/constructors detected: registerClient, registerNetworking.
- Imports: none.
- Content SHA-256: `34c6f667e663dbc3e09a8aae89095347618c3bd2377f435bb5afa8c5ad7a43ba`.

### `src/main/java/com/utdmod/client/UTDSoundTickHandler.java`

- Package: `com.utdmod.client`; types: UTDSoundTickHandler.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `d419f6daacf7eb879c6d36119cfb43546a8b3403bf81af9c64f354670c79482c`.

### `src/main/java/com/utdmod/client/audio/UTDAudioManager.java`

- Package: `com.utdmod.client.audio`; types: UTDAudioManager.
- Methods/constructors detected: UTDAudioManager, updateAmbientSounds, deterministicFloat.
- Imports: com.utdmod.client.ClientFeelingCounters, com.utdmod.client.TensionSyncState, net.minecraft.client.MinecraftClient, net.minecraft.sound.SoundCategory, net.minecraft.sound.SoundEvents, net.minecraft.util.math.Vec3d.
- Content SHA-256: `c4fe8dcae0b39fa8e28c1763d95daa088432888bf5725003f316796d9f790dcc`.

### `src/main/java/com/utdmod/client/config/TensionOverlayConfig.java`

- Package: `com.utdmod.client.config`; types: TensionOverlayConfig.
- Methods/constructors detected: isVignetteEnabled, setVignetteEnabled, isDistortionEnabled, setDistortionEnabled, isPulseEnabled, setPulseEnabled, getIntensityMultiplier, setIntensityMultiplier, disableAll, enableAll, resetToDefaults.
- Imports: net.fabricmc.api.EnvType, net.fabricmc.api.Environment.
- Content SHA-256: `50b8cf0a31e4f9dbf84b421a4d501345d5a5429a2202d5d11e6bffd06dc24294`.

### `src/main/java/com/utdmod/client/model/TensionSerpentModel.java`

- Package: `com.utdmod.client.model`; types: TensionSerpentModel.
- Methods/constructors detected: TensionSerpentModel, getTexturedModelData, setAngles, render.
- Imports: com.utdmod.UTDMod, com.utdmod.entity.TensionSerpentEntity, net.minecraft.client.model.ModelData, net.minecraft.client.model.ModelPart, net.minecraft.client.model.ModelPartBuilder, net.minecraft.client.model.ModelPartData, net.minecraft.client.model.ModelTransform, net.minecraft.client.model.TexturedModelData, net.minecraft.client.render.VertexConsumer, net.minecraft.client.render.entity.model.EntityModel, net.minecraft.client.render.entity.model.EntityModelLayer, net.minecraft.client.util.math.MatrixStack, net.minecraft.util.Identifier.
- Content SHA-256: `03423002d5dea6ac98023be80e3e49f5ab4016a7bfcb5e07715eb689480fc298`.

### `src/main/java/com/utdmod/client/model/TensionWraithModel.java`

- Package: `com.utdmod.client.model`; types: TensionWraithModel.
- Methods/constructors detected: TensionWraithModel, getTexturedModelData, setAngles, render.
- Imports: com.utdmod.UTDMod, com.utdmod.entity.TensionWraithEntity, net.minecraft.client.model.ModelData, net.minecraft.client.model.ModelPart, net.minecraft.client.model.ModelPartBuilder, net.minecraft.client.model.ModelPartData, net.minecraft.client.model.ModelTransform, net.minecraft.client.model.TexturedModelData, net.minecraft.client.render.VertexConsumer, net.minecraft.client.render.entity.model.EntityModel, net.minecraft.client.render.entity.model.EntityModelLayer, net.minecraft.client.util.math.MatrixStack, net.minecraft.util.Identifier.
- Content SHA-256: `fdd4b5556d0dace3f47472d5e2612f357b50475668f85649e6b7ed4dd3b93cde`.

### `src/main/java/com/utdmod/client/overlay/TensionMeterOverlay.java`

- Package: `com.utdmod.client.overlay`; types: TensionMeterOverlay.
- Methods/constructors detected: onHudRender.
- Imports: com.utdmod.UTDMod, net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback, net.minecraft.client.MinecraftClient, net.minecraft.client.gui.DrawContext, net.minecraft.util.Identifier.
- Content SHA-256: `ec8281f1501bd23555f2028ee88393611c76db34021474f539fa6aa9490d14c2`.

### `src/main/java/com/utdmod/client/research/BaritoneClientIntegration.java`

- Package: `com.utdmod.client.research`; types: is, at, BaritoneClientIntegration, that, Reason, Availability, must.
- Methods/constructors detected: BaritoneClientIntegration, Availability, isBaritoneLoaded, probe, createExecutor, selectExecutor, reflectiveBaritoneExecutor.
- Imports: java.lang.reflect.Constructor, java.util.function.Supplier, net.fabricmc.loader.api.FabricLoader, net.minecraft.client.MinecraftClient.
- Content SHA-256: `a9720051f98df5b755bb04b133507b2f4ad4e8b5baaaf12d9954ff7210d37783`.

### `src/main/java/com/utdmod/client/research/ClientBaritoneExecutor.java`

- Package: `com.utdmod.client.research`; types: references, is, ClientBaritoneExecutor, ShelterSchematic.
- Methods/constructors detected: ClientBaritoneExecutor, isAvailable, mineBlocks, applyObjective, tick, isAtTarget, isIdle, isMining, isExploring, isBuilding, isBuildComplete, currentTask, stopAll, baritone, ShelterSchematic, desiredState.
- Imports: baritone.api.BaritoneAPI, baritone.api.IBaritone, baritone.api.pathing.goals.GoalBlock, baritone.api.process.IBuilderProcess, baritone.api.process.ICustomGoalProcess, baritone.api.process.IExploreProcess, baritone.api.process.IMineProcess, baritone.api.schematic.AbstractSchematic, com.utdmod.research.agent.ResearchObjectiveType, net.minecraft.block.BlockState, net.minecraft.block.Blocks, net.minecraft.client.MinecraftClient, net.minecraft.util.math.BlockPos, java.util.List.
- Content SHA-256: `72b4d79b8b9f7bacbe2aab4b2f8fcd6a3fd47641e7abba068683fa2214698cef`.

### `src/main/java/com/utdmod/client/research/ClientResearchExecutor.java`

- Package: `com.utdmod.client.research`; types: is, ClientResearchExecutor.
- Methods/constructors detected: none detected.
- Imports: com.utdmod.research.agent.ResearchObjectiveType, net.minecraft.util.math.BlockPos.
- Content SHA-256: `ad84f7bb1a1363473a9b98983b168f6865eb801a66bdfd6df4e76947cd079118`.

### `src/main/java/com/utdmod/client/research/HarnessInterventionClient.java`

- Package: `com.utdmod.client.research`; types: HarnessInterventionClient, ReportSink.
- Methods/constructors detected: HarnessInterventionClient, get, installHandlers, onWorldJoin, tick, onRequest, startIntervention, onCancel, stopExecutor, report, availabilityReason, startupFailureDetail, clearActive, activeInterventionId, activeProtocolType, setExecutorForTesting, setAvailabilityForTesting, setReportSinkForTesting, resetForTesting.
- Imports: com.utdmod.experiment.harness.HarnessInterventionAction, com.utdmod.experiment.harness.HarnessInterventionState, com.utdmod.experiment.harness.HarnessProtocolType, com.utdmod.network.HarnessInterventionReportPacket, com.utdmod.network.HarnessInterventionRequestPacket, com.utdmod.research.agent.ResearchObjectiveType, net.minecraft.client.MinecraftClient, net.minecraft.util.math.BlockPos, org.slf4j.Logger, org.slf4j.LoggerFactory, java.util.function.Supplier.
- Content SHA-256: `aa5651b7a4d6784f7540f1c1da980c9d125b3a51e59f7e24477b3870ccfa911a`.

### `src/main/java/com/utdmod/client/research/NoOpClientResearchExecutor.java`

- Package: `com.utdmod.client.research`; types: NoOpClientResearchExecutor.
- Methods/constructors detected: NoOpClientResearchExecutor, isAvailable, applyObjective, mineBlocks, tick, isAtTarget, isIdle, isMining, isExploring, isBuilding, isBuildComplete, currentTask.
- Imports: com.utdmod.research.agent.ResearchObjectiveType, net.minecraft.util.math.BlockPos.
- Content SHA-256: `de13b4f6c14f300c3fbe0ad9cc97632bfae121bdd1df954cc0cd56cd516af698`.

### `src/main/java/com/utdmod/client/research/ResearchClientController.java`

- Package: `com.utdmod.client.research`; types: path, ResearchClientController.
- Methods/constructors detected: ResearchClientController, get, installHandlers, configure, onWorldJoin, tick, onObjective.
- Imports: com.utdmod.network.ResearchAgentObjectivePacket, com.utdmod.network.ResearchAgentRegisterPacket, com.utdmod.network.ResearchAgentStatusPacket, com.utdmod.research.agent.ResearchObjectiveType, net.minecraft.client.MinecraftClient, net.minecraft.util.math.BlockPos.
- Content SHA-256: `c45467b846714e94c385ae15726137d8cacd2a82d724aa3246daadd32e52c2de`.

### `src/main/java/com/utdmod/client/ui/TensionHud.java`

- Package: `com.utdmod.client.ui`; types: TensionHud.
- Methods/constructors detected: register, updateTension, renderHud.
- Imports: com.utdmod.client.TensionSyncState, com.utdmod.client.visual.ClientRegionPresentation, net.fabricmc.api.EnvType, net.fabricmc.api.Environment, net.minecraft.client.MinecraftClient, net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback, net.minecraft.client.gui.DrawContext.
- Content SHA-256: `30ea23f25652bb108a8536e6708745024d7e932e92af505a1cde4c99488b19b3`.

### `src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java`

- Package: `com.utdmod.client.visual`; types: ClientRegionPresentation.
- Methods/constructors detected: ClientRegionPresentation, tick, renderOverlay, currentHudAccentColor, currentTransition, drawTransportArrows, drawActivationOutline, drawDepthOutline, shouldSpawnStateParticle, shouldPlayAmbientCue, spawnStateParticle, playAmbientCue, effectiveParticleRate, effectiveAmbientCueChance, lerp, blendColor.
- Imports: com.utdmod.client.TensionSyncState, com.utdmod.client.ClientFeelingCounters, com.utdmod.core.RegionState, com.utdmod.research.ResearchConfig, net.fabricmc.api.EnvType, net.fabricmc.api.Environment, net.minecraft.client.MinecraftClient, net.minecraft.client.gui.DrawContext, net.minecraft.client.network.ClientPlayerEntity, net.minecraft.particle.DefaultParticleType, net.minecraft.sound.SoundCategory.
- Content SHA-256: `c51ee871d9fb8439de8f2c18f45cf60a6081d8617d404dda0d798e05205a6d19`.

### `src/main/java/com/utdmod/client/visual/ClientRegionalAtmosphere.java`

- Package: `com.utdmod.client.visual`; types: ClientRegionalAtmosphere.
- Methods/constructors detected: ClientRegionalAtmosphere, tick.
- Imports: com.utdmod.client.ClientFeelingCounters, com.utdmod.client.TensionSyncState, net.minecraft.client.MinecraftClient, net.minecraft.particle.ParticleTypes.
- Content SHA-256: `128bc97855375de92dbaa9756b12d7b3a88e5d7316afebe964e191e357b9ee05`.

### `src/main/java/com/utdmod/client/visual/RegionPresentationProfile.java`

- Package: `com.utdmod.client.visual`; types: RegionPresentationProfile.
- Methods/constructors detected: RegionPresentationProfile, forState, blend, lerp, blendColor, profileName, forOrdinal.
- Imports: com.utdmod.core.RegionState, net.minecraft.particle.DefaultParticleType, net.minecraft.particle.ParticleTypes, net.minecraft.sound.SoundCategory, net.minecraft.sound.SoundEvent, net.minecraft.sound.SoundEvents.
- Content SHA-256: `696e075f6e956fe8118e1e784db570d57b2625121f3cd2bd58688438bbb37cf8`.

### `src/main/java/com/utdmod/client/visual/SubstrateOverlayRenderer.java`

- Package: `com.utdmod.client.visual`; types: SubstrateOverlayRenderer.
- Methods/constructors detected: SubstrateOverlayRenderer, tick.
- Imports: com.utdmod.network.SubstrateOverlayPacket, net.fabricmc.api.EnvType, net.fabricmc.api.Environment, net.minecraft.client.MinecraftClient, net.minecraft.particle.ParticleTypes, net.minecraft.util.math.ChunkPos, java.util.Map.
- Content SHA-256: `b14cb3412cc2df35911d19525edf182e1dcda0203369ab6a572aedbaca3c2d30`.

### `src/main/java/com/utdmod/client/visual/TensionParticleTypes.java`

- Package: `com.utdmod.client.visual`; types: TensionParticleTypes.
- Methods/constructors detected: registerParticle, DefaultParticleType, initializeParticles.
- Imports: net.minecraft.particle.ParticleType, net.minecraft.particle.DefaultParticleType, net.minecraft.registry.Registries, net.minecraft.registry.Registry, net.minecraft.util.Identifier.
- Content SHA-256: `16501082271139dc7fbce5f556cf56e42cd646353d498495ca17c047e4f900ca`.

### `src/main/java/com/utdmod/client/visual/TensionScreenOverlay.java`

- Package: `com.utdmod.client.visual`; types: TensionScreenOverlay.
- Methods/constructors detected: TensionScreenOverlay, tierLabel, vignetteAlpha, render.
- Imports: com.utdmod.client.ClientFeelingCounters, com.utdmod.client.TensionSyncState, com.utdmod.UTDMod, net.minecraft.client.MinecraftClient, net.minecraft.client.gui.DrawContext, net.minecraft.util.Identifier.
- Content SHA-256: `f036b4cb8f7915f2b19c9ae35ab24bafbf7978940fb1c5696715462c892070f7`.

### `src/main/java/com/utdmod/client/visual/TensionSerpentRenderer.java`

- Package: `com.utdmod.client.visual`; types: TensionSerpentRenderer.
- Methods/constructors detected: TensionSerpentRenderer, render, createSpawnEffect, createTrailEffect, createAttackEffect, deterministicDouble, getTexture.
- Imports: com.mojang.blaze3d.systems.RenderSystem, com.utdmod.entity.TensionSerpentEntity, net.minecraft.client.MinecraftClient, net.minecraft.particle.ParticleTypes, net.minecraft.client.render.VertexConsumerProvider, net.minecraft.client.render.entity.EntityRenderer, net.minecraft.client.render.entity.EntityRendererFactory, net.minecraft.client.util.math.MatrixStack, net.minecraft.util.Identifier, net.minecraft.util.math.Vec3d, net.minecraft.particle.ParticleEffect, org.lwjgl.opengl.GL11.
- Content SHA-256: `3594b7a835842e8a84776b246e6261ce13eafe85d225f0dfeeab53995be3ff3d`.

### `src/main/java/com/utdmod/client/visual/TensionWraithVisualEffects.java`

- Package: `com.utdmod.client.visual`; types: TensionWraithVisualEffects.
- Methods/constructors detected: createSpawnEffect, deterministicDouble.
- Imports: com.utdmod.entity.TensionWraithEntity, net.minecraft.client.MinecraftClient, net.minecraft.client.world.ClientWorld, net.minecraft.particle.ParticleTypes, net.minecraft.util.math.Vec3d.
- Content SHA-256: `a480da4ddc0362a8dbbeddafe2814fbaf78df2e7ef6e32b6a44e16ad06ea9f71`.

### `src/main/java/com/utdmod/command/ExperimentCommands.java`

- Package: `com.utdmod.command`; types: ExperimentCommands.
- Methods/constructors detected: ExperimentCommands, register, anchor, originPlayer, originArgs, originHere, reset, diagAddHere, diagAddArgs, diagRegisterFiveChunks, diagRemove, diagClear, diagStatus.
- Imports: com.mojang.brigadier.arguments.IntegerArgumentType, com.mojang.brigadier.context.CommandContext, com.utdmod.experiment.ExperimentLogger, com.utdmod.experiment.ExperimentTelemetry, net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback, net.minecraft.server.command.CommandManager, net.minecraft.server.command.ServerCommandSource, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.text.Text, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `b442831e8e64c553896e3da34857a84be46817f28c33fd80fe505ea27f4af4f5`.

### `src/main/java/com/utdmod/command/HarnessCommands.java`

- Package: `com.utdmod.command`; types: HarnessCommands, for.
- Methods/constructors detected: HarnessCommands, register, startMining, startMovement, startConstruction, launch, buildRunner, neighbourRing, controlChunk, list, status, cancel, report.
- Imports: com.mojang.brigadier.arguments.IntegerArgumentType, com.mojang.brigadier.arguments.StringArgumentType, com.mojang.brigadier.context.CommandContext, com.utdmod.experiment.harness.ClientLinkedHarnessInterventionRunner, com.utdmod.experiment.harness.ConstructionProtocol, com.utdmod.experiment.harness.ExperimentHarness, com.utdmod.experiment.harness.ExperimentHarnessManager, com.utdmod.experiment.harness.HarnessInterventionRunner, com.utdmod.experiment.harness.HarnessMetadata, com.utdmod.experiment.harness.HarnessObservation, com.utdmod.experiment.harness.HarnessProtocol, com.utdmod.experiment.harness.HarnessProtocolType, com.utdmod.experiment.harness.HarnessProvenance, com.utdmod.experiment.harness.HarnessRecord, com.utdmod.experiment.harness.MiningProtocol, com.utdmod.experiment.harness.MovementProtocol, com.utdmod.experiment.harness.NoOpHarnessInterventionRunner, com.utdmod.experiment.harness.ServerHarnessObservationSource; ….
- Content SHA-256: `e2af9a945caba8d5b034e2e412f6686acb1d0fed6c2cad8225033a4ba626fb35`.

### `src/main/java/com/utdmod/command/HeadlessTestCommands.java`

- Package: `com.utdmod.command`; types: HeadlessTestCommands.
- Methods/constructors detected: HeadlessTestCommands, register, reportStatus, testOreCrystallization, simulateMiningPath, parseBlockId.
- Imports: com.mojang.brigadier.arguments.IntegerArgumentType, com.mojang.brigadier.arguments.StringArgumentType, com.mojang.brigadier.context.CommandContext, com.utdmod.research.ResearchPerturbationBridge, net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback, net.minecraft.block.Block, net.minecraft.block.Blocks, net.minecraft.block.BlockState, net.minecraft.particle.ParticleTypes, net.minecraft.server.command.CommandManager, net.minecraft.server.command.ServerCommandSource, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.text.Text, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `e0a9a90ccf8daa867fad25cc5e026e30ad8ba19800f20df6e15af4b69b9bda15`.

### `src/main/java/com/utdmod/command/ResearchBotCommands.java`

- Package: `com.utdmod.command`; types: ResearchBotCommands.
- Methods/constructors detected: ResearchBotCommands, register, world, spawn, agentSpawn, agentSpawnAt, agentStop, agentStatus, expMineCoal, expMineIron, assignMining, expExplore, expWander, expBuildShelter, expCombat, expAssignGeneric, expFarmer, expTrade, expTransport, remove.
- Imports: com.mojang.brigadier.arguments.IntegerArgumentType, com.mojang.brigadier.arguments.BoolArgumentType, com.mojang.brigadier.arguments.StringArgumentType, com.mojang.brigadier.context.CommandContext, com.utdmod.research.ResearchConfig, com.utdmod.research.player.ResearchPlayerController, com.utdmod.research.player.ResearchPlayerEntityFactory, com.utdmod.research.player.ResearchPlayerLogger, com.utdmod.research.player.ResearchPlayerRegistry, com.utdmod.research.player.ResearchPlayerSnapshot, com.utdmod.research.player.ResearchPlayerState, com.utdmod.research.experiment.ResearchExperimentConfig, com.utdmod.research.experiment.ResearchExperimentManager, net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback, net.minecraft.server.command.CommandManager, net.minecraft.server.command.ServerCommandSource, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld; ….
- Content SHA-256: `b1f487069254d2ddc3aa61f0ca230b0d26f6d9569f4e8f711431941850af3e21`.

### `src/main/java/com/utdmod/command/ResearchCommands.java`

- Package: `com.utdmod.command`; types: ResearchCommands.
- Methods/constructors detected: ResearchCommands, register, enableType, disableType, botEnable, botDisable, botType, botSeed, visualMode, recordingState, status, dump, snapshot.
- Imports: com.mojang.brigadier.arguments.IntegerArgumentType, com.mojang.brigadier.arguments.StringArgumentType, com.mojang.brigadier.context.CommandContext, com.utdmod.research.PerturbationRecorder, com.utdmod.research.PerturbationType, com.utdmod.research.ReplayAnalysisSupport, com.utdmod.research.ResearchConfig, net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback, net.minecraft.server.command.CommandManager, net.minecraft.server.command.ServerCommandSource, net.minecraft.text.Text.
- Content SHA-256: `f5f3f83edbb2ba501cefbc3cc21f04a1bed3efc4896ba7feb372a0c5dd097713`.

### `src/main/java/com/utdmod/command/ServerConsoleTestCommands.java`

- Package: `com.utdmod.command`; types: ServerConsoleTestCommands.
- Methods/constructors detected: ServerConsoleTestCommands, register, serverMineAt, serverMine, serverWalk, printRegions, printRegionInfo, printPerf, resetPerf, printEcologyRuntime, printChunkInfo.
- Imports: com.mojang.brigadier.arguments.IntegerArgumentType, com.mojang.brigadier.arguments.StringArgumentType, com.mojang.brigadier.context.CommandContext, com.utdmod.core.Region, com.utdmod.core.RegionManager, com.utdmod.core.TensionServerTick, com.utdmod.ecology.RegionEcologyManager, com.utdmod.ecology.RegionHistory, com.utdmod.experiment.harness.ServerSideMiningRunner, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.InterpretationService, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.SpatialTrafficLedger, com.utdmod.tension.SubstrateState, net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback, net.minecraft.server.command.CommandManager, net.minecraft.server.command.ServerCommandSource, net.minecraft.server.world.ServerWorld; ….
- Content SHA-256: `cf66550a77b3d6e7edfcceaa52d4a412975c5967b2a2e78d90774c71c38aeeb6`.

### `src/main/java/com/utdmod/config/UTDConfig.java`

- Package: `com.utdmod.config`; types: UTDConfig.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `a4f4ef2729fc2913305b1f5dbefb749d5fbea053646feb55c5cc76f44aabbc00`.

### `src/main/java/com/utdmod/core/ActionBarQueue.java`

- Package: `com.utdmod.core`; types: ActionBarQueue, Entry.
- Methods/constructors detected: Entry, ActionBarQueue, post, tick, onPlayerDisconnect, clear.
- Imports: net.minecraft.server.network.ServerPlayerEntity, net.minecraft.text.Text, java.util.Iterator, java.util.LinkedHashMap, java.util.Map, java.util.UUID.
- Content SHA-256: `abd52243d4b1a6f3068f5bf7fe7fb197f0ddcc974a48da2d45af849b05f318f5`.

### `src/main/java/com/utdmod/core/CouplingSplit.java`

- Package: `com.utdmod.core`; types: CouplingSplit.
- Methods/constructors detected: CouplingSplit.
- Imports: none.
- Content SHA-256: `67f4a586a95268b2db160c3c9ce433d29e897dd13e5aca024a406eef1a6d846e`.

### `src/main/java/com/utdmod/core/Region.java`

- Package: `com.utdmod.core`; types: Region.
- Methods/constructors detected: Region, getId, getIdentityId, getWorldKey, getChunks, getChunkCount, withAdditionalChunks, getMeanTension, getMaxTension, getVarianceTension, getActiveFraction, getMeanDepth, getMeanMemory, getMeanActivation, getMaxActivation, getAverageTension, getFracturedChunks, getDecoupledChunks, getStormChunks, getCentroidX.
- Imports: com.utdmod.tension.TensionThresholds, net.minecraft.util.math.ChunkPos, net.minecraft.registry.RegistryKey, net.minecraft.world.World, java.util.Collections, java.util.HashSet, java.util.Set.
- Content SHA-256: `f4b5d97fb5d036578c0503b338b274b78bee356998f1e90f134c473f8e2a1ed3`.

### `src/main/java/com/utdmod/core/RegionDiagnosticsManager.java`

- Package: `com.utdmod.core`; types: RegionDiagnosticsManager, EcoState, RegionSnapshot, Agg.
- Methods/constructors detected: RegionSnapshot, ecoState, RegionDiagnosticsManager, pack, get, movingTowardHotterRegion, tensionHostileBias, refresh, getLastSampleTick.
- Imports: com.utdmod.diag.DiagnosticLogs, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.ChunkTensionManager, com.utdmod.tension.SubstrateObservationModel, com.utdmod.tension.TensionThresholds, net.minecraft.server.MinecraftServer, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, java.util.HashMap, java.util.Map.
- Content SHA-256: `67b73dbf43fb8071c40da715db4e80a3f8421e1117cf2ff8dc09abf8e3399e2e`.

### `src/main/java/com/utdmod/core/RegionManager.java`

- Package: `com.utdmod.core`; types: RegionManager, ChunkKey, IdentityAssignment, that, whose.
- Methods/constructors detected: getTotalRegionsCreated, peekNextIdentityId, isHydrated, RegionManager, ChunkKey, equals, hashCode, getRegions, getRegionForChunk, IdentityAssignment, assignIdentity, isRestoredContinuation, ensureHydrated, persistNow, refresh, restorableChunks, restorePersistedRegions.
- Imports: com.utdmod.tension.ChunkTensionData, com.utdmod.tension.SubstrateObservationModel, com.utdmod.tension.SubstrateState, com.utdmod.tension.TensionThresholds, com.utdmod.ecology.RegionEcologyManager, net.minecraft.registry.RegistryKey, net.minecraft.server.MinecraftServer, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, net.minecraft.world.World, java.util.ArrayDeque, java.util.ArrayList, java.util.Collections, java.util.Comparator, java.util.Deque, java.util.HashMap, java.util.HashSet, java.util.List; ….
- Content SHA-256: `78cf6b178205b9060e8ddeb5bd612ac517a359c61f36beded36125b52bec4a07`.

### `src/main/java/com/utdmod/core/RegionPersistentState.java`

- Package: `com.utdmod.core`; types: existed, whose, RegionPersistentState, contract, RegionRecord, matched, LocalUnitRecord, contract, set, contract, has, does, TensionServerTickHelper.
- Methods/constructors detected: RegionRecord, getIdentityId, getWorldKey, getChunks, getAge, getMaturity, getState, getHistory, getSuccession, getStress, getLowTensionTicks, getPreviousState, getLastSeenEpochMs, isLive, toNbt, LocalUnitRecord, getX, getZ, getServerState, persist.
- Imports: com.utdmod.ecology.LocalEcologyState, com.utdmod.ecology.RegionEcologyManager, com.utdmod.ecology.RegionHistory, com.utdmod.ecology.SuccessionState, net.minecraft.nbt.NbtCompound, net.minecraft.nbt.NbtElement, net.minecraft.nbt.NbtHelper, net.minecraft.nbt.NbtIo, net.minecraft.nbt.NbtList, net.minecraft.registry.RegistryKey, net.minecraft.registry.RegistryKeys, net.minecraft.server.MinecraftServer, net.minecraft.server.world.ServerWorld, net.minecraft.util.Identifier, net.minecraft.util.math.ChunkPos, net.minecraft.world.PersistentState, net.minecraft.world.PersistentStateManager, net.minecraft.world.World; ….
- Content SHA-256: `17069a4c3b7a00839ff536cdc6816bc8c07d5db99e359db6391057523ab5ab30`.

### `src/main/java/com/utdmod/core/RegionState.java`

- Package: `com.utdmod.core`; types: RegionState.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `11a841f7680e46aa4324ecf6c330b92c651cb1d66da72f510cd875fe29fbcf92`.

### `src/main/java/com/utdmod/core/TensionActivityLedger.java`

- Package: `com.utdmod.core`; types: TensionActivityLedger.
- Methods/constructors detected: TensionActivityLedger, reset, addMovement, addMining, addCombat, addRitual, getMovement, getMining, getCombat, getRitual.
- Imports: none.
- Content SHA-256: `9203a049951c18e23469c3f827f83f4022086414ef8e3ac471f96f280ad9e917`.

### `src/main/java/com/utdmod/core/TensionEvent.java`

- Package: `com.utdmod.core`; types: TensionEvent.
- Methods/constructors detected: TensionEvent.
- Imports: net.minecraft.util.math.ChunkPos.
- Content SHA-256: `bfa1b2354aa7776ecf1ca536bb37dc728eb873879c95dd10ff97476244a925d0`.

### `src/main/java/com/utdmod/core/TensionManager.java`

- Package: `com.utdmod.core`; types: TensionManager.
- Methods/constructors detected: TensionManager, recompute, getTension, getMaxTension, getVariance, getActiveFraction, getMeanDepth, getMaxDepth, getMeanMemory, getMeanActivation, isStormActive, getCorruptionLevel, getCorruptionLevelName, updateCorruptionState, setTension, addEvent, addMiningTension, reduceTension, tickGlobalDynamics, triggerWraithEvent.
- Imports: com.utdmod.tension.ChunkTensionData, com.utdmod.tension.SubstrateObservationModel, com.utdmod.tension.SubstrateState, com.utdmod.tension.TensionThresholds, net.minecraft.registry.tag.BiomeTags, net.minecraft.server.MinecraftServer, java.util.Map, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, net.minecraft.world.Heightmap, net.minecraft.world.World.
- Content SHA-256: `a5400c9526678a38bf5634a6fad4e47d056f4a9a8545f3ae551ed7b698991597`.

### `src/main/java/com/utdmod/core/TensionServerTick.java`

- Package: `com.utdmod.core`; types: TensionServerTick.
- Methods/constructors detected: getTickCounter, clearPlayerPosition, addCumulativeSource, logCumulativeSources, TensionServerTick, register, triggerLocalStorm, onEndServerTick, tickSubstrate, updateChunkStateFromMetric, updatePlayerRegionEvents, trackPlayerMovement, isPositionDiscontinuity, recordExploration, markChunkObserved, isChunkObserved, trimDiscoveryLedger, tickWraithSpawns, tickSerpentSpawns, chunkData.
- Imports: com.utdmod.core.ActionBarQueue, com.utdmod.diag.DiagnosticLogs, com.utdmod.entity.TensionSerpentEntity, com.utdmod.entity.TensionWraithEntity, com.utdmod.experiment.ExperimentLogger, com.utdmod.experiment.ExperimentTelemetry, com.utdmod.field.FieldActuatorRegistry, com.utdmod.interpretation.InterpretationService, com.utdmod.interpretation.RegionalWeatherCoordinator, com.utdmod.interpretation.WorldPresentationState, com.utdmod.network.SubstrateOverlayPacket, com.utdmod.network.TensionSyncPacket, com.utdmod.research.PerturbationType, com.utdmod.research.ResearchBotManager, com.utdmod.research.ResearchObserver, com.utdmod.research.ResearchPerturbationBridge, com.utdmod.research.player.ResearchPlayerRegistry, com.utdmod.signals.PlayerStateIntegrator; ….
- Content SHA-256: `186e2e6b6036a6c558b2b651830bb7a71f5b3f621c3a294449c8e88e7cdb86ab`.

### `src/main/java/com/utdmod/core/TensionTraceClock.java`

- Package: `com.utdmod.core`; types: TensionTraceClock.
- Methods/constructors detected: TensionTraceClock, setServerTick, getServerTick.
- Imports: none.
- Content SHA-256: `0d270dd47fb36112f0ff4054a6d87260cc972ac97c8d03e5a55b1a0972252afb`.

### `src/main/java/com/utdmod/core/TensionTraceLogger.java`

- Package: `com.utdmod.core`; types: TensionTraceLogger.
- Methods/constructors detected: TensionTraceLogger, log, traceStructured, traceField, traceSystem.
- Imports: net.minecraft.util.math.ChunkPos.
- Content SHA-256: `cf443bfa489005cf617fc3f30e35a2f8d46fed091934d879fa62ba30e4747bab`.

### `src/main/java/com/utdmod/core/TensionView.java`

- Package: `com.utdmod.core`; types: TensionView, reference, return.
- Methods/constructors detected: TensionView, getForWorld.
- Imports: net.minecraft.world.World.
- Content SHA-256: `3436bc42e677314f3d59505ee64562b0209830bb01399f5e303f282b4154754a`.

### `src/main/java/com/utdmod/core/TerrainMutationSafety.java`

- Package: `com.utdmod.core`; types: is, TerrainMutationSafety, GroundMaterial.
- Methods/constructors detected: TerrainMutationSafety, classify, isRoadSurface, isNaturalSoil, canEcologicallyMutate, isPlantableSoil, canWearAsRoad, isRecoverableGround, restoreGroundToGrass.
- Imports: net.minecraft.block.Block, net.minecraft.block.BlockState, net.minecraft.block.Blocks, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos.
- Content SHA-256: `077f7548c3c43fea6cc990842f9eefc6a03d1f603382446e26ee259ae344a0d1`.

### `src/main/java/com/utdmod/coupling/EndogenousCoupling.java`

- Package: `com.utdmod.coupling`; types: EndogenousCoupling.
- Methods/constructors detected: EndogenousCoupling, installProvider, clearProvider, hasProvider, sample, memorySource, depthSource, clamp01.
- Imports: net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `013a5a91b746540dfca68c1cc8d60a93b63def3be4dde7e8773de3fc521c1e62`.

### `src/main/java/com/utdmod/coupling/EndogenousProvider.java`

- Package: `com.utdmod.coupling`; types: EndogenousProvider.
- Methods/constructors detected: none detected.
- Imports: net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `32bc1080da97efc32f2a3b45cdf203e96fa5e1d7fe65f795f0fca57a14f28cea`.

### `src/main/java/com/utdmod/coupling/EndogenousSource.java`

- Package: `com.utdmod.coupling`; types: EndogenousSource.
- Methods/constructors detected: EndogenousSource, organicMemoryForcing, structuralDepthForcing, isZero, clamp01, toString.
- Imports: none.
- Content SHA-256: `06eadb4715e31da283e5be102612d8e924416a20ea8260f91112cdb964ffef68`.

### `src/main/java/com/utdmod/debug/AIDebugLoggerTest.java`

- Package: `com.utdmod.debug`; types: AIDebugLogger.
- Methods/constructors detected: resetCounters, increment, logTensionChangeRateYLevelDelta, logRitualBlockActivationTension, logSerpentSpawnTriggerTime, logWraithSpawnDistanceOnTrigger, logVillagerTradeRewardAppliedCount, logGolemApathyTriggerCount, logHighTensionDuration, logEventSummary, getEventStats.
- Imports: java.util.HashMap, java.util.Map.
- Content SHA-256: `91c6538168c5708b69f2b49e71786db4256839ae76af2afb250b9efc34497ea3`.

### `src/main/java/com/utdmod/diag/DiagnosticLogs.java`

- Package: `com.utdmod.diag`; types: DiagnosticLogs, cannot, is.
- Methods/constructors detected: stateDisplayName, chunkStateLogName, DiagnosticLogs, printSection, isPerChunkDebugEnabled, isGlobalFlowDebugEnabled, isCausalDebugEnabled, causalInfo, persistenceQuarantine, substrateSnapshot, formatFieldSummaryLine, formatRegionSummaryLine, fieldSummary, regionSummary, regionCreated, regionMerged, regionDestroyed, regionStateChanged, globalLevelChanged, playerEnterRegion.
- Imports: java.util.List, com.utdmod.core.Region, com.utdmod.core.RegionState, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.SubstrateState, com.utdmod.tension.TensionThresholds, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `510cda111afde58d5fe65f99523139bc1c143b42e69dedbdf97639c232eccca1`.

### `src/main/java/com/utdmod/diag/InvocationProfiler.java`

- Package: `com.utdmod.diag`; types: makes, InvocationProfiler, Snapshot.
- Methods/constructors detected: Snapshot, toLine, InvocationProfiler, getName, start, record, snapshot, snapshotAndReset, reset, percentile.
- Imports: java.util.Arrays.
- Content SHA-256: `2aca650c4757df2f99e20e75ec77c3ae687f554405d8bb7658c810ed94e7e953`.

### `src/main/java/com/utdmod/diag/TickTimeProfiler.java`

- Package: `com.utdmod.diag`; types: TickTimeProfiler, Snapshot.
- Methods/constructors detected: Snapshot, toLine, TickTimeProfiler, register, onEndTick, snapshot, reportAndMaybeReset, logNow, emitSnapshot, percentile.
- Imports: net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents, net.minecraft.server.MinecraftServer, java.util.Arrays.
- Content SHA-256: `e08453724962bdd8d37631ffb90396600ae555e6996f7188307eae7b1aaee0fa`.

### `src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java`

- Package: `com.utdmod.ecology`; types: DisturbanceInterpreter, EventType, Breakdown, ordinal.
- Methods/constructors detected: DisturbanceInterpreter, EventType, counterIndex, weight, label, Breakdown, total, of, dominant, interpret, energy, clamp.
- Imports: none.
- Content SHA-256: `c2254f42a6bb68d85fff119f847173efa7743aaad5d7a76a4210d8a1765d81bb`.

### `src/main/java/com/utdmod/ecology/DormantEvolution.java`

- Package: `com.utdmod.ecology`; types: is, DormantEvolution, Plan.
- Methods/constructors detected: DormantEvolution, Plan, hasWork, plan, step.
- Imports: com.utdmod.environment.EnvironmentContext, com.utdmod.environment.EnvironmentalProcess, com.utdmod.environment.EnvironmentalScheduler.
- Content SHA-256: `6cc60d66fadec98f1cbc377a1980a55ce4a43effc0a2165a75f7f8fc028b93e7`.

### `src/main/java/com/utdmod/ecology/EcologicalEndogenousCoupling.java`

- Package: `com.utdmod.ecology`; types: owns, EcologicalEndogenousCoupling.
- Methods/constructors detected: EcologicalEndogenousCoupling, signal.
- Imports: com.utdmod.coupling.EndogenousSource, com.utdmod.environment.EnvironmentalState.
- Content SHA-256: `e789bdd33809e85778fa998001e8de725c0f4a0b3f8e08ebf76ad07e0a28cae7`.

### `src/main/java/com/utdmod/ecology/EcologyPolicy.java`

- Package: `com.utdmod.ecology`; types: EcologyPolicy.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `ef9602d41b517dab36302b44e94c476a704551a9dc0aa09a6793a9398be0baa9`.

### `src/main/java/com/utdmod/ecology/LocalEcologyState.java`

- Package: `com.utdmod.ecology`; types: LocalEcologyState.
- Methods/constructors detected: LocalEcologyState, succession, environment, localDisturbance, dominantType, lastUpdateTick, setLastUpdateTick, environmentLastStepTick, setEnvironmentLastStepTick, usesWorldTimeBase, addDisturbance, decayDisturbance, reset, copy, toNbt, fromNbt, parseType, toString.
- Imports: com.utdmod.environment.EnvironmentalState, net.minecraft.nbt.NbtCompound.
- Content SHA-256: `f2d95bd1518b675e943e39cb82576614200393de7e6eda14072ba27af41cf475`.

### `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`

- Package: `com.utdmod.ecology`; types: RegionEcologyManager, RegionalSubstrateState, SurfaceTreatment, LitterExchange, so, LocalKey, EcologySnapshot, into, still, LocalSnapshot, LocalEcologySnapshot.
- Methods/constructors detected: RegionalSubstrateState, from, treatmentFor, LitterExchange, LocalKey, of, RegionEcologyManager, EcologySnapshot, snapshotForPersistence, restoreFromPersistence, resetTransientCaches, register, isRegistered, getRegionSteps, getRegionsProcessed, getRegionalSuccessionUpdates, getLocalSuccessionUpdates, getBlocksApplied, getSpatialExchangePairs, getSpatialExchangeEvents.
- Imports: com.utdmod.core.Region, com.utdmod.core.RegionManager, com.utdmod.core.RegionState, com.utdmod.core.TensionServerTick, com.utdmod.core.TerrainMutationSafety, com.utdmod.coupling.EndogenousCoupling, com.utdmod.coupling.EndogenousProvider, com.utdmod.coupling.EndogenousSource, com.utdmod.diag.DiagnosticLogs, com.utdmod.environment.EnvironmentalInitialization, com.utdmod.environment.EnvironmentalProcess, com.utdmod.environment.EnvironmentalScheduler, com.utdmod.environment.EnvironmentContext, com.utdmod.environment.MinecraftEnvironmentContextSource, com.utdmod.interpretation.SpatialBehaviorHelper, com.utdmod.tension.TensionThresholds, net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents, net.minecraft.block.Block; ….
- Content SHA-256: `3a9a362c9cf8ca288039812a80d9a949ff1714dd3b1b653ba249a833e8c10aae`.

### `src/main/java/com/utdmod/ecology/RegionHistory.java`

- Package: `com.utdmod.ecology`; types: RegionHistory.
- Methods/constructors detected: RegionHistory, copy, recordTreeCut, recordBlocksMined, recordFireStarted, recordStructureBuilt, recordAnimalKilled, recordCropHarvested, setAge, advanceAge, getTreesCut, getBlocksMined, getFiresStarted, getStructuresBuilt, getAnimalsKilled, getCropsHarvested, getAge.
- Imports: none.
- Content SHA-256: `509d6102a6a7579af6f3f3b418599c7fe052234667d51d1b8429e55c28c330fe`.

### `src/main/java/com/utdmod/ecology/SpatialEcology.java`

- Package: `com.utdmod.ecology`; types: SpatialEcology, Summary, ordinal.
- Methods/constructors detected: SpatialEcology, severity, Summary, summarize, effectiveStage, neighbourRecoverySupport, neighbourDisturbance, boundedMean.
- Imports: java.util.Collection.
- Content SHA-256: `c757df60bfc9a790670826a7f348b4996f2dd4748e1abc6c33c71a82e8baf06f`.

### `src/main/java/com/utdmod/ecology/SpatialEcologyTransport.java`

- Package: `com.utdmod.ecology`; types: can, SpatialEcologyTransport.
- Methods/constructors detected: SpatialEcologyTransport, mixingFraction, litterFluxIntoI, propaguleSource, propagulePressure, applyLitterExchange, boundedMean, clamp, clamp01.
- Imports: com.utdmod.environment.EnvironmentalState.
- Content SHA-256: `076e03e123fc72086042a374b0c68d1ff4523247f76077889c23c70dd6c895de`.

### `src/main/java/com/utdmod/ecology/SuccessionModel.java`

- Package: `com.utdmod.ecology`; types: deliberately, SuccessionModel, Family, Stage.
- Methods/constructors detected: SuccessionModel, Stage, family, index, isDegradation, isRecovery, isMature, degradationStageFor, recoveryStageFor, update, degrade, recover, markMature, clamp, sanitize.
- Imports: none.
- Content SHA-256: `a1be01432c3eaa5773fdd297912b96a3fea196627d8cecd5b5e8a8bbf9b2e4d8`.

### `src/main/java/com/utdmod/ecology/SuccessionProcess.java`

- Package: `com.utdmod.ecology`; types: adds, with, growing, or, that, nutrient, is, SuccessionProcess, must, vulnerability, Report, Step.
- Methods/constructors detected: SuccessionProcess, Report, step, applyDisturbance, effectiveSoil, legacy, Step, stepOnce, competitiveAdvantage, complexity, fraction, ramp, clamp01, sanitize.
- Imports: com.utdmod.environment.EnvironmentContext, com.utdmod.environment.EnvironmentalState.
- Content SHA-256: `3205be098a5205006592b2388d388839bcac11fc595cae011d39b0a532734b96`.

### `src/main/java/com/utdmod/ecology/SuccessionState.java`

- Package: `com.utdmod.ecology`; types: written, SuccessionState, written.
- Methods/constructors detected: SuccessionState, copy, reset, stage, family, isDegrading, isRecovering, isMature, degradationProgress, recoveryProgress, groundDisturbance, vegetationCondition, regenerationPotential, ecologicalStability, soilMaturity, lastSuccessionUpdate, setStage, setDegradationProgress, setRecoveryProgress, setGroundDisturbance.
- Imports: net.minecraft.nbt.NbtCompound.
- Content SHA-256: `05d0d2de6b9a92950506497ce10705815af420c0ac30302b4c1f22eb35e73c19`.

### `src/main/java/com/utdmod/ecology/TensionSpawnEcology.java`

- Package: `com.utdmod.ecology`; types: TensionSpawnEcology, Context.
- Methods/constructors detected: TensionSpawnEcology, Context, push, pop, register, onEntityLoad, isPassiveSpawn, maybeLogEcology, onWorldTickEnd, spawnExtraPack.
- Imports: com.utdmod.core.RegionDiagnosticsManager, com.utdmod.diag.DiagnosticLogs, net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents, net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents, net.minecraft.entity.Entity, net.minecraft.entity.EntityType, net.minecraft.entity.SpawnGroup, net.minecraft.entity.mob.HostileEntity, net.minecraft.entity.mob.MobEntity, net.minecraft.entity.passive.PassiveEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, net.minecraft.util.math.random.Random, net.minecraft.world.Heightmap, net.minecraft.world.World, java.util.ArrayDeque, java.util.Deque.
- Content SHA-256: `b11bf2f46ceb43dfab716ef4c5f1f86b79c2ea6669c46c0856ee9834bd60aa37`.

### `src/main/java/com/utdmod/ecology/VisualPattern.java`

- Package: `com.utdmod.ecology`; types: is, is, VisualPattern, Cover, DegradationPlan, RecoveryPlan.
- Methods/constructors detected: VisualPattern, mix64, hash, hash01, index, stepSeed, fade, lerp, lattice, valueNoise, intactnessField, refugeField, exposureTarget, thinningTarget, recoveryGroundTarget, recoveryCoverTarget, DegradationPlan, transitional, refugeProtected, degradationPlan.
- Imports: none.
- Content SHA-256: `70425545817edd3819b2ea4d889f071e40dfd7aaecbbafd6b11b5210714156b9`.

### `src/main/java/com/utdmod/entity/TensionSerpentEntity.java`

- Package: `com.utdmod.entity`; types: TensionSerpentEntity.
- Methods/constructors detected: TensionSerpentEntity, initGoals, isInvisible, tick, dealDamage.
- Imports: com.utdmod.core.TensionManager, com.utdmod.tension.TensionThresholds, net.minecraft.entity.EntityType, net.minecraft.entity.LivingEntity, net.minecraft.entity.damage.DamageSource, net.minecraft.entity.damage.DamageTypes, net.minecraft.entity.mob.MobEntity, net.minecraft.entity.player.PlayerEntity, net.minecraft.registry.tag.FluidTags, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.world.World, net.minecraft.entity.SpawnReason, java.util.Random.
- Content SHA-256: `fc7aac04581ecda15e550176d09af44b040e1e4ab3c1cefa003960bf55845e7b`.

### `src/main/java/com/utdmod/entity/TensionWraithEntity.java`

- Package: `com.utdmod.entity`; types: TensionWraithEntity.
- Methods/constructors detected: TensionWraithEntity, createTensionWraithAttributes, initGoals, logAvoidance, tick, deterministicDouble.
- Imports: com.utdmod.tension.ChunkTensionData, com.utdmod.tension.SubstrateState, com.utdmod.tension.TensionThresholds, net.minecraft.entity.EntityType, net.minecraft.entity.ai.goal.*, net.minecraft.entity.attribute.DefaultAttributeContainer, net.minecraft.entity.attribute.EntityAttributes, net.minecraft.entity.mob.HostileEntity, net.minecraft.entity.player.PlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, net.minecraft.util.math.Vec3d, net.minecraft.world.World.
- Content SHA-256: `bb1a82b7ed43c2b2fe637bbf55bf1a5457767b2bedfac1cc36aaeca03c5fcc3e`.

### `src/main/java/com/utdmod/environment/DeterministicNoise.java`

- Package: `com.utdmod.environment`; types: DeterministicNoise.
- Methods/constructors detected: DeterministicNoise, mix, hash2, unit, smooth, value, fbm.
- Imports: none.
- Content SHA-256: `e4e9d2368ba1cd50dc18f8d2e911883779054e759aa86bd700974e866a6914e8`.

### `src/main/java/com/utdmod/environment/EnvironmentContext.java`

- Package: `com.utdmod.environment`; types: intentionally, EnvironmentContext.
- Methods/constructors detected: EnvironmentContext, temperate, barren, fertile, of, isFinite, clamp01.
- Imports: none.
- Content SHA-256: `cb9c133953cb3d5c2b62bf99f4d9651794291cc8b4fcdc81ca1cc130952ff0b4`.

### `src/main/java/com/utdmod/environment/EnvironmentalInitialization.java`

- Package: `com.utdmod.environment`; types: EnvironmentalInitialization.
- Methods/constructors detected: EnvironmentalInitialization, ensureInitialized, initializedCopy.
- Imports: none.
- Content SHA-256: `a665fcf7982dc5c20497422fa50a9513ebf9730a3c6c80c7a5d9bd511b9d1a7c`.

### `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`

- Package: `com.utdmod.environment`; types: EnvironmentalInitializer.
- Methods/constructors detected: EnvironmentalInitializer, initialize, clamp01.
- Imports: none.
- Content SHA-256: `d01f755512ddf6ec493eb3d595ab0410f427b184d4285c96c127b6c5ab8b6698`.

### `src/main/java/com/utdmod/environment/EnvironmentalProcess.java`

- Package: `com.utdmod.environment`; types: EnvironmentalProcess, FluxReport, Flux.
- Methods/constructors detected: EnvironmentalProcess, FluxReport, step, Flux, stepOnce, clamp01, clamp.
- Imports: none.
- Content SHA-256: `c6c8da0d1e9138f9c2ee3d3bb24e0ed72b6b58e7d1fc1aea749268232315eb92`.

### `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`

- Package: `com.utdmod.environment`; types: is, EnvironmentalScheduler.
- Methods/constructors detected: EnvironmentalScheduler, shouldStep, elapsedSeconds.
- Imports: none.
- Content SHA-256: `d980bccb0615c0e5d42cb79842da43380b6806491c6f505938d7ebfe96efc045`.

### `src/main/java/com/utdmod/environment/EnvironmentalState.java`

- Package: `com.utdmod.environment`; types: does, EnvironmentalState.
- Methods/constructors detected: EnvironmentalState, pioneer, grass, shrub, tree, nutrients, litter, habitatComplexity, isInitialized, totalCover, toArray, setValues, apply, reset, copy, sanitize, isValid, enforceCoverPartition, clamp01, toNbt.
- Imports: net.minecraft.nbt.NbtCompound.
- Content SHA-256: `d4f25c5f66d3fbb143c8e631c565cf8af444cc521593de80e8f376187681bec8`.

### `src/main/java/com/utdmod/environment/MinecraftEnvironmentContextSource.java`

- Package: `com.utdmod.environment`; types: that, MinecraftEnvironmentContextSource.
- Methods/constructors detected: MinecraftEnvironmentContextSource, sample, substrateQuality, normalize, normalizeSigned, clamp01.
- Imports: com.utdmod.core.TerrainMutationSafety, net.minecraft.world.biome.Biome, net.minecraft.block.BlockState, net.minecraft.registry.entry.RegistryEntry, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, net.minecraft.world.Heightmap.
- Content SHA-256: `ec92c2b89e1573f3c4763cc0e970acf5c79c3ecd7643b44526b8a2e621b2c085`.

### `src/main/java/com/utdmod/event/LivingEntityDamageEvents.java`

- Package: `com.utdmod.event`; types: LivingEntityDamageEvents, AfterDamageCallback.
- Methods/constructors detected: initialize.
- Imports: net.fabricmc.fabric.api.event.Event, net.fabricmc.fabric.api.event.EventFactory, net.minecraft.entity.LivingEntity, net.minecraft.util.ActionResult.
- Content SHA-256: `4626b96468ddb7a52adbdc2a0fc7657ba778cadee2bc0c10046f8de71a566599`.

### `src/main/java/com/utdmod/event/TensionEvents.java`

- Package: `com.utdmod.event`; types: TensionEvents, PendingPlacement, PendingFire.
- Methods/constructors detected: PendingPlacement, PendingFire, TensionEvents, registerEvents, isAdjacentToRecentLog, addLocal, reduceLocal.
- Imports: com.utdmod.core.TensionActivityLedger, com.utdmod.core.TensionManager, com.utdmod.core.TensionTraceClock, com.utdmod.ecology.RegionHistory, com.utdmod.ecology.RegionEcologyManager, com.utdmod.research.PerturbationType, com.utdmod.research.ResearchPerturbationBridge, com.utdmod.tick.TensionLogger, com.utdmod.tension.ChunkTensionManager, com.utdmod.tension.TensionThresholds, com.utdmod.UTDMod, net.fabricmc.fabric.api.entity.event.v1.EntitySleepEvents, net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents, net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents, net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents, net.fabricmc.fabric.api.event.player.UseBlockCallback, net.minecraft.block.Block, net.minecraft.block.BlockState; ….
- Content SHA-256: `dbcd9f9b82f4e336c3ebb5501728cce56089b9c987fe0678c9ebd09b31c2a200`.

### `src/main/java/com/utdmod/event/TensionMobHooks.java`

- Package: `com.utdmod.event`; types: TensionMobHooks.
- Methods/constructors detected: TensionMobHooks, register.
- Imports: com.utdmod.tension.ChunkTensionData, com.utdmod.tension.ChunkTensionManager, net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents, net.minecraft.entity.Entity, net.minecraft.entity.attribute.EntityAttributeInstance, net.minecraft.entity.attribute.EntityAttributeModifier, net.minecraft.entity.attribute.EntityAttributes, net.minecraft.entity.mob.HostileEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, java.util.UUID.
- Content SHA-256: `623b93909ca0b9c2d58c9d4e8a80e577cbe047771946f71c9a4634204a8c7d17`.

### `src/main/java/com/utdmod/experiment/ActuatorOutcome.java`

- Package: `com.utdmod.experiment`; types: ActuatorOutcome.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `287b5f4cf55a12efb32f391c606e696c8049692c439bfb561691b9b3982bbc92`.

### `src/main/java/com/utdmod/experiment/ExperimentLogger.java`

- Package: `com.utdmod.experiment`; types: ExperimentLogger, RegionStats, is.
- Methods/constructors detected: setLogRootForTests, resetForTests, ExperimentLogger, initialize, ensureInitialized, logActuatorInvocation, logGlobalDecision, logActuatorDecision, buildActuatorDecisionEntry, addDiagnosticChunk, removeDiagnosticChunk, clearDiagnosticChunks, isDiagnosticChunk, logPerturbationApplied, logIntegrationStep, logSubstrateSnapshot, logInterpretationSnapshot, logPerturbationEvent, maybeLogFieldSummary, startCausalityChain.
- Imports: com.utdmod.config.UTDConfig, com.utdmod.core.Region, com.utdmod.core.RegionManager, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.InterpretationService, com.utdmod.interpretation.SubstrateSemantics, com.utdmod.research.ResearchConfig, com.utdmod.research.SubstratePerturbation, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.SubstrateState, net.fabricmc.loader.api.FabricLoader, net.fabricmc.loader.api.ModContainer, net.minecraft.server.MinecraftServer, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, java.io.BufferedWriter, java.io.IOException; ….
- Content SHA-256: `658070ce73ea9afae36fef9e2cbefa850f9d317b9ac72842d1be43a4836d3155`.

### `src/main/java/com/utdmod/experiment/ExperimentTelemetry.java`

- Package: `com.utdmod.experiment`; types: ExperimentTelemetry, Test1.
- Methods/constructors detected: ExperimentTelemetry, setAnchorWorldTick, setTest2Origin, clearTest2Origin, resetAll, onChunkStateTransition, tick, runTest2.
- Imports: com.utdmod.diag.DiagnosticLogs, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.ChunkTensionManager, net.minecraft.server.MinecraftServer, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, java.util.HashMap, java.util.HashSet, java.util.Map, java.util.Set.
- Content SHA-256: `0b03f206284b2882b3659c7274d3a8350bc95c0ec49e20002bc4a5932118985f`.

### `src/main/java/com/utdmod/experiment/harness/ClientLinkedHarnessInterventionRunner.java`

- Package: `com.utdmod.experiment.harness`; types: ClientLinkedHarnessInterventionRunner, Transport, PlayerTransport.
- Methods/constructors detected: ClientLinkedHarnessInterventionRunner, forPlayer, isAvailable, describe, start, poll, cancel, abort, finish, completedOutcome, failedOutcome, observedOutcome, notExecutedOutcome, cancelledOutcome, baseVerification, blockId, requestedCount, PlayerTransport, targetId, isConnected.
- Imports: com.utdmod.network.HarnessInterventionRequestPacket, net.minecraft.server.network.ServerPlayerEntity, java.util.ArrayList, java.util.LinkedHashMap, java.util.List, java.util.Map, java.util.UUID, java.util.concurrent.atomic.AtomicLong.
- Content SHA-256: `76e1c784102f6977c1e67c85493030fad492885fa02d459047dee7a4fa9658aa`.

### `src/main/java/com/utdmod/experiment/harness/ConstructionProtocol.java`

- Package: `com.utdmod.experiment.harness`; types: ConstructionProtocol, docs.
- Methods/constructors detected: ConstructionProtocol, executorAvailable, protocolId, spec.
- Imports: net.minecraft.util.math.ChunkPos, java.util.LinkedHashMap, java.util.Map.
- Content SHA-256: `e17814b7b2b808502bd7714086a86881daf776c9a895cdc7fdbe9a23c314febd`.

### `src/main/java/com/utdmod/experiment/harness/ExperimentHarness.java`

- Package: `com.utdmod.experiment.harness`; types: ExperimentHarness, flags.
- Methods/constructors detected: ExperimentHarness, buildRoleMap, id, state, record, metadata, protocol, isTerminal, requestCancel, tick, processCurrentPhase, processInitializing, processBaseline, processIntervention, processObservation, processRecovery, capturePhase, captureInitialState, validCount, transitionTo.
- Imports: net.minecraft.util.math.ChunkPos, org.slf4j.Logger, org.slf4j.LoggerFactory, java.util.ArrayList, java.util.LinkedHashMap, java.util.LinkedHashSet, java.util.List, java.util.Map, java.util.Set.
- Content SHA-256: `87e3b9ad98ab2e78317a029f07f4ae458234ea9c00359ddcf3b4053e623cbc6a`.

### `src/main/java/com/utdmod/experiment/harness/ExperimentHarnessManager.java`

- Package: `com.utdmod.experiment.harness`; types: plus, ExperimentHarnessManager, artifacts, ArtifactSink.
- Methods/constructors detected: ExperimentHarnessManager, register, nextId, start, tick, priorRuns, cancel, get, active, completed, completedById, setArtifactSink, resetForTesting, writeArtifacts.
- Imports: com.utdmod.core.TensionServerTick, net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents, java.io.IOException, java.util.ArrayList, java.util.LinkedHashMap, java.util.List, java.util.Map, java.util.concurrent.atomic.AtomicLong.
- Content SHA-256: `84f219fbf9af80ceb93defa55e8f5054cee7a8bd8d3afb284de8cf104ef4ce30`.

### `src/main/java/com/utdmod/experiment/harness/HarnessAnalysis.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessAnalysis, the, to, ClassificationLabel, ExperimentClassification, has.
- Methods/constructors detected: HarnessAnalysis, analyze, ExperimentClassification, classify, hasValidObservations, interventionCompletion, missingObservations, interventionVsControl, spatialResponse, recovery, reproducibility, identifiers, meanPeakActivation, meanDeltaActivation, meanIntegratedActivation, integrateActivation, meanActivation, peakActivation, maxActivation, validOnly.
- Imports: net.minecraft.util.math.ChunkPos, java.util.ArrayList, java.util.LinkedHashMap, java.util.List, java.util.Map.
- Content SHA-256: `89fa3c0034f00f9e113dbad37b7a5b0488f5f451767a65f8525b463c99a857d6`.

### `src/main/java/com/utdmod/experiment/harness/HarnessArtifacts.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessArtifacts.
- Methods/constructors detected: HarnessArtifacts, directory, write, writeString, sanitize.
- Imports: java.io.IOException, java.nio.charset.StandardCharsets, java.nio.file.Files, java.nio.file.Path, java.nio.file.Paths, java.util.LinkedHashMap, java.util.Map.
- Content SHA-256: `e3795eb4502c674c68696c79ca45b9597e9e36fb428b70740228395128774774`.

### `src/main/java/com/utdmod/experiment/harness/HarnessControls.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessControls, Validation.
- Methods/constructors detected: HarnessControls, Validation, isolated, key, keys, validate.
- Imports: net.minecraft.util.math.ChunkPos, java.util.ArrayList, java.util.LinkedHashSet, java.util.List, java.util.Set.
- Content SHA-256: `96fad4449307ee67a7eae85fabf882a4acde6327181b915198fd0cc69a40ec8c`.

### `src/main/java/com/utdmod/experiment/harness/HarnessInterventionAction.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessInterventionAction.
- Methods/constructors detected: HarnessInterventionAction, id, fromId.
- Imports: none.
- Content SHA-256: `b37ad715ed152ac39022d82697b5c9a5bf5299661ab0ecd6f3e0cc5165a05f58`.

### `src/main/java/com/utdmod/experiment/harness/HarnessInterventionOutcome.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessInterventionOutcome, Status.
- Methods/constructors detected: HarnessInterventionOutcome, notExecuted, toMap.
- Imports: java.util.ArrayList, java.util.Collections, java.util.LinkedHashMap, java.util.List, java.util.Map.
- Content SHA-256: `688af5be5c70d03a22135235373ddfc1b88d63375c7065797d67153e799b29da`.

### `src/main/java/com/utdmod/experiment/harness/HarnessInterventionRegistry.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessInterventionRegistry, Session.
- Methods/constructors detected: Session, HarnessInterventionRegistry, reserve, get, remove, onReport, onPlayerDisconnect, sessionsFor, resetForTesting, advance, rank.
- Imports: net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.math.BlockPos, org.slf4j.Logger, org.slf4j.LoggerFactory, java.util.ArrayList, java.util.List, java.util.Map, java.util.UUID, java.util.concurrent.ConcurrentHashMap.
- Content SHA-256: `d287c43f74d196d2857f44414e2a3b8394b3b8bdca7a2a4f910ac32158ecf36f`.

### `src/main/java/com/utdmod/experiment/harness/HarnessInterventionRunner.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessInterventionRunner.
- Methods/constructors detected: abort.
- Imports: none.
- Content SHA-256: `c48cebd5ea7246a2cd1dd515ae3c99c8ed39a80c73f9c0b4d217d0fccf13cfc5`.

### `src/main/java/com/utdmod/experiment/harness/HarnessInterventionSpec.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessInterventionSpec.
- Methods/constructors detected: HarnessInterventionSpec, toMap.
- Imports: net.minecraft.util.math.ChunkPos, java.util.ArrayList, java.util.Collections, java.util.LinkedHashMap, java.util.List, java.util.Map.
- Content SHA-256: `3eceb064a0f3c2dcc14d954067dc9978dbe3460021dd01810aafca2d2c92f59a`.

### `src/main/java/com/utdmod/experiment/harness/HarnessInterventionState.java`

- Package: `com.utdmod.experiment.harness`; types: makes, HarnessInterventionState.
- Methods/constructors detected: HarnessInterventionState, id, fromId, isTerminal.
- Imports: none.
- Content SHA-256: `5764ea481eff998f7bfaf1a13a02224903a0be82a1714f22e33cc31564035132`.

### `src/main/java/com/utdmod/experiment/harness/HarnessJson.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessJson.
- Methods/constructors detected: HarnessJson, write, writeMap, writeIterable, writeString, indent.
- Imports: java.util.Map.
- Content SHA-256: `f89d72871fa66cc216d295d7a901a10d128339cf6e7a87949201dca461221ee1`.

### `src/main/java/com/utdmod/experiment/harness/HarnessLifecycleState.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessLifecycleState.
- Methods/constructors detected: isTerminal.
- Imports: none.
- Content SHA-256: `5d74514bd1b6ce682c7a3cee4b20a1d540c5e41163e7be50b99355d2474cacdf`.

### `src/main/java/com/utdmod/experiment/harness/HarnessMetadata.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessMetadata, Builder.
- Methods/constructors detected: HarnessMetadata, toMap, chunkList, deepCopy, builder, Builder, worldSeed, dimensionId, minecraftVersion, fabricLoaderVersion, fabricApiVersion, utdVersion, provenanceId, startCoordinates, addTargetChunk, addObservationChunk, addControlChunk, interventionParameter, addTelemetryRef, startTick.
- Imports: net.minecraft.util.math.ChunkPos, java.util.ArrayList, java.util.LinkedHashMap, java.util.List, java.util.Map.
- Content SHA-256: `71b6b36b2531e30593f5a1f79eb6243551f8947e89f496803ce85a719b5c1ebb`.

### `src/main/java/com/utdmod/experiment/harness/HarnessObservation.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessObservation, Builder.
- Methods/constructors detected: HarnessObservation, missing, builder, toMap, toString, Builder, integrationStep, activation, memory, depth, organization, transport, regionalBaseline, structuralResistance, ecologicalStress, environmentalStability, diffusionContribution, erosionContribution, chunkState, invalid.
- Imports: net.minecraft.util.math.ChunkPos, java.util.LinkedHashMap, java.util.Map.
- Content SHA-256: `37dd9900cac551ed7ff10bf86ae0c68c34254f36c6bf51f3fe5e7e8502efc467`.

### `src/main/java/com/utdmod/experiment/harness/HarnessObservationSource.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessObservationSource.
- Methods/constructors detected: none detected.
- Imports: net.minecraft.util.math.ChunkPos.
- Content SHA-256: `20a1a494b66d60d799a97b2475635ed940c1065541634161d4c5ae79ef9c5a69`.

### `src/main/java/com/utdmod/experiment/harness/HarnessOperatorFactory.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessOperatorFactory.
- Methods/constructors detected: HarnessOperatorFactory, controllerFor.
- Imports: com.utdmod.research.agent.RemoteResearchController, com.utdmod.research.agent.ResearchAgentController, com.utdmod.research.player.ResearchPlayerPersistence, com.utdmod.research.player.ResearchPlayerRegistry, com.utdmod.research.player.ResearchPlayerSnapshot, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld.
- Content SHA-256: `70d669c44ea5b4ab105455c0b55086bc33e58c407b242bee7d3ead75e4665ff2`.

### `src/main/java/com/utdmod/experiment/harness/HarnessProtocol.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessProtocol.
- Methods/constructors detected: toMap.
- Imports: java.util.LinkedHashMap, java.util.Map.
- Content SHA-256: `2dc2ec6e36c2b0d15839b41c69275b7bc081100329f714511d6327ba9add28bc`.

### `src/main/java/com/utdmod/experiment/harness/HarnessProtocolType.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessProtocolType.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `7d57b2ed2f6721a0e36127ba7528d695360498c32de1171089a93bd7aff4a3d3`.

### `src/main/java/com/utdmod/experiment/harness/HarnessProvenance.java`

- Package: `com.utdmod.experiment.harness`; types: HarnessProvenance.
- Methods/constructors detected: HarnessProvenance, provenanceId, str, minecraftVersion, fabricLoaderVersion, fabricApiVersion, utdVersion, modVersion.
- Imports: com.utdmod.provenance.SessionProvenance, net.fabricmc.loader.api.FabricLoader, java.util.Map.
- Content SHA-256: `bc257bb101f3dad74e95b7b3ffd6d9ddd72df62b1e69ec4e407ac40f9dba68cc`.

### `src/main/java/com/utdmod/experiment/harness/HarnessRecord.java`

- Package: `com.utdmod.experiment.harness`; types: of, HarnessRecord.
- Methods/constructors detected: HarnessRecord, experimentId, protocolId, addTransition, addObservation, observationsFor, observationsForRole, observedChunks, toMap.
- Imports: net.minecraft.util.math.ChunkPos, java.util.ArrayList, java.util.LinkedHashMap, java.util.LinkedHashSet, java.util.List, java.util.Map, java.util.Set.
- Content SHA-256: `c493df277abae86e566113724577a09ec6194d33d82c3254bf73ef2f614d96cf`.

### `src/main/java/com/utdmod/experiment/harness/HarnessReportWriter.java`

- Package: `com.utdmod.experiment.harness`; types: and, HarnessReportWriter.
- Methods/constructors detected: HarnessReportWriter, write, row, fmt.
- Imports: java.util.List, java.util.Map.
- Content SHA-256: `a4c95d1726e6c810947bcdc8f7a173bbcbb44cbffbeba0fdacf0b26c3be10b97`.

### `src/main/java/com/utdmod/experiment/harness/InterventionBlockLedger.java`

- Package: `com.utdmod.experiment.harness`; types: of, InterventionBlockLedger, Result, Active.
- Methods/constructors detected: Result, Active, InterventionBlockLedger, begin, end, snapshot, record, onBlockBreak, resetForTesting.
- Imports: net.minecraft.block.BlockState, net.minecraft.block.entity.BlockEntity, net.minecraft.entity.player.PlayerEntity, net.minecraft.registry.Registries, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.math.BlockPos, net.minecraft.world.World, java.util.ArrayList, java.util.LinkedHashSet, java.util.List, java.util.Map, java.util.Set, java.util.UUID, java.util.concurrent.ConcurrentHashMap.
- Content SHA-256: `50438af304a95059365e8f8327236eff42d5cc46346957cc75c6bcfe6346c4f0`.

### `src/main/java/com/utdmod/experiment/harness/MiningProtocol.java`

- Package: `com.utdmod.experiment.harness`; types: MiningProtocol.
- Methods/constructors detected: MiningProtocol, protocolId, spec.
- Imports: net.minecraft.util.math.ChunkPos, java.util.LinkedHashMap, java.util.Map.
- Content SHA-256: `a3a50628c8e6d65f6154a6f3b51bb8e1944dd7db9b3b46da617a2d080c18dc59`.

### `src/main/java/com/utdmod/experiment/harness/MovementProtocol.java`

- Package: `com.utdmod.experiment.harness`; types: MovementProtocol.
- Methods/constructors detected: MovementProtocol, route, protocolId, spec.
- Imports: net.minecraft.util.math.ChunkPos, java.util.ArrayList, java.util.LinkedHashMap, java.util.List, java.util.Map.
- Content SHA-256: `68435d53aef61ae856f57e17c3f20f4693f4c0190e437d0e8d7763161270cf23`.

### `src/main/java/com/utdmod/experiment/harness/NoOpHarnessInterventionRunner.java`

- Package: `com.utdmod.experiment.harness`; types: NoOpHarnessInterventionRunner.
- Methods/constructors detected: NoOpHarnessInterventionRunner, isAvailable, describe, start, poll, cancel.
- Imports: none.
- Content SHA-256: `a83609104c9948377ae4f34515059c9c125a3b06d72f023a95671bf394eec40b`.

### `src/main/java/com/utdmod/experiment/harness/ResearchAgentInterventionRunner.java`

- Package: `com.utdmod.experiment.harness`; types: depends, ResearchAgentInterventionRunner.
- Methods/constructors detected: ResearchAgentInterventionRunner, isAvailable, describe, start, poll, pollMining, pollMovement, gotoWaypoint, cancel.
- Imports: com.utdmod.research.agent.ResearchAgentController, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, java.util.List, java.util.function.Function.
- Content SHA-256: `2c263f19219899b0e2c47459f5f15f27e5b141ea1b242a2aa876d50bdc987742`.

### `src/main/java/com/utdmod/experiment/harness/ServerHarnessObservationSource.java`

- Package: `com.utdmod.experiment.harness`; types: ServerHarnessObservationSource.
- Methods/constructors detected: ServerHarnessObservationSource, isReady, describe, observe.
- Imports: com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.InterpretationService, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.HarnessFieldMetrics, com.utdmod.tension.SpatialStencil, com.utdmod.tension.SubstrateState, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, java.util.Map.
- Content SHA-256: `645ec30bbfd238bb28999ae8d0b27b1a80b47442621294b771e434e493248755`.

### `src/main/java/com/utdmod/experiment/harness/ServerSideMiningRunner.java`

- Package: `com.utdmod.experiment.harness`; types: ServerSideMiningRunner.
- Methods/constructors detected: ServerSideMiningRunner, isAvailable, describe, start, poll, cancel, executeMining, parseBlockId.
- Imports: com.utdmod.research.PerturbationType, com.utdmod.research.ResearchPerturbationBridge, net.minecraft.block.Block, net.minecraft.block.Blocks, net.minecraft.registry.Registries, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.Identifier, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, java.util.ArrayList, java.util.List.
- Content SHA-256: `d3c95bcfa9fb3c16db4d097b4c097e46286e230fccf44cd359485c8cda0bb171`.

### `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java`

- Package: `com.utdmod.field`; types: EcologicalVegetationActuator, to.
- Methods/constructors detected: actuate, getId, resolveTarget, neighbourhoodObstructed, inHeight, coverBlock, shouldEvaluate, cooldownKey, cleanupIfDue, runtimeSnapshot, resetDiagnostics.
- Imports: com.utdmod.core.TerrainMutationSafety, com.utdmod.diag.DiagnosticLogs, com.utdmod.ecology.RegionEcologyManager, com.utdmod.experiment.ActuatorOutcome, com.utdmod.experiment.ExperimentLogger, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.SpatialBehaviorHelper, com.utdmod.interpretation.SubstrateSemantics, net.minecraft.block.Block, net.minecraft.block.BlockState, net.minecraft.block.Blocks, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, net.minecraft.world.Heightmap, java.util.LinkedHashMap, java.util.Locale, java.util.Map.
- Content SHA-256: `dcb1f8ec0adf45f7f8029a6191392d4dd09a7614237fa39cca495ffb709b16d7`.

### `src/main/java/com/utdmod/field/FieldActuator.java`

- Package: `com.utdmod.field`; types: FieldActuator.
- Methods/constructors detected: none detected.
- Imports: com.utdmod.experiment.ActuatorOutcome, com.utdmod.interpretation.ChunkInterpretation, net.minecraft.server.world.ServerWorld.
- Content SHA-256: `69149762fab44c7e7dbbb641b059eac86f7a201742225079817837a8eaef4d6b`.

### `src/main/java/com/utdmod/field/FieldActuatorRegistry.java`

- Package: `com.utdmod.field`; types: FieldActuatorRegistry.
- Methods/constructors detected: FieldActuatorRegistry, register, actuateAll, initialize, registeredIds, registeredCount.
- Imports: com.utdmod.experiment.ActuatorOutcome, com.utdmod.experiment.ExperimentLogger, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.core.TensionTraceClock, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, java.util.HashMap, java.util.Map.
- Content SHA-256: `d4c9f8cc983ac602272075997658b8e3ddcf8bb582ed9963b42069a827cd705b`.

### `src/main/java/com/utdmod/field/GrassWearActuator.java`

- Package: `com.utdmod.field`; types: GrassWearActuator, PathWearResult.
- Methods/constructors detected: PathWearResult, isPathEligible, evaluatePathGate, telemetryGateOrNull, telemetryTraceOrNull, wearSpatialTraffic, targetBlockFor, buildActuatorEvaluationRecord, deriveOutcomeStage, actuate, getId.
- Imports: com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.IntentType, com.utdmod.interpretation.SpatialBehaviorHelper, com.utdmod.interpretation.SpatialBehaviorHelper.PathWearTrace, com.utdmod.interpretation.SubstrateSemantics, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.SpatialTrafficLedger, com.utdmod.tension.SubstrateState, net.minecraft.block.Block, net.minecraft.block.Blocks, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, java.util.LinkedHashMap, java.util.List, java.util.Map, java.util.concurrent.atomic.AtomicLong.
- Content SHA-256: `e95386102e13d0e88210face9683833033b2d956a8ba908e053c0a971a8fcdf2`.

### `src/main/java/com/utdmod/field/MobBehaviorActuator.java`

- Package: `com.utdmod.field`; types: is, MobBehaviorActuator.
- Methods/constructors detected: actuate, getId.
- Imports: com.utdmod.experiment.ActuatorOutcome, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.mob.MobConditioningService, net.minecraft.server.world.ServerWorld.
- Content SHA-256: `d868170926be730c1a97242b4ae37222154d2a3612279afbaba70d50c3335382`.

### `src/main/java/com/utdmod/field/ParticleVisualActuator.java`

- Package: `com.utdmod.field`; types: ParticleVisualActuator.
- Methods/constructors detected: actuate, spawn, getId.
- Imports: com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.SpatialBehaviorHelper, com.utdmod.interpretation.SubstrateSemantics, net.minecraft.particle.ParticleEffect, net.minecraft.particle.ParticleTypes, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `791851a4a01df029bde47d025b61cba7e9bb1cef1bd5985f1372522126e2f4ba`.

### `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`

- Package: `com.utdmod.field`; types: ResourceRegenerationActuator, RegenResult, OreGateResult, OrePlacementTrace, derives, for.
- Methods/constructors detected: searchOffsets, computeOreTargetY, oreVeinSize, canDepositOre, recordOreDeposit, cleanupExpiredOreCooldowns, clearOreCooldowns, cooldownKey, cooldownRemainingTicks, OreGateResult, computeMiningPotential, isOreEligible, evaluateOreGate, telemetryGateOrNull, telemetryTraceOrNull, placedCount, buildActuatorEvaluationRecord, deriveOutcomeStage, actuate, doActuate.
- Imports: com.utdmod.UTDMod, com.utdmod.diag.DiagnosticLogs, com.utdmod.experiment.ActuatorOutcome, com.utdmod.experiment.ExperimentLogger, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.IntentType, com.utdmod.interpretation.SpatialBehaviorHelper, com.utdmod.interpretation.SubstrateSemantics, com.utdmod.tension.SubstrateState, net.minecraft.block.Block, net.minecraft.block.Blocks, net.minecraft.block.BlockState, net.minecraft.particle.ParticleTypes, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.state.property.Properties, net.minecraft.state.property.Property, net.minecraft.text.Text; ….
- Content SHA-256: `277bd4ad48c0bfaa16186ff0d40dc8c22e0174a40519338972a1228d2afc7056`.

### `src/main/java/com/utdmod/field/RoadWearMetrics.java`

- Package: `com.utdmod.field`; types: RoadWearMetrics.
- Methods/constructors detected: RoadWearMetrics, recordMovementSample, recordCellsUpdated, recordCellsEligibleForWear, recordMutationAttempt, recordMutationCompleted, recordInvalidSurfaceSkipped, recordChunkWearProcessed, recordUpdateDuration, recordPersistenceCost, snapshot, reset.
- Imports: java.util.LinkedHashMap, java.util.Map, java.util.concurrent.atomic.AtomicLong.
- Content SHA-256: `40bd7f52eb0ac8be1a921a801a0460ef862b760221ffd558953ed147526a40a9`.

### `src/main/java/com/utdmod/field/RoadWearModel.java`

- Package: `com.utdmod.field`; types: RoadWearModel, RoadStage, Composition.
- Methods/constructors detected: RoadWearModel, compositionRank, compositionOf, canProgress, stageFor, isWearable, effectiveValue, neighborValue, compositionFor, unitHash.
- Imports: com.utdmod.tension.SpatialTrafficLedger, net.minecraft.block.Block, net.minecraft.block.Blocks.
- Content SHA-256: `658b20667c5a080088aa26595a9dd2ec3817aeaf9f1cda8f7562f28e8cf972ee`.

### `src/main/java/com/utdmod/field/SettlementStructureActuator.java`

- Package: `com.utdmod.field`; types: SettlementStructureActuator, PlacementResult.
- Methods/constructors detected: cooldownKey, canPlaceFrontierMarker, recordFrontierPlacement, cleanupExpiredCooldowns, actuate, aggregateOutcome, placeSettlementMarker, placeFrontierMarker, markAbandonment, findSurface, getId.
- Imports: com.utdmod.experiment.ActuatorOutcome, com.utdmod.experiment.ExperimentLogger, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.IntentType, com.utdmod.interpretation.InterpretationService, com.utdmod.interpretation.SpatialBehaviorHelper, com.utdmod.interpretation.SubstrateSemantics, net.minecraft.block.Block, net.minecraft.block.BlockState, net.minecraft.block.Blocks, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, java.util.HashMap, java.util.Map.
- Content SHA-256: `b238c76416b7251ecee3213158706733b480de8b24a60d5bda9df0d3295598c5`.

### `src/main/java/com/utdmod/field/VegetationEstablishment.java`

- Package: `com.utdmod.field`; types: does, VegetationEstablishment, Cover, SiteRejection, State, Decision.
- Methods/constructors detected: VegetationEstablishment, State, Decision, establishes, isSubstrateAuthorised, score, decide, checkSite, isEligible, variant, candidateOffset, mix, finite, clamp01, fmt.
- Imports: com.utdmod.core.TerrainMutationSafety, com.utdmod.core.TerrainMutationSafety.GroundMaterial.
- Content SHA-256: `ded8d08df65d0f18b339388f78b58d61476f54fe3db446b067347a70de63e5ae`.

### `src/main/java/com/utdmod/field/VillageActuator.java`

- Package: `com.utdmod.field`; types: VillageActuator.
- Methods/constructors detected: actuate, actuateVillager, getId.
- Imports: com.utdmod.experiment.ActuatorOutcome, com.utdmod.experiment.ExperimentLogger, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.IntentType, com.utdmod.interpretation.SpatialBehaviorHelper, com.utdmod.interpretation.SubstrateSemantics, net.minecraft.entity.passive.VillagerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.Box, net.minecraft.util.math.ChunkPos, net.minecraft.util.math.Vec3d, java.util.List.
- Content SHA-256: `587d67c2951c734760fa016ddcdf2ea98fdf4f83b1509d720064b32edefd8a65`.

### `src/main/java/com/utdmod/field/WeatherActuator.java`

- Package: `com.utdmod.field`; types: WeatherActuator.
- Methods/constructors detected: actuate, getId.
- Imports: com.utdmod.interpretation.ChunkInterpretation, net.minecraft.server.world.ServerWorld.
- Content SHA-256: `b5915e65d2ff7b80a8c1a598aaaf92409bdfb85d7c2d64ddb68849f7d0490577`.

### `src/main/java/com/utdmod/interpretation/BehaviorSelector.java`

- Package: `com.utdmod.interpretation`; types: BehaviorSelector, ChunkPosKey.
- Methods/constructors detected: persistenceFor, select, priority, ChunkPosKey, value.
- Imports: java.util.HashMap, java.util.Map.
- Content SHA-256: `a2fe9473a0f4a2e4176f5a8b19b9a0827f0c6e07206afa74e64430deabecad3c`.

### `src/main/java/com/utdmod/interpretation/ChunkInterpretation.java`

- Package: `com.utdmod.interpretation`; types: ChunkInterpretation.
- Methods/constructors detected: ChunkInterpretation.
- Imports: com.utdmod.tension.SubstrateState, com.utdmod.tension.SpatialStencil, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `844f60ba2d972305b71f38915448b1c1670379d64ff5210e4342ef72a9ca5ee5`.

### `src/main/java/com/utdmod/interpretation/DepthNormalization.java`

- Package: `com.utdmod.interpretation`; types: DepthNormalization.
- Methods/constructors detected: DepthNormalization, deepHistory, saturating01, clamp01.
- Imports: none.
- Content SHA-256: `71c0d212806ba7141ad48338f304c2fa1192331b85199b823d9fc3f85116f315`.

### `src/main/java/com/utdmod/interpretation/GameplayIntent.java`

- Package: `com.utdmod.interpretation`; types: GameplayIntent.
- Methods/constructors detected: GameplayIntent.
- Imports: none.
- Content SHA-256: `32ddff49f067f47a7ab48df4d3ddbc43dd63ee9487d35038aebcf4451a5c2dd4`.

### `src/main/java/com/utdmod/interpretation/IntentType.java`

- Package: `com.utdmod.interpretation`; types: IntentType.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `789f5645594bfafc940120e8ef5b44c25fe6653a36cee849bca25909414af223`.

### `src/main/java/com/utdmod/interpretation/InterpretationService.java`

- Package: `com.utdmod.interpretation`; types: InterpretationService.
- Methods/constructors detected: InterpretationService, interpretWorld, get, latestForWorld, clearWorld.
- Imports: com.utdmod.config.UTDConfig, com.utdmod.core.TensionTraceClock, com.utdmod.experiment.ExperimentLogger, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.ModalState, com.utdmod.tension.SubstrateState, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, java.util.HashMap, java.util.Map.
- Content SHA-256: `fd0025e2dae44e62dfbf4df9bf3f42a36ec63f37c558bafeb1b87d03aa9d4608`.

### `src/main/java/com/utdmod/interpretation/InterpretationThresholds.java`

- Package: `com.utdmod.interpretation`; types: InterpretationThresholds.
- Methods/constructors detected: InterpretationThresholds.
- Imports: none.
- Content SHA-256: `463d33f4bf6d49c9064e24258c1400a639347620d1c3f4be89b266411c4b9bb6`.

### `src/main/java/com/utdmod/interpretation/ModalInterpretationEngine.java`

- Package: `com.utdmod.interpretation`; types: ModalInterpretationEngine.
- Methods/constructors detected: compute, signaturesDistinguishable.
- Imports: com.utdmod.tension.AspectType, com.utdmod.tension.ModalState, java.util.EnumMap, java.util.Map.
- Content SHA-256: `a1de7945564691fdc728d45f500dd3e479a4ec9a782dec0c8c50c922e0504443`.

### `src/main/java/com/utdmod/interpretation/ModalSemantics.java`

- Package: `com.utdmod.interpretation`; types: ModalSemantics.
- Methods/constructors detected: ModalSemantics, intensity, buildLegacySignature.
- Imports: com.utdmod.tension.AspectType, java.util.Collections, java.util.EnumMap, java.util.Map.
- Content SHA-256: `c71df8ec82e7ce273e5b37761a22c270a17103c5af18ec195b73671e052c7b03`.

### `src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java`

- Package: `com.utdmod.interpretation`; types: RegionalWeatherCoordinator, WeatherDecision.
- Methods/constructors detected: RegionalWeatherCoordinator, decide, applyWorldWeather.
- Imports: com.utdmod.experiment.ActuatorOutcome, com.utdmod.experiment.ExperimentLogger, com.utdmod.tension.SubstrateState, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, net.minecraft.world.WorldProperties, net.minecraft.world.level.ServerWorldProperties, java.util.Map.
- Content SHA-256: `0a986421094dd7ba546dd92dda2eed25153c12efb283fe47df5c5d2b0bfa0a7f`.

### `src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java`

- Package: `com.utdmod.interpretation`; types: SpatialBehaviorHelper, CorridorDirection, PathWearTrace.
- Methods/constructors detected: SpatialBehaviorHelper, CorridorDirection, isChunkLoaded, resolveCorridorDirection, resolvePathDirection, corridorTarget, fleeFromCorridor, wearCorridorSegment, wearPathAt, wearColumnTo, wearPathAtY, isDecorativeCover, resolveGroundY, findSurfaceBlock, isPathEligibleBlock, findSurface.
- Imports: com.utdmod.core.TerrainMutationSafety, com.utdmod.field.RoadWearModel, net.minecraft.block.Block, net.minecraft.block.BlockState, net.minecraft.block.Blocks, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, net.minecraft.util.math.Vec3d.
- Content SHA-256: `682fb7266b90e6d6edcfd58a26549662c1eff6309bd3019dd3f7a0dbe2aa7ab2`.

### `src/main/java/com/utdmod/interpretation/SubstrateInterpretationEngine.java`

- Package: `com.utdmod.interpretation`; types: SubstrateInterpretationEngine.
- Methods/constructors detected: SubstrateInterpretationEngine, computeSemantics, inferIntent, intent, computeLocalDensity, computeAverageTransport, computeCorridorStrength, computeTransportBias, clamp01.
- Imports: com.utdmod.tension.SpatialStencil, com.utdmod.tension.SubstrateState, net.minecraft.util.math.ChunkPos, java.util.Map.
- Content SHA-256: `76595b8335ee47fd81c4c5d2b47dad4914d1c93a4fb88149118cd31ace1f2358`.

### `src/main/java/com/utdmod/interpretation/SubstrateSemantics.java`

- Package: `com.utdmod.interpretation`; types: SubstrateSemantics.
- Methods/constructors detected: SubstrateSemantics.
- Imports: none.
- Content SHA-256: `90a4a75828196abb1b48212c1186750f317443878f35ec6655cc1f0bf16ced86`.

### `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`

- Package: `com.utdmod.interpretation`; types: WorldPresentationState.
- Methods/constructors detected: WorldPresentationState, update, ecologicalStress, stability, prosperity, recovery, corridorChunks, settlementChunks.
- Imports: com.utdmod.network.PresentationSyncPacket, net.minecraft.server.MinecraftServer, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, java.util.Map.
- Content SHA-256: `26fc1f8e2833633a2256ee43eec70fb7df9e8b9e9203320e710e8415a030e177`.

### `src/main/java/com/utdmod/item/RitualStabilizerItem.java`

- Package: `com.utdmod.item`; types: RitualStabilizerItem.
- Methods/constructors detected: RitualStabilizerItem, use.
- Imports: com.utdmod.core.TensionManager, com.utdmod.core.TensionTraceClock, com.utdmod.tick.TensionLogger, com.utdmod.tension.ChunkTensionManager, net.minecraft.entity.player.PlayerEntity, net.minecraft.item.Item, net.minecraft.item.ItemStack, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.text.Text, net.minecraft.util.Hand, net.minecraft.util.TypedActionResult, net.minecraft.util.math.ChunkPos, net.minecraft.world.World.
- Content SHA-256: `9ae541cbac711abc0fd234031e54956ec52cac734e76c05e8768658b9b585ca8`.

### `src/main/java/com/utdmod/item/TensionConsumableItem.java`

- Package: `com.utdmod.item`; types: TensionConsumableItem.
- Methods/constructors detected: TensionConsumableItem, use.
- Imports: com.utdmod.core.TensionManager, com.utdmod.core.TensionTraceClock, com.utdmod.tick.TensionLogger, com.utdmod.tension.ChunkTensionManager, net.fabricmc.fabric.api.item.v1.FabricItemSettings, net.minecraft.entity.effect.StatusEffectInstance, net.minecraft.entity.effect.StatusEffects, net.minecraft.entity.player.PlayerEntity, net.minecraft.item.Item, net.minecraft.item.ItemStack, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.sound.SoundCategory, net.minecraft.sound.SoundEvents, net.minecraft.util.Hand, net.minecraft.util.TypedActionResult, net.minecraft.util.math.ChunkPos, net.minecraft.world.World.
- Content SHA-256: `3de4f3ade670ed40125b4b3d1bb55536c41b9eafc22754b6540e52288532e4c8`.

### `src/main/java/com/utdmod/items/SignalProbeItem.java`

- Package: `com.utdmod.items`; types: SignalProbeItem.
- Methods/constructors detected: SignalProbeItem, use.
- Imports: com.utdmod.core.TensionManager, com.utdmod.core.TensionTraceClock, com.utdmod.core.TensionTraceLogger, net.minecraft.entity.player.PlayerEntity, net.minecraft.item.Item, net.minecraft.item.ItemStack, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.Hand, net.minecraft.util.TypedActionResult, net.minecraft.world.World.
- Content SHA-256: `3dfa2f84698e74f3c67bf75be9148d888f1af51f1fe7134c33f1fee4e78f6f26`.

### `src/main/java/com/utdmod/items/WardingCrystalItem.java`

- Package: `com.utdmod.items`; types: WardingCrystalItem.
- Methods/constructors detected: WardingCrystalItem, use.
- Imports: net.minecraft.entity.player.PlayerEntity, net.minecraft.item.Item, net.minecraft.item.ItemStack, net.minecraft.util.Hand, net.minecraft.util.TypedActionResult, net.minecraft.world.World.
- Content SHA-256: `a58fbd248e1cdb8e610d7fcee3c00967772791face47371c40b820126ec44dac`.

### `src/main/java/com/utdmod/mixin/SpawnHelperMixin.java`

- Package: `com.utdmod.mixin`; types: SpawnHelperMixin.
- Methods/constructors detected: utdSpawnEnter, utdSpawnExit.
- Imports: com.utdmod.ecology.TensionSpawnEcology, net.minecraft.entity.SpawnGroup, net.minecraft.server.world.ServerWorld, net.minecraft.world.SpawnHelper, net.minecraft.world.chunk.WorldChunk, org.spongepowered.asm.mixin.Mixin, org.spongepowered.asm.mixin.injection.At, org.spongepowered.asm.mixin.injection.Inject, org.spongepowered.asm.mixin.injection.callback.CallbackInfo.
- Content SHA-256: `68c5473c649ee0ade7a73502f547647b331400caa1db8bd9a860625fb377398b`.

### `src/main/java/com/utdmod/mob/ConditioningBand.java`

- Package: `com.utdmod.mob`; types: ConditioningBand.
- Methods/constructors detected: ConditioningBand, engaged, margin.
- Imports: none.
- Content SHA-256: `8944475883de4a51978c3af2d7b0e5b27a9d3c77299a07ad06eddb196ca87a08`.

### `src/main/java/com/utdmod/mob/MobConditioningConfig.java`

- Package: `com.utdmod.mob`; types: is, MobConditioningConfig.
- Methods/constructors detected: MobConditioningConfig, load, setEnabled.
- Imports: java.util.Properties.
- Content SHA-256: `2079052c2ee5a91fb116a9f91645e1640972269a4256ee9115af6a7ba908956d`.

### `src/main/java/com/utdmod/mob/MobConditioningEngine.java`

- Package: `com.utdmod.mob`; types: never, MobConditioningEngine.
- Methods/constructors detected: MobConditioningEngine, has, shouldWriteNavigation, evaluate, evaluatePassive, evaluateHostile, evaluateVillager, stressSpeedAdd, stressFollowAdd, stressAttackAdd, modalSpeedAdd, modalFollowAdd, modalScale, clamp.
- Imports: com.utdmod.interpretation.IntentType, com.utdmod.interpretation.ModalSemantics, com.utdmod.interpretation.SubstrateSemantics.
- Content SHA-256: `167544bc36ef8cb66924c7b0eec925d11fbc7ffbec4739a7e1e6f9cea8b679c9`.

### `src/main/java/com/utdmod/mob/MobConditioningMetrics.java`

- Package: `com.utdmod.mob`; types: MobConditioningMetrics, Snapshot.
- Methods/constructors detected: MobConditioningMetrics, recordChunk, addEntitiesEvaluated, addEntitiesConditioned, addStateTransitions, addModifierApplications, addModifierRemovals, addNavigationWrites, addInterpretationLookups, Snapshot, snapshot, reset.
- Imports: none.
- Content SHA-256: `d52c1a6181ead56deec9df751035420e85e6dfc7209d19f3d8419683f6e400ad`.

### `src/main/java/com/utdmod/mob/MobConditioningService.java`

- Package: `com.utdmod.mob`; types: MobConditioningService.
- Methods/constructors detected: MobConditioningService, registerLifecycle, clear, latchSize, conditionChunk, applyPassive, applyHostile, shouldLiftBreedingCooldown, moveTo, setModifier.
- Imports: com.utdmod.experiment.ActuatorOutcome, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.IntentType, com.utdmod.interpretation.ModalSemantics, com.utdmod.interpretation.SpatialBehaviorHelper, com.utdmod.interpretation.SubstrateSemantics, net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents, net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents, net.minecraft.entity.Entity, net.minecraft.entity.attribute.EntityAttributeInstance, net.minecraft.entity.attribute.EntityAttributeModifier, net.minecraft.entity.attribute.EntityAttributes, net.minecraft.entity.mob.MobEntity, net.minecraft.entity.passive.AnimalEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.Box, net.minecraft.util.math.ChunkPos, net.minecraft.util.math.Vec3d; ….
- Content SHA-256: `d48a089c628fef03cd9e03a5869c873e5191c045d33ecb2df6cd188299965b41`.

### `src/main/java/com/utdmod/mob/SpeciesConditioning.java`

- Package: `com.utdmod.mob`; types: SpeciesConditioning, Group, AttributeTarget.
- Methods/constructors detected: SpeciesConditioning, group, attributeTarget, of.
- Imports: net.minecraft.entity.EntityType, net.minecraft.entity.mob.MobEntity.
- Content SHA-256: `9c9091a6412ec0339575b181ab2e7007c8bfbdf23952612041f42500d0723549`.

### `src/main/java/com/utdmod/net/Networking.java`

- Package: `(default)`; types: none detected.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

### `src/main/java/com/utdmod/network/DebugSpikeTensionPacket.java`

- Package: `com.utdmod.network`; types: DebugSpikeTensionPacket.
- Methods/constructors detected: DebugSpikeTensionPacket, registerServerReceiver, sendToServer.
- Imports: com.utdmod.core.TensionManager, com.utdmod.core.TensionTraceClock, com.utdmod.core.TensionTraceLogger, io.netty.buffer.Unpooled, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.network.PacketByteBuf, net.minecraft.util.Identifier.
- Content SHA-256: `74ef3d3b01b9863d14befe55ca166e4c64fb54ec6f1f819046eca202360ebadb`.

### `src/main/java/com/utdmod/network/ExperimentClientReportPacket.java`

- Package: `com.utdmod.network`; types: ExperimentClientReportPacket.
- Methods/constructors detected: registerServer, send.
- Imports: com.utdmod.diag.DiagnosticLogs, com.utdmod.UTDMod, io.netty.buffer.Unpooled, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.client.MinecraftClient, net.minecraft.network.PacketByteBuf, net.minecraft.server.MinecraftServer, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.Identifier.
- Content SHA-256: `d26f1d73ad9d7b444393f4fd22336c7a44d634d3cf62f27a0624559e0d8c694c`.

### `src/main/java/com/utdmod/network/HarnessInterventionReportPacket.java`

- Package: `com.utdmod.network`; types: HarnessInterventionReportPacket.
- Methods/constructors detected: HarnessInterventionReportPacket, registerServer, send.
- Imports: com.utdmod.UTDMod, com.utdmod.experiment.harness.HarnessInterventionRegistry, com.utdmod.experiment.harness.HarnessInterventionState, io.netty.buffer.Unpooled, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.network.PacketByteBuf, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.Identifier, net.minecraft.util.math.BlockPos.
- Content SHA-256: `335b8d1f7f31af73447542c4ebb7e39c32dcda174a99f37e58929c5c69352773`.

### `src/main/java/com/utdmod/network/HarnessInterventionRequestPacket.java`

- Package: `com.utdmod.network`; types: HarnessInterventionRequestPacket, Handler.
- Methods/constructors detected: HarnessInterventionRequestPacket, send, registerClient.
- Imports: com.utdmod.UTDMod, com.utdmod.experiment.harness.HarnessInterventionAction, com.utdmod.experiment.harness.HarnessProtocolType, io.netty.buffer.Unpooled, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.client.MinecraftClient, net.minecraft.network.PacketByteBuf, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.Identifier.
- Content SHA-256: `7186e75869c3335c8745ba013419642b88797628caf9218565c8333205e68d94`.

### `src/main/java/com/utdmod/network/PresentationSyncPacket.java`

- Package: `com.utdmod.network`; types: PresentationSyncPacket.
- Methods/constructors detected: PresentationSyncPacket, broadcast, registerReceiver, onClientPacket.
- Imports: com.utdmod.client.TensionSyncState, com.utdmod.UTDMod, io.netty.buffer.Unpooled, net.fabricmc.api.EnvType, net.fabricmc.api.Environment, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.PacketSender, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.client.MinecraftClient, net.minecraft.client.network.ClientPlayNetworkHandler, net.minecraft.network.PacketByteBuf, net.minecraft.server.MinecraftServer, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.Identifier.
- Content SHA-256: `7bfcecbfd7a04cb7e740ece1a84bad86b3805bb0776b088cb55af2d1b3e8da90`.

### `src/main/java/com/utdmod/network/ResearchAgentObjectivePacket.java`

- Package: `com.utdmod.network`; types: ResearchAgentObjectivePacket, ResearchAgentObjectiveHandler.
- Methods/constructors detected: ResearchAgentObjectivePacket, send, registerClient.
- Imports: com.utdmod.UTDMod, com.utdmod.research.agent.ResearchObjectiveType, io.netty.buffer.Unpooled, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.PacketSender, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.client.MinecraftClient, net.minecraft.client.network.ClientPlayNetworkHandler, net.minecraft.network.PacketByteBuf, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.Identifier, net.minecraft.util.math.BlockPos.
- Content SHA-256: `5d7e810889cc2055b0fc6e760d375e9738664803df7b73d905414a212f04655f`.

### `src/main/java/com/utdmod/network/ResearchAgentRegisterPacket.java`

- Package: `com.utdmod.network`; types: ResearchAgentRegisterPacket.
- Methods/constructors detected: ResearchAgentRegisterPacket, registerServer, send.
- Imports: com.utdmod.UTDMod, com.utdmod.research.agent.ResearchClientAgentManager, io.netty.buffer.Unpooled, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.network.PacketByteBuf, net.minecraft.util.Identifier.
- Content SHA-256: `f0cd4faffff2c17bd217f964e04db5b571c4604a1b8f3e14ca5f68640b704c12`.

### `src/main/java/com/utdmod/network/ResearchAgentStatusPacket.java`

- Package: `com.utdmod.network`; types: ResearchAgentStatusPacket.
- Methods/constructors detected: ResearchAgentStatusPacket, registerServer, send.
- Imports: com.utdmod.UTDMod, com.utdmod.research.agent.ResearchClientAgentManager, io.netty.buffer.Unpooled, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.network.PacketByteBuf, net.minecraft.util.Identifier, net.minecraft.util.math.BlockPos.
- Content SHA-256: `8edba7e54f100b2f414d06675968f31ed4ab3fd8b85ddc97089638adf4f81b6b`.

### `src/main/java/com/utdmod/network/ResearchSyncPacket.java`

- Package: `com.utdmod.network`; types: ResearchSyncPacket.
- Methods/constructors detected: ResearchSyncPacket, sendToPlayer, sendToAllPlayers, registerReceiver, onClientPacket.
- Imports: com.utdmod.client.TensionSyncState, com.utdmod.research.ResearchSnapshot, com.utdmod.UTDMod, io.netty.buffer.Unpooled, net.fabricmc.api.EnvType, net.fabricmc.api.Environment, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.PacketSender, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.client.MinecraftClient, net.minecraft.client.network.ClientPlayNetworkHandler, net.minecraft.network.PacketByteBuf, net.minecraft.server.MinecraftServer, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.Identifier.
- Content SHA-256: `1765d28b888bed055a74246e96aba07e60450cea885630bd8bf811509bcc3985`.

### `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`

- Package: `com.utdmod.network`; types: SubstrateOverlayPacket, bytecode, initialisation.
- Methods/constructors detected: sendToPlayer, classifyTier, registerReceiver, onClientPacket.
- Imports: com.utdmod.UTDMod, com.utdmod.tension.ChunkTensionManager, io.netty.buffer.Unpooled, net.fabricmc.api.EnvType, net.fabricmc.api.Environment, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.PacketSender, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.client.MinecraftClient, net.minecraft.client.network.ClientPlayNetworkHandler, net.minecraft.network.PacketByteBuf, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.Identifier, net.minecraft.util.math.ChunkPos, java.util.Collections, java.util.HashMap, java.util.Map.
- Content SHA-256: `8df266adbc3a0f442433c914abd5f765e59595be72f6facbb84e12bb9e5fe855`.

### `src/main/java/com/utdmod/network/TensionSyncPacket.java`

- Package: `com.utdmod.network`; types: TensionSyncPacket, TensionData.
- Methods/constructors detected: sendToPlayer, sendToAllPlayers, registerReceiver, onClientPacket, write, read, TensionData.
- Imports: com.utdmod.client.TensionSyncState, com.utdmod.core.RegionDiagnosticsManager, com.utdmod.UTDMod, com.utdmod.tension.ChunkTensionManager, io.netty.buffer.Unpooled, net.fabricmc.api.EnvType, net.fabricmc.api.Environment, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.PacketSender, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.client.MinecraftClient, net.minecraft.network.PacketByteBuf, net.minecraft.server.MinecraftServer, net.minecraft.client.network.ClientPlayNetworkHandler, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.Identifier, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `cbe4af41ca5e27eb7b07b3c25dd0584e99af725e03bf0b7c1c4a1e60750f3641`.

### `src/main/java/com/utdmod/network/UseCrystalPacket.java`

- Package: `com.utdmod.network`; types: UseCrystalPacket.
- Methods/constructors detected: sendToServer, registerReceiver, handleCrystalUse.
- Imports: com.utdmod.core.TensionManager, com.utdmod.core.TensionTraceClock, com.utdmod.ritual.RitualHandler, com.utdmod.tick.TensionLogger, com.utdmod.tension.ChunkTensionManager, com.utdmod.UTDMod, io.netty.buffer.Unpooled, net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking, net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking, net.minecraft.network.PacketByteBuf, net.minecraft.server.MinecraftServer, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.text.Text, net.minecraft.util.Identifier, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `73ba96b830725de48a87256ec2b44b020f24973e1b408afc117ffe726f1a1082`.

### `src/main/java/com/utdmod/player/PlayerStateTension.java`

- Package: `com.utdmod.player`; types: PlayerStateTension.
- Methods/constructors detected: updatePlayer, getTension.
- Imports: none.
- Content SHA-256: `19511e61b0c1e23d107ef7f0b5730b2b129ce9c98daed0e0641f14fa22fa1fbd`.

### `src/main/java/com/utdmod/provenance/SessionProvenance.java`

- Package: `com.utdmod.provenance`; types: that, answers, bytes, SessionProvenance, itself, for, cannot, from, SHA, is, loader, directories, directories, on.
- Methods/constructors detected: SessionProvenance, capture, resetCache, hasEffectiveConfigDrifted, build, readManifest, runtimeModVersion, modVersion, detectLoadedArtifact, loadedClassFingerprints, runtimeEnvironment, effectiveConfigSection, configSubset, hashOf, valueOrUnavailable, collectUnavailable, sha256File, sha256Bytes.
- Imports: com.utdmod.config.UTDConfig, com.utdmod.tension.ParameterSet, net.fabricmc.loader.api.FabricLoader, net.fabricmc.loader.api.ModContainer, net.fabricmc.loader.api.metadata.ModMetadata, java.io.InputStream, java.nio.file.Files, java.nio.file.Path, java.security.MessageDigest, java.util.ArrayList, java.util.LinkedHashMap, java.util.List, java.util.Map, java.util.Optional, java.util.Properties, java.util.TreeMap.
- Content SHA-256: `7eaebe5ae75da6b5de5b8557e099c529cece32111c8092fdc71d0c95655987cc`.

### `src/main/java/com/utdmod/registry/ModBlockEntities.java`

- Package: `com.utdmod.registry`; types: ModBlockEntities.
- Methods/constructors detected: registerBlockEntities.
- Imports: com.utdmod.UTDMod, com.utdmod.block.RitualBlockEntity, net.fabricmc.fabric.api.object.builder.v1.block.entity.FabricBlockEntityTypeBuilder, net.minecraft.block.entity.BlockEntityType, net.minecraft.registry.Registries, net.minecraft.registry.Registry, net.minecraft.util.Identifier.
- Content SHA-256: `e267e317df7b4d5e3abfc8b8be7d8f54bf845f08315d907967d7ce858f864616`.

### `src/main/java/com/utdmod/registry/ModBlocks.java`

- Package: `com.utdmod.registry`; types: ModBlocks.
- Methods/constructors detected: registerModBlocks.
- Imports: com.utdmod.UTDMod, com.utdmod.block.RitualBlock, net.minecraft.block.AbstractBlock, net.minecraft.block.Block, net.minecraft.block.MapColor, net.minecraft.registry.Registries, net.minecraft.registry.Registry, net.minecraft.sound.BlockSoundGroup, net.minecraft.util.Identifier.
- Content SHA-256: `27d76c3f720815db93e3927519836da5d7679ead28aa7d3f88853f1951377404`.

### `src/main/java/com/utdmod/registry/ModEntities.java`

- Package: `com.utdmod.registry`; types: ModEntities.
- Methods/constructors detected: registerModEntities.
- Imports: com.utdmod.UTDMod, com.utdmod.entity.TensionWraithEntity, com.utdmod.entity.TensionSerpentEntity, net.minecraft.entity.EntityDimensions, net.minecraft.entity.EntityType, net.minecraft.entity.SpawnGroup, net.minecraft.registry.Registries, net.minecraft.registry.Registry, net.minecraft.util.Identifier.
- Content SHA-256: `8a1c52ad3a1a9c4fa2eb3aab2e52086eadcb9292aef48226bda66f6c7892f1a6`.

### `src/main/java/com/utdmod/registry/ModEntityAttributes.java`

- Package: `com.utdmod.registry`; types: ModEntityAttributes.
- Methods/constructors detected: registerTensionSerpentAttributes, registerTensionWraithAttributes, registerAllAttributes.
- Imports: com.utdmod.UTDMod, net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry, net.minecraft.entity.attribute.EntityAttributes.
- Content SHA-256: `28e1f3cd03a00c5b54f4fb91592d99e4409fb3cf60d9bde946f7bde4ae89dec5`.

### `src/main/java/com/utdmod/registry/ModItemGroups.java`

- Package: `com.utdmod.registry`; types: ModItemGroups.
- Methods/constructors detected: registerItemGroups.
- Imports: net.minecraft.item.ItemGroups, net.minecraft.item.ItemStack, net.minecraft.registry.Registries, net.minecraft.registry.Registry, net.minecraft.text.Text, net.minecraft.util.Identifier, net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup, com.utdmod.UTDMod.
- Content SHA-256: `43cade00f32c09e32f74db94ff6c2c426807f7e9281748fdba596a9b05afd435`.

### `src/main/java/com/utdmod/registry/ModItems.java`

- Package: `com.utdmod.registry`; types: ModItems, load.
- Methods/constructors detected: registerItem, registerModItems.
- Imports: com.utdmod.UTDMod, com.utdmod.item.RitualStabilizerItem, com.utdmod.items.SignalProbeItem, com.utdmod.items.WardingCrystalItem, net.fabricmc.fabric.api.item.v1.FabricItemSettings, net.minecraft.item.BlockItem, net.minecraft.item.Item, net.minecraft.registry.Registries, net.minecraft.registry.Registry, net.minecraft.util.Identifier.
- Content SHA-256: `8e5044074e5a5e636bb297dc6337ce9bb5620bef8825524f0ac7eaaa20ed461d`.

### `src/main/java/com/utdmod/registry/ModModelProvider.java`

- Package: `com.utdmod.registry`; types: ModModelProvider, is.
- Methods/constructors detected: registerClientModels.
- Imports: com.utdmod.UTDMod, net.fabricmc.fabric.api.client.rendering.v1.BlockEntityRendererRegistry, net.fabricmc.fabric.api.client.rendering.v1.ColorProviderRegistry, net.minecraft.client.render.block.BlockModelRenderer, net.minecraft.client.util.ModelIdentifier.
- Content SHA-256: `2757b35b2f4b98d888c2ffd13558f011fba7c48498c21cd42664cf54b1f0fb17`.

### `src/main/java/com/utdmod/registry/ModSoundEvents.java`

- Package: `com.utdmod.registry`; types: ModSoundEvents.
- Methods/constructors detected: registerSoundEvent, registerAllSoundEvents.
- Imports: com.utdmod.UTDMod, net.minecraft.registry.Registries, net.minecraft.registry.Registry, net.minecraft.sound.SoundEvent, net.minecraft.util.Identifier.
- Content SHA-256: `7d386901f2ecc940a71f3be3fc788d267877d7e94a746ad461e4a6131ae1729e`.

### `src/main/java/com/utdmod/registry/ModSounds.java`

- Package: `com.utdmod.registry`; types: ModSounds, to.
- Methods/constructors detected: registerSoundEvent, registerModSounds.
- Imports: com.utdmod.UTDMod, net.minecraft.registry.Registries, net.minecraft.registry.Registry, net.minecraft.sound.SoundEvent, net.minecraft.util.Identifier.
- Content SHA-256: `8009362a2027dedfd5070048bc5c3cee7d6c5dbfd449acc87ae9de0d3b35e07a`.

### `src/main/java/com/utdmod/renderer/SerpentCamouflageLayer.java`

- Package: `com.utdmod.renderer`; types: SerpentCamouflageLayer.
- Methods/constructors detected: SerpentCamouflageLayer, render.
- Imports: com.utdmod.entity.TensionSerpentEntity, net.minecraft.client.render.RenderLayer, net.minecraft.client.render.entity.feature.FeatureRenderer, net.minecraft.client.render.entity.feature.FeatureRendererContext, net.minecraft.client.render.entity.model.EntityModel, net.minecraft.client.util.math.MatrixStack, net.minecraft.client.render.VertexConsumer, net.minecraft.client.render.VertexConsumerProvider, net.minecraft.util.Identifier.
- Content SHA-256: `4e7a40fcb38e7e25585c7f0fc7b1b93635ebefd665652e8ce425a6c6b8b42acb`.

### `src/main/java/com/utdmod/renderer/TensionWraithRenderer.java`

- Package: `com.utdmod.renderer`; types: TensionWraithRenderer, we.
- Methods/constructors detected: TensionWraithRenderer, getTexture.
- Imports: com.utdmod.UTDMod, com.utdmod.entity.TensionWraithEntity, net.minecraft.client.render.entity.EntityRendererFactory, net.minecraft.client.render.entity.MobEntityRenderer, net.minecraft.util.Identifier, com.utdmod.client.model.TensionWraithModel.
- Content SHA-256: `15940be8245757df2f199b4fbc9813d68cdf0f95ab9f899d05507c779d6d12fe`.

### `src/main/java/com/utdmod/replay/BehavioralMetrics.java`

- Package: `com.utdmod.replay`; types: BehavioralMetrics.
- Methods/constructors detected: BehavioralMetrics, summarize, compare.
- Imports: com.utdmod.tension.AspectType, com.utdmod.tension.ModalState, com.utdmod.tension.SubstrateState, java.util.LinkedHashMap, java.util.List, java.util.Map.
- Content SHA-256: `738a3793fb41627852adc640ec34b9d3c028a751938b634c68f1d33c954d9809`.

### `src/main/java/com/utdmod/replay/BehavioralPerturbationTransforms.java`

- Package: `com.utdmod.replay`; types: BehavioralPerturbationTransforms.
- Methods/constructors detected: BehavioralPerturbationTransforms, identity, scaleIntervals, burstGroup, evenDistribute, thin, densify, retag, retagOne, sortedCopy.
- Imports: java.util.ArrayList, java.util.Comparator, java.util.List.
- Content SHA-256: `c7d92bd98bb57a14a6ab401bf627c15c335276f5afeace20400e2b0e7fa901a2`.

### `src/main/java/com/utdmod/replay/EventProvenance.java`

- Package: `com.utdmod.replay`; types: provenance, EventProvenance.
- Methods/constructors detected: EventProvenance, fromId.
- Imports: none.
- Content SHA-256: `82e1008071d8fd05822ae950451cd7e56dc7a7d3ecbd41c3383344176de91374`.

### `src/main/java/com/utdmod/replay/OfflineFieldReplay.java`

- Package: `com.utdmod.replay`; types: OfflineFieldReplay, Mode, Config, Result, EventPartition.
- Methods/constructors detected: Config, singleCell, singleCellLiveCadence, spatialMoore, Result, allEventsAccountedFor, OfflineFieldReplay, run, partitionEvents, runSingleCell, runSpatial.
- Imports: com.utdmod.tension.AspectType, com.utdmod.tension.ModalParams, com.utdmod.tension.ModalState, com.utdmod.tension.ParameterSet, com.utdmod.tension.RegionalBaseline, com.utdmod.tension.SpatialStencil, com.utdmod.tension.SubstrateState, com.utdmod.tension.SubstrateTransport, net.minecraft.util.math.ChunkPos, java.util.ArrayList, java.util.Comparator, java.util.HashMap, java.util.LinkedHashMap, java.util.List, java.util.Map.
- Content SHA-256: `0d894ef15f13331e20485d0d69dc6eb1eff114d91cf467b9a04feef260df9aaa`.

### `src/main/java/com/utdmod/replay/ScenarioCatalog.java`

- Package: `com.utdmod.replay`; types: ScenarioCatalog, Id.
- Methods/constructors detected: ScenarioCatalog, eventsFor, oneMiningAction, sustainedMining, sparseMining, longRunningMine, stoneMining, industrialEqualAggregate, arcaneEqualAggregate, combatHotspot, ritualThenRecovery.
- Imports: com.utdmod.tension.AspectType, java.util.ArrayList, java.util.List, java.util.UUID.
- Content SHA-256: `4fac6d2e56b3cc693a2f5414f0fb6c5dd2e5d85f22db19d502df837d37754882`.

### `src/main/java/com/utdmod/replay/SemanticFieldSnapshot.java`

- Package: `com.utdmod.replay`; types: SemanticFieldSnapshot.
- Methods/constructors detected: SemanticFieldSnapshot, from, toMap, freeze.
- Imports: com.utdmod.tension.AspectType, com.utdmod.tension.ModalState, com.utdmod.tension.SubstrateState, java.util.Collections, java.util.EnumMap, java.util.LinkedHashMap, java.util.Map.
- Content SHA-256: `12b09955dd99b7b524ef7f87b611945478b5321813e2d39490eacc33abf64fd4`.

### `src/main/java/com/utdmod/replay/SemanticReplayEvent.java`

- Package: `com.utdmod.replay`; types: and, SemanticReplayEvent.
- Methods/constructors detected: SemanticReplayEvent, impulse, impulseWithAspect, withProvenance, equals, hashCode.
- Imports: com.utdmod.tension.AspectType, java.util.Collections, java.util.EnumMap, java.util.Map, java.util.Objects, java.util.UUID.
- Content SHA-256: `2bf25729233513f2a78d0d91fbf05c94e8db7918fadd105ba72ca063ed1c1879`.

### `src/main/java/com/utdmod/replay/SemanticReplayFixtureLoader.java`

- Package: `com.utdmod.replay`; types: SemanticReplayFixtureLoader.
- Methods/constructors detected: SemanticReplayFixtureLoader, loadPerturbationsFromClasspath, loadPerturbationsFromPath, loadPerturbations, parsePerturbation, matchLong, matchDouble, matchString.
- Imports: com.utdmod.tension.AspectType, java.io.BufferedReader, java.io.IOException, java.io.InputStream, java.io.InputStreamReader, java.nio.charset.StandardCharsets, java.nio.file.Files, java.nio.file.Path, java.util.ArrayList, java.util.EnumMap, java.util.List, java.util.Map, java.util.regex.Matcher, java.util.regex.Pattern.
- Content SHA-256: `5818809cec476dac8258be7984ad931e567882ee8513c38dce6a781fd6f99436`.

### `src/main/java/com/utdmod/replay/SemanticTelemetry.java`

- Package: `com.utdmod.replay`; types: SemanticTelemetry, has, built, receives, and, of, is, itself, was, of, binds.
- Methods/constructors detected: setPersistRootOverride, SemanticTelemetry, isEnabled, clear, size, droppedCount, persistIoFailures, persistPath, currentSessionId, openSessionIfPersisting, record, recordBounded, recordRunMeta, recordFieldSnapshot, recordPerturbation, recordActuatorEvaluation, snapshot, flushAndClosePersist, maybeEmitProvenanceIntegrityWarning, maybePersist.
- Imports: com.utdmod.config.UTDConfig, java.io.BufferedWriter, java.io.IOException, java.nio.charset.StandardCharsets, java.nio.file.Files, java.nio.file.Path, java.nio.file.StandardOpenOption, java.time.Instant, java.time.ZoneId, java.time.format.DateTimeFormatter, java.util.ArrayDeque, java.util.Collections, java.util.LinkedHashMap, java.util.List, java.util.Map.
- Content SHA-256: `09dd0540f55a7ac5b83bf543ec04b505003eb6f13772d2d6cfbb1c2852cd0785`.

### `src/main/java/com/utdmod/replay/SemanticTelemetrySchema.java`

- Package: `com.utdmod.replay`; types: SemanticTelemetrySchema, is, of.
- Methods/constructors detected: SemanticTelemetrySchema.
- Imports: none.
- Content SHA-256: `06eecaa5bb51b4c83373d0ae53e78d90fded14cc7beec6b4685ff52362108e90`.

### `src/main/java/com/utdmod/research/AspectContributionTable.java`

- Package: `com.utdmod.research`; types: AspectContributionTable, AspectInputSink.
- Methods/constructors detected: vec, forPerturbationType, applyAll.
- Imports: com.utdmod.tension.AspectType.
- Content SHA-256: `a8dcef5b2d33eee0cb279374c5a46e44b5220b7414f33669831d27330026f51a`.

### `src/main/java/com/utdmod/research/PerturbationRecorder.java`

- Package: `com.utdmod.research`; types: PerturbationRecorder.
- Methods/constructors detected: PerturbationRecorder, record, snapshot, count, dumpRecent.
- Imports: java.util.ArrayDeque, java.util.ArrayList, java.util.Deque, java.util.List.
- Content SHA-256: `f2232c19de29c06009f2b27b77e401e9013780dca82181754ffdcf4a2a3067de`.

### `src/main/java/com/utdmod/research/PerturbationType.java`

- Package: `com.utdmod.research`; types: PerturbationType.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `84d93c776f0c8a83fe7152ce1e08c4712bfe7f11c91ce92c73bba14a46a5c14f`.

### `src/main/java/com/utdmod/research/ReplayAnalysisSupport.java`

- Package: `com.utdmod.research`; types: ReplayAnalysisSupport.
- Methods/constructors detected: ReplayAnalysisSupport, captureSubstrateSnapshot, compareSnapshots, logComparison.
- Imports: com.utdmod.tension.ChunkTensionData, com.utdmod.tension.SubstrateState, net.minecraft.server.MinecraftServer, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos, java.util.ArrayList, java.util.HashMap, java.util.List, java.util.Map.
- Content SHA-256: `44bbbc474a6122e0cdc32d3493acbe74fd55e222837069cc0e9f9c6ba564932f`.

### `src/main/java/com/utdmod/research/ResearchBotManager.java`

- Package: `com.utdmod.research`; types: ResearchBotManager.
- Methods/constructors detected: ResearchBotManager, tick.
- Imports: com.utdmod.research.player.ResearchPlayerController, net.minecraft.server.MinecraftServer.
- Content SHA-256: `8d0d31f40b5482cbe0c3bc5bc2050d80972c1332715aead710d8478de664f6e7`.

### `src/main/java/com/utdmod/research/ResearchConfig.java`

- Package: `com.utdmod.research`; types: ResearchConfig.
- Methods/constructors detected: ResearchConfig, isEnabled, setEnabled, isBotEnabled, setBotEnabled, getBotType, setBotType, getBotSeed, setBotSeed, isRecordingEnabled, setRecordingEnabled, getVisualMode, setVisualMode, getEnabledTypesSummary, parseType.
- Imports: java.util.EnumSet, java.util.Locale, java.util.Set, java.util.stream.Collectors.
- Content SHA-256: `7d3c6638da7f2b0fc879247188dd1b9925d221ef6dcd58a2e5163a68545c32f5`.

### `src/main/java/com/utdmod/research/ResearchObservationEntry.java`

- Package: `com.utdmod.research`; types: ResearchObservationEntry.
- Methods/constructors detected: ResearchObservationEntry.
- Imports: none.
- Content SHA-256: `235b104c32e67cab106b6f872f9edb948f46db70bc256861132212edc996d80d`.

### `src/main/java/com/utdmod/research/ResearchObserver.java`

- Package: `com.utdmod.research`; types: ResearchObserver.
- Methods/constructors detected: ResearchObserver, tick, detectPhenomena, getNarrativeLog, clearNarrativeLog, addNarration, pushHistory, pushRegionHistory, updateHistories, detectPersistentHotspots, detectActivationWave, dominantDirection, detectFieldDepthGrowth, detectRegionalStabilization, detectRecovery, detectTransportCorridors, corridorChainLength, detectSynchronization, pearsonCorrelation, detectLongTermTrends.
- Imports: java.util.ArrayDeque, java.util.ArrayList, java.util.Deque, java.util.HashMap, java.util.HashSet, java.util.List, java.util.Map, java.util.Set, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.InterpretationService, com.utdmod.interpretation.InterpretationThresholds, com.utdmod.core.Region, com.utdmod.core.RegionManager, com.utdmod.core.TensionManager, com.utdmod.network.ResearchSyncPacket, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.ChunkTensionManager, com.utdmod.tension.SubstrateState; ….
- Content SHA-256: `7415e524a39903c6ae7daf315529f172411c7929b23ee052cc70575882590230`.

### `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java`

- Package: `com.utdmod.research`; types: ResearchPerturbationBridge, selected, for.
- Methods/constructors detected: ResearchPerturbationBridge, applyAspectContributions, applyLocalPerturbation, applyMiningPerturbation, applyForestryPerturbation, resolveForestryDetail, applyCombatPerturbation, recordLiveSemanticPerturbation.
- Imports: com.utdmod.UTDMod, com.utdmod.config.UTDConfig, com.utdmod.experiment.ExperimentLogger, com.utdmod.core.TensionTraceClock, com.utdmod.replay.EventProvenance, com.utdmod.replay.SemanticReplayEvent, com.utdmod.replay.SemanticTelemetry, com.utdmod.tick.TensionLogger, com.utdmod.tension.AspectType, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.ChunkTensionManager, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, java.util.EnumMap, java.util.Map.
- Content SHA-256: `5ea13250dd7f136b4c95531dd4f96442ce9bc6a62380daaa26e4b298dab633fe`.

### `src/main/java/com/utdmod/research/ResearchSnapshot.java`

- Package: `com.utdmod.research`; types: ResearchSnapshot.
- Methods/constructors detected: ResearchSnapshot.
- Imports: none.
- Content SHA-256: `119e35a00ad52a080a84fd762e1530e1b868de1561adf037f94f95e2f5f81a05`.

### `src/main/java/com/utdmod/research/SubstratePerturbation.java`

- Package: `com.utdmod.research`; types: SubstratePerturbation.
- Methods/constructors detected: SubstratePerturbation, toString.
- Imports: net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, java.util.UUID.
- Content SHA-256: `c4a8eeaf679ba672b80a78dd3d4e41a3656f78c5cd87f535230024c4ecac4cdf`.

### `src/main/java/com/utdmod/research/agent/RemoteResearchController.java`

- Package: `com.utdmod.research.agent`; types: RemoteResearchController.
- Methods/constructors detected: RemoteResearchController, dispatch, status, goTo, setTarget, getTarget, tick, isAtTarget, face, mine, mineByName, startServerMining, isMining, stopMining, explore, nextExplorationWaypoint, resetExploration, isExploring, setShelterOrigin, tickBuildStep.
- Imports: com.utdmod.research.player.ResearchExplorationWaypoints, com.utdmod.research.player.ResearchPlayerEntityFactory, com.utdmod.research.player.ResearchPlayerInventoryManager, com.utdmod.research.player.ResearchPlayerSnapshot, net.minecraft.block.Block, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos.
- Content SHA-256: `c4ae63f4abd87b8e6b7f5f8a95c11fb4d8f33b5d22f8da2b8c8a75b103c9b141`.

### `src/main/java/com/utdmod/research/agent/ResearchAgentController.java`

- Package: `com.utdmod.research.agent`; types: ResearchAgentController.
- Methods/constructors detected: none detected.
- Imports: com.utdmod.research.player.ResearchPlayerInventoryManager, net.minecraft.block.Block, net.minecraft.util.math.BlockPos.
- Content SHA-256: `c374016b1ed6c0b86ddef3b552018a35617321fa379269b3be49e73e22baf3d9`.

### `src/main/java/com/utdmod/research/agent/ResearchClientAgentManager.java`

- Package: `com.utdmod.research.agent`; types: ResearchClientAgentManager, PendingAgent.
- Methods/constructors detected: ResearchClientAgentManager, reserveAgent, onClientRegister, onClientStatus, onPlayerDisconnect, isClientConnected, getStatus, dispatchObjective, findLinkedPlayer, hasLinkedPlayer, applyPendingToPlayer, syncSnapshotFromPending, writeSnapshotFromConfig, restorePendingReservation, PendingAgent.
- Imports: com.utdmod.UTDMod, com.utdmod.network.ResearchAgentObjectivePacket, com.utdmod.research.experiment.ResearchExperimentConfig, com.utdmod.research.player.ResearchPlayerPersistence, com.utdmod.research.player.ResearchPlayerRegistry, com.utdmod.research.player.ResearchPlayerSnapshot, net.minecraft.server.MinecraftServer, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, java.util.Map, java.util.UUID, java.util.concurrent.ConcurrentHashMap.
- Content SHA-256: `41ac5182de135aeb94153cb64bad15408d8c00dba0492bbbc2c97fe30b027776`.

### `src/main/java/com/utdmod/research/agent/ResearchClientAgentStatus.java`

- Package: `com.utdmod.research.agent`; types: ResearchClientAgentStatus.
- Methods/constructors detected: none detected.
- Imports: net.minecraft.util.math.BlockPos.
- Content SHA-256: `336114b7eb59bc7c0227936f4e4abf800e2a2a060953bb725b4be57f951024bd`.

### `src/main/java/com/utdmod/research/agent/ResearchObjectiveType.java`

- Package: `com.utdmod.research.agent`; types: ResearchObjectiveType.
- Methods/constructors detected: ResearchObjectiveType, id, fromId.
- Imports: none.
- Content SHA-256: `e95f33e004c1f88cfec90c8e971e8416af3df6ca8341ccb79a9df1e6b5ed29ed`.

### `src/main/java/com/utdmod/research/experiment/BuilderExperiment.java`

- Package: `com.utdmod.research.experiment`; types: BuilderExperiment.
- Methods/constructors detected: protocolId, initialize, tick, isFinished, shutdown.
- Imports: com.utdmod.research.player.ResearchPlayerContext, net.minecraft.util.math.BlockPos.
- Content SHA-256: `6bbdf295fafec9c8cc45fba885c4ff85d3fe3e65a642273817cae18dcfa7a586`.

### `src/main/java/com/utdmod/research/experiment/CombatExperiment.java`

- Package: `com.utdmod.research.experiment`; types: CombatExperiment.
- Methods/constructors detected: protocolId, initialize, tick, shutdown.
- Imports: com.utdmod.research.player.ResearchPlayerContext.
- Content SHA-256: `13bf19b25e31e6c9c260e94c172c21050b78613d30254fe1d43b994fffee1443`.

### `src/main/java/com/utdmod/research/experiment/ExplorationExperiment.java`

- Package: `com.utdmod.research.experiment`; types: ExplorationExperiment.
- Methods/constructors detected: protocolId, initialize, tick, shutdown.
- Imports: com.utdmod.research.player.ResearchPlayerContext, net.minecraft.util.math.BlockPos.
- Content SHA-256: `460d5bc39dc5d28fd1411604168d7b7f9915c455705d2a47c4a0e3094a6d6148`.

### `src/main/java/com/utdmod/research/experiment/FarmerExperiment.java`

- Package: `com.utdmod.research.experiment`; types: FarmerExperiment.
- Methods/constructors detected: protocolId, initialize, tick, shutdown.
- Imports: com.utdmod.research.player.ResearchPlayerContext, net.minecraft.entity.passive.AnimalEntity.
- Content SHA-256: `301827906fcf853d3590bd61d1c20733df6f89458a828a49cad948644044ba07`.

### `src/main/java/com/utdmod/research/experiment/MiningExperiment.java`

- Package: `com.utdmod.research.experiment`; types: MiningExperiment.
- Methods/constructors detected: MiningExperiment, protocolId, initialize, tick, isFinished, shutdown.
- Imports: com.utdmod.research.player.ResearchPlayerContext, com.utdmod.research.player.ResearchPlayerInventoryManager, net.minecraft.item.Item, net.minecraft.item.Items, net.minecraft.util.math.BlockPos.
- Content SHA-256: `de29e3c98b9a45178f1839f48642be1da519b8a0eb891110c562bf96083055ac`.

### `src/main/java/com/utdmod/research/experiment/PassiveWanderExperiment.java`

- Package: `com.utdmod.research.experiment`; types: PassiveWanderExperiment.
- Methods/constructors detected: protocolId, initialize, tick, shutdown.
- Imports: com.utdmod.research.player.ResearchPlayerContext, net.minecraft.item.Items, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos.
- Content SHA-256: `c37dec0aa9075c80e537d8b4cdfba2ded332317567fcd9c35d059a7567b7facc`.

### `src/main/java/com/utdmod/research/experiment/ResearchExperiment.java`

- Package: `com.utdmod.research.experiment`; types: ResearchExperiment.
- Methods/constructors detected: none detected.
- Imports: com.utdmod.research.player.ResearchPlayerContext.
- Content SHA-256: `34b517d70b9e558c380ac50d7aae0784141f71dcb775c99ba214de3005b5d39b`.

### `src/main/java/com/utdmod/research/experiment/ResearchExperimentConfig.java`

- Package: `com.utdmod.research.experiment`; types: ResearchExperimentConfig.
- Methods/constructors detected: ResearchExperimentConfig, fromSnapshot.
- Imports: com.utdmod.research.player.ResearchPlayerSnapshot, net.minecraft.util.math.BlockPos.
- Content SHA-256: `3cabc6f67ed29feff010b8fc934158b2ad8352bbde0baef15183e4cfc168dda4`.

### `src/main/java/com/utdmod/research/experiment/ResearchExperimentLibrary.java`

- Package: `com.utdmod.research.experiment`; types: ResearchExperimentLibrary.
- Methods/constructors detected: ResearchExperimentLibrary, create, count, withinRadiusChunks.
- Imports: com.utdmod.research.player.ResearchPlayerContext, com.utdmod.research.player.ResearchPlayerInventoryManager, net.minecraft.item.Items, net.minecraft.util.math.BlockPos.
- Content SHA-256: `765a0ce219dbca54a094ef9adb4327ccfbdb0e7f6418821b539aaf6535216a23`.

### `src/main/java/com/utdmod/research/experiment/ResearchExperimentManager.java`

- Package: `com.utdmod.research.experiment`; types: ResearchExperimentManager.
- Methods/constructors detected: ResearchExperimentManager, applyFieldEnabled, applyCouplingPreset, reserveClientAgent, spawnAgent, assignExperiment, stopAgent, anyAgentRunning, findAgent, status.
- Imports: com.utdmod.config.UTDConfig, com.utdmod.research.PerturbationType, com.utdmod.research.ResearchConfig, com.utdmod.research.agent.ResearchClientAgentManager, com.utdmod.research.player.ResearchPlayerEntityFactory, com.utdmod.research.player.ResearchPlayerPersistence, com.utdmod.research.player.ResearchPlayerRegistry, com.utdmod.research.player.ResearchPlayerLogger, com.utdmod.research.player.ResearchPlayerSnapshot, com.utdmod.tension.ParameterSet, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos.
- Content SHA-256: `ad3bc4159316735475cc04cc17c8fb7cc021aac77d55cf2316a747374300b339`.

### `src/main/java/com/utdmod/research/experiment/ResourceTransportExperiment.java`

- Package: `com.utdmod.research.experiment`; types: ResourceTransportExperiment.
- Methods/constructors detected: protocolId, initialize, tick, shutdown.
- Imports: com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.InterpretationService, com.utdmod.research.player.ResearchPlayerContext, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `95dea8de32fb93a640d5239ba1d4d267c432afbd1c5666aa65bc3720aa2e22b3`.

### `src/main/java/com/utdmod/research/experiment/TimedExperiment.java`

- Package: `com.utdmod.research.experiment`; types: TimedExperiment.
- Methods/constructors detected: isFinished.
- Imports: com.utdmod.research.player.ResearchPlayerContext.
- Content SHA-256: `c80c27bea90a89ff113c79b02232411cb018b981df885abcb8a5807583326969`.

### `src/main/java/com/utdmod/research/experiment/TradeExperiment.java`

- Package: `com.utdmod.research.experiment`; types: TradeExperiment.
- Methods/constructors detected: protocolId, initialize, tick, shutdown.
- Imports: com.utdmod.research.player.ResearchPlayerContext, net.minecraft.entity.passive.VillagerEntity, java.util.Comparator.
- Content SHA-256: `dab22507ffd5611e476b29eebc4de6f1e9fa42028584a6f2b0c3ba1ad9094370`.

### `src/main/java/com/utdmod/research/player/DeterministicRandom.java`

- Package: `com.utdmod.research.player`; types: DeterministicRandom.
- Methods/constructors detected: DeterministicRandom, fromSeeds, nextLong, nextInt, nextDouble, getState, setState.
- Imports: none.
- Content SHA-256: `b16574a43a6e494593a7feef653bf617ea316526a0940b9cc8856131542b71e8`.

### `src/main/java/com/utdmod/research/player/ResearchExplorationWaypoints.java`

- Package: `com.utdmod.research.player`; types: ResearchExplorationWaypoints.
- Methods/constructors detected: ResearchExplorationWaypoints, nextWaypoint, reset.
- Imports: net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos.
- Content SHA-256: `5f3670779ed10ee444a64a1f6ccce84eaa6172c62be00dcbf6875fb0d53fb4ed`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerCombat.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerCombat.
- Methods/constructors detected: ResearchPlayerCombat, tickCombat.
- Imports: com.utdmod.research.agent.ResearchAgentController, net.minecraft.entity.mob.HostileEntity, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.Hand.
- Content SHA-256: `29e29b88348e7a3de14b8be0661fa2b4962a57a032a5feeddd1fa753595064a4`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerContext.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerContext.
- Methods/constructors detected: ResearchPlayerContext, syncRng.
- Imports: com.utdmod.research.agent.RemoteResearchController, com.utdmod.research.agent.ResearchAgentController, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos.
- Content SHA-256: `8e247ed58f5e5ea07e8f717c2a3d01fe162aa2df4257ff3b51d20e90a91818bc`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerController.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerController.
- Methods/constructors detected: ResearchPlayerController, tick, spawn, remove, start, stop, pause, resume, reset, gotoState, setHome, status, getPlayer.
- Imports: com.utdmod.research.experiment.ResearchExperimentConfig, com.utdmod.research.experiment.ResearchExperimentManager, com.utdmod.UTDMod, com.utdmod.research.ResearchConfig, com.utdmod.research.agent.ResearchClientAgentManager, net.minecraft.server.MinecraftServer, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos.
- Content SHA-256: `c99c5bdf5cae0cdf7b406be307278cca6966a036a07724c39f0315a0a98211a3`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerCrafting.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerCrafting.
- Methods/constructors detected: ResearchPlayerCrafting, craftPlanks, craftSticks, craftCraftingTable, craftWoodenPickaxe, craftStonePickaxe, craftFurnace, craftTorches, craftBed, craftIronPickaxe, craftItem.
- Imports: net.minecraft.item.Item, net.minecraft.item.Items, net.minecraft.server.network.ServerPlayerEntity.
- Content SHA-256: `1d9800656d89b917e77f3c09c5fa899e8b8034aac222ebe3b317954254d1201f`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerEntityFactory.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerEntityFactory.
- Methods/constructors detected: ResearchPlayerEntityFactory, defaultSpawn, horizontalDistance.
- Imports: net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.Vec3d.
- Content SHA-256: `a5669277cd5dc533e91a7cb6ca895871ff708e23e272f1b3e2eccab54e382f86`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerFsm.java`

- Package: `com.utdmod.research.player`; types: no, ResearchPlayerFsm.
- Methods/constructors detected: current, mapProtocolToState, tick.
- Imports: com.utdmod.research.experiment.ResearchExperiment, com.utdmod.research.experiment.ResearchExperimentLibrary.
- Content SHA-256: `b084c712d374736b21c71e2833078734e72c3cf083e3c586407d93fd00a7724a`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerInventoryManager.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerInventoryManager.
- Methods/constructors detected: ResearchPlayerInventoryManager, count, countLogs, has, hasPickaxe, hasWoodenPickaxe, hasStonePickaxe, selectBestTool, selectWeapon, equippedToolName, summary, consume, give.
- Imports: net.minecraft.item.Item, net.minecraft.item.ItemStack, net.minecraft.item.Items, net.minecraft.registry.Registries, net.minecraft.server.network.ServerPlayerEntity, java.util.Locale.
- Content SHA-256: `eac798bd1a24ad1a2d68271a7484763b1b2ac517d58d11686cdb6e14abd479a5`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerLogger.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerLogger.
- Methods/constructors detected: ResearchPlayerLogger, setEnabled, initialize, close, log, buildJsonLine, inferGoal, escape.
- Imports: com.utdmod.UTDMod, com.utdmod.interpretation.ChunkInterpretation, com.utdmod.interpretation.InterpretationService, com.utdmod.interpretation.SubstrateSemantics, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, java.io.BufferedWriter, java.io.IOException, java.nio.charset.StandardCharsets, java.nio.file.Files, java.nio.file.Path, java.nio.file.StandardOpenOption, java.time.Instant.
- Content SHA-256: `54ccde756b99ecdbac7e1079a374af6e60828466b7973abd1d08896c5badf4aa`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerPersistence.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerPersistence.
- Methods/constructors detected: get, ResearchPlayerPersistence, snapshot, saveSnapshot, writeNbt, fromNbt, writeBlockPos, readBlockPos.
- Imports: net.minecraft.nbt.NbtCompound, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.world.PersistentState, net.minecraft.world.PersistentStateManager.
- Content SHA-256: `414d8f8f6e95a8737bd3783d95abbf478f99551f18670a7542db72a2b2cf81bb`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerRegistry.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerRegistry.
- Methods/constructors detected: ResearchPlayerRegistry, register, unregister, get, getAgentId, getAll, clear.
- Imports: net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, java.util.ArrayList, java.util.Collections, java.util.List, java.util.Map, java.util.UUID, java.util.concurrent.ConcurrentHashMap.
- Content SHA-256: `3589a226eaec8f69a54fb75c0d5b5291dd41397bfff2076477bae7ed175066b6`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerSnapshot.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerSnapshot.
- Methods/constructors detected: none detected.
- Imports: net.minecraft.util.math.BlockPos.
- Content SHA-256: `efcc211d45a63aadaffb6ee2e89ebbd9add13844e639362d2735b7e494806ac3`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerState.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerState.
- Methods/constructors detected: parse.
- Imports: java.util.Locale.
- Content SHA-256: `b14feffeb48b18fb2d4fa21024282b8c360660919acc95b7b0cdd5e16bf45b74`.

### `src/main/java/com/utdmod/research/player/ResearchPlayerVision.java`

- Package: `com.utdmod.research.player`; types: ResearchPlayerVision.
- Methods/constructors detected: ResearchPlayerVision, findNearestLog, findNearestStone, findNearestCoal, findNearestIron, findNearestWater, findNearestCraftingTable, findNearestBed, findNearestFurnace, findNearestHostile, findNearestPassiveFood, findSurfaceAt, isLog, findNearestMatching.
- Imports: net.minecraft.block.Block, net.minecraft.block.BlockState, net.minecraft.block.Blocks, net.minecraft.entity.Entity, net.minecraft.entity.mob.HostileEntity, net.minecraft.entity.passive.AnimalEntity, net.minecraft.registry.tag.BlockTags, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.Box, java.util.ArrayList, java.util.Comparator, java.util.List.
- Content SHA-256: `2e9f2057a533e5def9fc408e1f51194010535e60f6ca3531d94df3f763fa4798`.

### `src/main/java/com/utdmod/research/player/baritone/BaritoneBuildingAdapter.java`

- Package: `com.utdmod.research.player.baritone`; types: BaritoneBuildingAdapter, ShelterSchematic.
- Methods/constructors detected: BaritoneBuildingAdapter, setShelterOrigin, tickBuildStep, isComplete, stop, tickServerBuildStep, placeInterior, buildPlan, placeBlock, findItemSlot, resolveBaritone, ShelterSchematic, desiredState.
- Imports: baritone.api.BaritoneAPI, baritone.api.IBaritone, baritone.api.process.IBuilderProcess, baritone.api.schematic.AbstractSchematic, baritone.api.schematic.ISchematic, com.utdmod.research.player.ResearchPlayerSnapshot, net.minecraft.block.BlockState, net.minecraft.block.Blocks, net.minecraft.item.ItemStack, net.minecraft.item.Items, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.ActionResult, net.minecraft.util.Hand, net.minecraft.util.hit.BlockHitResult, net.minecraft.util.math.BlockPos, net.minecraft.util.math.Direction, net.minecraft.util.math.Vec3d; ….
- Content SHA-256: `24f35db00acedb2e42e39f67defb98697aa2a94f9e648d76914c0b22a272f5ec`.

### `src/main/java/com/utdmod/research/player/baritone/BaritoneExplorationAdapter.java`

- Package: `com.utdmod.research.player.baritone`; types: BaritoneExplorationAdapter.
- Methods/constructors detected: BaritoneExplorationAdapter, explore, nextWaypoint, reset, isActive, stop, resolveBaritone.
- Imports: baritone.api.BaritoneAPI, baritone.api.IBaritone, baritone.api.process.IExploreProcess, com.utdmod.research.player.ResearchPlayerSnapshot, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos.
- Content SHA-256: `14a691103b592c4bcd7ea55e1233e9a2482511f20e66f8ee3d0afdfe4f8a01b4`.

### `src/main/java/com/utdmod/research/player/baritone/BaritoneMiningAdapter.java`

- Package: `com.utdmod.research.player.baritone`; types: BaritoneMiningAdapter.
- Methods/constructors detected: BaritoneMiningAdapter, mineBlocks, mineByName, startServerBreak, tickServerBreak, isBreaking, isBaritoneMining, stop, coalBlocks, ironBlocks, resolveBaritone.
- Imports: baritone.api.BaritoneAPI, baritone.api.IBaritone, baritone.api.process.IMineProcess, com.utdmod.research.player.ResearchPlayerInventoryManager, net.minecraft.block.Block, net.minecraft.block.Blocks, net.minecraft.network.packet.c2s.play.PlayerActionC2SPacket, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.Direction.
- Content SHA-256: `d7bd2366b3bae241c2a2c0165e58547ac65d225822984d39561eddf6ffdda7c2`.

### `src/main/java/com/utdmod/research/player/baritone/BaritoneNavigationAdapter.java`

- Package: `com.utdmod.research.player.baritone`; types: BaritoneNavigationAdapter.
- Methods/constructors detected: BaritoneNavigationAdapter, setTarget, getTarget, tick, isAtTarget, face, faceDirection, stop, isActive, tickServerNavigation, resolveBaritone.
- Imports: baritone.api.BaritoneAPI, baritone.api.IBaritone, baritone.api.pathing.goals.GoalBlock, baritone.api.process.ICustomGoalProcess, com.utdmod.research.player.ResearchPlayerEntityFactory, net.minecraft.entity.MovementType, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.Direction, net.minecraft.util.math.MathHelper, net.minecraft.util.math.Vec3d.
- Content SHA-256: `f0550c593eec1020188c5252840ebfc55dceb7feb47cc9ac37cc91b94241508c`.

### `src/main/java/com/utdmod/research/player/baritone/BaritoneResearchController.java`

- Package: `com.utdmod.research.player.baritone`; types: in, BaritoneResearchController.
- Methods/constructors detected: BaritoneResearchController, goTo, setTarget, getTarget, tick, isAtTarget, face, mine, mineByName, startServerMining, isMining, stopMining, explore, nextExplorationWaypoint, resetExploration, isExploring, setShelterOrigin, tickBuildStep, isBuildComplete, stop.
- Imports: com.utdmod.research.player.ResearchPlayerInventoryManager, com.utdmod.research.player.ResearchPlayerSnapshot, net.minecraft.block.Block, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos.
- Content SHA-256: `a04526c4b99e0dc3cc9375a55266e67fb52a5ae9e2e64723a665a1f154fe7c70`.

### `src/main/java/com/utdmod/ritual/RitualHandler.java`

- Package: `com.utdmod.ritual`; types: RitualHandler.
- Methods/constructors detected: performRitual, performWardingRitual, performStormCalmingRitual, canPerformRitual.
- Imports: com.utdmod.core.TensionActivityLedger, com.utdmod.core.TensionManager, net.minecraft.server.world.ServerWorld, net.minecraft.entity.player.PlayerEntity, net.minecraft.text.Text.
- Content SHA-256: `f96f1f3a7d73c063c8cd1919c79e8544ea17b10014d79a034e79bd61a2096bbb`.

### `src/main/java/com/utdmod/signals/BiomeTensionEffects.java`

- Package: `com.utdmod.signals`; types: BiomeTensionEffects.
- Methods/constructors detected: apply, onClientTick.
- Imports: none.
- Content SHA-256: `8ab4f08d7820dc37ed896b4fba69c91e60b4ce9cac9d2369352660fcf459761a`.

### `src/main/java/com/utdmod/signals/NoiseSignal.java`

- Package: `com.utdmod.signals`; types: NoiseSignal.
- Methods/constructors detected: compute.
- Imports: com.utdmod.util.RandomNoise.
- Content SHA-256: `9ed788497bc0cb95e9768fa7b71c62f407755b7c406ec6cf20b7b265ca36164e`.

### `src/main/java/com/utdmod/signals/PlayerStateIntegrator.java`

- Package: `com.utdmod.signals`; types: PlayerStateIntegrator.
- Methods/constructors detected: PlayerStateIntegrator, integrate, onServerPlayerTick.
- Imports: com.utdmod.core.TensionTraceClock, com.utdmod.tick.TensionLogger, com.utdmod.tension.ChunkTensionManager, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.util.math.ChunkPos, java.util.HashMap, java.util.Map, java.util.UUID.
- Content SHA-256: `7ab00177b92d82e3566e87de3f9a08818de7a9e9faa2915e3a643e52f2d6df28`.

### `src/main/java/com/utdmod/signals/SignalSmoother.java`

- Package: `com.utdmod.signals`; types: SignalSmoother.
- Methods/constructors detected: push.
- Imports: none.
- Content SHA-256: `e189fad440e483638db33326595dbf2830a106858cdd6e2c65f80fdb8a84a747`.

### `src/main/java/com/utdmod/signals/SmallSignal.java`

- Package: `com.utdmod.signals`; types: SmallSignal.
- Methods/constructors detected: update, getEffect.
- Imports: none.
- Content SHA-256: `62d4cd841ba1b48fca2cd738cfa7e43287a8e931753785b64b34bbf69646ced5`.

### `src/main/java/com/utdmod/signals/TensionHUD.java`

- Package: `com.utdmod.signals`; types: TensionHUD.
- Methods/constructors detected: render.
- Imports: none.
- Content SHA-256: `16d39201033ef3bab29b3ac0c397ec607e2d8ef84ee3e64333f7a5b9c6e88165`.

### `src/main/java/com/utdmod/sound/UTDSoundManager.java`

- Package: `com.utdmod.sound`; types: UTDSoundManager.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `0fcef20c75f5dc850271f37fc315cfe8563d0b05a8e048c5907660f467c5cf65`.

### `src/main/java/com/utdmod/spec/DesignRules.java`

- Package: `com.utdmod.spec`; types: DesignRules.
- Methods/constructors detected: DesignRules.
- Imports: none.
- Content SHA-256: `ec16c735271583d1b7ec20c45abe7dd86b7f798da172922a4ce2ad5d3827c2a2`.

### `src/main/java/com/utdmod/storm/StormManager.java`

- Package: `com.utdmod.storm`; types: StormManager.
- Methods/constructors detected: StormManager, selectStormRegion, computeReadiness, lightningChance, tick, logStormStart, strikeLightning, triggerRitualStorm, calmStorm.
- Imports: com.utdmod.core.Region, com.utdmod.core.RegionManager, com.utdmod.core.RegionState, com.utdmod.core.TensionManager, com.utdmod.core.TensionTraceClock, com.utdmod.diag.DiagnosticLogs, com.utdmod.ritual.RitualHandler, com.utdmod.tension.TensionThresholds, com.utdmod.tension.ChunkTensionData, net.minecraft.entity.EntityType, net.minecraft.entity.LightningEntity, net.minecraft.entity.player.PlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.text.Text, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, net.minecraft.util.math.Vec3d, net.minecraft.world.World; ….
- Content SHA-256: `6c5c54144df2aace395ddcbdc72a937941e18ab36f8e09b538607e7ea0f1dc75`.

### `src/main/java/com/utdmod/tension/AspectType.java`

- Package: `com.utdmod.tension`; types: AspectType.
- Methods/constructors detected: AspectType, fromId.
- Imports: none.
- Content SHA-256: `f515aca2919f68a9314385d40c2af47489badf244242c167f26f61b8a9d22feb`.

### `src/main/java/com/utdmod/tension/ChunkTensionData.java`

- Package: `com.utdmod.tension`; types: ChunkTensionData, ChunkState, of, substrate, cannot, values, without, must.
- Methods/constructors detected: getServerState, getActiveChunkPositions, getOrCreateSubstrateState, getSubstrateState, getSubstrateStatesView, getLastAccessMs, getQuarantinedChunkCount, getLocalTension, getRecentMiningRate, setRecentMiningRate, isStormActive, setStormActive, getChunkState, updateChunkClassification, addInstantaneousImpulse, addTraversalExposure, addTraversalExposureSegment, addChunkBoundaryCuts, addTraversalExposureToChunk, getTraversalExposure.
- Imports: com.utdmod.config.UTDConfig, com.utdmod.core.TensionManager, com.utdmod.core.TensionTraceClock, com.utdmod.core.TensionTraceLogger, com.utdmod.coupling.EndogenousCoupling, com.utdmod.coupling.EndogenousSource, com.utdmod.diag.DiagnosticLogs, com.utdmod.experiment.ExperimentLogger, com.utdmod.experiment.ExperimentTelemetry, com.utdmod.replay.SemanticFieldSnapshot, com.utdmod.replay.SemanticTelemetry, net.minecraft.nbt.NbtCompound, net.minecraft.nbt.NbtElement, net.minecraft.nbt.NbtList, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.BlockPos, net.minecraft.util.math.ChunkPos, net.minecraft.world.PersistentState; ….
- Content SHA-256: `bbe7648cc3e61ac94d23eff52520d5b7008b0fc6b7b33b4a01ff9f37d8bb1efc`.

### `src/main/java/com/utdmod/tension/ChunkTensionManager.java`

- Package: `com.utdmod.tension`; types: ChunkTensionManager, containing, containing, AppliedImpulse.
- Methods/constructors detected: ChunkTensionManager, getLocalTension, getChunkState, getOrCreateSubstrateState, addMiningTension, addForestryTension, addDeforestationTension, addSlaughterTension, AppliedImpulse, pruneInactive.
- Imports: com.utdmod.core.TensionActivityLedger, com.utdmod.tension.ChunkTensionData.ChunkState, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `21a9a4a82e58e566676ee5e6309135814f1e15b14a45637fa0c351f7f29963a9`.

### `src/main/java/com/utdmod/tension/CouplingMatrix.java`

- Package: `com.utdmod.tension`; types: CouplingMatrix.
- Methods/constructors detected: CouplingMatrix, set, get, applyToState, toString.
- Imports: none.
- Content SHA-256: `e68ed2448ffee176dab4450da8f27e7e8bdf61ff8f54ee3805563839f934a59c`.

### `src/main/java/com/utdmod/tension/FieldAttribution.java`

- Package: `com.utdmod.tension`; types: FieldAttribution.
- Methods/constructors detected: reset, set, get, sum, endogenous.
- Imports: none.
- Content SHA-256: `9e27b19a8a0e6b1c891365939dd8434329c215aadbd680a5251996bb1e95f2cd`.

### `src/main/java/com/utdmod/tension/FieldDerivative.java`

- Package: `com.utdmod.tension`; types: FieldDerivative.
- Methods/constructors detected: FieldDerivative, computeUnified, computeFieldOrganization, computeFieldErosion, computeMemoryFormation, computeMemoryDecayRate, clamp, toString.
- Imports: com.utdmod.coupling.EndogenousCoupling, com.utdmod.coupling.EndogenousSource.
- Content SHA-256: `96d6bfbbe4c2c4d9ccde7bce4b4d6abb278c27c7b589b934f7860521d36eda70`.

### `src/main/java/com/utdmod/tension/FieldStepContext.java`

- Package: `com.utdmod.tension`; types: FieldStepContext.
- Methods/constructors detected: FieldStepContext, unqualified, fullyQualified, withImpulse, withExposures, withRegionalBaseline, withAspectExposure, clamp01.
- Imports: none.
- Content SHA-256: `3da73b5ed3f7c253b5bd40ddbc3fd6895faf6f228b91b6fe0b466de46d6a41dd`.

### `src/main/java/com/utdmod/tension/HarnessFieldMetrics.java`

- Package: `com.utdmod.tension`; types: exists, HarnessFieldMetrics.
- Methods/constructors detected: HarnessFieldMetrics, organization, erosion, diffusion.
- Imports: none.
- Content SHA-256: `f2d58f742ff3d656df3bde520255038bb75c41a43446a58ab587e751abb314e5`.

### `src/main/java/com/utdmod/tension/ModalParams.java`

- Package: `com.utdmod.tension`; types: ModalParams.
- Methods/constructors detected: ModalParams, getConfigDecayRate, decayRate, exposureTauSeconds.
- Imports: com.utdmod.config.UTDConfig.
- Content SHA-256: `085e9f78f151ab351f3de6aeb4dde972e061ba581a82bb17e4fe5db64298cc68`.

### `src/main/java/com/utdmod/tension/ModalState.java`

- Package: `com.utdmod.tension`; types: ModalState.
- Methods/constructors detected: ModalState, addInput, integrateStep, getIntensity, getInputAccum, getExposure, meanExposure, meanIntensity, setIntensity, setInputAccum, setExposure, snapshotCopy, toNbt, fromNbt, readAspectDouble, clamp01, finiteOrZero.
- Imports: net.minecraft.nbt.NbtCompound.
- Content SHA-256: `a556132f5fa47f799e1b51702321461ec15296f5767569a1a9477890e6255c05`.

### `src/main/java/com/utdmod/tension/ParameterSet.java`

- Package: `com.utdmod.tension`; types: ParameterSet.
- Methods/constructors detected: ParameterSet, initializeDefaultCouplingMatrix, copyUnifiedDynamicsFrom, copy, runtime, resetRuntimeCache, applyConfigOverrides, describe.
- Imports: com.utdmod.config.UTDConfig, java.util.ArrayList, java.util.List.
- Content SHA-256: `e63565009d4010c10262d40e81deb4adf9bda39d93b480929e4236dc25d0dc39`.

### `src/main/java/com/utdmod/tension/RegionalBaseline.java`

- Package: `com.utdmod.tension`; types: RegionalBaseline, AspectHistoryLookup.
- Methods/constructors detected: RegionalBaseline, persistentContribution, meanPersistent, mooreNeighborhoodTarget.
- Imports: net.minecraft.util.math.ChunkPos.
- Content SHA-256: `351a794b631a320f943e6c6546dbcf00b0a2bb0c8c6a69089524755e7f506ea7`.

### `src/main/java/com/utdmod/tension/SpatialStencil.java`

- Package: `com.utdmod.tension`; types: SpatialStencil.
- Methods/constructors detected: SpatialStencil, zero, fromChunkNeighbors, toString.
- Imports: net.minecraft.util.math.ChunkPos, java.util.Map.
- Content SHA-256: `0c4215e094377204e0eaa353bfc81981e1ae335052187bb7d2ba58e33edbf6fa`.

### `src/main/java/com/utdmod/tension/SpatialTrafficLedger.java`

- Package: `com.utdmod.tension`; types: is, SpatialTrafficLedger.
- Methods/constructors detected: cellIndexAt, cellGridX, cellGridZ, addSegment, decay, getExposure, getAxisX, getAxisZ, getDurableWear, raiseDurableWear, maxExposure, hasWearableCells, isEmpty, nextSampleCursor, getSampleCursor, toNbt, fromNbt.
- Imports: net.minecraft.nbt.NbtCompound, net.minecraft.nbt.NbtElement, net.minecraft.nbt.NbtList.
- Content SHA-256: `d2012e0246c401e827daf330d2f8ffc8ca5c6cae0e6730952b5500e45fed3af8`.

### `src/main/java/com/utdmod/tension/SubstrateObservationModel.java`

- Package: `com.utdmod.tension`; types: SubstrateObservationModel.
- Methods/constructors detected: SubstrateObservationModel, computeLocalTension, computeReadiness, computePotential, computeDanger.
- Imports: none.
- Content SHA-256: `0f83603c18db0a8d12f2a3dfbbdca9136e69e7406373fbc0c35b5dac29640a87`.

### `src/main/java/com/utdmod/tension/SubstrateState.java`

- Package: `com.utdmod.tension`; types: SubstrateState.
- Methods/constructors detected: SubstrateState, updateFromLocalTension, updateWithTransport, advance, snapshotCopy, integrateCopy, applyUnifiedFieldStep, rampGate, refreshDerivedObservables, restoreFromPersistence, computeLocalTension, computeTransportContribution, computeReadiness, computeDestinationCapacity, computeEvidence, clamp, setBaseline, getActivation, getMemory, getTransport.
- Imports: com.utdmod.coupling.EndogenousSource.
- Content SHA-256: `b0c11dc634651514304c8ffe0c0ca7acb6123f4600a6562ed7723d5c0b7c8c00`.

### `src/main/java/com/utdmod/tension/SubstrateTransport.java`

- Package: `com.utdmod.tension`; types: SubstrateTransport, NeighborLookup, traffic.
- Methods/constructors detected: SubstrateTransport, computeIncoming, computePairwiseNetFlux, computeAbsoluteThroughput, applyLocalIncomingModifiers, accumulateEdgeFlux, computeRawFlux, computeTransportModifier, computeDepthModulation, computeDepthFeedback, computeTransportRadius, sigmoid, clamp.
- Imports: net.minecraft.util.math.ChunkPos, java.util.Map, java.util.function.Function.
- Content SHA-256: `1443c8ee39c62218b5d66ca9d93e4800e7df8e303a141e4020ae72357d7e35bd`.

### `src/main/java/com/utdmod/tension/TensionThresholds.java`

- Package: `com.utdmod.tension`; types: TensionThresholds.
- Methods/constructors detected: TensionThresholds, areChunkThresholdsValid.
- Imports: none.
- Content SHA-256: `7ef960313127469a0d019835ecd239982455d31495e22a9b29815116fa557cd1`.

### `src/main/java/com/utdmod/tick/CompositeTickHandler.java`

- Package: `com.utdmod.tick`; types: CompositeTickHandler.
- Methods/constructors detected: register.
- Imports: net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents.
- Content SHA-256: `8cb6f49b910cc9840f1f11f4b0566a322d71b9154e58aea7cc4d66a5ac8ef031`.

### `src/main/java/com/utdmod/tick/OptimizedTickHandler.java`

- Package: `com.utdmod.tick`; types: OptimizedTickHandler.
- Methods/constructors detected: register.
- Imports: net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents.
- Content SHA-256: `54b9786f60474c1e8952d36b726d39eade1766e816a4951ae5fb612fcff8df9e`.

### `src/main/java/com/utdmod/tick/TensionLogger.java`

- Package: `com.utdmod.tick`; types: TensionLogger.
- Methods/constructors detected: log, traceWithGlobals.
- Imports: com.utdmod.core.TensionEvent, com.utdmod.core.TensionManager, com.utdmod.core.TensionTraceLogger, com.utdmod.diag.DiagnosticLogs, com.utdmod.tension.ChunkTensionData, com.utdmod.tension.ChunkTensionManager, net.minecraft.server.network.ServerPlayerEntity, net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos.
- Content SHA-256: `9c0dc5eb570651622fa32241d45d6411b1096d1734f8dcf852bbe2f7ebfa676d`.

### `src/main/java/com/utdmod/tick/TickLogger.java`

- Package: `com.utdmod.tick`; types: TickLogger.
- Methods/constructors detected: none detected.
- Imports: none.
- Content SHA-256: `ef4b5bd045bc409bbf1f57687ac340512193786fd9cbd6b0c5e75d0e28bceeb6`.

### `src/main/java/com/utdmod/util/MathTools.java`

- Package: `com.utdmod.util`; types: MathTools.
- Methods/constructors detected: clamp.
- Imports: none.
- Content SHA-256: `c6e3f54217908b954771b525a5fc514d0ade7a715b0207a9bd935e15d0c2ef01`.

### `src/main/java/com/utdmod/util/RandomNoise.java`

- Package: `com.utdmod.util`; types: is, RandomNoise.
- Methods/constructors detected: RandomNoise, next.
- Imports: java.util.Random.
- Content SHA-256: `41ab0f965818ef04494dbaf0e9721685c7c7efff200a70b377b4ad331f25dcf0`.

### `src/main/java/com/utdmod/validation/AutoMiningValidator.java`

- Package: `com.utdmod.validation`; types: AutoMiningValidator.
- Methods/constructors detected: AutoMiningValidator, register, runValidation.
- Imports: com.utdmod.experiment.harness.ServerSideMiningRunner, com.utdmod.experiment.harness.HarnessInterventionOutcome, net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents, net.minecraft.server.MinecraftServer, net.minecraft.server.world.ServerWorld, net.minecraft.text.Text, net.minecraft.util.math.ChunkPos, org.slf4j.Logger, org.slf4j.LoggerFactory.
- Content SHA-256: `aabfad2141bf3a9044227bd3dcd7b8e8538781d6494c31f722975b635995cf67`.


## Additional section-level review

- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/client/UTDModClient.java`
- `src/main/java/com/utdmod/client/UTDModClientInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalInitializer.java`
- `src/main/java/com/utdmod/environment/EnvironmentalScheduler.java`
- `src/main/java/com/utdmod/field/GrassWearActuator.java`
- `src/main/java/com/utdmod/field/ParticleVisualActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/field/SettlementStructureActuator.java`
- `src/main/java/com/utdmod/field/VillageActuator.java`
- `src/main/java/com/utdmod/interpretation/WorldPresentationState.java`
- `src/main/java/com/utdmod/network/PresentationSyncPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java`
- `src/main/java/com/utdmod/UTDMod.java`
- `src/main/java/com/utdmod/api/SubstrateEvent.java`
- `src/main/java/com/utdmod/api/SubstrateEventSink.java`
- `src/main/java/com/utdmod/api/SubstrateEventValidator.java`
- `src/main/java/com/utdmod/api/UTDEnvironmentApi.java`
- `src/main/java/com/utdmod/config/UTDConfig.java`
- `src/main/java/com/utdmod/core/RegionManager.java`
- `src/main/java/com/utdmod/core/RegionPersistentState.java`
- `src/main/java/com/utdmod/core/TensionServerTick.java`
- `src/main/java/com/utdmod/coupling/EndogenousCoupling.java`
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`
- `src/main/java/com/utdmod/ecology/SpatialEcologyTransport.java`
- `src/main/java/com/utdmod/ecology/TensionSpawnEcology.java`
- `src/main/java/com/utdmod/event/TensionEvents.java`
- `src/main/java/com/utdmod/field/FieldActuatorRegistry.java`
- `src/main/java/com/utdmod/field/MobBehaviorActuator.java`
- `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`
- `src/main/java/com/utdmod/interpretation/InterpretationService.java`
- `src/main/java/com/utdmod/interpretation/ModalInterpretationEngine.java`
- `src/main/java/com/utdmod/interpretation/ModalSemantics.java`
- `src/main/java/com/utdmod/network/TensionSyncPacket.java`
- `src/main/java/com/utdmod/research/AspectContributionTable.java`
- `src/main/java/com/utdmod/research/PerturbationType.java`
- `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java`
- `src/main/java/com/utdmod/tension/AspectType.java`
- `src/main/java/com/utdmod/tension/ChunkTensionData.java`
- `src/main/java/com/utdmod/tension/CouplingMatrix.java`
- `src/main/java/com/utdmod/tension/FieldDerivative.java`
- `src/main/java/com/utdmod/tension/ModalParams.java`
- `src/main/java/com/utdmod/tension/ModalState.java`
- `src/main/java/com/utdmod/tension/ParameterSet.java`
- `src/main/java/com/utdmod/tension/SubstrateState.java`
