package com.utdmod.integration.scriptor;

import com.utdmod.api.SubstrateEvent;
import com.utdmod.api.UTDEnvironmentApi;
import com.utdmod.api.UTDEnvironmentApi.Availability;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;

/**
 * Companion-free decision math backing the Scriptor words (Phase G, G-D).
 *
 * <p>This class holds the <em>entire</em> behavioural policy of the Scriptor integration: whether a
 * chunk is eligible, and how a bounded magnitude is derived from real UTD variables. The Scriptor
 * adapter classes ({@code UTDInfuseRegionAction}, {@code UTDTensionResponseAction},
 * {@code UTDRegionalDescriptor}, {@code UTDRegionTargetSubject}) only resolve a world and a chunk
 * and delegate here, which is what makes the policy verifiable on the unit-test runtime where the
 * Scriptor jar is absent.
 *
 * <p><b>Missing state is never a genuine zero.</b> Only a loaded chunk carrying real stored
 * substrate ({@link Availability#AVAILABLE} or {@link Availability#NO_REGION}) is eligible. A
 * {@code UNINITIALIZED}, {@code CHUNK_UNLOADED} or {@code UNAVAILABLE} snapshot produces no
 * actuation at all.
 *
 * <p>Every returned magnitude is clamped to {@code [0, }{@link SubstrateEvent#MAX_DISTURBANCE}{@code ]},
 * so no word can ever submit an out-of-contract perturbation.
 */
public final class SpellSubstrateMath {

    private SpellSubstrateMath() {}

    /** @return whether the snapshot is backed by a loaded chunk with real stored substrate. */
    public static boolean hasStoredSubstrate(EnvironmentSnapshot env) {
        if (env == null) {
            return false;
        }
        Availability availability = env.availability();
        return availability == Availability.AVAILABLE || availability == Availability.NO_REGION;
    }

    /** @return whether the chunk carries a genuine active UTD region ({@code regionIdentity > 0}). */
    public static boolean hasActiveRegion(EnvironmentSnapshot env) {
        return hasStoredSubstrate(env) && env.hasRegion();
    }

    /** Clamp a raw magnitude into {@code [0, MAX_DISTURBANCE]}; NaN and negatives become {@code 0}. */
    public static double clampMagnitude(double raw) {
        if (!(raw > 0.0)) {
            return 0.0;
        }
        return Math.min(raw, SubstrateEvent.MAX_DISTURBANCE);
    }

    /**
     * {@code utdmod:infuse_region} magnitude: a configured floor plus a configured gain times the
     * local tension {@code T(x)}, bounded by both the configured cap and the core cap.
     */
    public static double infuseMagnitude(EnvironmentSnapshot env, double base, double gain, double cap) {
        if (!hasStoredSubstrate(env)) {
            return 0.0;
        }
        double ceiling = Math.min(clampMagnitude(cap), SubstrateEvent.MAX_DISTURBANCE);
        double raw = Math.max(0.0, base) + Math.max(0.0, gain) * Math.max(0.0, env.localTension());
        return Math.min(clampMagnitude(raw), ceiling);
    }

    /**
     * {@code utdmod:tension_response} amplification factor: a bounded, monotonic function of local
     * tension normalised by the reference tension. Ineligible state yields the attenuation floor.
     */
    public static double tensionFactor(EnvironmentSnapshot env, double reference, double minFactor, double maxFactor) {
        double lo = Math.max(0.0, Math.min(minFactor, maxFactor));
        double hi = Math.max(0.0, Math.max(minFactor, maxFactor));
        if (!hasStoredSubstrate(env) || !(reference > 0.0)) {
            return lo;
        }
        double normalised = env.localTension() / reference;
        if (normalised < 0.0) {
            normalised = 0.0;
        }
        if (normalised > 1.0) {
            normalised = 1.0;
        }
        return lo + (hi - lo) * normalised;
    }

    /**
     * {@code utdmod:tension_response} magnitude: the configured base scaled by the bounded tension
     * factor, then clamped by the configured cap and the core cap.
     */
    public static double tensionResponseMagnitude(EnvironmentSnapshot env, double base, double reference,
                                                  double minFactor, double maxFactor, double cap) {
        if (!hasStoredSubstrate(env)) {
            return 0.0;
        }
        double ceiling = Math.min(clampMagnitude(cap), SubstrateEvent.MAX_DISTURBANCE);
        double factor = tensionFactor(env, reference, minFactor, maxFactor);
        return Math.min(clampMagnitude(Math.max(0.0, base) * factor), ceiling);
    }
}
