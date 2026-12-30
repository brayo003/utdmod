package com.utdmod.marl.phase2;

/** Immutable Phase 2 observation sample with provenance metadata. */
public final class Phase2Observation {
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

    public Phase2Observation(String schemaId, double[] features, long publishedEpochId,
                             long publishedTick, long sampledServerTick, int chunkX, int chunkZ,
                             double entityX, double entityZ, int chunkPresenceMask,
                             boolean resourceSupported) {
        if (schemaId == null) throw new NullPointerException("schemaId");
        if (!Phase2ObservationContract.isSupportedSchema(schemaId)) {
            throw new IllegalArgumentException("unsupported Phase 2 observation schema: " + schemaId);
        }
        int expected = Phase2ObservationContract.expectedDimension(schemaId);
        if (features == null || features.length != expected) {
            throw new IllegalArgumentException("Phase 2 observation " + schemaId
                + " must have " + expected + " features");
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
    public int dimension() { return features.length; }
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
        return blockIndex >= 0 && blockIndex < 5 && (chunkPresenceMask & (1 << blockIndex)) != 0;
    }

    public boolean finite() {
        for (double value : features) {
            if (!Double.isFinite(value)) return false;
        }
        return Double.isFinite(entityX) && Double.isFinite(entityZ);
    }
}
