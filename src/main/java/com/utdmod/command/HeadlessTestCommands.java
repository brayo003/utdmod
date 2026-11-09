package com.utdmod.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.utdmod.research.ResearchPerturbationBridge;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.block.BlockState;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

/**
 * Headless test commands for crystallization validation.
 *
 * The 'simulate_mining' command exercises the same substrate input path as
 * real player mining (ResearchPerturbationBridge.applyMiningPerturbation) but
 * is NOT a real player event. Use real player mining for LIVE PLAYER-EVENT
 * verification, or 'simulate_mining' for SAME-PATH INTEGRATION testing.
 *
 * The 'test_ore' command directly forces a block change for visual/manual
 * testing only and must never be treated as proof of substrate-mediated
 * crystallization.
 */
public final class HeadlessTestCommands {

    private HeadlessTestCommands() {}

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registry, env) ->
            dispatcher.register(CommandManager.literal("utdheadless")
                // INVALID REMOVED: 'mine' command used ServerSideMiningRunner which bypassed
                // PlayerBlockBreakEvents.AFTER and substrate input path. Use 'simulate_mining'
                // for same-path integration testing, or real player mining for live validation.
                .then(CommandManager.literal("report")
                    .executes(HeadlessTestCommands::reportStatus))
                .then(CommandManager.literal("test_ore")
                    .executes(ctx -> testOreCrystallization(ctx, 60))
                    .then(CommandManager.argument("y", IntegerArgumentType.integer(-64, 320))
                        .executes(ctx -> testOreCrystallization(ctx,
                            IntegerArgumentType.getInteger(ctx, "y")))))
                .then(CommandManager.literal("simulate_mining")
                    .executes(ctx -> simulateMiningPath(ctx, "minecraft:stone", 128))
                    .then(CommandManager.argument("block", StringArgumentType.string())
                        .executes(ctx -> simulateMiningPath(ctx,
                            StringArgumentType.getString(ctx, "block"), 128))
                        .then(CommandManager.argument("count", IntegerArgumentType.integer(1, 500))
                            .executes(ctx -> simulateMiningPath(ctx,
                                StringArgumentType.getString(ctx, "block"),
                                IntegerArgumentType.getInteger(ctx, "count"))))))));
    }

    private static int reportStatus(CommandContext<ServerCommandSource> ctx) {
        ServerCommandSource source = ctx.getSource();
        ServerWorld world = source.getWorld();

        source.sendFeedback(() -> Text.literal(
            "[UTD Headless] Server tick: " + world.getTime()), false);
        source.sendFeedback(() -> Text.literal(
            "[UTD Headless] Check logs/utd_experiments/ for actuator telemetry"), false);

        return 1;
    }

    private static int testOreCrystallization(CommandContext<ServerCommandSource> ctx, int y) {
        ServerCommandSource source = ctx.getSource();
        ServerWorld world = source.getWorld();

        BlockPos playerPos = source.getPlayer() != null ? source.getPlayer().getBlockPos() : new BlockPos(0, y, 0);

        BlockPos targetPos = new BlockPos(playerPos.getX(), y, playerPos.getZ());
        ChunkPos chunkPos = new ChunkPos(targetPos);

        Block existing = world.getBlockState(targetPos).getBlock();

        if (existing != Blocks.STONE && existing != Blocks.DEEPSLATE) {
            source.sendFeedback(() -> Text.literal(
                "[UTD Test] Target block at " + targetPos + " is " + existing.getName().getString() +
                " (needs to be stone or deepslate)"), false);
            return 0;
        }

        Block testOre = Blocks.DIAMOND_ORE;
        BlockState oldState = world.getBlockState(targetPos);
        world.setBlockState(targetPos, testOre.getDefaultState());

        source.sendFeedback(() -> Text.literal(
            "[UTD Test] FORCED CRYSTALLIZATION at " + targetPos), false);
        source.sendFeedback(() -> Text.literal(
            "[UTD Test] Changed " + existing.getName().getString() + " -> " + testOre.getName().getString()), false);
        source.sendFeedback(() -> Text.literal(
            "[UTD Test] Chunk: " + chunkPos.x + "," + chunkPos.z), false);

        world.spawnParticles(
            ParticleTypes.FLAME,
            targetPos.getX() + 0.5,
            targetPos.getY() + 0.5,
            targetPos.getZ() + 0.5,
            50,
            0.5,
            0.5,
            0.5,
            0.1
        );

        source.sendFeedback(() -> Text.literal(
            "[UTD Test] Visual marker: flame particles spawned at target"), false);

        return 1;
    }

    private static int simulateMiningPath(
        CommandContext<ServerCommandSource> ctx, String block, int count) {
        ServerCommandSource source = ctx.getSource();
        ServerWorld world = source.getWorld();
        ServerPlayerEntity player = source.getPlayer();

        if (player == null) {
            source.sendFeedback(() -> Text.literal(
                "[UTD Integration] ERROR: No player to simulate mining events"), false);
            return 0;
        }

        ChunkPos targetChunk = new ChunkPos(player.getBlockPos());
        Block targetBlock = parseBlockId(block);
        if (targetBlock == null) {
            targetBlock = Blocks.STONE;
        }

        source.sendFeedback(() -> Text.literal(
            "[UTD Integration] SAME-PATH MINING TEST in chunk " +
            targetChunk.x + "," + targetChunk.z + ": " + count + " " + block + " blocks"), false);
        source.sendFeedback(() -> Text.literal(
            "[UTD Integration] This calls ResearchPerturbationBridge.applyMiningPerturbation()"), false);
        source.sendFeedback(() -> Text.literal(
            "[UTD Integration] INTEGRATION-TEST ONLY - not real player events"), false);

        int baseX = targetChunk.getStartX();
        int baseZ = targetChunk.getStartZ();
        final int[] broken = {0};
        final java.util.List<BlockPos> brokenPositions = new java.util.ArrayList<>();
        final java.util.Map<BlockPos, Block> initialStates = new java.util.LinkedHashMap<>();

        // Phase 1: Capture initial states and execute substrate perturbation + block break
        for (int radius = 0; radius < 8 && broken[0] < count; radius++) {
            for (int dx = -radius; dx <= radius && broken[0] < count; dx++) {
                for (int dz = -radius; dz <= radius && broken[0] < count; dz++) {
                    if (Math.abs(dx) != radius && Math.abs(dz) != radius) continue;

                    int x = baseX + 8 + dx;
                    int z = baseZ + 8 + dz;

                    for (int y = 60; y >= -54 && broken[0] < count; y--) {
                        BlockPos pos = new BlockPos(x, y, z);
                        Block existing = world.getBlockState(pos).getBlock();

                        if (existing == targetBlock || (targetBlock == Blocks.STONE &&
                            (existing == Blocks.STONE || existing == Blocks.DEEPSLATE))) {

                            // Capture initial state before intervention
                            initialStates.put(pos, existing);

                            // Call the SAME substrate perturbation method as real player mining
                            boolean accepted = ResearchPerturbationBridge.applyMiningPerturbation(
                                world, targetChunk, pos, player, block);

                            if (accepted) {
                                // Then break the block
                                world.setBlockState(pos, Blocks.AIR.getDefaultState());
                                broken[0]++;
                                brokenPositions.add(pos);
                            }
                        }
                    }
                }
            }
        }

        // Phase 2: Independent world-state verification
        final int[] verified = {0};
        final int[] mismatch = {0};
        final int[] notChanged = {0};

        for (BlockPos pos : brokenPositions) {
            Block expectedFinal = Blocks.AIR;
            Block initial = initialStates.get(pos);
            Block observed = world.getBlockState(pos).getBlock();

            if (observed == expectedFinal) {
                // Verify it was actually the target block before intervention
                if (initial == targetBlock || (targetBlock == Blocks.STONE &&
                    (initial == Blocks.STONE || initial == Blocks.DEEPSLATE))) {
                    verified[0]++;
                } else {
                    // Block was already AIR or wrong type - not attributable to intervention
                    source.sendFeedback(() -> Text.literal(
                        "[UTD Verification] " + pos + " was already " + initial +
                        " (not attributable to intervention)"), false);
                }
            } else if (observed == initial) {
                // Block didn't change
                notChanged[0]++;
                source.sendFeedback(() -> Text.literal(
                    "[UTD Verification] " + pos + " unchanged: " + initial), false);
            } else {
                // Block changed to unexpected state
                mismatch[0]++;
                source.sendFeedback(() -> Text.literal(
                    "[UTD Verification] " + pos + " MISMATCH: expected " + expectedFinal +
                    ", observed " + observed), false);
            }
        }

        source.sendFeedback(() -> Text.literal(
            "[UTD Integration] Mining simulation complete. Accepted perturbations: " +
            broken[0] + " / " + count), false);
        source.sendFeedback(() -> Text.literal(
            "[UTD Integration] WORLD_OUTCOME: Verified=" + verified[0] +
            " NotChanged=" + notChanged[0] + " Mismatch=" + mismatch[0]), false);
        source.sendFeedback(() -> Text.literal(
            "[UTD Integration] Check substrate telemetry and actuator logs"), false);

        return broken[0];
    }

    private static Block parseBlockId(String blockId) {
        if (blockId == null || blockId.isBlank()) return Blocks.STONE;
        try {
            return switch (blockId.replace("minecraft:", "")) {
                case "stone" -> Blocks.STONE;
                case "deepslate" -> Blocks.DEEPSLATE;
                case "coal_ore" -> Blocks.COAL_ORE;
                case "iron_ore" -> Blocks.IRON_ORE;
                case "gold_ore" -> Blocks.GOLD_ORE;
                case "diamond_ore" -> Blocks.DIAMOND_ORE;
                default -> Blocks.STONE;
            };
        } catch (Exception e) {
            return Blocks.STONE;
        }
    }
}
