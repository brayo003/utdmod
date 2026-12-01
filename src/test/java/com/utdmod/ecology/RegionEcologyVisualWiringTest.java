package com.utdmod.ecology;

import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.regex.Pattern;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Structural regression coverage for the ecological visual layer.
 *
 * <p>These are <b>not</b> gameplay proof. They only guard the engineering properties that are
 * easy to regress silently while editing the live manager:
 * <ul>
 *   <li>the visual layer is a pure, world-free class (no Minecraft imports, no mutable state);</li>
 *   <li>the live manager routes every degradation/recovery decision through it rather than through
 *       {@code world.random};</li>
 *   <li>the observational visual counters exist, so a gameplay run can attribute mutations to the
 *       visual layer instead of guessing.</li>
 * </ul>
 * Gameplay acceptance is established separately by the campaign evidence, never by this test.
 */
class RegionEcologyVisualWiringTest {

    private static final Path MANAGER =
        Path.of("src/main/java/com/utdmod/ecology/RegionEcologyManager.java");
    private static final Path PATTERN =
        Path.of("src/main/java/com/utdmod/ecology/VisualPattern.java");

    @Test
    void visualPatternIsPureAndWorldFree() throws Exception {
        assertTrue(Files.isRegularFile(PATTERN),
            "the source-level visual contract test must run from the project root");
        String source = Files.readString(PATTERN);
        assertFalse(source.contains("net.minecraft"),
            "VisualPattern must not depend on Minecraft classes, so its rules stay unit-testable");
        assertFalse(source.contains("ServerWorld"),
            "VisualPattern must not read a live world");
        assertFalse(source.contains("world.random"),
            "VisualPattern must not use a random source");
        assertFalse(source.contains("SuccessionModel.update"),
            "the visual layer must never advance succession state");
    }

    @Test
    void managerRoutesDecisionsThroughTheVisualLayerAndNotWorldRandom() throws Exception {
        String source = Files.readString(MANAGER);
        assertTrue(source.contains("VisualPattern.degradationPlan("),
            "degradation outcomes must come from the deterministic visual plan");
        assertTrue(source.contains("VisualPattern.recoveryPlan("),
            "recovery outcomes must come from the deterministic visual plan");
        assertFalse(source.contains("world.random."),
            "visual decisions must not fall back to the non-deterministic world RNG");
    }

    @Test
    void successionActionRoutesARecoveringUnitByItsOwnState() throws Exception {
        // Rule R (S3-B): the router must not let a blended degradation-family effective stage
        // re-present a genuinely recovering unit as degradation. applySuccessionAction requires a
        // live ServerWorld, so the guard is asserted at the source level, as for the other
        // world-dependent routing contracts in this class.
        String source = Files.readString(MANAGER);
        assertTrue(source.contains("succession.isRecovering()"),
            "Rule R: the router must consult the authoritative local succession state");
        assertTrue(source.contains("succession.stage().index()"),
            "Rule R: routing by the local state must use the local stage index, not only the blend");
        assertTrue(source.contains("policy == EcologyPolicy.ANCIENT || succession.isMature()"),
            "the ANCIENT/mature guard must be preserved ahead of the recovery routing");
    }

    @Test
    void flowerColumnsAreProtectedFromGroundExposure() throws Exception {
        String source = Files.readString(MANAGER);
        assertTrue(source.contains("private static boolean flowerAbove("),
            "a flower-aware guard must exist: excluding flowers from thinning is not enough, "
                + "because replacing the supporting block removes the flower through support physics");
        String guard = "!flowerAbove(world, surfacePos)";
        int count = source.split(Pattern.quote(guard), -1).length - 1;
        assertTrue(count >= 5,
            "every ground-exposure and ground-replacement write must consult the flower guard "
                + "(found " + count + " guarded sites)");
    }

    @Test
    void runtimeSnapshotExposesVisualCostAndComposition() {
        Map<String, Object> snapshot = RegionEcologyManager.runtimeSnapshot();
        assertTrue(snapshot.containsKey("visual_columns"));
        assertTrue(snapshot.containsKey("visual_exposed"));
        assertTrue(snapshot.containsKey("visual_transitional"));
        assertTrue(snapshot.containsKey("visual_refuges"));
        assertTrue(snapshot.containsKey("visual_restored"));
        assertTrue(snapshot.containsKey("visual_regrown"));
        assertTrue(snapshot.containsKey("visual_us_mean"),
            "the independent per-column visual cost must be measurable");
        assertTrue(snapshot.containsKey("visual_us_max"));
    }
}
