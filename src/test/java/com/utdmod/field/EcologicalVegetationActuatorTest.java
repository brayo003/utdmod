package com.utdmod.field;

import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.core.TerrainMutationSafety.GroundMaterial;
import com.utdmod.experiment.ActuatorOutcome;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Pure-logic coverage for the AWE-5 vegetation actuator.
 *
 * <p>The block-writing path requires a live {@code ServerWorld}, which this source set cannot
 * construct (the Minecraft block registry is not initialisable here). These tests therefore cover
 * the complete decision, determinism, boundedness and site-safety contract. The production call
 * path and the actual world write are covered by the AWE-5 evidence harness and documented as
 * runtime-only.
 */
class EcologicalVegetationActuatorTest {

    @AfterEach
    void reset() {
        EcologicalVegetationActuator.resetDiagnostics();
    }

    private static VegetationEstablishment.State state(
        double activation, double memory, double deepHistory, double stress,
        double vegetation, double soil, double propagule, int stage,
        boolean mature, boolean recovering) {
        return new VegetationEstablishment.State(
            activation, memory, deepHistory, stress, 0.5, 0.4,
            0.2, propagule, vegetation, 0.8, soil, stage, mature, recovering);
    }

    @Test
    void actuatorIdIsEcologicalVegetation() {
        assertEquals("ecological_vegetation", new EcologicalVegetationActuator().getId());
    }

    @Test
    void nullInputsAreSafe() {
        EcologicalVegetationActuator actuator = new EcologicalVegetationActuator();
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, actuator.actuate(null, null));
    }

    @Test
    void immatureSubstrateNeverEstablishes() {
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(
            state(0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0, false, false));
        assertEquals(VegetationEstablishment.Cover.NONE, decision.cover());
        assertFalse(decision.establishes());
    }

    @Test
    void highStressSuppressesEstablishmentEvenOnDeepHistory() {
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(
            state(0.02, 0.3, 0.8, 0.9, 1.0, 0.6, 0.05, 4, false, false));
        assertEquals(VegetationEstablishment.Cover.NONE, decision.cover(),
            "a degrading substrate must not establish new visible cover");
    }

    @Test
    void barrenLocalVegetationMustRecoverFirst() {
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(
            state(0.02, 0.3, 0.8, 0.2, 0.1, 0.6, 0.05, 2, false, false));
        assertEquals(VegetationEstablishment.Cover.NONE, decision.cover());
    }

    @Test
    void establishedSubstrateProducesHerbaceousCover() {
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(
            state(0.02, 0.10, 0.30, 0.15, 0.9, 0.15, 0.0, 0, false, false));
        assertTrue(decision.establishes());
        assertEquals(VegetationEstablishment.Cover.SHORT_GRASS, decision.cover());
    }

    @Test
    void deepSubstrateWithPropagulesProducesWoodyCover() {
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(
            state(0.02, 0.25, 0.70, 0.15, 0.95, 0.20, 0.05, 2, false, false));
        assertEquals(VegetationEstablishment.Cover.OAK_SAPLING, decision.cover());
    }

    @Test
    void deepSubstrateWithoutPropagulesNeedsDevelopedSoilForWoodyCover() {
        VegetationEstablishment.Decision noSource = VegetationEstablishment.decide(
            state(0.02, 0.25, 0.70, 0.15, 0.95, 0.10, 0.0, 2, false, false));
        assertNotEquals(VegetationEstablishment.Cover.OAK_SAPLING, noSource.cover(),
            "woody cover requires an actual propagule source or developed local soil");

        VegetationEstablishment.Decision developedSoil = VegetationEstablishment.decide(
            state(0.02, 0.25, 0.70, 0.15, 0.95, 0.40, 0.0, 2, false, false));
        assertEquals(VegetationEstablishment.Cover.OAK_SAPLING, developedSoil.cover());
    }

    @Test
    void matureSubstrateProducesAncientCover() {
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(
            state(0.02, 0.3, 0.85, 0.1, 1.0, 0.6, 0.05, 0, true, false));
        assertEquals(VegetationEstablishment.Cover.MOSS_CARPET, decision.cover());
    }

    // -----------------------------------------------------------------------
    // 2026-12-03 gate correction (D-2/D-9): authorization is D + calmness;
    // memory is no longer an unconditional gate.
    // -----------------------------------------------------------------------

    @Test
    void historicallyDisturbedNowCalmEstablishesDespiteLowMemory() {
        // deepHistory 0.5 authorizes; memory 0.01 (far below the retired
        // MIN_MEMORY 0.04) no longer blocks recovery; activation 0.01 = calm.
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(
            state(0.01, 0.01, 0.50, 0.20, 0.8, 0.40, 0.0, 0, false, false));
        assertTrue(decision.establishes(),
            "a historically disturbed but currently calm site must be able to recover");
        assertEquals(VegetationEstablishment.Cover.SHORT_GRASS, decision.cover());
    }

    @Test
    void currentlyDisturbedSiteIsRejectedEvenWithDeepHistory() {
        // activation 0.08 = a walking/mining-level current disturbance:
        // never authorized regardless of structural history (D-9).
        VegetationEstablishment.Decision decision = VegetationEstablishment.decide(
            state(0.08, 0.30, 0.80, 0.20, 1.0, 0.50, 0.05, 2, false, false));
        assertEquals(VegetationEstablishment.Cover.NONE, decision.cover(),
            "an actively disturbed site must not establish while the disturbance continues");
        assertFalse(decision.establishes());
    }

    @Test
    void decisionAndCandidatesAreDeterministic() {
        VegetationEstablishment.State state = state(0.02, 0.3, 0.8, 0.1, 1.0, 0.5, 0.05, 2, false, false);
        VegetationEstablishment.Decision first = VegetationEstablishment.decide(state);
        VegetationEstablishment.Decision second = VegetationEstablishment.decide(state);
        assertEquals(first, second, "equal inputs must produce equal decisions");

        int variant = VegetationEstablishment.variant(state);
        for (int attempt = 0; attempt < VegetationEstablishment.MAX_CANDIDATES; attempt++) {
            assertEquals(
                VegetationEstablishment.candidateOffset(424242L, 3, -7, variant, attempt),
                VegetationEstablishment.candidateOffset(424242L, 3, -7, variant, attempt));
        }
    }

    @Test
    void candidatesAreBoundedAndChunkDependent() {
        Set<Integer> offsets = new HashSet<>();
        for (int attempt = 0; attempt < VegetationEstablishment.MAX_CANDIDATES; attempt++) {
            int offset = VegetationEstablishment.candidateOffset(99L, 0, 0, 0, attempt);
            assertTrue(offset >= 0 && offset <= 255, "offset must address one of the 256 columns");
            offsets.add(offset);
        }
        assertEquals(VegetationEstablishment.MAX_CANDIDATES, offsets.size(),
            "each attempt must nominate a distinct column in the same chunk");
        assertNotEquals(
            VegetationEstablishment.candidateOffset(99L, 0, 0, 0, 0),
            VegetationEstablishment.candidateOffset(99L, 1, 0, 0, 0),
            "different chunks must nominate different columns");
    }

    @Test
    void workIsBoundedPerEvaluation() {
        assertTrue(VegetationEstablishment.MAX_CANDIDATES <= 8);
        assertTrue(VegetationEstablishment.MAX_PLACEMENTS_PER_EVALUATION <= 2);
        assertTrue(VegetationEstablishment.EVALUATION_INTERVAL_TICKS >= 100);
        assertTrue(VegetationEstablishment.PLACEMENT_COOLDOWN_TICKS
            >= VegetationEstablishment.EVALUATION_INTERVAL_TICKS);
    }

    @Test
    void siteSafetyRejectsOccupiedObstructedDarkAndUnloadedColumns() {
        assertEquals(VegetationEstablishment.SiteRejection.NOT_LOADED,
            VegetationEstablishment.checkSite(GroundMaterial.GRASS_BLOCK, false, true, true, false, 15));
        assertEquals(VegetationEstablishment.SiteRejection.OUT_OF_HEIGHT,
            VegetationEstablishment.checkSite(GroundMaterial.GRASS_BLOCK, true, false, true, false, 15));
        assertEquals(VegetationEstablishment.SiteRejection.TARGET_NOT_AIR,
            VegetationEstablishment.checkSite(GroundMaterial.GRASS_BLOCK, true, true, false, false, 15));
        assertEquals(VegetationEstablishment.SiteRejection.SURFACE_NOT_PLANTABLE,
            VegetationEstablishment.checkSite(GroundMaterial.STONE, true, true, true, false, 15));
        assertEquals(VegetationEstablishment.SiteRejection.OBSTRUCTED,
            VegetationEstablishment.checkSite(GroundMaterial.GRASS_BLOCK, true, true, true, true, 15));
        assertEquals(VegetationEstablishment.SiteRejection.TOO_DARK,
            VegetationEstablishment.checkSite(GroundMaterial.GRASS_BLOCK, true, true, true, false, 4));
        assertTrue(VegetationEstablishment.isEligible(
            VegetationEstablishment.checkSite(GroundMaterial.GRASS_BLOCK, true, true, true, false, 15)));
    }

    @Test
    void playerBlocksAreNotPlantableSurfaces() {
        assertTrue(TerrainMutationSafety.isPlantableSoil(GroundMaterial.GRASS_BLOCK));
        assertTrue(TerrainMutationSafety.isPlantableSoil(GroundMaterial.DIRT));
        assertTrue(TerrainMutationSafety.isPlantableSoil(GroundMaterial.COARSE_DIRT));
        assertFalse(TerrainMutationSafety.isPlantableSoil(GroundMaterial.STONE));
        assertFalse(TerrainMutationSafety.isPlantableSoil(GroundMaterial.SAND));
        assertFalse(TerrainMutationSafety.isPlantableSoil(GroundMaterial.ROAD_SURFACE));
        assertFalse(TerrainMutationSafety.isPlantableSoil(GroundMaterial.OTHER));
    }

    @Test
    void noWorldMeansNoLocalSnapshotAndNoPropagules() {
        assertNull(com.utdmod.ecology.RegionEcologyManager.localEcologySnapshot(null, null));
        assertEquals(0.0, com.utdmod.ecology.RegionEcologyManager.localPropagulePressure(null, null));
    }
}
