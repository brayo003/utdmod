package com.utdmod.marl.taskd;

import net.minecraft.util.math.ChunkPos;

import java.util.LinkedHashMap;
import java.util.Map;

/** Immutable record of one Task D substrate contribution. */
public final class TaskDContributionRecord {
    private final String experimentId;
    private final String producerId;
    private final TaskDRole role;
    private final ChunkPos target;
    private final int requestedCount;
    private final double computedImpulse;
    private final boolean applied;
    private final long atTick;
    private final String reason;

    public TaskDContributionRecord(String experimentId, String producerId, TaskDRole role,
                                   ChunkPos target, int requestedCount, double computedImpulse,
                                   boolean applied, long atTick, String reason) {
        this.experimentId = experimentId;
        this.producerId = producerId;
        this.role = role;
        this.target = target;
        this.requestedCount = requestedCount;
        this.computedImpulse = computedImpulse;
        this.applied = applied;
        this.atTick = atTick;
        this.reason = reason;
    }

    public String experimentId() { return experimentId; }
    public String producerId() { return producerId; }
    public TaskDRole role() { return role; }
    public ChunkPos target() { return target; }
    public int requestedCount() { return requestedCount; }
    public double computedImpulse() { return computedImpulse; }
    public boolean applied() { return applied; }
    public long atTick() { return atTick; }
    public String reason() { return reason; }

    public Map<String, Object> toMap() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("experiment_id", experimentId);
        m.put("producer_id", producerId);
        m.put("role", role.name());
        m.put("agent_id", role.agentId());
        m.put("target_chunk", java.util.List.of(target.x, target.z));
        m.put("requested_count", requestedCount);
        m.put("computed_impulse", computedImpulse);
        m.put("applied", applied);
        m.put("at_tick", atTick);
        m.put("reason", reason);
        m.put("per_unit_impulse", TaskDContract.PER_UNIT_IMPULSE);
        m.put("max_units", TaskDContract.MAX_UNITS);
        m.put("max_impulse_per_call", TaskDContract.MAX_IMPULSE_PER_CALL);
        return m;
    }
}
