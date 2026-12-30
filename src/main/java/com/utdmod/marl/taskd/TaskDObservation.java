package com.utdmod.marl.taskd;

import net.minecraft.util.math.ChunkPos;

import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Verified 10-D Task D observation with explicit provenance. A missing/unloaded environment
 * is never represented as an all-zero observation: adapters throw
 * {@link TaskDObservationUnavailableException}. Controlled zeroing is permitted only through
 * the explicitly labelled C_RELAY_CLEARED override.
 */
public final class TaskDObservation {
    private final String schemaId;
    private final double[] features;
    private final String receiverId;
    private final TaskDRole receiverRole;
    private final ChunkPos receiverChunk;
    private final long sampledServerTick;
    private final long publishedEpochId;
    private final long publishedTick;
    private final int chunkPresenceMask;
    private final boolean controlledOverride;
    private final String controlId;

    public TaskDObservation(String schemaId, double[] features, String receiverId,
                            TaskDRole receiverRole, ChunkPos receiverChunk,
                            long sampledServerTick, long publishedEpochId, long publishedTick,
                            int chunkPresenceMask, boolean controlledOverride, String controlId) {
        if (!TaskDContract.OBS_SCHEMA_ID.equals(schemaId)) {
            throw new TaskDObservationUnavailableException(
                TaskDObservationUnavailableException.Reason.INVALID_CONTRACT, receiverId,
                "schema mismatch: " + schemaId);
        }
        if (features == null || features.length != TaskDContract.FULL_DIM) {
            throw new TaskDObservationUnavailableException(
                TaskDObservationUnavailableException.Reason.INVALID_CONTRACT, receiverId,
                "expected " + TaskDContract.FULL_DIM + " features");
        }
        for (int i = 0; i < features.length; i++) {
            if (!Double.isFinite(features[i])) {
                throw new TaskDObservationUnavailableException(
                    TaskDObservationUnavailableException.Reason.NON_FINITE_SUBSTRATE, receiverId,
                    "non-finite feature[" + i + "]=" + features[i]);
            }
        }
        this.schemaId = schemaId;
        this.features = features.clone();
        this.receiverId = receiverId;
        this.receiverRole = receiverRole;
        this.receiverChunk = new ChunkPos(receiverChunk.x, receiverChunk.z);
        this.sampledServerTick = sampledServerTick;
        this.publishedEpochId = publishedEpochId;
        this.publishedTick = publishedTick;
        this.chunkPresenceMask = chunkPresenceMask;
        this.controlledOverride = controlledOverride;
        this.controlId = controlId;
    }

    public String schemaId() { return schemaId; }
    public double[] features() { return features.clone(); }
    public String receiverId() { return receiverId; }
    public TaskDRole receiverRole() { return receiverRole; }
    public ChunkPos receiverChunk() { return new ChunkPos(receiverChunk.x, receiverChunk.z); }
    public long sampledServerTick() { return sampledServerTick; }
    public long publishedEpochId() { return publishedEpochId; }
    public long publishedTick() { return publishedTick; }
    public int chunkPresenceMask() { return chunkPresenceMask; }
    public boolean controlledOverride() { return controlledOverride; }
    public String controlId() { return controlId; }

    public double[] substrateSlice() {
        return Arrays.copyOfRange(features, TaskDContract.ORDINARY_DIM, TaskDContract.FULL_DIM);
    }

    /** Explicit C_RELAY_CLEARED experimental control; labelled and never used for missing data. */
    public TaskDObservation withControlledSubstrateOverride(double[] replacementSubstrate,
                                                           String explicitControlId) {
        if (replacementSubstrate == null
            || replacementSubstrate.length != TaskDContract.SUBSTRATE_DIM) {
            throw new IllegalArgumentException("replacement substrate must be 6-D");
        }
        double[] next = features.clone();
        System.arraycopy(replacementSubstrate, 0, next, TaskDContract.ORDINARY_DIM,
            TaskDContract.SUBSTRATE_DIM);
        return new TaskDObservation(schemaId, next, receiverId, receiverRole, receiverChunk,
            sampledServerTick, publishedEpochId, publishedTick, chunkPresenceMask, true,
            explicitControlId);
    }

    public Map<String, Object> toMap() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("schema_id", schemaId);
        m.put("features", features.clone());
        m.put("ordinary_features", Arrays.copyOf(features, TaskDContract.ORDINARY_DIM));
        m.put("substrate_features", substrateSlice());
        m.put("receiver_id", receiverId);
        m.put("receiver_role", receiverRole.name());
        m.put("receiver_chunk", java.util.List.of(receiverChunk.x, receiverChunk.z));
        m.put("sampled_server_tick", sampledServerTick);
        m.put("published_epoch_id", publishedEpochId);
        m.put("published_tick", publishedTick);
        m.put("chunk_presence_mask", chunkPresenceMask);
        m.put("controlled_override", controlledOverride);
        m.put("control_id", controlId);
        return m;
    }
}
