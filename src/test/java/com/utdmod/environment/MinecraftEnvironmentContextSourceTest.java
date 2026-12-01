package com.utdmod.environment;

import com.utdmod.core.TerrainMutationSafety;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Pure mapping checks for the production context adapter. The world-sampling entry point cannot be
 * exercised without a live server, so only the material classification is covered here; the sampler
 * itself is declared NOT EXERCISED at runtime in the AWE-1 report.
 */
class MinecraftEnvironmentContextSourceTest {

    @Test
    void substrateQualityIsMonotoneFromOrganicToStone() {
        double grass = MinecraftEnvironmentContextSource.substrateQuality(
            TerrainMutationSafety.GroundMaterial.GRASS_BLOCK);
        double dirt = MinecraftEnvironmentContextSource.substrateQuality(
            TerrainMutationSafety.GroundMaterial.DIRT);
        double coarse = MinecraftEnvironmentContextSource.substrateQuality(
            TerrainMutationSafety.GroundMaterial.COARSE_DIRT);
        double sand = MinecraftEnvironmentContextSource.substrateQuality(
            TerrainMutationSafety.GroundMaterial.SAND);
        double gravel = MinecraftEnvironmentContextSource.substrateQuality(
            TerrainMutationSafety.GroundMaterial.GRAVEL);
        double stone = MinecraftEnvironmentContextSource.substrateQuality(
            TerrainMutationSafety.GroundMaterial.STONE);

        assertTrue(grass > dirt);
        assertTrue(dirt > coarse);
        assertTrue(coarse > sand);
        assertTrue(sand > gravel);
        assertTrue(gravel > stone);
        assertTrue(stone >= 0.0 && grass <= 1.0);
    }

    @Test
    void everyMaterialMapsIntoUnitRange() {
        for (TerrainMutationSafety.GroundMaterial material
            : TerrainMutationSafety.GroundMaterial.values()) {
            double q = MinecraftEnvironmentContextSource.substrateQuality(material);
            assertTrue(q >= 0.0 && q <= 1.0, material + " -> " + q);
        }
    }

    @Test
    void nullMaterialUsesNeutralDefault() {
        assertEquals(0.40, MinecraftEnvironmentContextSource.substrateQuality(null), 0.0);
    }
}
