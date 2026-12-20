package com.utdmod.field;

import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.core.TerrainMutationSafety.GroundMaterial;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SpatialTrafficLedger;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression coverage for the S3-G D1 durable-wear restoration bypass.
 *
 * <p>These tests drive the production {@link ResourceRegenerationActuator#regenerateSurfaceRecoveryImpl}
 * surface-column selection path through its package-private {@code SurfaceRecoveryAccess} seam, and
 * the production {@link TerrainMutationSafety#restoreGroundToGrass(TerrainMutationSafety.RestorationTarget)}
 * decision/audit core. The live {@code ServerWorld}/{@code Blocks} adapters cannot be initialised in
 * the headless unit-test source set, so the in-memory target below supplies only block reads/writes
 * and the audit callback; eligibility, durable-claim rejection, TOCTOU re-read and audit ordering
 * execute in production code. The production adapters are additionally guarded structurally.
 */
class ResourceRegenerationSurfaceRecoveryTest {

    private static final ChunkPos EVIDENCE_CHUNK = new ChunkPos(-1, -2);
    // chunkStart(-16,-32) + (4,4) == the live S3-G oscillation column (-12,-28).
    private static final BlockPos EVIDENCE_POS = new BlockPos(-12, 66, -28);

    @Test
    void activeDurableWearClaimBlocksActuatorSurfaceRestorationAtEvidenceColumn() {
        ChunkTensionData data = new ChunkTensionData();
        SpatialTrafficLedger ledger = data.getOrCreateSpatialTraffic(EVIDENCE_CHUNK);
        int cell = SpatialTrafficLedger.cellIndexAt(
            EVIDENCE_POS.getX(), EVIDENCE_POS.getZ());
        ledger.raiseDurableWear(cell, 18.756);

        InMemorySurface surface = new InMemorySurface(data)
            .withCoarseDirt(EVIDENCE_POS);

        ResourceRegenerationActuator.RegenResult result =
            ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl(
                surface, EVIDENCE_CHUNK, 0.9);

        assertEquals(ResourceRegenerationActuator.RegenResult.NO_CHANGE, result,
            "a claimed coarse-dirt target was found but must not be reported as changed");
        assertEquals(GroundMaterial.COARSE_DIRT, surface.materialAt(EVIDENCE_POS),
            "an actively claimed durable-wear cell must remain coarse dirt");
        assertTrue(surface.writes.isEmpty(),
            "the actuator path must not write grass while the durable-wear claim is active");
        assertTrue(surface.events.isEmpty(),
            "a blocked restoration must not emit a successful GROUND_RESTORATION event");
    }

    @Test
    void blockedRestorationEmitsNoFalseSuccessfulMutationEventEvenAcrossRepeatedTicks() {
        ChunkTensionData data = new ChunkTensionData();
        SpatialTrafficLedger ledger = data.getOrCreateSpatialTraffic(EVIDENCE_CHUNK);
        ledger.raiseDurableWear(
            SpatialTrafficLedger.cellIndexAt(EVIDENCE_POS.getX(), EVIDENCE_POS.getZ()), 100.0);

        InMemorySurface surface = new InMemorySurface(data)
            .withCoarseDirt(EVIDENCE_POS);

        for (int attempt = 0; attempt < 40; attempt++) {
            ResourceRegenerationActuator.RegenResult result =
                ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl(
                    surface, EVIDENCE_CHUNK, 0.9);
            assertEquals(ResourceRegenerationActuator.RegenResult.NO_CHANGE, result);
        }

        assertEquals(0, surface.writes.size(),
            "no restoration write may occur while the claim remains active");
        assertEquals(0, surface.events.size(),
            "blocked attempts must never emit successful GROUND_RESTORATION events");
    }

    @Test
    void unclaimedEligibleCoarseDirtIsRestoredAndAuditedThroughActuatorPath() {
        InMemorySurface surface = new InMemorySurface(new ChunkTensionData())
            .withCoarseDirt(EVIDENCE_POS);

        ResourceRegenerationActuator.RegenResult result =
            ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl(
                surface, EVIDENCE_CHUNK, 0.9);

        assertEquals(ResourceRegenerationActuator.RegenResult.CHANGED, result,
            "an eligible unclaimed coarse-dirt cell must still be restored");
        assertEquals(GroundMaterial.GRASS_BLOCK, surface.materialAt(EVIDENCE_POS));
        assertEquals(List.of(EVIDENCE_POS), surface.writes,
            "restoration must target the chunkStart+4 column at the scanned y");
        assertEquals(1, surface.events.size(),
            "a successful restoration must emit exactly one GROUND_RESTORATION audit event");
        AuditEvent event = surface.events.get(0);
        assertEquals(EVIDENCE_POS, event.pos);
        assertEquals("recovery", event.subsystem);
        assertEquals("GROUND_RESTORATION", event.category);
        assertEquals(1, event.writesAtAudit,
            "the audit event must be emitted after the grass write, not before it");
    }

    @Test
    void expiredRoadClaimPermitsRestorationThroughActuatorPath() {
        ChunkTensionData data = new ChunkTensionData();
        SpatialTrafficLedger ledger = data.getOrCreateSpatialTraffic(EVIDENCE_CHUNK);
        int cell = SpatialTrafficLedger.cellIndexAt(
            EVIDENCE_POS.getX(), EVIDENCE_POS.getZ());
        ledger.raiseDurableWear(cell, 0.51);

        InMemorySurface surface = new InMemorySurface(data)
            .withCoarseDirt(EVIDENCE_POS);

        ResourceRegenerationActuator.RegenResult blocked =
            ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl(
                surface, EVIDENCE_CHUNK, 0.9);
        assertEquals(ResourceRegenerationActuator.RegenResult.NO_CHANGE, blocked);
        assertTrue(surface.events.isEmpty());

        // Existing ledger expiry semantics: prune once durable wear drops below 0.5.
        ledger.decay(1.0, 0.5);
        assertFalse(TerrainMutationSafety.isRoadClaimedAt(
                data, EVIDENCE_POS.getX(), EVIDENCE_POS.getZ()),
            "the claim must expire under the ledger's existing prune semantics");

        ResourceRegenerationActuator.RegenResult restored =
            ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl(
                surface, EVIDENCE_CHUNK, 0.9);
        assertEquals(ResourceRegenerationActuator.RegenResult.CHANGED, restored,
            "restoration must become eligible again after the claim expires");
        assertEquals(GroundMaterial.GRASS_BLOCK, surface.materialAt(EVIDENCE_POS));
        assertEquals(1, surface.writes.size());
        assertEquals(1, surface.events.size());
    }

    @Test
    void actuatorSelectsChunkStartPlusFourColumnAndScansY60To99() {
        int expectedX = EVIDENCE_CHUNK.getStartX() + 4;
        int expectedZ = EVIDENCE_CHUNK.getStartZ() + 4;
        assertEquals(-12, expectedX);
        assertEquals(-28, expectedZ);

        // Targets outside the fixed column and outside the [60,100) scan are ignored.
        InMemorySurface ignored = new InMemorySurface(new ChunkTensionData())
            .withCoarseDirt(new BlockPos(expectedX - 1, 66, expectedZ))
            .withCoarseDirt(new BlockPos(expectedX + 1, 66, expectedZ))
            .withCoarseDirt(new BlockPos(expectedX, 66, expectedZ - 1))
            .withCoarseDirt(new BlockPos(expectedX, 59, expectedZ))
            .withCoarseDirt(new BlockPos(expectedX, 100, expectedZ));

        ResourceRegenerationActuator.RegenResult noTarget =
            ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl(
                ignored, EVIDENCE_CHUNK, 0.9);
        assertEquals(ResourceRegenerationActuator.RegenResult.NO_TARGET, noTarget);
        assertTrue(ignored.writes.isEmpty());

        // Lowest and highest in-range cells are both reachable.
        BlockPos low = new BlockPos(expectedX, 60, expectedZ);
        InMemorySurface lowSurface = new InMemorySurface(new ChunkTensionData())
            .withCoarseDirt(low);
        assertEquals(ResourceRegenerationActuator.RegenResult.CHANGED,
            ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl(
                lowSurface, EVIDENCE_CHUNK, 0.9));
        assertEquals(List.of(low), lowSurface.writes);

        BlockPos high = new BlockPos(expectedX, 99, expectedZ);
        InMemorySurface highSurface = new InMemorySurface(new ChunkTensionData())
            .withCoarseDirt(high);
        assertEquals(ResourceRegenerationActuator.RegenResult.CHANGED,
            ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl(
                highSurface, EVIDENCE_CHUNK, 0.9));
        assertEquals(List.of(high), highSurface.writes);
    }

    @Test
    void recoveryStateBelowThresholdStillSkipsSurfaceScan() {
        InMemorySurface surface = new InMemorySurface(new ChunkTensionData())
            .withCoarseDirt(EVIDENCE_POS);

        ResourceRegenerationActuator.RegenResult result =
            ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl(
                surface, EVIDENCE_CHUNK, 0.49);

        assertEquals(ResourceRegenerationActuator.RegenResult.NO_TARGET, result);
        assertTrue(surface.writes.isEmpty());
        assertTrue(surface.events.isEmpty());
    }

    @Test
    void productionAdaptersDelegateSurfaceRestorationToCentralSafety() throws Exception {
        String actuatorSource = Files.readString(
            Path.of("src/main/java/com/utdmod/field/ResourceRegenerationActuator.java"));
        int implStart = actuatorSource.indexOf(
            "static RegenResult regenerateSurfaceRecoveryImpl(SurfaceRecoveryAccess world");
        assertTrue(implStart >= 0, "surface recovery seam must exist");
        String impl = actuatorSource.substring(implStart,
            actuatorSource.indexOf("findAgeProperty", implStart));
        assertFalse(impl.contains("setBlockState"),
            "the actuator's surface-recovery path must not write blocks directly");
        assertFalse(impl.contains("WorldMutationAudit.mutation"),
            "the actuator's surface-recovery path must not emit its own mutation event");
        assertTrue(impl.contains("world.restoreGroundToGrass(pos)"),
            "the actuator surface path must call the protected restoration seam");

        int adapterStart = actuatorSource.indexOf(
            "class ServerWorldSurfaceRecoveryAccess");
        String adapter = actuatorSource.substring(adapterStart,
            actuatorSource.indexOf("private RegenResult regenerateSurfaceRecoveryImpl", adapterStart));
        assertTrue(adapter.contains("TerrainMutationSafety.restoreGroundToGrass(world, pos)"),
            "the live adapter must route restoration through TerrainMutationSafety");

        String safetySource = Files.readString(
            Path.of("src/main/java/com/utdmod/core/TerrainMutationSafety.java"));
        assertTrue(safetySource.contains("\"GROUND_RESTORATION\""),
            "central safety must retain the GROUND_RESTORATION audit event");
        assertTrue(safetySource.contains("\"TerrainMutationSafety.restoreGroundToGrass\""),
            "central safety must retain mutation attribution");
    }

    // -----------------------------------------------------------------------
    // In-memory production-seam adapters
    // -----------------------------------------------------------------------

    private record AuditEvent(BlockPos pos, String subsystem, String category, int writesAtAudit) {}

    private static final class InMemorySurface
        implements ResourceRegenerationActuator.SurfaceRecoveryAccess {
        private final ChunkTensionData data;
        private final Map<BlockPos, GroundMaterial> blocks = new HashMap<>();
        private final List<BlockPos> writes = new ArrayList<>();
        private final List<AuditEvent> events = new ArrayList<>();
        private GroundMaterial materialRead;

        InMemorySurface(ChunkTensionData data) {
            this.data = data;
        }

        InMemorySurface withCoarseDirt(BlockPos pos) {
            blocks.put(pos, GroundMaterial.COARSE_DIRT);
            return this;
        }

        GroundMaterial materialAt(BlockPos pos) {
            return blocks.getOrDefault(pos, GroundMaterial.OTHER);
        }

        @Override
        public boolean isCoarseDirt(BlockPos pos) {
            return materialAt(pos) == GroundMaterial.COARSE_DIRT;
        }

        @Override
        public boolean restoreGroundToGrass(BlockPos pos) {
            return TerrainMutationSafety.restoreGroundToGrass(
                new TerrainMutationSafety.RestorationTarget() {
                    @Override
                    public GroundMaterial currentMaterial() {
                        materialRead = materialAt(pos);
                        return materialRead;
                    }

                    @Override
                    public boolean isRestorationCurrentlyAllowed(GroundMaterial material) {
                        return TerrainMutationSafety.isRestorationAllowed(
                            material, data, pos.getX(), pos.getZ());
                    }

                    @Override
                    public boolean unchangedSinceRead() {
                        return materialAt(pos) == materialRead;
                    }

                    @Override
                    public void writeGrass() {
                        blocks.put(pos, GroundMaterial.GRASS_BLOCK);
                        writes.add(pos);
                    }

                    @Override
                    public void auditRestoration() {
                        events.add(new AuditEvent(
                            pos, "recovery", "GROUND_RESTORATION", writes.size()));
                    }
                });
        }
    }
}
