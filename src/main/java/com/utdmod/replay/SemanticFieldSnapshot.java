package com.utdmod.replay;

import com.utdmod.tension.AspectType;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.SubstrateState;

import java.util.Collections;
import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Versioned field + aspect snapshot for telemetry / offline replay traces.
 *
 * <p><b>Integration phase</b>: consumers must read {@link #integrationPhase}. Live and
 * offline paths emit {@link #PHASE_POST_SUBSTRATE_POST_MODAL} so substrate and modal
 * values are from the same integration step (not mixed pre/post modal).
 */
public final class SemanticFieldSnapshot {
    /** Substrate written; modal integrateStep completed for this tick (or modal disabled). */
    public static final String PHASE_POST_SUBSTRATE_POST_MODAL = "post_substrate_post_modal";
    /** Substrate written; modal not yet stepped this tick (legacy / diagnostic only). */
    public static final String PHASE_POST_SUBSTRATE_PRE_MODAL = "post_substrate_pre_modal";

    public final int schemaVersion;
    public final long tick;
    public final int chunkX;
    public final int chunkZ;
    public final double activation;
    public final double memory;
    public final double depth;
    public final double baseline;
    public final double structuralResistance;
    public final double activationExposure;
    public final double flowExposure;
    public final double memoryTimerSeconds;
    public final double stabilityTimerSeconds;
    public final Map<AspectType, Double> aspectIntensities;
    public final Map<AspectType, Double> aspectExposures;
    /** Explicit integration-phase label; never null. */
    public final String integrationPhase;

    public SemanticFieldSnapshot(int schemaVersion, long tick, int chunkX, int chunkZ,
                                 double activation, double memory, double depth, double baseline,
                                 double structuralResistance, double activationExposure, double flowExposure,
                                 double memoryTimerSeconds, double stabilityTimerSeconds,
                                 Map<AspectType, Double> aspectIntensities,
                                 Map<AspectType, Double> aspectExposures) {
        this(schemaVersion, tick, chunkX, chunkZ, activation, memory, depth, baseline,
            structuralResistance, activationExposure, flowExposure, memoryTimerSeconds, stabilityTimerSeconds,
            aspectIntensities, aspectExposures, PHASE_POST_SUBSTRATE_POST_MODAL);
    }

    public SemanticFieldSnapshot(int schemaVersion, long tick, int chunkX, int chunkZ,
                                 double activation, double memory, double depth, double baseline,
                                 double structuralResistance, double activationExposure, double flowExposure,
                                 double memoryTimerSeconds, double stabilityTimerSeconds,
                                 Map<AspectType, Double> aspectIntensities,
                                 Map<AspectType, Double> aspectExposures,
                                 String integrationPhase) {
        this.schemaVersion = schemaVersion;
        this.tick = tick;
        this.chunkX = chunkX;
        this.chunkZ = chunkZ;
        this.activation = activation;
        this.memory = memory;
        this.depth = depth;
        this.baseline = baseline;
        this.structuralResistance = structuralResistance;
        this.activationExposure = activationExposure;
        this.flowExposure = flowExposure;
        this.memoryTimerSeconds = memoryTimerSeconds;
        this.stabilityTimerSeconds = stabilityTimerSeconds;
        this.aspectIntensities = freeze(aspectIntensities);
        this.aspectExposures = freeze(aspectExposures);
        this.integrationPhase = integrationPhase == null || integrationPhase.isBlank()
            ? PHASE_POST_SUBSTRATE_POST_MODAL : integrationPhase;
    }

    public static SemanticFieldSnapshot from(long tick, int chunkX, int chunkZ,
                                             SubstrateState state, ModalState modal) {
        return from(tick, chunkX, chunkZ, state, modal, PHASE_POST_SUBSTRATE_POST_MODAL);
    }

    public static SemanticFieldSnapshot from(long tick, int chunkX, int chunkZ,
                                             SubstrateState state, ModalState modal,
                                             String integrationPhase) {
        EnumMap<AspectType, Double> intensities = new EnumMap<>(AspectType.class);
        EnumMap<AspectType, Double> exposures = new EnumMap<>(AspectType.class);
        if (modal != null) {
            for (AspectType a : AspectType.values()) {
                intensities.put(a, modal.getIntensity(a));
                exposures.put(a, modal.getExposure(a));
            }
        }
        return new SemanticFieldSnapshot(
            SemanticTelemetrySchema.VERSION, tick, chunkX, chunkZ,
            state.getActivation(), state.getMemory(), state.getFieldDepth(), state.getBaseline(),
            state.getStructuralResistance(), state.getActivationExposure(), state.getFlowExposure(),
            state.getMemoryTimerSeconds(), state.getStabilityTimerSeconds(),
            intensities, exposures, integrationPhase);
    }

    public Map<String, Object> toMap() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("event", SemanticTelemetrySchema.EVENT_FIELD_SNAPSHOT);
        m.put("schema_version", schemaVersion);
        m.put("tick", tick);
        m.put("chunk_x", chunkX);
        m.put("chunk_z", chunkZ);
        m.put("integration_phase", integrationPhase);
        m.put("activation", activation);
        m.put("memory", memory);
        m.put("field_depth", depth);
        m.put("baseline", baseline);
        m.put("structural_resistance", structuralResistance);
        m.put("activation_exposure", activationExposure);
        m.put("flow_exposure", flowExposure);
        m.put("memory_timer_seconds", memoryTimerSeconds);
        m.put("stability_timer_seconds", stabilityTimerSeconds);
        if (!aspectIntensities.isEmpty()) {
            Map<String, Double> aspects = new LinkedHashMap<>();
            for (var e : aspectIntensities.entrySet()) {
                aspects.put(e.getKey().contractId, e.getValue());
            }
            m.put("aspect_intensities", aspects);
        }
        if (!aspectExposures.isEmpty()) {
            Map<String, Double> exposures = new LinkedHashMap<>();
            for (var e : aspectExposures.entrySet()) {
                exposures.put(e.getKey().contractId, e.getValue());
            }
            m.put("aspect_exposures", exposures);
        }
        return m;
    }

    private static Map<AspectType, Double> freeze(Map<AspectType, Double> src) {
        if (src == null || src.isEmpty()) {
            return Collections.emptyMap();
        }
        EnumMap<AspectType, Double> copy = new EnumMap<>(AspectType.class);
        copy.putAll(src);
        return Collections.unmodifiableMap(copy);
    }
}
