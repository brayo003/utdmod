package com.utdmod.validation;

import com.utdmod.experiment.harness.ServerSideMiningRunner;
import com.utdmod.experiment.harness.HarnessInterventionOutcome;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.ChunkPos;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Automatic mining validator that runs a crystallization test
 * shortly after server startup, without requiring console input.
 */
public final class AutoMiningValidator {
    private static final Logger LOGGER = LoggerFactory.getLogger("UTD_AutoValidator");
    private static boolean hasRun = false;
    private static final int STARTUP_DELAY_TICKS = 100; // 5 seconds

    private AutoMiningValidator() {}

    public static void register() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (hasRun) return;

            long tick = server.getOverworld().getTime();
            if (tick >= STARTUP_DELAY_TICKS) {
                hasRun = true;
                runValidation(server);
            }
        });
    }

    private static void runValidation(MinecraftServer server) {
        ServerWorld world = server.getOverworld();
        ChunkPos targetChunk = new ChunkPos(0, 0);

        LOGGER.info("[CRYSTALLIZATION VALIDATION] Starting automated mining test in chunk (0,0)");
        LOGGER.info("[CRYSTALLIZATION VALIDATION] Target: 128 stone blocks");

        // Run server-side mining
        ServerSideMiningRunner runner = new ServerSideMiningRunner(world, targetChunk, "minecraft:stone", 128);
        long startTick = world.getTime();
        runner.start(null, startTick);

        // Immediate completion
        HarnessInterventionOutcome outcome = runner.poll(startTick);

        LOGGER.info("[CRYSTALLIZATION VALIDATION] Mining complete. Blocks broken: {} / {}",
            outcome.blocksMined, 128);

        if (outcome.blocksMined > 0) {
            LOGGER.info("[CRYSTALLIZATION VALIDATION] SUCCESS: Mining executed.");
            LOGGER.info("[CRYSTALLIZATION VALIDATION] Check logs for ResourceRegenerationActuator output to verify crystallization");
        } else {
            LOGGER.warn("[CRYSTALLIZATION VALIDATION] WARNING: No blocks were broken");
        }

        // Force the server to stop after validation
        LOGGER.info("[CRYSTALLIZATION VALIDATION] Validation complete. Shutting down server in 5 seconds...");
        server.execute(() -> {
            try {
                Thread.sleep(5000);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            server.stop(false);
        });
    }
}
