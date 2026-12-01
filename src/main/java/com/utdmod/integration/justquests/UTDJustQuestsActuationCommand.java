package com.utdmod.integration.justquests;

import com.mojang.brigadier.arguments.DoubleArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.utdmod.api.SubstrateEvent;
import com.utdmod.integration.IntegrationSourceRegistry;
import com.utdmod.integration.UTDIntegrationActuation;

import java.util.Collections;

import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;

/**
 * The controlled {@code justquests:command} reward target for quest-to-UTD actuation (§7).
 *
 * <p>JustQuests has no custom-reward registry (its {@code QuestReward} dispatch is fixed on eight
 * built-in ids), so the only supported completion-to-actuation path is its built-in
 * {@code justquests:command} reward. A quest reward therefore points at
 * {@code /utdquest actuate <magnitude>}, which submits one <em>bounded</em> perturbation through the
 * integration gate {@link UTDIntegrationActuation} using the registered source
 * {@link IntegrationSourceRegistry#JUSTQUESTS_REWARD}.
 *
 * <p>The command never mutates UTD internals directly. The gate applies the registered-source
 * check, the per-source/per-chunk rate limit and the sink's own magnitude/aspect validation, and the
 * command returns a failing result code (and logs) when the submission is rejected rather than
 * claiming a successful actuation.
 */
public final class UTDJustQuestsActuationCommand {

    /** Actuation event type stamped on the substrate event. */
    public static final Identifier EVENT_TYPE = new Identifier("utdmod", "quest_reward");

    private UTDJustQuestsActuationCommand() {}

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registry, environment) ->
            dispatcher.register(CommandManager.literal("utdquest")
                .requires(source -> source.hasPermissionLevel(2))
                .then(CommandManager.literal("actuate")
                    .then(CommandManager.argument("magnitude",
                            DoubleArgumentType.doubleArg(0.0, SubstrateEvent.MAX_DISTURBANCE))
                        .executes(UTDJustQuestsActuationCommand::actuate)))));
    }

    private static int actuate(CommandContext<ServerCommandSource> ctx) {
        ServerPlayerEntity player = ctx.getSource().getPlayer();
        if (player == null) {
            ctx.getSource().sendError(net.minecraft.text.Text.literal(
                "[UTD] /utdquest actuate must be run by a player"));
            return 0;
        }
        ServerWorld world = player.getServerWorld();
        if (world == null) {
            ctx.getSource().sendError(net.minecraft.text.Text.literal(
                "[UTD] player has no server world"));
            return 0;
        }
        ChunkPos chunk = player.getChunkPos();
        double magnitude = DoubleArgumentType.getDouble(ctx, "magnitude");

        UTDIntegrationActuation.Result result = UTDIntegrationActuation.submit(
            world,
            IntegrationSourceRegistry.JUSTQUESTS_REWARD,
            EVENT_TYPE,
            chunk,
            Collections.emptyMap(),
            magnitude,
            world.getTime());

        if (result.accepted()) {
            ctx.getSource().sendFeedback(() -> net.minecraft.text.Text.literal(
                "[UTD] quest reward actuation accepted at " + chunk.x + "," + chunk.z
                    + " (magnitude=" + magnitude + ")"), false);
            return 1;
        }
        com.utdmod.UTDMod.LOGGER.warn(
            "[UTD] quest reward actuation rejected: reason={} detail={}", result.reason(), result.detail());
        ctx.getSource().sendError(net.minecraft.text.Text.literal(
            "[UTD] quest reward actuation rejected: " + result.reason()));
        return 0;
    }
}
