package com.utdmod.integration.scriptor;

import com.utdmod.api.SubstrateEvent;

import java.util.Properties;

/**
 * Bounded, operator-configurable limits for Scriptor spell-originated substrate actuation
 * (Phase G, G-D).
 *
 * <p>The directive requires that every Scriptor effect be <em>bounded</em> and
 * <em>configurable</em>. This class owns both: hard ceilings that can never be exceeded, and the
 * properties that a server operator may use to tune the effect below those ceilings. Values are
 * read from {@code utd-mod-config.properties} through {@link #load(Properties)}; a missing or
 * malformed entry leaves the documented default in place (never an unbounded or negative value).
 *
 * <p>Deliberately companion-free: it references no Scriptor type, so it is unit-testable headlessly
 * and is never part of the optional-classload graph.
 */
public final class ScriptorActuationConfig {

    // Property keys read from utd-mod-config.properties.
    public static final String KEY_ENABLED = "scriptor_actuation_enabled";
    public static final String KEY_MAX_MAGNITUDE = "scriptor_max_magnitude";
    public static final String KEY_TENSION_GAIN = "scriptor_tension_gain";
    public static final String KEY_BASE_MAGNITUDE = "scriptor_base_magnitude";
    public static final String KEY_TENSION_REFERENCE = "scriptor_tension_reference";
    public static final String KEY_TENSION_MIN_FACTOR = "scriptor_tension_min_factor";
    public static final String KEY_TENSION_MAX_FACTOR = "scriptor_tension_max_factor";

    /** Hard ceiling on any single Scriptor-submitted magnitude; can never exceed the core cap. */
    public static final double DEFAULT_MAX_MAGNITUDE = 0.5;

    /** Magnitude added per unit of local tension by {@code utdmod:infuse_region}. */
    public static final double DEFAULT_TENSION_GAIN = 1.0;

    /** Floor magnitude of {@code utdmod:infuse_region} and base scale of {@code tension_response}. */
    public static final double DEFAULT_BASE_MAGNITUDE = 0.05;

    /** Local tension at which {@code tension_response} saturates its amplification factor. */
    public static final double DEFAULT_TENSION_REFERENCE = 0.35;

    /** Lower bound of the {@code tension_response} amplification factor (attenuation). */
    public static final double DEFAULT_TENSION_MIN_FACTOR = 0.25;

    /** Upper bound of the {@code tension_response} amplification factor (amplification). */
    public static final double DEFAULT_TENSION_MAX_FACTOR = 2.0;

    private static final double HARD_FACTOR_CEILING = 100.0;

    /** Master switch for the whole Scriptor integration's actuation. */
    public static volatile boolean enabled = true;

    public static volatile double maxMagnitude = DEFAULT_MAX_MAGNITUDE;
    public static volatile double tensionGain = DEFAULT_TENSION_GAIN;
    public static volatile double baseMagnitude = DEFAULT_BASE_MAGNITUDE;
    public static volatile double tensionReference = DEFAULT_TENSION_REFERENCE;
    public static volatile double tensionMinFactor = DEFAULT_TENSION_MIN_FACTOR;
    public static volatile double tensionMaxFactor = DEFAULT_TENSION_MAX_FACTOR;

    private ScriptorActuationConfig() {}

    /**
     * Overlay the operator configuration onto the documented defaults. Every value is clamped to a
     * safe range; an absent or unparseable key is ignored so the bounded default survives.
     */
    public static void load(Properties props) {
        if (props == null) {
            return;
        }
        enabled = Boolean.parseBoolean(props.getProperty(KEY_ENABLED, Boolean.toString(enabled)));
        maxMagnitude = clamp(parse(props, KEY_MAX_MAGNITUDE, maxMagnitude), 0.0, SubstrateEvent.MAX_DISTURBANCE);
        tensionGain = clamp(parse(props, KEY_TENSION_GAIN, tensionGain), 0.0, HARD_FACTOR_CEILING);
        baseMagnitude = clamp(parse(props, KEY_BASE_MAGNITUDE, baseMagnitude), 0.0, SubstrateEvent.MAX_DISTURBANCE);
        tensionReference = clamp(parse(props, KEY_TENSION_REFERENCE, tensionReference), 1.0E-6, HARD_FACTOR_CEILING);
        tensionMinFactor = clamp(parse(props, KEY_TENSION_MIN_FACTOR, tensionMinFactor), 0.0, HARD_FACTOR_CEILING);
        tensionMaxFactor = clamp(parse(props, KEY_TENSION_MAX_FACTOR, tensionMaxFactor), 0.0, HARD_FACTOR_CEILING);
    }

    /** Test seam: restore the documented defaults. */
    public static void resetToDefaults() {
        enabled = true;
        maxMagnitude = DEFAULT_MAX_MAGNITUDE;
        tensionGain = DEFAULT_TENSION_GAIN;
        baseMagnitude = DEFAULT_BASE_MAGNITUDE;
        tensionReference = DEFAULT_TENSION_REFERENCE;
        tensionMinFactor = DEFAULT_TENSION_MIN_FACTOR;
        tensionMaxFactor = DEFAULT_TENSION_MAX_FACTOR;
    }

    private static double parse(Properties props, String key, double fallback) {
        String raw = props.getProperty(key);
        if (raw == null) {
            return fallback;
        }
        try {
            double value = Double.parseDouble(raw.trim());
            return Double.isFinite(value) ? value : fallback;
        } catch (NumberFormatException e) {
            return fallback;
        }
    }

    private static double clamp(double value, double lo, double hi) {
        if (!Double.isFinite(value)) {
            return lo;
        }
        return Math.min(hi, Math.max(lo, value));
    }
}
