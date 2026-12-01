package com.utdmod.integration.justquests;

import com.utdmod.api.EcologySnapshot;
import com.utdmod.api.SnapshotAvailability;
import com.utdmod.api.UTDEnvironmentApi;
import com.utdmod.api.UTDEnvironmentApi.Availability;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;
import org.junit.jupiter.api.Test;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Headless proof for the companion-free predicates backing the JustQuests objectives.
 *
 * <p>The objective records themselves reference JustQuests types and so cannot be loaded on the unit
 * test runtime ({@code modCompileOnly} jars are not on {@code testRuntimeClasspath}). The evaluation
 * logic they delegate to is deliberately free of any JustQuests type, which is what makes it
 * verifiable here.
 */
class JustQuestsRuleTest {

    // ---- RegionStateRule / UTDDiscoverRegionObjective (discover_region) ----

    @Test
    void regionStateRequiresRegionWhenConfigured() {
        RegionStateRule rule = new RegionStateRule(Optional.of("ANCIENT"), 100, 0.5, 4, true);
        assertFalse(rule.matches(env(Availability.NO_REGION, 0, "NONE", 0, 0.0, 0)));
        assertTrue(rule.matches(env(Availability.AVAILABLE, 7, "ANCIENT", 100, 0.5, 4)));
    }

    @Test
    void regionStateCanOptOutOfRegionRequirement() {
        RegionStateRule rule = new RegionStateRule(Optional.empty(), 0, 0.0, 0, false);
        assertTrue(rule.matches(env(Availability.NO_REGION, 0, "NONE", 0, 0.0, 0)),
            "requireRegion=false must accept a loaded chunk with no region");
    }

    @Test
    void regionStateStateNameIsCaseInsensitive() {
        RegionStateRule rule = new RegionStateRule(Optional.of("ancient"), 0, 0.0, 0, true);
        assertTrue(rule.matches(env(Availability.AVAILABLE, 3, "ANCIENT", 0, 0.0, 0)));
    }

    @Test
    void regionStateEnforcesEveryThreshold() {
        assertFalse(new RegionStateRule(Optional.of("ANCIENT"), 101, 0.0, 0, true)
            .matches(env(Availability.AVAILABLE, 3, "ANCIENT", 100, 0.0, 0)), "age below minimum");
        assertFalse(new RegionStateRule(Optional.of("ANCIENT"), 0, 0.6, 0, true)
            .matches(env(Availability.AVAILABLE, 3, "ANCIENT", 0, 0.5, 0)), "maturity below minimum");
        assertFalse(new RegionStateRule(Optional.of("ANCIENT"), 0, 0.0, 5, true)
            .matches(env(Availability.AVAILABLE, 3, "ANCIENT", 0, 0.0, 4)), "chunks below minimum");
        assertFalse(new RegionStateRule(Optional.of("YOUNG"), 0, 0.0, 0, true)
            .matches(env(Availability.AVAILABLE, 3, "ANCIENT", 0, 0.0, 0)), "state mismatch");
    }

    @Test
    void regionStateRejectsNullAndUnavailable() {
        RegionStateRule rule = new RegionStateRule(Optional.empty(), 0, 0.0, 0, false);
        assertFalse(rule.matches(null));
        assertFalse(rule.matches(env(Availability.UNAVAILABLE, 0, "NONE", 0, 0.0, 0)));
        assertFalse(rule.matches(env(Availability.UNINITIALIZED, 0, "NONE", 0, 0.0, 0)));
    }

    // ---- SubstrateRule / UTDSubstrateConditionObjective (substrate_condition) ----

    @Test
    void substrateConditionRequiresAllMinima() {
        SubstrateRule rule = new SubstrateRule(0.10, 0.02, 0.01, 0.005, 0.001);
        assertTrue(rule.matches(substrate(Availability.AVAILABLE, 0.10, 0.02, 0.01, 0.005, 0.001)),
            "equal-to-minimum must match (no strict inequality)");
        assertFalse(rule.matches(substrate(Availability.AVAILABLE, 0.09, 0.02, 0.01, 0.005, 0.001)));
        assertFalse(rule.matches(substrate(Availability.AVAILABLE, 0.10, 0.01, 0.01, 0.005, 0.001)));
        assertFalse(rule.matches(substrate(Availability.AVAILABLE, 0.10, 0.02, 0.009, 0.005, 0.001)));
        assertFalse(rule.matches(substrate(Availability.AVAILABLE, 0.10, 0.02, 0.01, 0.004, 0.001)));
        assertFalse(rule.matches(substrate(Availability.AVAILABLE, 0.10, 0.02, 0.01, 0.005, 0.0009)));
    }

    @Test
    void substrateConditionAcceptsLoadedChunkWithoutRegionButNotMissingState() {
        SubstrateRule rule = new SubstrateRule(0.10, 0.02, 0.01, 0.005, 0.001);
        assertTrue(rule.matches(substrate(Availability.NO_REGION, 0.10, 0.02, 0.01, 0.005, 0.001)),
            "NO_REGION still carries valid substrate fields and is eligible");
        assertFalse(rule.matches(substrate(Availability.UNINITIALIZED, 1.0, 1.0, 1.0, 1.0, 1.0)),
            "a loaded-but-uninitialized chunk must never satisfy a substrate quest");
        assertFalse(rule.matches(substrate(Availability.CHUNK_UNLOADED, 1.0, 1.0, 1.0, 1.0, 1.0)));
        assertFalse(rule.matches(substrate(Availability.UNAVAILABLE, 1.0, 1.0, 1.0, 1.0, 1.0)));
        assertFalse(rule.matches(null));
    }

    // ---- SuccessionRule / UTDSuccessionObjective (succession_stage) ----

    @Test
    void successionRequiresAvailableLocalUnit() {
        SuccessionRule rule = new SuccessionRule(Optional.of("FOREST"), 2);
        assertTrue(rule.matches(ecology(SnapshotAvailability.AVAILABLE, "FOREST", 2)));
        assertFalse(rule.matches(ecology(SnapshotAvailability.UNINITIALIZED, "FOREST", 2)));
        assertFalse(rule.matches(ecology(SnapshotAvailability.UNAVAILABLE, "FOREST", 2)));
        assertFalse(rule.matches(null));
    }

    @Test
    void successionEnforcesStageAndIndex() {
        SuccessionRule rule = new SuccessionRule(Optional.of("FOREST"), 2);
        assertFalse(rule.matches(ecology(SnapshotAvailability.AVAILABLE, "FOREST", 1)), "index below minimum");
        assertFalse(rule.matches(ecology(SnapshotAvailability.AVAILABLE, "GRASSLAND", 5)), "stage mismatch");
        assertTrue(new SuccessionRule(Optional.empty(), 3)
            .matches(ecology(SnapshotAvailability.AVAILABLE, "ANYTHING", 3)), "empty stage means any");
    }

    // ---- objective amount() contract ----

    @Test
    void ruleAmountIsBinary() {
        RegionStateRule region = new RegionStateRule(Optional.of("ANCIENT"), 0, 0.0, 0, true);
        assertEquals(1, region.amount(env(Availability.AVAILABLE, 1, "ANCIENT", 0, 0.0, 0)));
        assertEquals(0, region.amount(env(Availability.NO_REGION, 0, "NONE", 0, 0.0, 0)));

        SubstrateRule substrate = new SubstrateRule(0.5, 0.0, 0.0, 0.0, 0.0);
        assertEquals(1, substrate.amount(substrate(Availability.AVAILABLE, 0.5, 0.0, 0.0, 0.0, 0.0)));
        assertEquals(0, substrate.amount(substrate(Availability.AVAILABLE, 0.4, 0.0, 0.0, 0.0, 0.0)));

        SuccessionRule succession = new SuccessionRule(Optional.empty(), 3);
        assertEquals(1, succession.amount(ecology(SnapshotAvailability.AVAILABLE, "FOREST", 3)));
        assertEquals(0, succession.amount(ecology(SnapshotAvailability.AVAILABLE, "FOREST", 2)));
    }

    // ---- helpers ----

    private static EnvironmentSnapshot env(Availability availability, int regionIdentity, String state,
                                           int age, double maturity, int chunks) {
        return new EnvironmentSnapshot(
            availability, "minecraft:overworld", 0, 0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            regionIdentity, state, age, maturity, chunks,
            0, 0, 0, 0, 0, 0);
    }

    private static EnvironmentSnapshot substrate(Availability availability, double tension, double activation,
                                                 double memory, double fieldDepth, double resistance) {
        return new EnvironmentSnapshot(
            availability, "minecraft:overworld", 0, 0,
            tension, activation, memory, fieldDepth, 0.001, resistance, 0.0,
            0, "NONE", 0, 0.0, 0,
            0, 0, 0, 0, 0, 0);
    }

    private static EcologySnapshot ecology(SnapshotAvailability availability, String stage, int stageIndex) {
        return new EcologySnapshot(
            availability, "minecraft:overworld", 0, 0, 0L,
            stage, stageIndex, "NONE",
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0L,
            false,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, null, 0L, 0L);
    }
}
