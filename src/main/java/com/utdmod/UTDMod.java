package com.utdmod;

import com.utdmod.command.ExperimentCommands;
import com.utdmod.command.ResearchBotCommands;
import com.utdmod.command.ResearchCommands;
import com.utdmod.config.UTDConfig;
import com.utdmod.core.RegionManager;
import com.utdmod.core.TensionServerTick;
import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.ecology.TensionSpawnEcology;
import com.utdmod.event.TensionEvents;
import com.utdmod.event.TensionMobHooks;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.field.FieldActuatorRegistry;
import com.utdmod.mob.MobConditioningConfig;
import com.utdmod.mob.MobConditioningService;
import com.utdmod.mob.ZombieSubstrateContributionConfig;
import com.utdmod.mob.ZombieSubstrateContributionService;
import com.utdmod.marl.taskd.TaskDConfig;
import com.utdmod.marl.taskd.TaskDLiveRuntime;
import com.utdmod.marl.MarlSkeletonConfig;
import com.utdmod.marl.MarlSkeletonService;
import com.utdmod.marl.comm.MarlPhase8Telemetry;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.marl.phase9.Phase9ExecutionTracker;
import com.utdmod.marl.phase9.Phase9ObservationConfig;
import com.utdmod.marl.phase9.Phase9TaskConfig;
import com.utdmod.marl.phase9.Phase9Telemetry;
import com.utdmod.network.DebugSpikeTensionPacket;
import com.utdmod.network.ExperimentClientReportPacket;
import com.utdmod.network.ResearchAgentRegisterPacket;
import com.utdmod.network.ResearchAgentStatusPacket;
import com.utdmod.research.agent.ResearchClientAgentManager;
import com.utdmod.network.UseCrystalPacket;
import com.utdmod.registry.ModBlockEntities;
import com.utdmod.registry.ModBlocks;
import com.utdmod.registry.ModEntities;
import com.utdmod.registry.ModEntityAttributes;
import com.utdmod.registry.ModItemGroups;
import com.utdmod.registry.ModItems;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerWorldEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerChunkEvents;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.io.InputStream;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

public class UTDMod implements ModInitializer {
    public static final String MOD_ID = "utdmod";
    public static final Logger LOGGER = LoggerFactory.getLogger("UTDMod");

    @Override
    public void onInitialize() {
        System.out.println("[UTDMod] Starting initialization...");

        // Load configuration from properties file
        loadConfig();

        System.out.println("[UTD] modalEnabled = " + UTDConfig.modalEnabled);

        ModBlocks.registerModBlocks();
        ModBlockEntities.registerBlockEntities();
        ModItems.registerModItems();
        ModItemGroups.registerItemGroups();

        ModEntityAttributes.registerAllAttributes();
        ModEntities.registerModEntities();

        System.out.println("[UTDMOD_DIAG] terminal: [GLOBAL_FLOW]/20t [REGION]/200t [TENSION_STATE] [EVENT_EFFECT] transitions [STORM] on trigger/end");

        TensionEvents.registerEvents();
        // Hostile pressure now driven by MobBehaviorActuator via interpreted ecological stress.
        // TensionMobHooks.register();

        ExperimentCommands.register();
        ResearchCommands.register();
        ResearchBotCommands.register();
        com.utdmod.command.HarnessCommands.register();
        com.utdmod.command.HeadlessTestCommands.register();
        com.utdmod.command.ServerConsoleTestCommands.register();
        com.utdmod.command.TaskDCommands.register();
        com.utdmod.command.MarlSkeletonAuditCommands.register();
        // Optional companion integrations (JustQuests, Scriptor, Jade). Companion-free entry point:
        // it loads each isolated integration class reflectively only when the mod is present, so
        // this entrypoint never statically references an optional dependency.
        com.utdmod.integration.IntegrationManager.registerOptionalIntegrations();
        // AutoMiningValidator disabled - bypasses PlayerBlockBreakEvents.AFTER and substrate path
        // com.utdmod.validation.AutoMiningValidator.register();
        ExperimentClientReportPacket.registerServer();
        ResearchAgentRegisterPacket.registerServer();
        ResearchAgentStatusPacket.registerServer();
        com.utdmod.network.HarnessInterventionReportPacket.registerServer();
        net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents.AFTER.register(
            com.utdmod.experiment.harness.InterventionBlockLedger::onBlockBreak);
        ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> {
            ResearchClientAgentManager.onPlayerDisconnect(handler.player);
            com.utdmod.experiment.harness.HarnessInterventionRegistry.onPlayerDisconnect(
                handler.player.getUuid());
            // Clear cached position so a reconnecting player does not produce a false
            // movement impulse on their first tick (stale position → large dx/dy/dz).
            TensionServerTick.clearPlayerPosition(handler.player.getUuid());
            // Clear any pending action-bar messages so stale UUIDs don't accumulate.
            com.utdmod.core.ActionBarQueue.onPlayerDisconnect(handler.player.getUuid());
        });
        // Independent ecology and contextual-spawn systems. Registered after TensionServerTick so
        // the substrate has been integrated and RegionManager refreshed in the same server tick
        // before succession steps. RegionEcologyManager.register() is idempotent.
        UseCrystalPacket.registerReceiver();
        DebugSpikeTensionPacket.registerServerReceiver();

        FieldActuatorRegistry.initialize();
        // Per-entity conditioning latch cleanup (ENTITY_UNLOAD) + server-stop reset. Registered
        // here so it is guaranteed present before the first substrate tick can condition a mob.
        MobConditioningService.registerLifecycle();
        // Phase 1 separate MARL skeleton controller and bounded zombie substrate contribution:
        // both independently opt-in (default false) and have their own per-entity/chunk latches.
        MarlSkeletonService.registerLifecycle();
        ZombieSubstrateContributionService.registerLifecycle();
        TensionServerTick.register();
        net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents.END_SERVER_TICK.register(
            server -> Phase9ExecutionTracker.tick(server,
                com.utdmod.core.TensionTraceClock.getServerTick()));
        net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents.END_SERVER_TICK.register(
            server -> com.utdmod.marl.phase10.Phase10ExecutionTracker.tick(server,
                com.utdmod.core.TensionTraceClock.getServerTick()));
        // Runs after the substrate scheduler and physical execution tracker, so only committed
        // publications and measured terminal movement results can release reciprocal stages.
        com.utdmod.marl.phase10.Phase10ReciprocalRuntime.registerLifecycle();
        TensionSpawnEcology.register();
        RegionEcologyManager.register();
        com.utdmod.experiment.harness.ExperimentHarnessManager.register();
        ServerChunkEvents.CHUNK_LOAD.register((world, chunk) ->
            com.utdmod.tension.ChunkTensionData.getServerState(world)
                .onChunkLoaded(chunk.getPos(), world));
        ServerChunkEvents.CHUNK_UNLOAD.register((world, chunk) ->
            com.utdmod.tension.ChunkTensionData.getServerState(world)
                .onChunkUnloaded(chunk.getPos()));
        ServerLifecycleEvents.SERVER_STARTED.register(server ->
            // The public source registry is cleared on stop; re-assert every integration source so
            // the integration-layer and public-registry views of allowed sources never diverge
            // across a same-JVM world reload.
            com.utdmod.integration.IntegrationSourceRegistry.resyncPublicRegistry());
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> {
            ExperimentLogger.logRunEnd(server, TensionServerTick.getTickCounter(), "server_stop");
            // Discard any in-flight bounded region-discovery slice before the world set is torn
            // down, so a partially-built graph cannot survive into a later same-JVM server.
            RegionManager.abortPendingRegionBuild();
            // Capture the exact final regional identity/age/history before vanilla saves worlds.
            RegionManager.persistNow(server);
            com.utdmod.replay.SemanticTelemetry.flushAndClosePersist();
            // Close the causal-attribution session gracefully so session.json records a clean stop.
            if (UTDConfig.causalTelemetryEnabled && UTDConfig.causalTelemetryPersist) {
                com.utdmod.experiment.CausalMutationTelemetry.getInstance().close(true);
            }
            com.utdmod.core.TensionManager.resetMetrics();
            // Drop companion region-change listeners so the static list cannot leak across a
            // server restart within the same JVM.
            com.utdmod.api.UTDEnvironmentApi.clearListeners();
            // Drop UTDEventProvider subscriptions for the same reason.
            com.utdmod.api.UTDEventProvider.clearSubscriptions();
            // Drop the public actuation provider's recorded-outcome history for the same reason.
            com.utdmod.api.UTDActuationProvider.clearOutcomes();
            // Clear source registry rate-limit state on server stop.
            com.utdmod.api.SubstrateSourceRegistry.clearAll();
            com.utdmod.marl.comm.MarlPhase8Telemetry.close();
            Phase9ExecutionTracker.clear(server, TensionServerTick.getTickCounter());
            Phase9Telemetry.close();
            com.utdmod.marl.phase10.Phase10Telemetry.close();
        });
        // Reinitialize the experiment logger whenever a world is loaded.  This handles the
        // dual-world-in-one-JVM pattern (e.g. implement → inna) where SERVER_STOPPING never
        // fires between worlds, leaving the previous session's closed BufferedWriter in place
        // and causing a cascade of "Stream closed" IOExceptions for the entire next session.
        ServerWorldEvents.LOAD.register((server, world) -> {
            // Only reinitialize on the overworld load to avoid duplicate inits for nether/end.
            if (world.getRegistryKey().equals(net.minecraft.world.World.OVERWORLD)) {
                ExperimentLogger.reinitializeForWorldLoad(server);
                com.utdmod.core.ActionBarQueue.clear();
                // Open the causal-attribution session once per loaded world. The causal telemetry
                // store is inert (dir == null) until beginSession runs, so this is the gate that
                // makes causal mutation records actually persist at runtime.
                if (UTDConfig.causalTelemetryEnabled && UTDConfig.causalTelemetryPersist
                    && com.utdmod.experiment.CausalMutationTelemetry.getInstance().sessionDir() == null) {
                    String experimentId = UTDConfig.causalExperimentId;
                    String session = com.utdmod.experiment.CausalMutationTelemetry.getInstance()
                        .beginSession(experimentId == null ? "" : experimentId);
                    LOGGER.info("[UTDMod] Causal mutation telemetry session opened: {} (experimentId={})",
                        session, experimentId);
                }
            }
        });

        System.out.println("[UTDMod] Mod initialized!");
        System.out.println("[UTD] marl_taskd_enabled=" + TaskDConfig.enabled);
        TaskDLiveRuntime.registerLifecycle();
    }

    private static void loadConfig() {
        Properties props = new Properties();
        try (InputStream is = UTDMod.class.getClassLoader().getResourceAsStream("utd-mod-config.properties")) {
            if (is != null) {
                props.load(is);
            }
        } catch (IOException e) {
            LOGGER.warn("[UTDMod] Failed to load bundled config: " + e.getMessage());
        }
        // External overlay: -Dutd.config=<path> or cwd config/utd-mod-config.properties.
        // Only keys present in the overlay replace bundled values.
        Path overlay = null;
        String systemPath = System.getProperty("utd.config");
        if (systemPath != null && !systemPath.isBlank()) {
            overlay = Path.of(systemPath);
        } else {
            Path cwdOverlay = Path.of("config", "utd-mod-config.properties");
            if (Files.isRegularFile(cwdOverlay)) overlay = cwdOverlay;
        }
        if (overlay != null) {
            if (Files.isRegularFile(overlay)) {
                try (Reader reader = Files.newBufferedReader(overlay, StandardCharsets.UTF_8)) {
                    Properties override = new Properties();
                    override.load(reader);
                    for (String name : override.stringPropertyNames()) {
                        props.setProperty(name, override.getProperty(name));
                    }
                    LOGGER.info("[UTDMod] Applied external config overlay: {} ({} keys)",
                        overlay.toAbsolutePath(), override.size());
                } catch (IOException e) {
                    LOGGER.warn("[UTDMod] Failed to load external config overlay " + overlay
                        + ": " + e.getMessage());
                }
            } else {
                LOGGER.warn("[UTDMod] External config overlay not found: " + overlay);
            }
        } else {
            LOGGER.info("[UTDMod] No external config overlay; using bundled defaults");
        }
        try {
            UTDConfig.modalEnabled = Boolean.parseBoolean(props.getProperty("modal_enabled", "false"));
            UTDConfig.semanticTelemetryEnabled = Boolean.parseBoolean(
                props.getProperty("semantic_telemetry_enabled", "false"));
            UTDConfig.semanticTelemetryPersist = Boolean.parseBoolean(
                props.getProperty("semantic_telemetry_persist", "false"));
            UTDConfig.causalTelemetryEnabled = Boolean.parseBoolean(
                props.getProperty("causal_telemetry_enabled", "false"));
            UTDConfig.causalTelemetryPersist = Boolean.parseBoolean(
                props.getProperty("causal_telemetry_persist", "false"));
            UTDConfig.causalExperimentId = props.getProperty("causal_experiment_id", "");
            MobConditioningConfig.load(props);
            MarlSkeletonConfig.load(props);
            SkeletonContributionConfig.load(props);
            ZombieSubstrateContributionConfig.load(props);
            TaskDConfig.load(props);
            com.utdmod.integration.scriptor.ScriptorActuationConfig.load(props);
            MarlPhase8Telemetry.configure(props);
            Phase9ObservationConfig.load(props);
            com.utdmod.marl.phase10.Phase10ObservationConfig.load(props);
            Phase9TaskConfig.load(props);
            Phase9Telemetry.configure(props);
            com.utdmod.marl.phase10.Phase10Telemetry.configure(props);
        } catch (RuntimeException e) {
            LOGGER.warn("[UTDMod] Failed to apply config: " + e.getMessage());
        }
    }
}
