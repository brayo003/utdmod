package com.utdmod.marl;

import java.util.Arrays;

/** Immutable Minecraft observation sample with explicit provenance metadata. */
public final class MinecraftObservation {
    private final String schemaId;
    private final double[] features;
    private final long publishedEpochId;
    private final long publishedTick;
    private final long sampledServerTick;
    private final int chunkX;
    private final int chunkZ;
    private final double entityX;
    private final double entityZ;
    private final int chunkPresenceMask;
    private final boolean resourceSupported;

    public MinecraftObservation(String schemaId, double[] features, long publishedEpochId,
                                long publishedTick, long sampledServerTick,
                                int chunkX, int chunkZ, double entityX, double entityZ,
                                int chunkPresenceMask, boolean resourceSupported) {
        if (schemaId == null) throw new NullPointerException("schemaId");
        if (features == null || features.length != MinecraftObservationContract.DIMENSION) {
            throw new IllegalArgumentException("Minecraft observation must have 32 features");
        }
        this.schemaId = schemaId;
        this.features = features.clone();
        this.publishedEpochId = publishedEpochId;
        this.publishedTick = publishedTick;
        this.sampledServerTick = sampledServerTick;
        this.chunkX = chunkX;
        this.chunkZ = chunkZ;
        this.entityX = entityX;
        this.entityZ = entityZ;
        this.chunkPresenceMask = chunkPresenceMask;
        this.resourceSupported = resourceSupported;
    }

    public String schemaId() { return schemaId; }
    public double[] features() { return features.clone(); }
    public long publishedEpochId() { return publishedEpochId; }
    public long publishedTick() { return publishedTick; }
    public long sampledServerTick() { return sampledServerTick; }
    public int chunkX() { return chunkX; }
    public int chunkZ() { return chunkZ; }
    public double entityX() { return entityX; }
    public double entityZ() { return entityZ; }
    public int chunkPresenceMask() { return chunkPresenceMask; }
    public boolean resourceSupported() { return resourceSupported; }
    public boolean chunkPresent(int blockIndex) {
        return (chunkPresenceMask & (1 << blockIndex)) != 0;
    }

    public boolean finite() {
        for (double v : features) if (!Double.isFinite(v)) return false;
        return Double.isFinite(entityX) && Double.isFinite(entityZ);
    }

    @Override
    public String toString() {
        return "MinecraftObservation{" + schemaId + ", epoch=" + publishedEpochId
            + ", tick=" + publishedTick + ", chunk=(" + chunkX + "," + chunkZ + ")"
            + ", mask=" + chunkPresenceMask + ", features=" + Arrays.toString(features) + "}";
    }
}
