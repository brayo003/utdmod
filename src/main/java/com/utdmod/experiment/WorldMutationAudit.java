package com.utdmod.experiment;

import net.minecraft.world.World;
import net.minecraft.block.BlockState;
import net.minecraft.util.math.BlockPos;

import java.util.LinkedHashMap;
import java.util.Map;

/** Lightweight read-only observation helpers for UTD world-mutation attribution. */
public final class WorldMutationAudit {
    private WorldMutationAudit() {}

    public static void mutation(World world, String subsystem, String clazz, String method,
                                BlockPos pos, String category, BlockState prev, BlockState result,
                                String triggerId, String policyState) {
        try {
            Map<String, Object> f = new LinkedHashMap<>();
            f.put("tick", world.getTime());
            f.put("world", String.valueOf(world));
            f.put("x", pos.getX()); f.put("y", pos.getY()); f.put("z", pos.getZ());
            f.put("chunk", (pos.getX() >> 4) + "," + (pos.getZ() >> 4));
            f.put("category", category);
            f.put("prev", prev == null ? "null" : prev.getBlock().getTranslationKey());
            f.put("result", result == null ? "null" : result.getBlock().getTranslationKey());
            if (triggerId != null) f.put("triggerEventId", triggerId);
            if (policyState != null) f.put("policy", policyState);
            CausalMutationTelemetry.getInstance().emit("causal_mutation", subsystem, clazz, method, f);
        } catch (Throwable t) { /* telemetry must never change simulation */ }
    }

    /** Convenience overload: allocates a fresh causal trace id, no policy context. */
    public static void mutation(World world, String subsystem, String clazz, String method,
                                BlockPos pos, String category, BlockState prev, BlockState result) {
        mutation(world, subsystem, clazz, method, pos, category, prev, result, newTraceId(), null);
    }

    /**
     * Record a non-mutating causal stage (mining-history update, policy evaluation, scheduler
     * selection, vegetation decision) so the intervention-to-mutation chain has its intermediate
     * stages in the same JSONL stream as the mutations themselves.
     */
    public static void event(World world, String subsystem, String clazz, String method,
                             String event, Map<String, Object> fields) {
        try {
            Map<String, Object> f = new LinkedHashMap<>();
            f.put("tick", world == null ? -1L : world.getTime());
            if (world != null) f.put("world", String.valueOf(world));
            f.put("traceId", newTraceId());
            if (fields != null) f.putAll(fields);
            CausalMutationTelemetry.getInstance().emit(event, subsystem, clazz, method, f);
        } catch (Throwable t) { /* telemetry must never change simulation */ }
    }

    public static String newTraceId() {
        try { return CausalMutationTelemetry.getInstance().newTraceId(); } catch (Throwable t) { return null; }
    }
}
