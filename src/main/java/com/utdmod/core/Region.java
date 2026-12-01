package com.utdmod.core;

import com.utdmod.tension.TensionThresholds;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.registry.RegistryKey;
import net.minecraft.world.World;

import java.util.Collections;
import java.util.HashSet;
import java.util.Set;

/**
 * A connected component of active chunks.
 * Regions are views over substrate history — they summarize, not own, state.
 * All tension values are derived metrics computed from substrate variables.
 */
public final class Region {
    private final int id;
    /**
     * Stable identity across refreshes, independent of the ephemeral {@link #id}.
     *
     * <p>{@code id} is the telemetry/parity identifier and is reassigned 1..N on every refresh.
     * {@code identityId} is inherited from the best-overlap predecessor region (or allocated
     * fresh for a genuinely new component), so lifecycle, ecology history and player-entry
     * tracking survive a refresh even when the 1..N ids shift. It is additive: the legacy
     * {@code id} contract is unchanged.
     */
    private final int identityId;
    private final RegistryKey<World> worldKey;
    private final Set<ChunkPos> chunks;
    private final int chunkCount;
    /**
     * Order-independent content fingerprint of {@link #chunks}, computed once at construction.
     *
     * <p>Phase A4 uses it to decide in O(1) whether a persistent selection cursor still matches
     * the region membership. It is metadata only: no simulation decision reads it.
     */
    private final long membershipFingerprint;

    // Derived tension statistics (T = computeLocalTension() per chunk)
    private final double meanTension;
    private final double maxTension;
    private final double varianceTension;
    private final double activeFraction;

    // Substrate field statistics
    private final double meanDepth;
    private final double meanMemory;
    private final double meanActivation;
    private final double maxActivation;

    // Legacy geometry
    private final int fracturedChunks;
    private final int decoupledChunks;
    private final int stormChunks;
    private final double centroidX;
    private final double centroidZ;

    private int age;
    private long lastUpdatedTick;
    private double maturity;
    private double potential;

    private static final double MATURITY_ALPHA = 0.005;
    private static final double FRACTURED_DENSITY_BONUS = 0.10;
    private static final double STORM_DENSITY_BONUS = 0.14;
    private static final double CONTRIBUTION_FRACTURED_BONUS = 0.08;
    private static final double CONTRIBUTION_STORM_BONUS = 0.12;

    public Region(
        int id,
        RegistryKey<World> worldKey,
        Set<ChunkPos> chunks,
        double meanTension,
        double maxTension,
        double varianceTension,
        double activeFraction,
        double meanDepth,
        double meanMemory,
        double meanActivation,
        double maxActivation,
        int fracturedChunks,
        int decoupledChunks,
        int stormChunks,
        double centroidX,
        double centroidZ,
        int age,
        long lastUpdatedTick,
        double maturity
    ) {
        this(id, id, worldKey, chunks, meanTension, maxTension, varianceTension, activeFraction,
            meanDepth, meanMemory, meanActivation, maxActivation, fracturedChunks, decoupledChunks,
            stormChunks, centroidX, centroidZ, age, lastUpdatedTick, maturity);
    }

    public Region(
        int id,
        int identityId,
        RegistryKey<World> worldKey,
        Set<ChunkPos> chunks,
        double meanTension,
        double maxTension,
        double varianceTension,
        double activeFraction,
        double meanDepth,
        double meanMemory,
        double meanActivation,
        double maxActivation,
        int fracturedChunks,
        int decoupledChunks,
        int stormChunks,
        double centroidX,
        double centroidZ,
        int age,
        long lastUpdatedTick,
        double maturity
    ) {
        this.id = id;
        this.identityId = identityId;
        this.worldKey = worldKey;
        this.chunks = Collections.unmodifiableSet(new HashSet<>(chunks));
        this.chunkCount = this.chunks.size();
        this.membershipFingerprint = fingerprintMembership(this.chunks);
        this.meanTension = meanTension;
        this.maxTension = maxTension;
        this.varianceTension = varianceTension;
        this.activeFraction = activeFraction;
        this.meanDepth = meanDepth;
        this.meanMemory = meanMemory;
        this.meanActivation = meanActivation;
        this.maxActivation = maxActivation;
        this.fracturedChunks = fracturedChunks;
        this.decoupledChunks = decoupledChunks;
        this.stormChunks = stormChunks;
        this.centroidX = centroidX;
        this.centroidZ = centroidZ;
        this.age = Math.max(1, age);
        this.lastUpdatedTick = lastUpdatedTick;
        this.maturity = Math.max(0.0, maturity);
        this.potential = 0.0;
    }

    public int getId() { return id; }
    /** Stable cross-refresh identity; see {@link #identityId}. */
    public int getIdentityId() { return identityId; }
    public RegistryKey<World> getWorldKey() { return worldKey; }
    public Set<ChunkPos> getChunks() { return chunks; }
    public int getChunkCount() { return chunkCount; }

    /**
     * Order-independent fingerprint of the membership set. O(1) to read; used to invalidate
     * persistent selection cursors when a region's chunks change.
     */
    public long getMembershipFingerprint() { return membershipFingerprint; }

    /**
     * Copy of this region with extra chunk membership, used when a live identity absorbs loaded
     * dormant members during restoration.
     *
     * <p>Derived statistics are deliberately preserved from the active component rather than
     * recomputed: the added members are by definition below the formation threshold, and missing
     * or inactive substrate must not be folded in as zeros. Membership and identity are what the
     * restoration pass needs to keep continuous; the next active refresh re-derives statistics
     * from whichever chunks are actually active.
     */
    public Region withAdditionalChunks(Set<ChunkPos> extra) {
        if (extra == null || extra.isEmpty()) {
            return this;
        }
        Set<ChunkPos> merged = new HashSet<>(chunks);
        merged.addAll(extra);
        if (merged.size() == chunks.size()) {
            return this;
        }
        return new Region(id, identityId, worldKey, merged,
            meanTension, maxTension, varianceTension, activeFraction,
            meanDepth, meanMemory, meanActivation, maxActivation,
            fracturedChunks, decoupledChunks, stormChunks,
            centroidX, centroidZ, age, lastUpdatedTick, maturity);
    }

    /** Mean derived tension T = F(A,M,D,C,R) over all region chunks. */
    public double getMeanTension() { return meanTension; }
    /** Peak derived tension over all region chunks. */
    public double getMaxTension() { return maxTension; }
    /** Variance of derived tension — distinguishes uniform vs hotspot. */
    public double getVarianceTension() { return varianceTension; }
    /** Fraction of chunks above ACTIVE_TENSION_THRESHOLD. */
    public double getActiveFraction() { return activeFraction; }
    /** Mean substrate field depth — historical age of the region. */
    public double getMeanDepth() { return meanDepth; }
    /** Mean substrate memory — persistence of disturbance. */
    public double getMeanMemory() { return meanMemory; }
    /** Mean substrate activation. */
    public double getMeanActivation() { return meanActivation; }
    /** Peak substrate activation. */
    public double getMaxActivation() { return maxActivation; }

    /**
     * @deprecated Use {@link #getMeanTension()} — tension is now a derived metric.
     */
    @Deprecated
    public double getAverageTension() { return meanTension; }

    public int getFracturedChunks() { return fracturedChunks; }
    public int getDecoupledChunks() { return decoupledChunks; }
    public int getStormChunks() { return stormChunks; }
    public double getCentroidX() { return centroidX; }
    public double getCentroidZ() { return centroidZ; }
    public int getAge() { return age; }
    public long getLastUpdatedTick() { return lastUpdatedTick; }
    public double getMaturity() { return maturity; }
    public double getPotential() { return potential; }

    public double getFracturedDensity() {
        return chunkCount > 0 ? fracturedChunks / (double) chunkCount : 0.0;
    }

    public double getStormDensity() {
        return chunkCount > 0 ? stormChunks / (double) chunkCount : 0.0;
    }

    public double computePotential() {
        double sizeScale = Math.sqrt(Math.max(1, chunkCount));
        double densityBonus = 1.0 + FRACTURED_DENSITY_BONUS * getFracturedDensity()
                                  + STORM_DENSITY_BONUS * getStormDensity();
        return meanTension * sizeScale * densityBonus;
    }

    public void updateMaturity(long tick) {
        double p = computePotential();
        this.potential = p;
        this.maturity += MATURITY_ALPHA * (p - this.maturity);
        this.lastUpdatedTick = tick;
    }

    public double getContribution() {
        double densityBonus = 1.0 + CONTRIBUTION_FRACTURED_BONUS * getFracturedDensity()
                                  + CONTRIBUTION_STORM_BONUS * getStormDensity();
        return maturity * densityBonus;
    }

    /**
     * Order-independent fingerprint of membership. Sum and rotated XOR of a per-chunk mix plus
     * the cardinality; collision-resistant enough for cache invalidation, not a security hash.
     */
    private static long fingerprintMembership(Set<ChunkPos> chunks) {
        long sum = 0L;
        long xor = 0L;
        for (ChunkPos chunk : chunks) {
            long h = ((long) chunk.x << 32) ^ (chunk.z & 0xFFFFFFFFL);
            h ^= h >>> 33;
            h *= 0xff51afd7ed558ccdL;
            h ^= h >>> 33;
            sum += h;
            xor ^= Long.rotateLeft(h, 23);
        }
        long mixed = (sum * 0x9E3779B97F4A7C15L) ^ xor;
        mixed ^= mixed >>> 29;
        mixed += (long) chunks.size() * 0xC2B2AE3D27D4EB4FL;
        return mixed;
    }

    public RegionState getState() {
        if (maturity > 2.25 && age > 3200) {
            return RegionState.ANCIENT;
        }
        if (meanTension >= TensionThresholds.CHUNK_FRACTURED_THRESHOLD && chunkCount >= 6
                && fracturedChunks >= Math.max(1, chunkCount / 8)) {
            return RegionState.FRACTURED;
        }
        // Region age is not ecological pressure. It is a refresh counter, so using it as a
        // standalone STRAINED trigger made every sufficiently old region permanently STRAINED
        // regardless of substrate recovery (S3-B defect). Substrate tension and maturity remain
        // the only broad-state drivers; age still contributes to ANCIENT above.
        if (meanTension >= TensionThresholds.CHUNK_STRAINED_THRESHOLD || maturity > 0.5) {
            return RegionState.STRAINED;
        }
        if (meanTension >= 0.35 || maturity > 0.35) {
            return RegionState.GROWING;
        }
        return RegionState.DORMANT;
    }
}
