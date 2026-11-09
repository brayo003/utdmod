package com.utdmod.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.utdmod.experiment.harness.ServerSideMiningRunner;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.ChunkPos;

/**
 * Server console test commands for crystallization validation.
 * These can be run from the server console without a player.
 *
 * SYNTHETIC_INTERVENTION: The 'mine' command uses ServerSideMiningRunner which
 * calls the substrate perturbation bridge but does NOT represent a genuine player
 * block-breaking event. This is for same-path substrate integration testing only.
 */
public final class ServerConsoleTestCommands {

    private ServerConsoleTestCommands() {}

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registry, env) ->
            dispatcher.register(CommandManager.literal("utdserver")
                .requires(source -> source.hasPermissionLevel(2))
                .then(CommandManager.literal("mine")
                    .executes(ctx -> serverMine(ctx, "minecraft:stone", 64))
                    .then(CommandManager.argument("block", StringArgumentType.string())
                        .executes(ctx -> serverMine(ctx,
                            StringArgumentType.getString(ctx, "block"), 64))
                        .then(CommandManager.argument("count", IntegerArgumentType.integer(1, 1000))
                            .executes(ctx -> serverMine(ctx,
                                StringArgumentType.getString(ctx, "block"),
                                IntegerArgumentType.getInteger(ctx, "count"))))))));
    }

    private static int serverMine(
        CommandContext<ServerCommandSource> ctx, String block, int count) {
        ServerCommandSource source = ctx.getSource();
        ServerWorld world = source.getWorld();

        // Use chunk (0,0) for testing
        ChunkPos targetChunk = new ChunkPos(0, 0);

        ServerSideMiningRunner runner = new ServerSideMiningRunner(world, targetChunk, block, count);

        source.sendFeedback(() -> Text.literal(
            "[UTD Server] SYNTHETIC_INTERVENTION mining in chunk (0,0): " +
            count + " " + block + " blocks"), true);
        source.sendFeedback(() -> Text.literal(
            "[UTD Server] Mode: SYNTHETIC_INTERVENTION (not genuine player event)"), true);

        long startTick = world.getTime();
        runner.start(null, startTick);

        // Immediate completion
        var outcome = runner.poll(startTick);

        source.sendFeedback(() -> Text.literal(
            "[UTD Server] Mining complete. Blocks broken: " +
            outcome.blocksMined + " / " + count), true);

        if (outcome.blocksMined > 0) {
            source.sendFeedback(() -> Text.literal(
                "[UTD Server] Check logs for crystallization actuator output"), true);
        }

        return 1;
    }
}
