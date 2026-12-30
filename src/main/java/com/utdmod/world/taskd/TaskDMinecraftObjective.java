package com.utdmod.world.taskd;

import com.utdmod.entity.TaskDReceiverEntity;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.taskd.TaskDTelemetry;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.registry.Registries;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;

import java.util.LinkedHashMap;
import java.util.Map;

/** Performs and measures A2's consequential block interaction without exposing the hidden answer. */
public final class TaskDMinecraftObjective {
    public record ActionResult(boolean requested, boolean executed, boolean changedWorld,
                               int action, BlockPos target, String beforeBlock,
                               String afterBlock, String reason) {
        public static ActionResult unavailable(String reason) {
            return new ActionResult(false, false, false, -1, null, null, null, reason);
        }
    }

    private TaskDMinecraftObjective() { }

    public static int targetIndexForAction(int action) {
        return action == 1 ? 0 : action == 2 ? 1 : -1;
    }

    /** Restores only Task D's own stone markers to their verified air baseline. */
    public static void cleanup(ServerWorld world, BlockPos target0, BlockPos target1) {
        if (world == null) return;
        for (BlockPos pos : new BlockPos[]{target0, target1}) {
            if (pos != null && world.isChunkLoaded(pos)
                    && world.getBlockState(pos).isOf(Blocks.STONE)) {
                world.setBlockState(pos, Blocks.AIR.getDefaultState());
            }
        }
    }

    /**
     * Action 1 breaks target 0 and action 2 breaks target 1. The caller supplies only the
     * public target positions. This method has no hidden-bit or correct-answer parameter.
     */
    public static ActionResult execute(ServerWorld world, TaskDReceiverEntity receiver,
                                       int action, BlockPos target0, BlockPos target1) {
        if (world == null || receiver == null || target0 == null || target1 == null) {
            return ActionResult.unavailable("objective world, receiver, and both targets are required");
        }
        int targetIndex = targetIndexForAction(action);
        if (targetIndex < 0) {
            return record(world, receiver, new ActionResult(true, false, false, action, null, null, null,
                action == 0 ? "NOOP" : "INVALID_ACTION"));
        }
        BlockPos target = (targetIndex == 0 ? target0 : target1).toImmutable();
        if (!world.isChunkLoaded(target)) {
            return record(world, receiver, new ActionResult(true, false, false, action, target,
                null, null, "TARGET_CHUNK_UNLOADED"));
        }
        if (receiver.squaredDistanceTo(target.toCenterPos()) > 36.0) {
            return record(world, receiver, new ActionResult(true, false, false, action, target,
                null, null, "TARGET_OUT_OF_REACH"));
        }
        BlockState before = world.getBlockState(target);
        String beforeId = Registries.BLOCK.getId(before.getBlock()).toString();
        if (before.isAir()) {
            return record(world, receiver, new ActionResult(true, false, false, action,
                target, beforeId, beforeId, "TARGET_ALREADY_EMPTY"));
        }
        boolean broke = world.breakBlock(target, true, receiver);
        BlockState after = world.getBlockState(target);
        String afterId = Registries.BLOCK.getId(after.getBlock()).toString();
        boolean changed = !before.equals(after);
        return record(world, receiver, new ActionResult(true, broke && changed, changed,
            action, target, beforeId, afterId,
            broke && changed ? "BLOCK_REMOVED" : "WORLD_DID_NOT_CHANGE"));
    }

    private static ActionResult record(ServerWorld world, TaskDReceiverEntity receiver,
                                       ActionResult result) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("experiment_id", receiver.experimentId());
        event.put("trial_id", receiver.trialId());
        event.put("receiver_uuid", receiver.getUuidAsString());
        event.put("server_tick", TensionTraceClock.getServerTick() + 1L);
        event.put("requested_action", result.action());
        event.put("executed_action", result.executed() ? result.action() : null);
        event.put("target_block_pos", result.target() == null ? null :
            java.util.List.of(result.target().getX(), result.target().getY(), result.target().getZ()));
        event.put("initial_block", result.beforeBlock());
        event.put("resulting_block", result.afterBlock());
        event.put("world_changed", result.changedWorld());
        event.put("objective_completed", result.executed());
        event.put("reason", result.reason());
        TaskDTelemetry.getInstance().recordEvent("objective_state", event);
        if (result.requested()) {
            TaskDTelemetry.getInstance().recordEvent("action_executed", new LinkedHashMap<>(event));
        }
        return result;
    }
}
