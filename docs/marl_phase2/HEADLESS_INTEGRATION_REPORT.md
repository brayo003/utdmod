# Headless Causal Integration Report

## Scope
Headless causal integration is demonstrated in
`src/test/java/com/utdmod/marl/phase2/Phase2CausalIntegrationTest.java` (one comprehensive
JUnit test, part of the 10 Phase 2 Java tests). It uses the **real** Java substrate
integration/publication path (`ChunkTensionData`, `ZombieSubstrateContributionService`,
`integrateAllSubstrateStates`, `MinecraftObservationAdapter`) and the new bundled Phase 2
policy (`Phase2PolicyModel.loadBundled()` -> `Phase2MlpSkeletonPolicy`). No Minecraft
client/server/world is launched; world/state objects are headless/minimally bootstrapped.

## Causal chain verified
1. **Zombie contribution -> real Java substrate**: two fresh `ChunkTensionData` harnesses at
   tick 1. Disabled control: `ZombieSubstrateContributionConfig.setEnabled(false)`,
   `ZombieSubstrateContributionService.applyCounts(data, Map.of(chunk, 8), 1L)` contributes 0
   chunks. Enabled: contributes 1 chunk, then both call real
   `integrateAllSubstrateStates(world, List.of(center))`.
2. **Real publish -> adapter**: `Phase2ObservationAdapter.sample(...)` reads published state.
   After zombie contribution, the published chunk activation rises (bounded `< 0.05`), the
   published epoch increments (`>= 1`), and only the substrate slice differs; combat indices
   0..17 and presence 50..54 are identical between disabled and enabled controls.
3. **New real policy, not fixture/Stage 5E**: bundled model loads and passes Phase 2
   compatibility. The test searches a deterministic combat grid + seeded random combat states
   to find states where the real trained policy's requested action differs between disabled
   and enabled real-substrate observations, and where masking the substrate slice also changes
   a real requested action. Assertions require both changes to exist.
4. **Controller validate/execute/reject**: on a causally sensitive state, `decidePhase2(...)`
   returns the same requested action as the policy, with `requestedAction` equal to the
   causal difference, policy id starting `phase2_B_seed2001` and containing model version
   `phase2-v1`, full 55-D schema, and matching published epoch. A FIRE-requesting context is
   found where the policy requests FIRE; controller returns `APPLIED`/`ACTION_ALLOWED`.
   Telemetry records execution success and a fail-closed null executor failure separately;
   `VanillaSkeletonActionExecutor.apply(null, FIRE, null)` returns false.
5. **Environment state change -> subsequent observation**: after the applied FIRE, simulated
   post-execution combat state (target health reduced by 0.25, fire cooldown active) is fed
   through the adapter at tick 25; the subsequent observation differs in target health, and
   the controller produces a valid subsequent decision (APPLIED or safe HOLD). At tick 26 the
   controller rejects another FIRE inside cooldown / decision cooldown as safe HOLD fallback.
   This state transition is an explicitly simulated headless update, not a Minecraft arrow
   simulation.
6. **Complete telemetry**: snapshot records >=3 decisions, >=1 applied, >=1 fallback; event
   log includes FIRE requested/effective APPLIED and HOLD FALLBACK with COOLDOWN reason; all
   events carry Phase 2 policy id/version and exact full schema.
7. **Masked/disabled controls**: masked observation (substrate+presence zeroed) is accepted
   by inference with finite value; masked changes some policy actions; disabled zombie
   contribution leaves published activation/features different from enabled. This proves the
   action difference tracks real substrate contribution, not a constant fixture.
8. **Not historical Stage 5E**: `MarlModel.loadBundled()` historical policy still fails
   `PolicyCompatibilityReport.check(...)`; IDs differ; Phase 1 `MinecraftObservationAdapter`
   still emits `utd-minecraft-skeleton-obs-v1`; Phase 1 controller on historical policy returns
   `FALLBACK` with reason `POLICY_INCOMPATIBLE...` (HOLD only). Stage 5E resource/NPZ hashes
   are unchanged (see implementation report).

## Execution evidence
Command: `./gradlew test --tests 'com.utdmod.marl.phase2.*' --offline --console=plain`
Exit: 0; `BUILD SUCCESSFUL`; 3 suites, 10 tests, 0 failures, 0 errors, 0 skipped.

Full build: `./gradlew build --offline --console=plain`
Exit: 0; `BUILD SUCCESSFUL`; 215 suites, 1731 tests, 0 failures, 0 errors, 0 skipped.

## Limits and non-claims
- This is headless Java integration, not live Minecraft gameplay; no Minecraft process was
  launched. Actual in-game entity/target/projectile behavior, real vanilla goal arbitration,
  and world save/load lifecycle were not tested live.
- The causal test proves the real Java substrate contribution can change the real new policy's
  requested action through the adapter/controller and that telemetry/validation/cooldowns
  operate; it does not claim that every trained seed or live state shows substrate-driven
  behavior (evaluation D results are mixed; see `PHASE2_RESULTS.md`).
- No claim of AGI, general combat competence, or live behavioral transfer.
