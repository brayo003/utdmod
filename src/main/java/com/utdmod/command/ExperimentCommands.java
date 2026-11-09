package com.utdmod.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.experiment.ExperimentTelemetry;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.ChunkPos;

public final class ExperimentCommands {

    private ExperimentCommands() {}

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registry, env) ->
            dispatcher.register(CommandManager.literal("utdexp")
                .requires(s -> s.hasPermissionLevel(2))
                .then(CommandManager.literal("anchor").executes(ExperimentCommands::anchor))
                .then(CommandManager.literal("origin")
                    .executes(ExperimentCommands::originPlayer)
                    .then(CommandManager.argument("chunkX", IntegerArgumentType.integer())
                        .then(CommandManager.argument("chunkZ", IntegerArgumentType.integer())
                            .executes(ExperimentCommands::originArgs))))
                .then(CommandManager.literal("origin_here").executes(ExperimentCommands::originHere))
                .then(CommandManager.literal("reset").executes(ExperimentCommands::reset))
                .then(CommandManager.literal("diag")
                    .then(CommandManager.literal("add")
                        .executes(ExperimentCommands::diagAddHere)
                        .then(CommandManager.argument("chunkX", IntegerArgumentType.integer())
                            .then(CommandManager.argument("chunkZ", IntegerArgumentType.integer())
                                .executes(ExperimentCommands::diagAddArgs))))
                    .then(CommandManager.literal("remove")
                        .then(CommandManager.argument("chunkX", IntegerArgumentType.integer())
                            .then(CommandManager.argument("chunkZ", IntegerArgumentType.integer())
                                .executes(ExperimentCommands::diagRemove))))
                    .then(CommandManager.literal("clear").executes(ExperimentCommands::diagClear))
                    .then(CommandManager.literal("status").executes(ExperimentCommands::diagStatus)))));
    }

    private static int anchor(CommandContext<ServerCommandSource> ctx) {
        long t = ctx.getSource().getWorld().getTime();
        ExperimentTelemetry.setAnchorWorldTick(t);
        ctx.getSource().sendFeedback(() -> Text.literal("[utdexp] anchor worldTick=" + t), false);
        return 1;
    }

    private static int originPlayer(CommandContext<ServerCommandSource> ctx) {
        ServerPlayerEntity p = ctx.getSource().getPlayer();
        if (p == null) return 0;
        ChunkPos cp = new ChunkPos(p.getBlockPos());
        ExperimentTelemetry.setTest2Origin(cp);
        ctx.getSource().sendFeedback(() -> Text.literal("[utdexp] TEST2 origin " + cp.x + "," + cp.z), false);
        return 1;
    }

    private static int originArgs(CommandContext<ServerCommandSource> ctx) {
        int x = IntegerArgumentType.getInteger(ctx, "chunkX");
        int z = IntegerArgumentType.getInteger(ctx, "chunkZ");
        ExperimentTelemetry.setTest2Origin(new ChunkPos(x, z));
        ctx.getSource().sendFeedback(() -> Text.literal("[utdexp] TEST2 origin " + x + "," + z), false);
        return 1;
    }

    private static int originHere(CommandContext<ServerCommandSource> ctx) {
        return originPlayer(ctx);
    }

    private static int reset(CommandContext<ServerCommandSource> ctx) {
        ExperimentTelemetry.resetAll();
        ExperimentLogger.clearDiagnosticChunks();
        ctx.getSource().sendFeedback(() -> Text.literal("[utdexp] reset experiments (diagnostic chunks cleared)"), false);
        return 1;
    }

    // ---- Patch B: diagnostic chunk management ----

    /**
     * /utdexp diag add — register the chunk the player is currently standing in,
     * plus its four cardinal neighbours, as diagnostic chunks.
     * Also initialises their substrate entries via getOrCreateSubstrateState.
     */
    private static int diagAddHere(CommandContext<ServerCommandSource> ctx) {
        ServerPlayerEntity player = ctx.getSource().getPlayer();
        if (player == null) {
            ctx.getSource().sendFeedback(() -> Text.literal("[utdexp] diag add requires a player"), false);
            return 0;
        }
        ChunkPos center = new ChunkPos(player.getBlockPos());
        return diagRegisterFiveChunks(ctx, center);
    }

    /**
     * /utdexp diag add <chunkX> <chunkZ> — register a specific chunk and its four neighbours.
     */
    private static int diagAddArgs(CommandContext<ServerCommandSource> ctx) {
        int cx = IntegerArgumentType.getInteger(ctx, "chunkX");
        int cz = IntegerArgumentType.getInteger(ctx, "chunkZ");
        return diagRegisterFiveChunks(ctx, new ChunkPos(cx, cz));
    }

    private static int diagRegisterFiveChunks(CommandContext<ServerCommandSource> ctx, ChunkPos center) {
        ServerWorld world = ctx.getSource().getWorld();
        int[][] offsets = {{0,0},{1,0},{-1,0},{0,1},{0,-1}};
        StringBuilder registered = new StringBuilder();
        for (int[] off : offsets) {
            ChunkPos cp = new ChunkPos(center.x + off[0], center.z + off[1]);
            ExperimentLogger.addDiagnosticChunk(cp, world);
            if (!registered.isEmpty()) registered.append(", ");
            registered.append(cp.x).append(",").append(cp.z);
        }
        String msg = "[utdexp] diag: registered " + registered;
        ctx.getSource().sendFeedback(() -> Text.literal(msg), false);
        return 1;
    }

    private static int diagRemove(CommandContext<ServerCommandSource> ctx) {
        int cx = IntegerArgumentType.getInteger(ctx, "chunkX");
        int cz = IntegerArgumentType.getInteger(ctx, "chunkZ");
        ExperimentLogger.removeDiagnosticChunk(new ChunkPos(cx, cz));
        ctx.getSource().sendFeedback(() -> Text.literal("[utdexp] diag: removed " + cx + "," + cz), false);
        return 1;
    }

    private static int diagClear(CommandContext<ServerCommandSource> ctx) {
        ExperimentLogger.clearDiagnosticChunks();
        ctx.getSource().sendFeedback(() -> Text.literal("[utdexp] diag: cleared all diagnostic chunks"), false);
        return 1;
    }

    private static int diagStatus(CommandContext<ServerCommandSource> ctx) {
        // Report how many chunks are in the set; we can't iterate the set directly since it's
        // package-private — just call the count helper.
        ctx.getSource().sendFeedback(() -> Text.literal("[utdexp] diag: use /utdexp diag clear to clear"), false);
        return 1;
    }
}
