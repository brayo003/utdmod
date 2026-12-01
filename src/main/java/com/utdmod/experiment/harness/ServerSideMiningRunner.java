package com.utdmod.experiment.harness;

import com.utdmod.research.PerturbationType;
import com.utdmod.research.ResearchPerturbationBridge;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.registry.Registries;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.List;

/**
 * Server-side mining simulator for headless validation.
 *
 * SYNTHETIC_INTERVENTION: This runner calls the substrate perturbation bridge but
 * does NOT represent a genuine player block-breaking event. The Minecraft
 * PlayerBlockBreakEvents.AFTER handler is NOT invoked. This is a synthetic
 * substrate input test, not live player validation.
 */
public final class ServerSideMiningRunner implements HarnessInterventionRunner {

    private final ServerWorld world;
    private final ChunkPos targetChunk;
    private final String targetBlockId;
    private final int targetCount;
    private final List<BlockPos> brokenBlocks;
    private int brokenSoFar;
    private boolean started;
    private boolean finished;
    private long startTick;
    private ServerPlayerEntity dummyPlayer;

    public ServerSideMiningRunner(ServerWorld world, ChunkPos targetChunk, String targetBlockId, int targetCount) {
        this.world = world;
        this.targetChunk = targetChunk;
        this.targetBlockId = targetBlockId;
        this.targetCount = targetCount;
        this.brokenBlocks = new ArrayList<>();
        this.brokenSoFar = 0;
        this.started = false;
        this.finished = false;
        this.startTick = -1L;
        this.dummyPlayer = null; // Will be set from actual player if available
    }

    @Override
    public boolean isAvailable() {
        return world != null && targetChunk != null;
    }

    @Override
    public String describe() {
        return "server-side mining simulator (chunk=" + targetChunk.x + "," + targetChunk.z +
            ", block=" + targetBlockId + ", count=" + targetCount + ")";
    }

    @Override
    public void start(HarnessInterventionSpec spec, long tick) {
        this.started = true;
        this.startTick = tick;
        executeMining();
    }

    @Override
    public HarnessInterventionOutcome poll(long tick) {
        if (!started) {
            return new HarnessInterventionOutcome(
                HarnessInterventionOutcome.Status.NOT_EXECUTED,
                false, true, 0, 0, 0, tick, tick, "not started", List.of());
        }
        if (finished) {
            List<String> coords = new ArrayList<>();
            for (BlockPos pos : brokenBlocks) {
                coords.add(pos.getX() + "," + pos.getY() + "," + pos.getZ());
            }
            return new HarnessInterventionOutcome(
                HarnessInterventionOutcome.Status.COMPLETED,
                true, true, brokenSoFar, 0, 0, startTick, tick, null, coords);
        }
        // Mining is instantaneous in this implementation
        executeMining();
        if (brokenSoFar >= targetCount) {
            finished = true;
            List<String> coords = new ArrayList<>();
            for (BlockPos pos : brokenBlocks) {
                coords.add(pos.getX() + "," + pos.getY() + "," + pos.getZ());
            }
            return new HarnessInterventionOutcome(
                HarnessInterventionOutcome.Status.COMPLETED,
                true, true, brokenSoFar, 0, 0, startTick, tick, null, coords);
        }
        List<String> coords = new ArrayList<>();
        for (BlockPos pos : brokenBlocks) {
            coords.add(pos.getX() + "," + pos.getY() + "," + pos.getZ());
        }
        return new HarnessInterventionOutcome(
            HarnessInterventionOutcome.Status.IN_PROGRESS,
            true, true, brokenSoFar, 0, 0, startTick, tick, null, coords);
    }

    @Override
    public void cancel(long tick) {
        finished = true;
    }

    private void executeMining() {
        Block targetBlock = parseBlockId(targetBlockId);
        if (targetBlock == null) {
            targetBlock = Blocks.STONE;
        }

        int baseX = targetChunk.getStartX();
        int baseZ = targetChunk.getStartZ();

        // SYNTHETIC_INTERVENTION: Calls substrate perturbation bridge but does NOT
        // represent a genuine player block-breaking event. PlayerBlockBreakEvents.AFTER
        // is NOT invoked. This is for same-path substrate integration testing only.
        for (int radius = 0; radius < 8 && brokenSoFar < targetCount; radius++) {
            for (int dx = -radius; dx <= radius && brokenSoFar < targetCount; dx++) {
                for (int dz = -radius; dz <= radius && brokenSoFar < targetCount; dz++) {
                    if (Math.abs(dx) != radius && Math.abs(dz) != radius) continue;

                    int x = baseX + 8 + dx;
                    int z = baseZ + 8 + dz;

                    // Search from Y=60 down to Y=-54
                    for (int y = 60; y >= -54 && brokenSoFar < targetCount; y--) {
                        BlockPos pos = new BlockPos(x, y, z);
                        Block existing = world.getBlockState(pos).getBlock();

                        if (existing == targetBlock || (targetBlock == Blocks.STONE &&
                            (existing == Blocks.STONE || existing == Blocks.DEEPSLATE))) {
                            // Call the substrate perturbation bridge (same path as real mining)
                            // but this is NOT a genuine player event
                            boolean accepted = com.utdmod.research.ResearchPerturbationBridge.applyMiningPerturbation(
                                world, targetChunk, pos, dummyPlayer, targetBlockId);
                            if (accepted) {
                                // Then break the block
                                world.setBlockState(pos, Blocks.AIR.getDefaultState());
                                brokenBlocks.add(pos);
                                brokenSoFar++;
                            }
                        }
                    }
                }
            }
        }
    }

    private Block parseBlockId(String blockId) {
        if (blockId == null || blockId.isBlank()) return Blocks.STONE;
        // Diagnostic runner: resolve any registered block id so cross-dimension validation
        // (netherrack, end_stone, …) exercises the production perturbation path instead of
        // silently falling back to stone. Unknown ids fall back to stone, preserving prior
        // behaviour for malformed input.
        String normalized = blockId.trim();
        if (!normalized.contains(":")) {
            normalized = "minecraft:" + normalized;
        }
        Identifier identifier = Identifier.tryParse(normalized);
        if (identifier != null) {
            Block resolved = Registries.BLOCK.get(identifier);
            if (resolved != Blocks.AIR) {
                return resolved;
            }
        }
        return Blocks.STONE;
    }
}
