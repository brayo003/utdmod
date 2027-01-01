package com.utdmod.marl.phase10;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/** Explicit stage eligibility supplied by the experiment scheduler; no cue/action fields. */
public final class Phase10StageRegistry {
    public record Assignment(String episodeId, int stageId, double destinationX, double destinationZ) {}
    private static final Map<UUID, Assignment> STAGES = new ConcurrentHashMap<>();
    private Phase10StageRegistry() {}

    public static void set(UUID agentId, int stageId) {
        set(agentId, "unspecified", stageId, Double.NaN, Double.NaN);
    }
    public static void set(UUID agentId, String episodeId, int stageId,
                           double destinationX, double destinationZ) {
        if (agentId == null) throw new NullPointerException("agentId");
        if (stageId < 0 || stageId >= Phase10ObservationContract.STAGE_DIMENSION) {
            throw new IllegalArgumentException("invalid Phase 10 stage " + stageId);
        }
        STAGES.put(agentId, new Assignment(episodeId, stageId, destinationX, destinationZ));
    }
    public static Assignment assignment(UUID agentId) { return STAGES.get(agentId); }
    public static void remove(UUID agentId) { if (agentId != null) STAGES.remove(agentId); }
    public static void clear() { STAGES.clear(); }
}
