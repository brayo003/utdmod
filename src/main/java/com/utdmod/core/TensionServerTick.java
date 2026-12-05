package com.utdmod.core;

import com.utdmod.core.ActionBarQueue;
import com.utdmod.diag.DiagnosticLogs;
import com.utdmod.entity.TensionSerpentEntity;
import com.utdmod.entity.TensionWraithEntity;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.experiment.ExperimentTelemetry;
import com.utdmod.field.FieldActuatorRegistry;
import com.utdmod.interpretation.InterpretationService;
import com.utdmod.interpretation.RegionalWeatherCoordinator;
import com.utdmod.interpretation.WorldPresentationState;
import com.utdmod.network.SubstrateOverlayPacket;
import com.utdmod.network.TensionSyncPacket;
import com.utdmod.research.PerturbationType;
import com.utdmod.research.ResearchBotManager;
import com.utdmod.research.ResearchObserver;
import com.utdmod.research.ResearchPerturbationBridge;
import com.utdmod.research.player.ResearchPlayerRegistry;
import com.utdmod.signals.PlayerStateIntegrator;
import com.utdmod.storm.StormManager;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ChunkTensionManager;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.TensionThresholds;
import com.utdmod.tick.TensionLogger;
import com.utdmod.UTDMod;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Server tick pipeline:
 *   player activity → substrate impulse → substrate integration → metric computation → sync
 *
 * The legacy local/global tension ODEs have been removed.
 * Substrate state (activation, memory, field depth, baseline) is the only dynamical field.
 * Local tension, regional tension, and global tension are all derived metrics.
 */
public final class TensionServerTick {

    private static long tickCounter = 0;

    private static final Map<UUID, double[]> lastPlayerPos = new HashMap<>();
    /** Session-scoped discovery ledger: first entry into a chunk by a player. */
    private static final Map<UUID, java.util.Set<Long>> discoveredChunks = new HashMap<>();
    private static final int MAX_DISCOVERED_CHUNKS_PER_PLAYER = 4096;
    /**
     * One-tick displacement above which a position change is treated as a teleport/respawn
     * discontinuity rather than locomotion. Ordinary walking is <0.5 blocks/tick, a sprint jump
     * <1.5, and even elytra cruise stays below 4. A larger jump must not deposit movement
     * exposure or count as exploring the destination chunk.
     */
    static final double TELEPORT_DISCONTINUITY_HORIZONTAL = 4.0;
    static final double TELEPORT_DISCONTINUITY_VERTICAL = 4.0;

    /**
     * Run-1 amendment A-1 (owner-authorized 2026-12-02). Multiplier applied to the
     * MOVEMENT perturbation amounts so locomotion alone can reach
     * {@link com.utdmod.tension.TensionThresholds#CHUNK_REGION_FORMATION_THRESHOLD}.
     *
     * <p>Scope is the MOVEMENT source only. Decay, mining, forestry, thresholds, aspect
     * channels and the S-channel are unchanged. Rationale and equilibrium arithmetic are
     * recorded in {@code analysis/AWE_LIVE_VALIDATION/AMENDMENT_A1_MOVEMENT_GAIN.md}.
     */
    static final double MOVEMENT_IMPULSE_SCALE = 2.0;

    /**
     * Minimum squared per-tick displacement for a tick to count as locomotion.
     *
     * <p>Run-1 amendment A-1 (owner-authorized 2026-12-02). The shipped value was
     * {@code 0.01} (0.1 blocks/tick = 2.0 m/s), which silently discarded slow but real
     * walking such as Baritone pathing through forest undergrowth (~0.6–0.7 m/s). The
     * new floor is {@code 0.0004} (0.02 blocks/tick = 0.4 m/s): real slow locomotion is
     * counted, while stationary jitter is still ignored.
     */
    static final double MOVEMENT_MIN_DISPLACEMENT_SQ = 0.0004;
    private static final Map<String, Double> cumulativeSources = new HashMap<>();
    private static final Map<UUID, Integer> lastKnownRegionByPlayer = new LinkedHashMap<>();
    private static int lastGlobalLevel = 0;

    // --- C4/A7.1: bounded spawn scheduling ---------------------------------------
    /**
     * Maximum eligible candidates evaluated per world per tick by the Wraith spawn trigger.
     * Bounds per-tick work to O(WRAITH_SCAN_BUDGET) instead of O(retained substrate states).
     */
    static final int WRAITH_SCAN_BUDGET = 64;
    /**
     * Cadence at which the eligible-candidate set is rebuilt from the retained substrate view.
     * A7.1: the rebuild itself is now incremental (see {@link #WRAITH_CANDIDATE_SCAN_BUDGET}); this
     * only gates when a new rebuild cycle <em>starts</em>.
     */
    static final int WRAITH_CANDIDATE_REFRESH_TICKS = 400;
    /**
     * A7.1: maximum retained substrate positions inspected per tick while incrementally rebuilding
     * the eligible Wraith candidate set. Bounds the rebuild to O(WRAITH_CANDIDATE_SCAN_BUDGET) per
     * tick instead of a synchronous O(retained) full-state scan every
     * {@link #WRAITH_CANDIDATE_REFRESH_TICKS}.
     */
    static final int WRAITH_CANDIDATE_SCAN_BUDGET = 256;
    /** Cadence at which the Wraith population count is refreshed from live entities. */
    static final int WRAITH_COUNT_REFRESH_TICKS = 20;
    /** Cadence at which live serpent presence is refreshed from live entities. */
    static final int SERPENT_PRESENCE_REFRESH_TICKS = 20;

    /** Per-world rotating scheduler state for the bounded Wraith scan. */
    private static final class WraithSpawnState {
        List<ChunkPos> candidates = List.of();
        int cursor;
        int wraithCount;
        long candidatesRefreshedAt = Long.MIN_VALUE;
        long countRefreshedAt = Long.MIN_VALUE;
        /** In-flight incremental candidate rebuild, or {@code null} when no rebuild is underway. */
        WraithCandidateRebuild rebuild;
    }

    private static final Map<ServerWorld, WraithSpawnState> wraithStates =
        new java.util.IdentityHashMap<>();
    private static boolean serpentPresent = false;
    private static long serpentPresenceRefreshedAt = Long.MIN_VALUE;

    public static long getTickCounter() { return tickCounter; }

    /** Remove a disconnected player's cached position to prevent a false movement impulse on reconnect. */
    public static void clearPlayerPosition(UUID playerId) {
        lastPlayerPos.remove(playerId);
        discoveredChunks.remove(playerId);
    }

    private static void addCumulativeSource(String source, double amount) {
        cumulativeSources.merge(source, amount, Double::sum);
    }

    private static void logCumulativeSources() {
        System.out.println("===== TENSION SOURCE TOTALS =====");
        for (var e : cumulativeSources.entrySet()) {
            System.out.printf("%s -> %.4f%n", e.getKey(), e.getValue());
        }
    }

    private TensionServerTick() {}

    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(TensionServerTick::onEndServerTick);
        // Phase 9.1 (G-09): whole-tick MSPT sampler. Registered after the UTD tick hook so the
        // measured interval includes UTD's own work.
        com.utdmod.diag.TickTimeProfiler.register();
        // PRODUCTION_EPOCH_SLICED_MIGRATION: initialise per-world production schedulers on world
        // load and abort any in-flight epoch on server stop.
        net.fabricmc.fabric.api.event.lifecycle.v1.ServerWorldEvents.LOAD.register((server, world) -> {
            if (world.getRegistryKey().equals(net.minecraft.world.World.OVERWORLD)
                    || world.getRegistryKey().equals(net.minecraft.world.World.NETHER)
                    || world.getRegistryKey().equals(net.minecraft.world.World.END)) {
                ChunkTensionData.getServerState(world).initProductionScheduler(world, 1);
                // FINAL_AWE9_CLOSURE: bounded interpretation scheduler.
                ChunkTensionData data = ChunkTensionData.getServerState(world);
                com.utdmod.interpretation.BehaviorSelector selector =
                    new com.utdmod.interpretation.BehaviorSelector();
                com.utdmod.interpretation.BoundedInterpretationScheduler interpSched =
                    new com.utdmod.interpretation.BoundedInterpretationScheduler(
                        world, data, selector,
                        com.utdmod.interpretation.BoundedInterpretationScheduler.DEFAULT_BUDGET);
                com.utdmod.interpretation.InterpretationService.registerScheduler(world, interpSched);
            }
        });
        net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents.SERVER_STOPPING.register(server -> {
            for (net.minecraft.server.world.ServerWorld sw : server.getWorlds()) {
                com.utdmod.tension.ProductionEpochScheduler sched =
                    ChunkTensionData.getServerState(sw).getProductionScheduler();
                if (sched != null) {
                    sched.abortForShutdown();
                }
                com.utdmod.interpretation.InterpretationService.clearWorld(sw);
            }
        });
    }

    public static void triggerLocalStorm(ChunkPos chunkPos, ServerWorld world) {
        if (UTDMod.LOGGER.isDebugEnabled()) {
            UTDMod.LOGGER.debug("Local storm triggered in chunk {},{} by substrate field state",
                chunkPos.x, chunkPos.z);
        }
        TensionTraceLogger.traceField(
            world.getTime(), "SYSTEM", "LOCAL_STORM_START", "local_storm_activated",
            chunkPos,
            ChunkTensionManager.getLocalTension(world, chunkPos),
            TensionManager.getTension(),
            ChunkTensionManager.getChunkState(world, chunkPos).name(),
            "local_storm_activated"
        );
    }

    private static void onEndServerTick(MinecraftServer server) {
        if (tickCounter == 0) {
            com.utdmod.experiment.ExperimentLogger.ensureInitialized(server);
        }
        tickCounter++;
        TensionTraceClock.setServerTick(tickCounter);
        TensionActivityLedger.reset();
        // A6: start a fresh per-tick work-accounting window. Purely observational — resets counters
        // only; it can never alter subsystem work because the declared aggregate ceiling is the sum
        // of the per-subsystem ceilings (see TickBudget).
        TickBudget.begin(tickCounter);
        long schedulerStartNanos = System.nanoTime();

        // 1. Player activity → substrate impulses
        for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
            trackPlayerMovement(player);
        }
        for (ServerPlayerEntity player : ResearchPlayerRegistry.getAll()) {
            if (server.getPlayerManager().getPlayerList().contains(player)) continue;
            trackPlayerMovement(player);
        }

        // 2. Substrate integration (every 5 ticks)
        if (tickCounter % 5 == 0) {
            tickSubstrate(server);
        }

        // 3. Region refresh (every 20 ticks)
        if (tickCounter % 20 == 0) {
            RegionManager.refresh(server, tickCounter);
        }

        // 4. Global metric recompute from substrate (every tick, cheap)
        TensionManager.recompute(server);

        // 4.5. Wraith spawn trigger (every tick, probabilistic)
        tickWraithSpawns(server);

        // 4.6. Serpent spawn trigger (every tick, probabilistic)
        tickSerpentSpawns(server);

        // 5. Region diagnostics (A7.3: bounded resumable refresh; a new sample is started every
        // 200 ticks and advanced by a bounded number of substrate entries per tick).
        RegionDiagnosticsManager.refresh(server, tickCounter);

        // 6. Player region events (every 20 ticks)
        if (tickCounter % 20 == 0) {
            updatePlayerRegionEvents(server);
        }

        // 6.5. ActionBarQueue drain (every 10 ticks) — re-sends active priority messages
        // (e.g. crystallisation notifications) so they remain visible for their full duration
        // without fading.  The 40-tick HUD step below reads the queue result to avoid
        // overwriting an active message with the tension readout.
        if (tickCounter % 10 == 0) {
            for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
                ActionBarQueue.tick(player, tickCounter);
            }
        }

        // 7. HUD + diagnostics (every 40 ticks)
        if (tickCounter % 40 == 0) {
            for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
                ServerWorld world = player.getServerWorld();
                ChunkPos chunkPos = new ChunkPos(player.getBlockPos());
                SubstrateState ss = ChunkTensionManager.getOrCreateSubstrateState(world, chunkPos);
                double localT = SubstrateObservationModel.computeLocalTension(ss);
                ChunkTensionData.ChunkState state = ChunkTensionManager.getChunkState(world, chunkPos);
                double globalT = TensionManager.getTension();
                String corruptionLevel = TensionManager.getCorruptionLevelName();
                String status = TensionManager.isStormActive() ? "STORM" : "Calm";
                // If a priority message (e.g. crystallisation notification) is active for this
                // player, ActionBarQueue.tick() re-sends it and returns true — suppress the
                // tension readout so the two messages do not fight for the action bar.
                boolean priorityActive = ActionBarQueue.tick(player, tickCounter);
                if (!priorityActive) {
                    player.sendMessage(Text.literal(String.format(
                        "Tension: %.2f (%s) | Global: %.2f (%s) | %s",
                        localT, state, globalT, corruptionLevel, status)), true);
                }
            }
            int newGlobalLevel = (int) Math.min(3, Math.floor(TensionManager.getTension() * 4));
            if (newGlobalLevel != lastGlobalLevel) {
                DiagnosticLogs.globalLevelChanged(lastGlobalLevel, newGlobalLevel);
                lastGlobalLevel = newGlobalLevel;
            }
        }

        // 8. Field summary diagnostics (every 20 ticks)
        if (tickCounter % 20 == 0) {
            var regions = RegionManager.getRegions();
            int regionCount = regions.size();
            int largestSize = regions.stream().mapToInt(Region::getChunkCount).max().orElse(0);
            int totalStorm = regions.stream().mapToInt(Region::getStormChunks).sum();
            int totalFractured = regions.stream().mapToInt(Region::getFracturedChunks).sum();
            double avgMaturity = regions.stream().mapToDouble(Region::getMaturity).average().orElse(0.0);
            double totalContrib = regions.stream().mapToDouble(Region::getContribution).sum();
            DiagnosticLogs.fieldSummary(tickCounter, TensionManager.getTension(),
                regionCount, largestSize, totalStorm, totalFractured, avgMaturity, totalContrib);
        }

        if (tickCounter % 100 == 0) {
            DiagnosticLogs.regionSummary(tickCounter, RegionManager.getRegions());
        }

        // 9. Sync to clients (every 20 ticks)
        if (tickCounter % 20 == 0) {
            TensionSyncPacket.sendToAllPlayers(server, TensionManager.getTension(), TensionManager.isStormActive());
            // Send substrate overlay data to each player
            for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
                SubstrateOverlayPacket.sendToPlayer(player, player.getServerWorld());
            }
        }

        // 10. Storm tick
        for (ServerWorld sw : server.getWorlds()) {
            StormManager.tick(sw);
        }

        // 11. Research / experiment infrastructure
        ResearchBotManager.tick(server, tickCounter);
        ResearchObserver.tick(server, tickCounter);
        ExperimentTelemetry.tick(server, tickCounter);
        com.utdmod.experiment.ExperimentLogger.maybeLogFieldSummary(server, tickCounter);

        // A6: close the per-tick work-accounting window and record the scheduler pass duration.
        TickBudget.recordDuration(System.nanoTime() - schedulerStartNanos);
        TickBudgetDiagnostics.maybeLog(tickCounter);

        if (tickCounter % (20 * 20) == 0) {
            logCumulativeSources();
        }
    }

    /**
     * Substrate integration tick.
     *
     * <p>PRODUCTION_EPOCH_SLICED_MIGRATION: drives the {@link com.utdmod.tension.ProductionEpochScheduler}
     * instead of the synchronous {@code integrateAllSubstrateStates}.
     *
     * <ul>
     *   <li>Every 5 ticks: call {@code onBoundary} to capture candidates + frozen inputs.</li>
     *   <li>Every tick: call {@code runSlice} to process one bounded slice.</li>
     *   <li>When an epoch commits: run interpretation + actuators on the committed candidates.</li>
     * </ul>
     *
     * <p>With divisor=1 (default), every epoch completes on its boundary tick —
     * numerically equivalent to the original synchronous path.
     */
    private static void tickSubstrate(MinecraftServer server) {
        for (ServerWorld sw : server.getWorlds()) {
            ChunkTensionData chunkData = ChunkTensionData.getServerState(sw);
            // World-time retention clock (D-7 fix): monotonic world time, pushed every tick.
            // Downtime does not advance it, so shutdown/restart never consumes the TTL budget.
            chunkData.setWorldTick(sw.getTime());
            com.utdmod.tension.ProductionEpochScheduler scheduler = chunkData.getProductionScheduler();

            // Fallback to synchronous path if scheduler not yet initialised
            // (first few ticks before WORLD_LOAD fires, or test environments).
            if (scheduler == null) {
                tickSubstrateSynchronous(sw, chunkData);
                continue;
            }

            long tick = com.utdmod.core.TensionTraceClock.getServerTick();

            // Every 5 ticks: capture a new logical epoch boundary.
            if (tickCounter % 5 == 0) {
                int candidateCount = scheduler.onBoundary(tick);
                ExperimentLogger.logIntegrationStep(tick, sw, candidateCount);
            }

            // Every tick: run one bounded slice (with divisor=1 this always commits immediately).
            long sliceStart = System.nanoTime();
            boolean committed = scheduler.runSlice(tick);
            TickBudget.recordDuration(System.nanoTime() - sliceStart);

            if (committed) {
                // Epoch committed — start a bounded interpretation job on the committed candidates.
                List<ChunkPos> loadedSubstrateChunks = scheduler.lastCommittedCandidates();
                com.utdmod.interpretation.BoundedInterpretationScheduler interpSched =
                    com.utdmod.interpretation.InterpretationService.getScheduler(sw);
                if (interpSched != null) {
                    // Trigger a new interpretation job from the just-published substrate state.
                    interpSched.onSubstrateCommit(
                        loadedSubstrateChunks,
                        chunkData.getPublishedSubstrateView(),
                        chunkData.getPublishedEpochId(),
                        tick);
                } else {
                    // Fallback: synchronous interpretation (no scheduler registered yet).
                    runInterpretationAndActuators(sw, chunkData, loadedSubstrateChunks, tick);
                }
            }

            // Drive the bounded interpretation scheduler every tick.
            // When it commits, run actuators on the completed snapshot.
            com.utdmod.interpretation.BoundedInterpretationScheduler interpSched =
                com.utdmod.interpretation.InterpretationService.getScheduler(sw);
            if (interpSched != null) {
                boolean interpCommitted = interpSched.runSlice(tick);
                if (interpCommitted) {
                    var interpretations = interpSched.latest();
                    runActuatorsFromSnapshot(sw, chunkData,
                        // Use the last committed candidate list for actuator iteration.
                        scheduler.lastCommittedCandidates(), interpretations, tick);
                }
            }

            // Prune inactive substrate entries (every ~5 min, world-time budget; D-7 fix).
            // Base TTL: 3 in-game days (72,000 world ticks). Guards inside
            // pruneInactiveWorld extend to 12/15/18 in-game days for
            // high-tension / contaminated chunks.
            if (tickCounter % (20 * 60 * 5) == 0) {
                chunkData.pruneInactiveWorld(3L * 24000L);
            }
        }
    }

    /**
     * Synchronous fallback integration path (original behaviour).
     * Used before the production scheduler is initialised (first ticks, test environments).
     * Kept as reference — not the normal production execution path.
     */
    private static void tickSubstrateSynchronous(ServerWorld sw, ChunkTensionData chunkData) {
        // World-time retention clock (D-7 fix) — same as the scheduler path.
        chunkData.setWorldTick(sw.getTime());
        List<ChunkPos> loadedSubstrateChunks = chunkData.collectLoadedIntegrationCandidates(
            (x, z) -> sw.isChunkLoaded(x, z));
        ExperimentLogger.logIntegrationStep(
            com.utdmod.core.TensionTraceClock.getServerTick(), sw, loadedSubstrateChunks.size());
        chunkData.integrateAllSubstrateStates(sw, loadedSubstrateChunks);
        long tick = com.utdmod.core.TensionTraceClock.getServerTick();
        runInterpretationAndActuators(sw, chunkData, loadedSubstrateChunks, tick);

        // Prune inactive substrate entries (every ~5 min, world-time budget; D-7 fix)
        if (tickCounter % (20 * 60 * 5) == 0) {
            chunkData.pruneInactiveWorld(3L * 24000L);
        }
    }

    private static void runInterpretationAndActuators(ServerWorld sw, ChunkTensionData chunkData,
                                                       List<ChunkPos> loadedSubstrateChunks,
                                                       long tick) {
        long interpStart = System.nanoTime();
        var interpretations = InterpretationService.interpretWorld(sw, loadedSubstrateChunks);
        TickBudget.record(TickBudget.Subsystem.INTERPRETATION, loadedSubstrateChunks.size());
        TickBudget.recordDuration(System.nanoTime() - interpStart);

        RegionalWeatherCoordinator.applyWorldWeather(sw, interpretations);
        WorldPresentationState.update(sw, interpretations);

        for (ChunkPos pos : loadedSubstrateChunks) {
            var interpretation = interpretations.get(pos);
            if (interpretation != null) {
                FieldActuatorRegistry.actuateAll(sw, interpretation);
            }

            SubstrateState ss = chunkData.getSubstrateState(pos);
            if (ss != null) {
                double t = SubstrateObservationModel.computeLocalTension(ss);
                updateChunkStateFromMetric(chunkData, pos, t, sw);
            }

            chunkData.tickContaminationMemory(pos, chunkData.getLocalTension(pos), sw.getTime());
        }
    }

    /**
     * Run actuators and per-chunk state updates from a completed interpretation snapshot.
     * Called when the {@link com.utdmod.interpretation.BoundedInterpretationScheduler} commits.
     */
    private static void runActuatorsFromSnapshot(ServerWorld sw, ChunkTensionData chunkData,
                                                  List<ChunkPos> candidates,
                                                  java.util.Map<ChunkPos, com.utdmod.interpretation.ChunkInterpretation> interpretations,
                                                  long tick) {
        RegionalWeatherCoordinator.applyWorldWeather(sw, interpretations);
        WorldPresentationState.update(sw, interpretations);

        for (ChunkPos pos : candidates) {
            var interpretation = interpretations.get(pos);
            if (interpretation != null) {
                FieldActuatorRegistry.actuateAll(sw, interpretation);
            }

            SubstrateState ss = chunkData.getSubstrateState(pos);
            if (ss != null) {
                double t = SubstrateObservationModel.computeLocalTension(ss);
                updateChunkStateFromMetric(chunkData, pos, t, sw);
            }

            chunkData.tickContaminationMemory(pos, chunkData.getLocalTension(pos), sw.getTime());
        }
    }

    /**
     * Drive ChunkState transitions from the derived tension metric T(x).
     * Replaces the legacy ODE-based state transitions.
     */
    private static void updateChunkStateFromMetric(ChunkTensionData chunkData, ChunkPos pos,
                                                    double t, ServerWorld world) {
        // Storm flag on chunk
        boolean stormHere = chunkData.isStormActive(pos);
        if (t > TensionThresholds.STORM_READINESS_THRESHOLD && !stormHere) {
            chunkData.setStormActive(pos, true);
            triggerLocalStorm(pos, world);
        }
        if (t < 0.25) {
            chunkData.setStormActive(pos, false);
        }
        chunkData.updateChunkClassification(pos, t, world);
    }

    private static void updatePlayerRegionEvents(MinecraftServer server) {
        for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
            Region region = RegionManager.getRegionForChunk(
                player.getServerWorld(), new ChunkPos(player.getBlockPos()));
            if (region == null) continue;
            Integer previousRegionId = lastKnownRegionByPlayer.get(player.getUuid());
            if (previousRegionId == null) {
                DiagnosticLogs.playerEnterRegion(player.getName().getString(), region.getIdentityId(), region.getState().name());
            } else if (!previousRegionId.equals(region.getIdentityId())) {
                DiagnosticLogs.playerExitRegion(player.getName().getString(), previousRegionId);
                DiagnosticLogs.playerEnterRegion(player.getName().getString(), region.getIdentityId(), region.getState().name());
            }
            lastKnownRegionByPlayer.put(player.getUuid(), region.getIdentityId());
        }
        lastKnownRegionByPlayer.keySet().removeIf(id -> server.getPlayerManager().getPlayer(id) == null);
    }

    private static void trackPlayerMovement(ServerPlayerEntity player) {
        PlayerStateIntegrator.onServerPlayerTick(player);

        ServerWorld world = player.getServerWorld();
        double[] last = lastPlayerPos.computeIfAbsent(player.getUuid(), ignored -> {
            // Initialize cache to current coordinates on first observation for all game modes
            return new double[] { player.getX(), player.getY(), player.getZ() };
        });
        double cx = player.getX(), cy = player.getY(), cz = player.getZ();

        if (player.isSpectator() || player.isCreative()) {
            last[0] = cx; last[1] = cy; last[2] = cz;
            return;
        }

        ChunkPos chunkPos = new ChunkPos(player.getBlockPos());
        double dx = cx - last[0], dy = cy - last[1], dz = cz - last[2];
        if (isPositionDiscontinuity(dx, dy, dz)) {
            // Teleport/respawn (command, portal, death): update the cache but do not treat the
            // jump as locomotion or as first-hand exploration. Marking the destination chunk as
            // observed prevents the next stationary tick from re-classifying the teleport as a
            // first entry and emitting an EXPLORATION impulse.
            last[0] = cx; last[1] = cy; last[2] = cz;
            markChunkObserved(player.getUuid(), chunkPos);
            return;
        }
        if (dx * dx + dy * dy + dz * dz > MOVEMENT_MIN_DISPLACEMENT_SQ) {
            String moveAction = "walk";
            double amount = 0.0015;
            if (player.isFallFlying())                              { moveAction = "elytra"; amount = 0.0035; }
            else if (player.isSprinting())                          { moveAction = "sprint"; amount = 0.0022; }
            else if (player.isTouchingWater() || player.isSubmergedInWater()) { moveAction = "swim"; amount = 0.002; }
            // Run-1 amendment A-1 (owner-authorized 2026-12-02): locomotion gain x2 so
            // movement alone can establish a region at CHUNK_REGION_FORMATION_THRESHOLD
            // for the S3-B treatment/control precondition. Scope: MOVEMENT source only.
            // See analysis/AWE_LIVE_VALIDATION/AMENDMENT_A1_MOVEMENT_GAIN.md.
            amount *= MOVEMENT_IMPULSE_SCALE;
            if (world.getRegistryKey().equals(World.NETHER))        { moveAction += "_nether"; amount *= 1.25; }

            boolean applied = ResearchPerturbationBridge.applyLocalPerturbation(
                world, chunkPos, player.getBlockPos(), player, PerturbationType.MOVEMENT, moveAction, amount);
            // No fallback: if bridge returns false (suppressed), no substrate mutation occurs
            addCumulativeSource("MOVEMENT", amount);
            TensionActivityLedger.addMovement(amount);

            if (applied) {
                // Separate slow wear ledger: accumulates in block-distance units so repeated
                // passes are visible even when per-tick Activation has fully relaxed. The
                // segment is split at chunk borders so a border tick is not lost.
                ChunkTensionData chunkData = ChunkTensionData.getServerState(world);
                chunkData.addTraversalExposureSegment(last[0], last[2], cx, cz);
                // Spatially distributed ledger: attributes the same segment to the 4x4 cells it
                // actually crosses, so road geometry follows the real route instead of the chunk's
                // dominant axis. Also split at chunk borders (handled inside).
                chunkData.addSpatialTrafficSegment(last[0], last[2], cx, cz);
            }
        }
        recordExploration(player, world, chunkPos);
        last[0] = cx; last[1] = cy; last[2] = cz;
    }

    /**
     * True when a one-tick displacement is too large to be locomotion. Package-private so the
     * discontinuity contract is unit-tested against the production predicate.
     */
    static boolean isPositionDiscontinuity(double dx, double dy, double dz) {
        return Math.hypot(dx, dz) > TELEPORT_DISCONTINUITY_HORIZONTAL
            || Math.abs(dy) > TELEPORT_DISCONTINUITY_VERTICAL;
    }

    /**
     * Session-scoped exploration pathway. A player's first entry into a chunk emits a
     * small EXPLORATION perturbation through the same bridge as every other gameplay
     * source. The ledger is intentionally session-scoped: reconnecting re-discovers the
     * immediate area rather than creating a silent permanent immunity.
     */
    private static void recordExploration(ServerPlayerEntity player, ServerWorld world, ChunkPos chunkPos) {
        java.util.Set<Long> discovered = discoveredChunks.computeIfAbsent(
            player.getUuid(), ignored -> new java.util.HashSet<>());
        long key = chunkPos.toLong();
        if (!discovered.add(key)) {
            return;
        }
        trimDiscoveryLedger(discovered);
        ResearchPerturbationBridge.applyLocalPerturbation(
            world, chunkPos, player.getBlockPos(), player,
            PerturbationType.EXPLORATION, "chunk_discovery", 0.0010);
    }

    /**
     * Record a teleport/respawn destination as already observed without emitting an
     * exploration impulse. Package-private for lifecycle tests.
     */
    static void markChunkObserved(UUID playerId, ChunkPos chunkPos) {
        if (playerId == null || chunkPos == null) return;
        java.util.Set<Long> discovered = discoveredChunks.computeIfAbsent(
            playerId, ignored -> new java.util.HashSet<>());
        discovered.add(chunkPos.toLong());
        trimDiscoveryLedger(discovered);
    }

    /** True when the player's discovery ledger already contains this chunk. */
    static boolean isChunkObserved(UUID playerId, ChunkPos chunkPos) {
        java.util.Set<Long> discovered = discoveredChunks.get(playerId);
        return discovered != null && discovered.contains(chunkPos.toLong());
    }

    private static void trimDiscoveryLedger(java.util.Set<Long> discovered) {
        while (discovered.size() > MAX_DISCOVERED_CHUNKS_PER_PLAYER) {
            java.util.Iterator<Long> it = discovered.iterator();
            if (!it.hasNext()) break;
            it.next();
            it.remove();
        }
    }

    /**
     * Probabilistic wraith spawn trigger.
     *
     * <p>C4/A7.1 bounded schedule: the eligible candidate set (loaded, non-STABLE, non-zero-tension
     * substrate positions) is rebuilt <em>incrementally</em> — a frozen reference list of retained
     * positions is walked under {@link #WRAITH_CANDIDATE_SCAN_BUDGET} per tick — and each tick at
     * most {@link #WRAITH_SCAN_BUDGET} candidates are evaluated through a persisted rotating cursor.
     * The live wraith population is counted at {@link #WRAITH_COUNT_REFRESH_TICKS} cadence rather
     * than every tick. No per-tick full-state or full-entity iteration remains, and the rebuild is
     * no longer a synchronous full scan on a single tick.
     *
     * <p>The previously published candidate list remains in place and keeps being evaluated until
     * the incremental rebuild completes, so candidate visibility is never partial. Eligibility, the
     * spawn-probability shape and the population cap are unchanged. When the eligible set exceeds
     * the per-tick budget the evaluated probability carries the set-to-budget weight so the expected
     * spawn rate is preserved (documented in the C4/A7 reports).
     */
    private static void tickWraithSpawns(MinecraftServer server) {
        for (ServerWorld sw : server.getWorlds()) {
            ChunkTensionData data = ChunkTensionData.getServerState(sw);
            WraithSpawnState st = wraithStates.computeIfAbsent(sw, ignored -> new WraithSpawnState());

            if (st.countRefreshedAt == Long.MIN_VALUE
                    || tickCounter - st.countRefreshedAt >= WRAITH_COUNT_REFRESH_TICKS) {
                st.wraithCount = countWraiths(sw);
                st.countRefreshedAt = tickCounter;
            }

            // A7.1: advance an in-flight bounded candidate rebuild, or start one when due. The
            // previous candidate list stays in place (and keeps being evaluated) until the new one
            // is completed, so no synchronous full-state scan is ever performed on one tick.
            if (st.rebuild != null) {
                TickBudget.record(TickBudget.Subsystem.WRAITH_SPAWNING,
                    st.rebuild.step(WRAITH_CANDIDATE_SCAN_BUDGET));
                if (st.rebuild.isComplete()) {
                    st.candidates = st.rebuild.finish();
                    st.rebuild = null;
                    st.cursor = 0;
                    st.candidatesRefreshedAt = tickCounter;
                }
            } else if (st.candidatesRefreshedAt == Long.MIN_VALUE
                    || tickCounter - st.candidatesRefreshedAt >= WRAITH_CANDIDATE_REFRESH_TICKS) {
                st.rebuild = new WraithCandidateRebuild(data, sw);
            }

            // Cap at 5 wraiths — stop evaluating, but keep advancing the rebuild above.
            if (st.wraithCount >= 5) continue;

            List<ChunkPos> candidates = st.candidates;
            int total = candidates.size();
            if (total == 0) continue;

            // Apply exponential cap penalty
            double capMultiplier = Math.pow(0.5, st.wraithCount);
            // Rate-preserving weight when only a slice of the candidate set is evaluated per tick.
            double sliceWeight = Math.min(8.0,
                total > WRAITH_SCAN_BUDGET ? (double) total / WRAITH_SCAN_BUDGET : 1.0);
            int evaluated = Math.min(WRAITH_SCAN_BUDGET, total);
            // A6: report the candidate-evaluation work for this world.
            TickBudget.record(TickBudget.Subsystem.WRAITH_SPAWNING, evaluated);

            for (int i = 0; i < evaluated; i++) {
                if (st.cursor >= total) st.cursor = 0; // fair wrap across ticks
                ChunkPos pos = candidates.get(st.cursor++);
                if (!sw.isChunkLoaded(pos.x, pos.z)) continue;
                SubstrateState state = data.getSubstrateState(pos);
                if (state == null) continue;
                if (data.getChunkState(pos) == ChunkTensionData.ChunkState.STABLE) continue;

                double t = SubstrateObservationModel.computeLocalTension(state);
                double baseProbability = 0.0002;
                double scaledProbability = baseProbability
                    * (t / TensionThresholds.CHUNK_STRAINED_THRESHOLD)
                    * capMultiplier * sliceWeight;

                if (sw.getRandom().nextFloat() < scaledProbability) {
                    TensionManager.triggerWraithEvent(sw);
                    st.wraithCount++;
                    break; // Only one spawn attempt per world per tick
                }
            }
        }
        if (wraithStates.size() > 8) {
            wraithStates.keySet().removeIf(w -> server.getWorld(w.getRegistryKey()) == null);
        }
    }

    private static int countWraiths(ServerWorld sw) {
        int count = 0;
        for (var entity : sw.iterateEntities()) {
            if (entity instanceof TensionWraithEntity) {
                count++;
            }
        }
        return count;
    }

    /**
     * A7.1: incremental, resumable rebuild of the eligible Wraith candidate set. Walks a frozen
     * reference list of retained substrate positions under a per-step budget; only on completion is
     * the (deterministically ordered) result published. Eligibility, ordering and the
     * load/state/tension filters are identical to the legacy synchronous rebuild.
     */
    private static final class WraithCandidateRebuild {
        private final ChunkTensionData data;
        private final ServerWorld world;
        private final List<ChunkPos> positions;
        private final List<ChunkPos> eligible = new ArrayList<>();
        private int cursor;

        WraithCandidateRebuild(ChunkTensionData data, ServerWorld world) {
            this.data = data;
            this.world = world;
            // One O(N) reference copy per rebuild cycle; per-entry evaluation is budgeted below.
            this.positions = new ArrayList<>(data.getSubstrateStatesView().keySet());
        }

        /** Advances at most {@code budget} positions and returns the number consumed. */
        int step(int budget) {
            int n = 0;
            while (n < budget && cursor < positions.size()) {
                ChunkPos pos = positions.get(cursor++);
                n++;
                if (!world.isChunkLoaded(pos.x, pos.z)) continue;
                if (data.getChunkState(pos) == ChunkTensionData.ChunkState.STABLE) continue;
                SubstrateState state = data.getSubstrateState(pos);
                if (state == null) continue;
                if (SubstrateObservationModel.computeLocalTension(state) <= 0.0) continue;
                eligible.add(pos);
            }
            return n;
        }

        boolean isComplete() {
            return cursor >= positions.size();
        }

        /** Deterministically ordered eligible positions; call only when {@link #isComplete()}. */
        List<ChunkPos> finish() {
            eligible.sort((a, b) -> a.x != b.x ? Integer.compare(a.x, b.x) : Integer.compare(a.z, b.z));
            return eligible;
        }
    }

    /**
     * Probabilistic serpent spawn trigger.
     * Checks global tension and rolls a spawn probability for the overworld.
     *
     * <p>C4 bounded schedule: live serpent presence is refreshed at
     * {@link #SERPENT_PRESENCE_REFRESH_TICKS} cadence instead of a per-tick entity scan over every
     * world. On a successful roll the cached presence is set immediately so a second spawn cannot
     * be attempted before the next refresh.
     */
    private static void tickSerpentSpawns(MinecraftServer server) {
        double globalTension = TensionManager.getTension();

        // Skip if below threshold
        if (globalTension < TensionThresholds.SERPENT_SPAWN_THRESHOLD) return;

        if (serpentPresenceRefreshedAt == Long.MIN_VALUE
                || tickCounter - serpentPresenceRefreshedAt >= SERPENT_PRESENCE_REFRESH_TICKS) {
            serpentPresent = isSerpentPresent(server);
            serpentPresenceRefreshedAt = tickCounter;
            // A6: one presence-scan work unit per refresh pass.
            TickBudget.record(TickBudget.Subsystem.SERPENT_SPAWNING, 1);
        }
        if (serpentPresent) return; // Serpent already exists, skip

        // Roll probability
        double baseProbability = 0.00005;
        double scaledProbability = baseProbability * (globalTension / TensionThresholds.SERPENT_SPAWN_THRESHOLD);

        // Get overworld for spawn
        ServerWorld overworld = server.getWorld(World.OVERWORLD);
        if (overworld != null && overworld.getRandom().nextFloat() < scaledProbability) {
            TensionManager.triggerSerpentEvent(overworld);
            serpentPresent = true;
        }
    }

    private static boolean isSerpentPresent(MinecraftServer server) {
        for (ServerWorld sw : server.getWorlds()) {
            for (var entity : sw.iterateEntities()) {
                if (entity instanceof TensionSerpentEntity) {
                    return true;
                }
            }
        }
        return false;
    }

    private static ChunkTensionData chunkData(ServerWorld world) {
        return ChunkTensionData.getServerState(world);
    }
}
