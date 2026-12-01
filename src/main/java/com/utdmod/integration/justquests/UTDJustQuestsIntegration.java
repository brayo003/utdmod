package com.utdmod.integration.justquests;

import com.erikedits.justquests.data.objective.QuestObjective;
import com.erikedits.justquests.progress.QuestProgressService;
import com.utdmod.api.EcologySnapshot;
import com.utdmod.api.UTDEnvironmentApi;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;
import com.utdmod.api.UTDStateProvider;
import com.utdmod.integration.IntegrationSourceRegistry;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

/**
 * JustQuests optional integration.
 *
 * <p>This class references JustQuests types, so it must only be loaded once JustQuests is confirmed
 * present. {@link com.utdmod.integration.IntegrationManager} performs that gate and loads this class
 * reflectively, so UTD's main entrypoint never statically references it (blaac §19).
 *
 * <p>Two responsibilities, on deliberately different lifecycles (blaac §20):
 * <ol>
 *   <li><b>Registry registration</b> — the custom objective codecs are registered at mod
 *       initialization, <em>before</em> quest datapacks are decoded, so the JSON can resolve the
 *       {@code utdmod:*} objective types.</li>
 *   <li><b>Runtime evaluation</b> — JustQuests objectives do not self-evaluate. A bounded server-tick
 *       driver reads the local UTD snapshot for each player and calls
 *       {@link QuestProgressService#advance}; the objective records themselves only decide whether
 *       the snapshot satisfies their condition.</li>
 * </ol>
 */
public final class UTDJustQuestsIntegration {

    /** Bounded driver cadence: objective state is polled for each player at most once per interval. */
    private static final long DRIVER_INTERVAL_TICKS = 5L;

    private static boolean registered;

    private UTDJustQuestsIntegration() {}

    /** Called once at mod initialization, only after JustQuests is confirmed loaded. */
    public static synchronized void register() {
        if (registered) {
            return;
        }
        registered = true;

        // 1. Registry registration: must precede quest-datapack decode.
        QuestObjective.register(UTDRegionStateObjective.TYPE_ID, UTDRegionStateObjective.MAP_CODEC);
        QuestObjective.register(UTDSubstrateConditionObjective.TYPE_ID, UTDSubstrateConditionObjective.MAP_CODEC);
        QuestObjective.register(UTDSuccessionObjective.TYPE_ID, UTDSuccessionObjective.MAP_CODEC);
        QuestObjective.register(UTDDiscoverRegionObjective.TYPE_ID, UTDDiscoverRegionObjective.MAP_CODEC);

        // 2. Reward-actuation source and its command (decision D-G4, §7).
        IntegrationSourceRegistry.register(IntegrationSourceRegistry.JUSTQUESTS_REWARD);
        UTDJustQuestsActuationCommand.register();

        // 3. Runtime driver: advances UTD objectives from live local state.
        ServerTickEvents.END_SERVER_TICK.register(UTDJustQuestsIntegration::onEndServerTick);

        com.utdmod.UTDMod.LOGGER.info(
            "[UTD] JustQuests integration registered: 4 objectives, reward source={}",
            IntegrationSourceRegistry.JUSTQUESTS_REWARD);
    }

    private static void onEndServerTick(MinecraftServer server) {
        if (server == null || server.getTicks() % DRIVER_INTERVAL_TICKS != 0) {
            return;
        }
        for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
            try {
                evaluatePlayer(player);
            } catch (RuntimeException e) {
                com.utdmod.UTDMod.LOGGER.warn(
                    "[UTD] JustQuests objective evaluation failed for {}",
                    player.getName().getString(), e);
            }
        }
    }

    /**
     * Advance every active quest objective for one player from that player's own chunk. The
     * snapshot is computed lazily: a player with no active quests pays nothing.
     */
    private static void evaluatePlayer(ServerPlayerEntity player) {
        ServerWorld world = player.getServerWorld();
        if (world == null) {
            return;
        }
        ChunkPos pos = player.getChunkPos();
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return;
        }
        PlayerContext context = new PlayerContext(world, pos);
        QuestProgressService.advance(player, objective -> amountFor(objective, context));
    }

    /**
     * The per-objective amount function. Only UTD objectives are advanced; every foreign objective
     * must return {@code 0} so UTD never affects quests it does not own.
     */
    private static int amountFor(QuestObjective objective, PlayerContext context) {
        if (objective instanceof UTDRegionStateObjective o) {
            return o.amount(context.environment());
        }
        if (objective instanceof UTDSubstrateConditionObjective o) {
            return o.amount(context.environment());
        }
        if (objective instanceof UTDDiscoverRegionObjective o) {
            return o.amount(context.environment());
        }
        if (objective instanceof UTDSuccessionObjective o) {
            return o.amount(context.ecology());
        }
        return 0;
    }

    /**
     * Lazily-evaluated per-player snapshot holder. Nothing is read from UTD until an objective
     * actually asks for it, so a player with no active quests causes zero snapshot work.
     */
    private static final class PlayerContext {
        private final ServerWorld world;
        private final ChunkPos pos;
        private boolean computed;
        private EnvironmentSnapshot environment;
        private EcologySnapshot ecology;

        PlayerContext(ServerWorld world, ChunkPos pos) {
            this.world = world;
            this.pos = pos;
        }

        EnvironmentSnapshot environment() {
            compute();
            return environment;
        }

        EcologySnapshot ecology() {
            compute();
            return ecology;
        }

        private void compute() {
            if (computed) {
                return;
            }
            computed = true;
            environment = UTDEnvironmentApi.snapshot(world, pos);
            ecology = UTDStateProvider.serverThreadProvider().getEcology(world, pos).orElse(null);
        }
    }
}
