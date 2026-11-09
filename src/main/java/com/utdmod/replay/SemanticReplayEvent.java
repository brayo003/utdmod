package com.utdmod.replay;

import com.utdmod.tension.AspectType;

import java.util.Collections;
import java.util.EnumMap;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

/**
 * Headless, Minecraft-free semantic event for offline field replay.
 * Magnitudes are already normalized at the fixture boundary.
 *
 * <p>Provenance and uncertainty are first-class and must survive load → replay → results.
 */
public final class SemanticReplayEvent {
    public final String eventId;
    public final long tick;
    public final int chunkX;
    public final int chunkZ;
    public final String eventType;
    public final String sourceId;
    public final double disturbanceMagnitude;
    public final Map<AspectType, Double> aspectInputs;
    public final EventProvenance provenance;
    /** Free-form certainty tag (e.g. reward_confirmed); may be empty. */
    public final String certainty;
    /** When true, results must not be used to retune production coefficients. */
    public final boolean calibrateCoefficients;
    /** Optional reference to an empirical source sequence id (for synthetic transforms). */
    public final String empiricalSourceRef;

    public SemanticReplayEvent(long tick, int chunkX, int chunkZ, String eventType, String sourceId,
                               double disturbanceMagnitude, Map<AspectType, Double> aspectInputs) {
        this(UUID.randomUUID().toString(), tick, chunkX, chunkZ, eventType, sourceId, disturbanceMagnitude, aspectInputs,
            EventProvenance.SYNTHETIC, "", false, null);
    }

    public SemanticReplayEvent(long tick, int chunkX, int chunkZ, String eventType, String sourceId,
                               double disturbanceMagnitude, Map<AspectType, Double> aspectInputs,
                               EventProvenance provenance, String certainty,
                               boolean calibrateCoefficients, String empiricalSourceRef) {
        this(UUID.randomUUID().toString(), tick, chunkX, chunkZ, eventType, sourceId, disturbanceMagnitude, aspectInputs,
            provenance, certainty, calibrateCoefficients, empiricalSourceRef);
    }

    public SemanticReplayEvent(String eventId, long tick, int chunkX, int chunkZ, String eventType, String sourceId,
                               double disturbanceMagnitude, Map<AspectType, Double> aspectInputs,
                               EventProvenance provenance, String certainty,
                               boolean calibrateCoefficients, String empiricalSourceRef) {
        this.eventId = eventId == null ? UUID.randomUUID().toString() : eventId;
        this.tick = tick;
        this.chunkX = chunkX;
        this.chunkZ = chunkZ;
        this.eventType = eventType == null ? "UNKNOWN" : eventType;
        this.sourceId = sourceId == null ? "synthetic" : sourceId;
        this.disturbanceMagnitude = disturbanceMagnitude;
        EnumMap<AspectType, Double> copy = new EnumMap<>(AspectType.class);
        if (aspectInputs != null) {
            copy.putAll(aspectInputs);
        }
        this.aspectInputs = Collections.unmodifiableMap(copy);
        this.provenance = provenance == null ? EventProvenance.SYNTHETIC : provenance;
        this.certainty = certainty == null ? "" : certainty;
        this.calibrateCoefficients = calibrateCoefficients;
        this.empiricalSourceRef = empiricalSourceRef;
    }

    public static SemanticReplayEvent impulse(long tick, double magnitude) {
        return new SemanticReplayEvent(UUID.randomUUID().toString(), tick, 0, 0, "IMPULSE", "synthetic", magnitude, null,
            EventProvenance.SYNTHETIC, "", false, null);
    }

    public static SemanticReplayEvent impulseWithAspect(long tick, double magnitude,
                                                       AspectType aspect, double aspectInput) {
        EnumMap<AspectType, Double> aspects = new EnumMap<>(AspectType.class);
        if (aspect != null && aspectInput > 0.0) {
            aspects.put(aspect, aspectInput);
        }
        return new SemanticReplayEvent(UUID.randomUUID().toString(), tick, 0, 0, "IMPULSE", "synthetic", magnitude, aspects,
            EventProvenance.SYNTHETIC, "", false, null);
    }

    public SemanticReplayEvent withProvenance(EventProvenance p, String certaintyTag) {
        return new SemanticReplayEvent(eventId, tick, chunkX, chunkZ, eventType, sourceId, disturbanceMagnitude,
            aspectInputs, p, certaintyTag, calibrateCoefficients, empiricalSourceRef);
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof SemanticReplayEvent that)) return false;
        return tick == that.tick && chunkX == that.chunkX && chunkZ == that.chunkZ
            && Double.compare(that.disturbanceMagnitude, disturbanceMagnitude) == 0
            && calibrateCoefficients == that.calibrateCoefficients
            && Objects.equals(eventId, that.eventId)
            && Objects.equals(eventType, that.eventType)
            && Objects.equals(sourceId, that.sourceId)
            && Objects.equals(aspectInputs, that.aspectInputs)
            && provenance == that.provenance
            && Objects.equals(certainty, that.certainty)
            && Objects.equals(empiricalSourceRef, that.empiricalSourceRef);
    }

    @Override
    public int hashCode() {
        return Objects.hash(eventId, tick, chunkX, chunkZ, eventType, sourceId, disturbanceMagnitude,
            aspectInputs, provenance, certainty, calibrateCoefficients, empiricalSourceRef);
    }
}
