package com.utdmod.marl.taskd;

import net.minecraft.util.math.ChunkPos;

/** Exact corrected Task D geometry and relay-target validation. */
public final class TaskDGeometry {
    private TaskDGeometry() {}

    public static ChunkPos sourceChunk(int hiddenBit) {
        return hiddenBit == 0 ? TaskDContract.SITE_0 : TaskDContract.SITE_1;
    }

    public static ChunkPos oppositeSource(ChunkPos source) {
        if (TaskDContract.SITE_0.equals(source)) return TaskDContract.SITE_1;
        if (TaskDContract.SITE_1.equals(source)) return TaskDContract.SITE_0;
        throw new IllegalArgumentException("not a Task D source site: " + source);
    }

    public static ChunkPos relayChunkForAction(int action) {
        if (action == 1) return TaskDContract.RELAY_SITE_0;
        if (action == 2) return TaskDContract.RELAY_SITE_1;
        throw new IllegalArgumentException("action has no relay site: " + action);
    }

    public static ChunkPos oppositeRelay(ChunkPos relay) {
        if (TaskDContract.RELAY_SITE_0.equals(relay)) return TaskDContract.RELAY_SITE_1;
        if (TaskDContract.RELAY_SITE_1.equals(relay)) return TaskDContract.RELAY_SITE_0;
        throw new IllegalArgumentException("not a Task D relay site: " + relay);
    }

    public static boolean isSourceTarget(ChunkPos pos) {
        return TaskDContract.SITE_0.equals(pos) || TaskDContract.SITE_1.equals(pos);
    }

    public static boolean isRelayTarget(ChunkPos pos) {
        return TaskDContract.RELAY_SITE_0.equals(pos) || TaskDContract.RELAY_SITE_1.equals(pos);
    }

    public static void validateTargetForRole(TaskDRole role, ChunkPos target) {
        if (target == null) throw new IllegalArgumentException("target chunk is null");
        if (role == TaskDRole.PRODUCER && !isSourceTarget(target)) {
            throw new IllegalArgumentException("producer target must be SITE_0 or SITE_1: " + target);
        }
        if (role == TaskDRole.RELAY && !isRelayTarget(target)) {
            throw new IllegalArgumentException("relay target must be RELAY_SITE_0 or RELAY_SITE_1: " + target);
        }
        if (role == TaskDRole.DECIDER && !TaskDContract.RELAY_DECIDER.equals(target)) {
            throw new IllegalArgumentException("decider has no contribution target: " + target);
        }
    }
}
