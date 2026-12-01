package com.utdmod.core;

import com.utdmod.core.TerrainMutationSafety.GroundMaterial;
import com.utdmod.ecology.DisturbanceInterpreter;
import com.utdmod.ecology.LocalEcologyState;
import com.utdmod.ecology.SuccessionModel;
import com.utdmod.field.RoadWearModel;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SpatialTrafficLedger;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.EnumSet;
import java.util.Set;
import java.util.function.Predicate;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Stage 5 cross-system integration tests: the interaction between organic road wear (workstream A)
 * and progressive ecological succession (workstream B).
 *
 * <p>These verify the shared mutation contract in {@link TerrainMutationSafety} — mutation
 * ownership, block eligibility, no accidental road removal, no double-counted events, and shared
 * persistence — plus that both subsystems bound their per-step and persistent footprint.
 *
 * <p>The Minecraft block registry cannot be initialised from the unit-test source set
 * ({@code net.minecraft.block.Blocks} throws {@code IllegalAccessError} on class init), so the rules
 * here are exercised through the block-free {@link GroundMaterial} predicates that both subsystems'
 * eligibility checks are defined against, and the road/ecology persistence layers are round-tripped
 * directly. The {@code Block} adapters and the actual {@code world.setBlockState} writes are
 * exercised at runtime, as for the existing road-wear and ecological decision-layer tests.
 */
class TerrainSystemIntegrationTest {

    // ---------------------------------------------------------------------------------------------
    // Mutation ownership / block eligibility
    // ---------------------------------------------------------------------------------------------

    @Test
    void naturalSubstrateEligibilityIsExactAndExcludesForeignBlocks() {
        assertEquals(
            EnumSet.of(GroundMaterial.GRASS_BLOCK, GroundMaterial.DIRT, GroundMaterial.COARSE_DIRT,
                GroundMaterial.STONE, GroundMaterial.SAND, GroundMaterial.GRAVEL),
            matching(TerrainMutationSafety::isNaturalSoil),
            "natural soil must be exactly the terrains the ecological model treats as substrate");

        // Functional, valuable, protected, support, fluid and player-placed blocks fall into OTHER
        // and are ineligible for every mutation, so neither subsystem touches them.
        assertFalse(TerrainMutationSafety.isNaturalSoil(GroundMaterial.OTHER));
        assertFalse(TerrainMutationSafety.canEcologicallyMutate(GroundMaterial.OTHER));
        assertFalse(TerrainMutationSafety.canWearAsRoad(GroundMaterial.OTHER));
        assertFalse(TerrainMutationSafety.isRecoverableGround(GroundMaterial.OTHER));
        assertFalse(TerrainMutationSafety.isRoadSurface(GroundMaterial.OTHER));
    }

    @Test
    void ecologyMutationExcludesTheEstablishedRoadSurface() {
        // Rule: an established road must not be indiscriminately restored/replaced by ecology.
        for (GroundMaterial material : GroundMaterial.values()) {
            if (TerrainMutationSafety.canEcologicallyMutate(material)) {
                assertFalse(TerrainMutationSafety.isRoadSurface(material),
                    "ecology must never mutate the road surface: " + material);
            }
        }
        assertFalse(TerrainMutationSafety.canEcologicallyMutate(GroundMaterial.ROAD_SURFACE));
        assertFalse(TerrainMutationSafety.isNaturalSoil(GroundMaterial.ROAD_SURFACE));
    }

    @Test
    void ecologyRecoveryCanNeverRemoveTheEstablishedRoadSurface() {
        // Rule: ecology recovery must not silently remove road persistence. The durable road surface
        // and the recoverable-ground set must be disjoint.
        for (GroundMaterial material : GroundMaterial.values()) {
            assertFalse(
                TerrainMutationSafety.isRoadSurface(material)
                    && TerrainMutationSafety.isRecoverableGround(material),
                "road surface and recoverable ground must be disjoint: " + material);
        }
        assertFalse(TerrainMutationSafety.isRecoverableGround(GroundMaterial.ROAD_SURFACE),
            "an established road surface is never a recovery target");
    }

    @Test
    void roadWearNeverRewritesTheEstablishedRoadSurface() {
        // Rule: wear on an already-established surface is idempotent; it never re-wears the durable
        // road material.
        assertFalse(TerrainMutationSafety.canWearAsRoad(GroundMaterial.ROAD_SURFACE));
        for (GroundMaterial material : GroundMaterial.values()) {
            if (TerrainMutationSafety.canWearAsRoad(material)) {
                assertFalse(TerrainMutationSafety.isRoadSurface(material),
                    "road wear must not target the road surface: " + material);
            }
        }
    }

    @Test
    void transitionalGroundIsReclaimableByBothWithoutOwnershipConflict() {
        // DIRT and COARSE_DIRT are the transitional materials produced by both systems. Ecology may
        // re-green DIRT/COARSE_DIRT and road wear may re-wear DIRT, so both are legitimate writers
        // of the transitional material without either erasing the other's persisted state.
        for (GroundMaterial transitional : new GroundMaterial[] {
            GroundMaterial.DIRT, GroundMaterial.COARSE_DIRT}) {
            assertTrue(TerrainMutationSafety.isRecoverableGround(transitional),
                transitional + " is transitional ground ecology may re-green");
        }
        assertTrue(TerrainMutationSafety.canWearAsRoad(GroundMaterial.DIRT),
            "road wear may re-wear transitional dirt");

        // The incompatible endpoints stay exclusive: the durable road surface is never recoverable,
        // and recoverable ground is never the road surface.
        assertFalse(TerrainMutationSafety.isRecoverableGround(GroundMaterial.ROAD_SURFACE));
        assertFalse(TerrainMutationSafety.canWearAsRoad(GroundMaterial.ROAD_SURFACE));
    }

    // ---------------------------------------------------------------------------------------------
    // Event provenance / no double counting
    // ---------------------------------------------------------------------------------------------

    @Test
    void repeatedObservationOfTheSameCountersAddsNoDisturbance() {
        // Disturbance is derived from counter *increments*, so re-observing unchanged counters —
        // which is what happens when the same action is seen by more than one handler, or a
        // system-generated mutation is re-read — contributes nothing. This is the guard against
        // double-counting a single action.
        int[] before = new int[DisturbanceInterpreter.COUNTER_COUNT];
        int[] after = before.clone();
        after[DisturbanceInterpreter.EventType.FORESTRY.counterIndex()] = 1;

        double firstStep = DisturbanceInterpreter.energy(before, after);
        assertTrue(firstStep > 0.0, "one felled tree must register once");

        assertEquals(0.0, DisturbanceInterpreter.energy(after, after), 0.0,
            "re-observing an already-counted increment must add no disturbance");
    }

    @Test
    void dominantTypeResolutionIsDeterministicOnTie() {
        // Rule: conflicting/ambiguous input is resolved deterministically. Equal-energy types break
        // by enum ordinal, so the chosen surface treatment is reproducible.
        int[] before = new int[DisturbanceInterpreter.COUNTER_COUNT];
        int[] after = before.clone();
        after[DisturbanceInterpreter.EventType.FORESTRY.counterIndex()] = 6; // 6 * 1.0 / 6 = 1.0
        after[DisturbanceInterpreter.EventType.FIRE.counterIndex()] = 3;     // 3 * 2.0 / 6 = 1.0

        DisturbanceInterpreter.Breakdown breakdown =
            DisturbanceInterpreter.interpret(before, after);
        assertEquals(1.0, breakdown.of(DisturbanceInterpreter.EventType.FORESTRY), 1e-9);
        assertEquals(1.0, breakdown.of(DisturbanceInterpreter.EventType.FIRE), 1e-9);
        assertEquals(DisturbanceInterpreter.EventType.FORESTRY, breakdown.dominant(),
            "ties must break by enum ordinal, deterministically");
    }

    // ---------------------------------------------------------------------------------------------
    // Shared persistence correctness
    // ---------------------------------------------------------------------------------------------

    @Test
    void roadAndEcologyPersistenceCoexistForTheSameChunk() {
        ChunkPos chunk = new ChunkPos(19, 12);

        // Road wear persists its durable traversal in the chunk tension store.
        ChunkTensionData tension = new ChunkTensionData();
        tension.addSpatialTrafficSegment(304.5, 200.5, 319.5, 200.5);
        SpatialTrafficLedger ledger = tension.getSpatialTraffic(chunk);
        assertNotNull(ledger, "a traversed chunk must have a spatial ledger");
        double exposureBefore = ledger.getExposure(8);
        assertTrue(exposureBefore > 0.0, "the traversed cell must record exposure");

        // Ecology persists its local succession unit in the region store, for the same chunk.
        LocalEcologyState eco = new LocalEcologyState();
        eco.succession().setStage(SuccessionModel.Stage.EARLY_RECOVERY);
        eco.addDisturbance(0.5, DisturbanceInterpreter.EventType.FORESTRY);
        RegionPersistentState ecology = RegionPersistentState.fromNbt(
            ecologyState(19, 12, eco));
        assertEquals(1, ecology.getLocalUnitCount());

        // Both round-trip through their own stores without interfering with each other.
        ChunkTensionData tensionRestored =
            ChunkTensionData.fromNbt(tension.writeNbt(new NbtCompound()));
        SpatialTrafficLedger ledgerRestored = tensionRestored.getSpatialTraffic(chunk);
        assertNotNull(ledgerRestored);
        assertEquals(exposureBefore, ledgerRestored.getExposure(8), 1e-9,
            "road traversal persistence must survive the round trip");

        RegionPersistentState ecologyRestored =
            RegionPersistentState.fromNbt(ecology.writeNbt(new NbtCompound()));
        assertEquals(1, ecologyRestored.getLocalUnitCount());
        assertEquals(eco.toString(), ecologyRestored.getLocalUnits().get(0).getState().toString(),
            "ecological state persistence must survive the round trip independently of road wear");
    }

    // ---------------------------------------------------------------------------------------------
    // Bounded combined scheduling / no unbounded state growth
    // ---------------------------------------------------------------------------------------------

    @Test
    void bothSubsystemsBoundTheirPerStepAndPersistentFootprint() {
        // Road wear converts a bounded number of columns per sampled cell.
        assertTrue(RoadWearModel.COLUMNS_PER_CELL > 0,
            "road wear must bound columns converted per cell");
        // The ecological local layer is capped, and the ecological model caps disturbance per step.
        assertTrue(RegionPersistentState.MAX_LOCAL_UNITS > 0,
            "the persisted local ecological layer must be bounded");
        assertTrue(DisturbanceInterpreter.MAX_PER_STEP > 0.0,
            "disturbance delivered per step must be capped");
    }

    // ---------------------------------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------------------------------

    private static Set<GroundMaterial> matching(Predicate<GroundMaterial> predicate) {
        Set<GroundMaterial> result = EnumSet.noneOf(GroundMaterial.class);
        for (GroundMaterial material : GroundMaterial.values()) {
            if (predicate.test(material)) {
                result.add(material);
            }
        }
        return result;
    }

    private static NbtCompound ecologyState(int x, int z, LocalEcologyState state) {
        NbtCompound unit = new NbtCompound();
        unit.putString("world", "minecraft:overworld");
        unit.putInt("x", x);
        unit.putInt("z", z);
        unit.put("eco", state.toNbt());

        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", RegionPersistentState.SCHEMA_VERSION);
        root.putInt("nextIdentityId", 1);
        root.putInt("totalRegionsCreated", 0);
        root.put("regions", new NbtList());
        NbtList localList = new NbtList();
        localList.add(unit);
        root.put("localUnits", localList);
        return root;
    }
}
