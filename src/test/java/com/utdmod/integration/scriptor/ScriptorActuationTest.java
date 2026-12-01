package com.utdmod.integration.scriptor;

import com.utdmod.api.SubstrateEvent;
import com.utdmod.api.UTDEnvironmentApi.Availability;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase G (G-D) proof for the Scriptor integration.
 *
 * <p>The Scriptor adapter classes reference Scriptor types and so cannot be loaded on the unit-test
 * runtime ({@code modCompileOnly} jars are not on {@code testRuntimeClasspath}). The behavioural
 * policy they delegate to ({@link SpellSubstrateMath}) is deliberately Scriptor-free and is proven
 * directly here; the adapters themselves are anchored to their source contract, mirroring the
 * technique used by {@code IntegrationActuationCoreTest}.
 */
class ScriptorActuationTest {

    private static final Path INFUSE =
        Path.of("src/main/java/com/utdmod/integration/scriptor/UTDInfuseRegionAction.java");
    private static final Path RESPONSE =
        Path.of("src/main/java/com/utdmod/integration/scriptor/UTDTensionResponseAction.java");
    private static final Path DESCRIPTOR =
        Path.of("src/main/java/com/utdmod/integration/scriptor/UTDRegionalDescriptor.java");
    private static final Path SUBJECT =
        Path.of("src/main/java/com/utdmod/integration/scriptor/UTDRegionTargetSubject.java");
    private static final Path INTEGRATION =
        Path.of("src/main/java/com/utdmod/integration/scriptor/UTDScriptorIntegration.java");

    @AfterEach
    void reset() {
        ScriptorActuationConfig.resetToDefaults();
    }

    // ---- eligibility -----------------------------------------------------------------------

    @Test
    void onlyLoadedChunksWithStoredSubstrateAreEligible() {
        assertTrue(SpellSubstrateMath.hasStoredSubstrate(env(Availability.AVAILABLE, 0.2, 0, "NONE")));
        assertTrue(SpellSubstrateMath.hasStoredSubstrate(env(Availability.NO_REGION, 0.2, 0, "NONE")));
        assertFalse(SpellSubstrateMath.hasStoredSubstrate(env(Availability.UNINITIALIZED, 0.2, 0, "NONE")));
        assertFalse(SpellSubstrateMath.hasStoredSubstrate(env(Availability.CHUNK_UNLOADED, 0.2, 0, "NONE")));
        assertFalse(SpellSubstrateMath.hasStoredSubstrate(env(Availability.UNAVAILABLE, 0.2, 0, "NONE")));
        assertFalse(SpellSubstrateMath.hasStoredSubstrate(null));
    }

    @Test
    void activeRegionRequiresRealRegionIdentity() {
        assertTrue(SpellSubstrateMath.hasActiveRegion(env(Availability.AVAILABLE, 0.2, 7, "ANCIENT")));
        assertFalse(SpellSubstrateMath.hasActiveRegion(env(Availability.NO_REGION, 0.2, 0, "NONE")),
            "a loaded chunk below the region threshold has no active region");
        assertFalse(SpellSubstrateMath.hasActiveRegion(env(Availability.UNINITIALIZED, 0.2, 0, "NONE")));
        assertFalse(SpellSubstrateMath.hasActiveRegion(null));
    }

    // ---- infuse_region ---------------------------------------------------------------------

    @Test
    void infuseMagnitudeFloorAndMonotonicity() {
        double base = 0.05;
        double gain = 1.0;
        double cap = 0.5;
        assertEquals(base, SpellSubstrateMath.infuseMagnitude(env(Availability.AVAILABLE, 0.0, 0, "NONE"), base, gain, cap),
            "zero tension yields the configured floor");
        double low = SpellSubstrateMath.infuseMagnitude(env(Availability.AVAILABLE, 0.1, 0, "NONE"), base, gain, cap);
        double high = SpellSubstrateMath.infuseMagnitude(env(Availability.AVAILABLE, 0.3, 0, "NONE"), base, gain, cap);
        assertTrue(high > low, "magnitude must rise with local tension");
        assertEquals(cap, SpellSubstrateMath.infuseMagnitude(env(Availability.AVAILABLE, 5.0, 0, "NONE"), base, gain, cap),
            "magnitude is capped at the configured ceiling");
    }

    @Test
    void infuseMagnitudeNeverExceedsCoreCapEvenWithUnsafeConfig() {
        double magnitude = SpellSubstrateMath.infuseMagnitude(
            env(Availability.AVAILABLE, 1000.0, 0, "NONE"), 5.0, 1000.0, 1000.0);
        assertTrue(magnitude <= SubstrateEvent.MAX_DISTURBANCE,
            "no configuration may exceed the core MAX_DISTURBANCE");
    }

    @Test
    void infuseMagnitudeIsZeroWhenIneligible() {
        assertEquals(0.0, SpellSubstrateMath.infuseMagnitude(env(Availability.UNINITIALIZED, 0.9, 0, "NONE"), 0.05, 1.0, 0.5));
        assertEquals(0.0, SpellSubstrateMath.infuseMagnitude(env(Availability.CHUNK_UNLOADED, 0.9, 0, "NONE"), 0.05, 1.0, 0.5));
        assertEquals(0.0, SpellSubstrateMath.infuseMagnitude(null, 0.05, 1.0, 0.5));
    }

    // ---- tension_response ------------------------------------------------------------------

    @Test
    void tensionFactorIsBoundedAndMonotonic() {
        double reference = 0.35;
        double min = 0.25;
        double max = 2.0;
        double atZero = SpellSubstrateMath.tensionFactor(env(Availability.AVAILABLE, 0.0, 0, "NONE"), reference, min, max);
        double atHalf = SpellSubstrateMath.tensionFactor(env(Availability.AVAILABLE, 0.175, 0, "NONE"), reference, min, max);
        double atSaturation = SpellSubstrateMath.tensionFactor(env(Availability.AVAILABLE, 0.35, 0, "NONE"), reference, min, max);
        double aboveSaturation = SpellSubstrateMath.tensionFactor(env(Availability.AVAILABLE, 5.0, 0, "NONE"), reference, min, max);

        assertEquals(min, atZero, 1e-9, "factor floor at zero tension");
        assertEquals(max, atSaturation, 1e-9, "factor ceiling at the reference tension");
        assertEquals(max, aboveSaturation, 1e-9, "factor saturates above the reference tension");
        assertTrue(atZero < atHalf && atHalf < atSaturation, "factor is monotonic in local tension");
        for (double f : new double[] {atZero, atHalf, atSaturation, aboveSaturation}) {
            assertTrue(f >= min && f <= max, "factor must stay within [min,max]");
        }
    }

    @Test
    void tensionResponseMagnitudeScalesWithinCap() {
        double base = 0.05;
        double reference = 0.35;
        double min = 0.25;
        double max = 2.0;
        double cap = 0.5;
        double low = SpellSubstrateMath.tensionResponseMagnitude(
            env(Availability.AVAILABLE, 0.0, 0, "NONE"), base, reference, min, max, cap);
        double high = SpellSubstrateMath.tensionResponseMagnitude(
            env(Availability.AVAILABLE, 0.35, 0, "NONE"), base, reference, min, max, cap);
        assertEquals(base * min, low, 1e-9);
        assertEquals(base * max, high, 1e-9);
        assertTrue(high > low, "response magnitude amplifies with local tension");
        assertTrue(high <= cap);
    }

    @Test
    void tensionResponseIsZeroWhenIneligible() {
        assertEquals(0.0, SpellSubstrateMath.tensionResponseMagnitude(
            env(Availability.UNINITIALIZED, 0.9, 0, "NONE"), 0.05, 0.35, 0.25, 2.0, 0.5));
        assertEquals(0.0, SpellSubstrateMath.tensionResponseMagnitude(
            null, 0.05, 0.35, 0.25, 2.0, 0.5));
    }

    @Test
    void clampMagnitudeRejectsNonPositiveAndNonFinite() {
        assertEquals(0.0, SpellSubstrateMath.clampMagnitude(-1.0));
        assertEquals(0.0, SpellSubstrateMath.clampMagnitude(0.0));
        assertEquals(0.0, SpellSubstrateMath.clampMagnitude(Double.NaN));
        assertEquals(SubstrateEvent.MAX_DISTURBANCE, SpellSubstrateMath.clampMagnitude(1000.0));
    }

    // ---- config ----------------------------------------------------------------------------

    @Test
    void configClampsUnsafeValuesAndIgnoresMalformedEntries() {
        Properties props = new Properties();
        props.setProperty(ScriptorActuationConfig.KEY_MAX_MAGNITUDE, "9999");          // > core cap
        props.setProperty(ScriptorActuationConfig.KEY_TENSION_GAIN, "-5");             // negative
        props.setProperty(ScriptorActuationConfig.KEY_TENSION_REFERENCE, "0");         // non-positive
        props.setProperty(ScriptorActuationConfig.KEY_TENSION_MIN_FACTOR, "not-a-number");
        props.setProperty(ScriptorActuationConfig.KEY_ENABLED, "false");
        ScriptorActuationConfig.load(props);

        assertTrue(ScriptorActuationConfig.maxMagnitude <= SubstrateEvent.MAX_DISTURBANCE);
        assertTrue(ScriptorActuationConfig.tensionGain >= 0.0);
        assertTrue(ScriptorActuationConfig.tensionReference > 0.0);
        assertEquals(ScriptorActuationConfig.DEFAULT_TENSION_MIN_FACTOR, ScriptorActuationConfig.tensionMinFactor,
            "a malformed entry falls back to the bounded default");
        assertFalse(ScriptorActuationConfig.enabled, "the enable switch is honoured");
    }

    @Test
    void configRoundTripsOperatorValueWithinBounds() {
        Properties props = new Properties();
        props.setProperty(ScriptorActuationConfig.KEY_MAX_MAGNITUDE, "0.25");
        props.setProperty(ScriptorActuationConfig.KEY_TENSION_GAIN, "0.5");
        ScriptorActuationConfig.load(props);
        assertEquals(0.25, ScriptorActuationConfig.maxMagnitude, 1e-9);
        assertEquals(0.5, ScriptorActuationConfig.tensionGain, 1e-9);
    }

    // ---- structural: adapter source contract ------------------------------------------------

    @Test
    void actionsSubmitBoundedActuationThroughTheRegisteredSource() throws Exception {
        for (Path path : new Path[] {INFUSE, RESPONSE}) {
            String source = Files.readString(path);
            assertTrue(source.contains("extends Action"), path + " must be a Scriptor Action");
            assertTrue(source.contains("UTDIntegrationActuation.submit"),
                path + " must submit through the integration gate");
            assertTrue(source.contains("IntegrationSourceRegistry.SCRIPTOR_SPELL"),
                path + " must use the registered scriptor source");
            assertTrue(source.contains("isChunkLoaded"), path + " must check the chunk is loaded");
            assertFalse(source.contains("getChunk("),
                path + " must never force-load a chunk to cast");
        }
    }

    @Test
    void descriptorImplementsCastContextAndChecksRegion() throws Exception {
        String source = Files.readString(DESCRIPTOR);
        assertTrue(source.contains("implements CastDescriptor"),
            "a bare descriptor has no effect; the word must use the contextual CastDescriptor hook");
        assertTrue(source.contains("cannotCast"));
        assertTrue(source.contains("hasActiveRegion"));
    }

    @Test
    void subjectValidatesTargetAgainstRegion() throws Exception {
        String source = Files.readString(SUBJECT);
        assertTrue(source.contains("extends Subject"));
        assertTrue(source.contains("getTargets"));
        assertTrue(source.contains("hasActiveRegion"));
        assertTrue(source.contains("getFinalTargetable"));
    }

    @Test
    void integrationRegistersAllFourWordsAndTheSource() throws Exception {
        String source = Files.readString(INTEGRATION);
        for (String id : new String[] {"infuse_region", "tension_response", "regional", "region_target"}) {
            assertTrue(source.contains(id), "the integration must register word '" + id + "'");
        }
        assertTrue(source.contains("IntegrationSourceRegistry.register(IntegrationSourceRegistry.SCRIPTOR_SPELL)"),
            "the integration must register the scriptor actuation source");
    }

    private static EnvironmentSnapshot env(Availability availability, double tension, int regionIdentity, String state) {
        return new EnvironmentSnapshot(
            availability, "minecraft:overworld", 0, 0,
            tension, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            regionIdentity, state, 0, 0.0, 0,
            0L, 0L, 0L, 0L, 0L, 0L);
    }
}
