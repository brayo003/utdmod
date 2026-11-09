package com.utdmod;

import com.utdmod.command.ExperimentCommands;
import com.utdmod.command.ResearchBotCommands;
import com.utdmod.command.ResearchCommands;
import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionServerTick;
import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.ecology.TensionSpawnEcology;
import com.utdmod.event.TensionEvents;
import com.utdmod.event.TensionMobHooks;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.field.FieldActuatorRegistry;
import com.utdmod.network.DebugSpikeTensionPacket;
import com.utdmod.network.ExperimentClientReportPacket;
import com.utdmod.network.ResearchAgentRegisterPacket;
import com.utdmod.network.ResearchAgentStatusPacket;
import com.utdmod.research.agent.ResearchClientAgentManager;
import com.utdmod.network.UseCrystalPacket;
import com.utdmod.registry.ModBlockEntities;
import com.utdmod.registry.ModBlocks;
import com.utdmod.registry.ModEntityAttributes;
import com.utdmod.registry.ModItemGroups;
import com.utdmod.registry.ModItems;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.io.InputStream;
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
        });
        // Independent ecology/supplemental spawn systems are disabled in the deterministic substrate validation path.
        // TensionSpawnEcology.register();
        // RegionEcologyManager.register();

        UseCrystalPacket.registerReceiver();
        DebugSpikeTensionPacket.registerServerReceiver();

        FieldActuatorRegistry.initialize();
        TensionServerTick.register();
        com.utdmod.experiment.harness.ExperimentHarnessManager.register();
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> {
            ExperimentLogger.logRunEnd(server, TensionServerTick.getTickCounter(), "server_stop");
            com.utdmod.replay.SemanticTelemetry.flushAndClosePersist();
        });

        System.out.println("[UTDMod] Mod initialized!");
    }

    private static void loadConfig() {
        Properties props = new Properties();
        try (InputStream is = UTDMod.class.getClassLoader().getResourceAsStream("utd-mod-config.properties")) {
            if (is != null) {
                props.load(is);
                UTDConfig.modalEnabled = Boolean.parseBoolean(props.getProperty("modal_enabled", "false"));
                UTDConfig.semanticTelemetryEnabled = Boolean.parseBoolean(
                    props.getProperty("semantic_telemetry_enabled", "false"));
                UTDConfig.semanticTelemetryPersist = Boolean.parseBoolean(
                    props.getProperty("semantic_telemetry_persist", "false"));
            }
        } catch (IOException e) {
            LOGGER.warn("[UTDMod] Failed to load config: " + e.getMessage());
        }
    }
}
