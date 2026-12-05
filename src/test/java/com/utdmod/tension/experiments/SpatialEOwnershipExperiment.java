package com.utdmod.tension.experiments;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.FieldStepContext;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateMutationBoundary;
import com.utdmod.tension.SubstrateState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * AUDIT-EXP-SPATIAL: 3-chunk spatial E ownership and local E-to-D coupling verification.
 *
 * <p>This experiment was constructed to satisfy the requirements of the
 * 2026-12-04 UTD Spatial E–D Ownership and Local Coupling Audit (Section 6).
 * It is <em>isolated</em>: no Minecraft world is launched; only production Java classes
 * are exercised directly.
 *
 * <p>Three independent SubstrateState instances stand in for three distinct chunks A, B, C.
 * They are stored in separate Map entries, reproducing the structure of
 * {@link ChunkTensionData}'s {@code substrateBoundary} map. No singleton or shared
 * mutable object is involved — each SubstrateState is a distinct heap allocation.
 *
 * <p>Experimental design:
 * <ul>
 *   <li>Chunk A receives 1,000 block-removal equivalents of physical disturbance.</li>
 *   <li>Chunk B receives 5,000 block-removal equivalents of physical disturbance.</li>
 *   <li>Chunk C receives 0 block-removal equivalents of physical disturbance.</li>
 *   <li>All three start with E = 0.0.</li>
 * </ul>
 *
 * <p>Expected E values (mathematical):
 * <pre>
 *   E_A = 1 - exp(-1000 / 10000) = 1 - exp(-0.1) ≈ 0.095163
 *   E_B = 1 - exp(-5000 / 10000) = 1 - exp(-0.5) ≈ 0.393469
 *   E_C = 0.0  (no disturbance)
 * </pre>
 *
 * <p>Verified properties:
 * <ol>
 *   <li>E_A ≠ E_B ≠ E_C — distinct chunks hold different E values.</li>
 *   <li>E_C = 0 — an undisturbed chunk acquires no E from its neighbours.</li>
 *   <li>D_A, D_B, D_C differ in proportion to their respective E values.</li>
 *   <li>No shared-state aliasing: mutating A does not change B or C's E.</li>
 *   <li>E survives NBT round-trip (chunk unload/reload) for each chunk independently.</li>
 *   <li>Result is deterministic under identical initial conditions.</li>
 * </ol>
 */
public class SpatialEOwnershipExperiment {

    private static final double K = 10000.0;
    private static final double TOLERANCE = 1e-10;
    private static final double INGAME_DAY_STEPS = 4800.0; // 24000 ticks / 5

    // --- production integration helper (mirrors ChunkTensionData.computeNextSubstrateState)
    // Uses a snapshot of the three-chunk map as neighbours. E transport is not
    // in SubstrateTransport: neighbour states influence A/M/D only.
    private static SubstrateState integrateOnce(SubstrateState state, ChunkPos pos,
                                                Map<ChunkPos, SubstrateState> snapshot,
                                                ParameterSet params,
                                                double extentBlocks) {
        SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, state, snapshot);
        double incomingTransport = com.utdmod.tension.SubstrateTransport.computeIncoming(
            pos, state, params, snapshot);
        double absoluteThroughput = com.utdmod.tension.SubstrateTransport.computeAbsoluteThroughput(
            pos, state, params, snapshot);
        double regionalBaseline = com.utdmod.tension.RegionalBaseline.mooreNeighborhoodTarget(
            pos, state, snapshot::get, 1);
        return state.integrateCopy(
            0.0, incomingTransport, absoluteThroughput, regionalBaseline,
            0.0, stencil, params,
            com.utdmod.coupling.EndogenousSource.NONE, null,
            extentBlocks);
    }

    // --- advance N quiet steps for a single isolated chunk (no neighbours)
    private static void advanceQuiet(SubstrateState state, int steps, ParameterSet params) {
        SpatialStencil st = new SpatialStencil();
        for (int i = 0; i < steps; i++) {
            state.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0, st, params, null, null, 0.0);
        }
    }

    // -----------------------------------------------------------------------
    // SPATIAL-1: Distinct E values after independent disturbances
    // -----------------------------------------------------------------------
    @Test
    void spatial1_independentEValues() {
        ParameterSet params = new ParameterSet();
        ChunkPos posA = new ChunkPos(0, 0);
        ChunkPos posB = new ChunkPos(1, 0);
        ChunkPos posC = new ChunkPos(2, 0);

        // Three distinct SubstrateState instances — independent heap objects.
        SubstrateState stateA = new SubstrateState();
        SubstrateState stateB = new SubstrateState();
        SubstrateState stateC = new SubstrateState();

        // Verify initial E = 0 for all.
        assertEquals(0.0, stateA.getExtent(), TOLERANCE, "initial E_A must be 0");
        assertEquals(0.0, stateB.getExtent(), TOLERANCE, "initial E_B must be 0");
        assertEquals(0.0, stateC.getExtent(), TOLERANCE, "initial E_C must be 0");

        // Apply extent accrual via the production path: applyUnifiedFieldStep with extentAccruedBlocks.
        // extentInput = 0 (no A impulse); extentAccruedBlocks = disturbance blocks.
        // This reproduces the consumePendingExtent → integrateCopy path exactly.
        stateA.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 1000.0);
        stateB.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 5000.0);
        // stateC: zero blocks intentionally.

        double eA = stateA.getExtent();
        double eB = stateB.getExtent();
        double eC = stateC.getExtent();

        double expectedA = 1.0 - Math.exp(-1000.0 / K);  // ≈ 0.095163
        double expectedB = 1.0 - Math.exp(-5000.0 / K);  // ≈ 0.393469

        // Verify against mathematical formula.
        assertEquals(expectedA, eA, TOLERANCE, "E_A must equal 1-exp(-0.1)");
        assertEquals(expectedB, eB, TOLERANCE, "E_B must equal 1-exp(-0.5)");
        assertEquals(0.0,       eC, TOLERANCE, "E_C must be 0 (no disturbance)");

        // Verify strict ordering: E_B > E_A > E_C.
        assertTrue(eB > eA, "E_B must exceed E_A");
        assertTrue(eA > eC, "E_A must exceed E_C (zero)");

        // Verify no aliasing: objects are distinct.
        assertNotSame(stateA, stateB, "A and B must be distinct objects");
        assertNotSame(stateA, stateC, "A and C must be distinct objects");
        assertNotSame(stateB, stateC, "B and C must be distinct objects");

        System.out.printf("[SPATIAL-1] E_A=%.8f (expected %.8f), E_B=%.8f (expected %.8f), E_C=%.8f%n",
            eA, expectedA, eB, expectedB, eC);
    }

    // -----------------------------------------------------------------------
    // SPATIAL-2: C acquires no E from neighbour disturbances
    // -----------------------------------------------------------------------
    @Test
    void spatial2_noSpilloverToC() {
        ParameterSet params = new ParameterSet();
        ChunkPos posA = new ChunkPos(0, 0);
        ChunkPos posB = new ChunkPos(1, 0);
        ChunkPos posC = new ChunkPos(2, 0);

        SubstrateState stateA = new SubstrateState();
        SubstrateState stateB = new SubstrateState();
        SubstrateState stateC = new SubstrateState();

        // Disturb A and B.
        stateA.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 1000.0);
        stateB.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 5000.0);

        // Build a snapshot that production integration would use as the neighbour map.
        Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
        snapshot.put(posA, stateA.snapshotCopy());
        snapshot.put(posB, stateB.snapshotCopy());
        snapshot.put(posC, stateC.snapshotCopy());

        // Run one integration step for C with its neighbours present but zero extent input.
        SubstrateState nextC = integrateOnce(stateC, posC, snapshot, params, 0.0);

        assertEquals(0.0, nextC.getExtent(), TOLERANCE,
            "E_C must remain 0 after integration with disturbed neighbours");

        // Run several more steps (60 in-game days) to let any indirect transport propagation settle.
        SubstrateState runningC = nextC;
        int stepsPerDay = (int) INGAME_DAY_STEPS;
        for (int day = 0; day < 60; day++) {
            // Refresh snapshot from current states (simulate production multi-step behaviour).
            snapshot.put(posA, stateA.snapshotCopy());
            snapshot.put(posB, stateB.snapshotCopy());
            snapshot.put(posC, runningC.snapshotCopy());
            for (int s = 0; s < stepsPerDay; s++) {
                runningC = integrateOnce(runningC, posC, snapshot, params, 0.0);
            }
        }

        assertEquals(0.0, runningC.getExtent(), TOLERANCE,
            "E_C must remain 0 after 60 days with disturbed neighbours");

        System.out.printf("[SPATIAL-2] E_C after 60 days = %.15f (must be 0.0)%n",
            runningC.getExtent());
    }

    // -----------------------------------------------------------------------
    // SPATIAL-3: D responds to local E, not cross-chunk E
    // -----------------------------------------------------------------------
    @Test
    void spatial3_dCoupledToLocalE() {
        ParameterSet params = new ParameterSet();

        SubstrateState stateA = new SubstrateState();
        SubstrateState stateB = new SubstrateState();
        SubstrateState stateC = new SubstrateState();

        // Apply disturbance via production path.
        stateA.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 1000.0);
        stateB.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 5000.0);

        double eA = stateA.getExtent();
        double eB = stateB.getExtent();
        double eC = stateC.getExtent();

        // Advance each chunk independently (no neighbours — isolates the E→D coupling channel).
        int steps90d = (int)(90 * INGAME_DAY_STEPS);
        advanceQuiet(stateA, steps90d, params);
        advanceQuiet(stateB, steps90d, params);
        advanceQuiet(stateC, steps90d, params);

        double dA = stateA.getFieldDepth();
        double dB = stateB.getFieldDepth();
        double dC = stateC.getFieldDepth();

        System.out.printf("[SPATIAL-3] After 90 days:%n");
        System.out.printf("  Chunk A: E=%.8f D=%.8f%n", eA, dA);
        System.out.printf("  Chunk B: E=%.8f D=%.8f%n", eB, dB);
        System.out.printf("  Chunk C: E=%.8f D=%.8f%n", eC, dC);

        // D must be strictly ordered in the same direction as E.
        assertTrue(dB > dA,
            "D_B must exceed D_A (E_B > E_A): D_B=" + dB + " D_A=" + dA);
        assertTrue(dA > dC,
            "D_A must exceed D_C (E_A > E_C=0): D_A=" + dA + " D_C=" + dC);

        // E values must still be intact (permanence).
        assertEquals(eA, stateA.getExtent(), TOLERANCE, "E_A must not decay over 90 days");
        assertEquals(eB, stateB.getExtent(), TOLERANCE, "E_B must not decay over 90 days");
        assertEquals(0.0, stateC.getExtent(), TOLERANCE, "E_C must remain 0");
    }

    // -----------------------------------------------------------------------
    // SPATIAL-4: No shared-state aliasing
    // -----------------------------------------------------------------------
    @Test
    void spatial4_noSharedStateAliasing() {
        ParameterSet params = new ParameterSet();

        SubstrateState stateA = new SubstrateState();
        SubstrateState stateB = new SubstrateState();
        SubstrateState stateC = new SubstrateState();

        // Disturb only A.
        stateA.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 5000.0);

        // Record pre-mutation E values for B and C.
        double eBefore = stateB.getExtent();
        double eCBefore = stateC.getExtent();

        // Further disturb A.
        stateA.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 5000.0);

        // B and C must be unaffected.
        assertEquals(eBefore, stateB.getExtent(), TOLERANCE,
            "Mutating A must not change B's E");
        assertEquals(eCBefore, stateC.getExtent(), TOLERANCE,
            "Mutating A must not change C's E");

        System.out.printf("[SPATIAL-4] After double-disturbing A: E_B=%.8f (unchanged), E_C=%.8f (unchanged)%n",
            stateB.getExtent(), stateC.getExtent());
    }

    // -----------------------------------------------------------------------
    // SPATIAL-5: NBT round-trip preserves independent E per chunk
    // -----------------------------------------------------------------------
    @Test
    void spatial5_nbtRoundTripPerChunk() {
        ParameterSet params = new ParameterSet();
        ChunkPos posA = new ChunkPos(5, 5);
        ChunkPos posB = new ChunkPos(6, 5);
        ChunkPos posC = new ChunkPos(7, 5);

        // Build a ChunkTensionData with three distinct chunks.
        ChunkTensionData data = new ChunkTensionData();

        SubstrateState ssA = data.getOrCreateSubstrateState(posA);
        ssA.restoreFromPersistence(0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.5, 0.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0,
            1.0 - Math.exp(-1000.0 / K)); // E_A

        SubstrateState ssB = data.getOrCreateSubstrateState(posB);
        ssB.restoreFromPersistence(0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.5, 0.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0,
            1.0 - Math.exp(-5000.0 / K)); // E_B

        SubstrateState ssC = data.getOrCreateSubstrateState(posC);
        // E_C remains 0 — no restore call needed, default is 0.

        double eA_pre = ssA.getExtent();
        double eB_pre = ssB.getExtent();
        double eC_pre = ssC.getExtent();

        // Serialize.
        NbtCompound nbt = new NbtCompound();
        data.writeNbt(nbt);

        // Deserialize (simulates chunk reload / world restart).
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);

        SubstrateState rA = restored.getSubstrateState(posA);
        SubstrateState rB = restored.getSubstrateState(posB);
        SubstrateState rC = restored.getSubstrateState(posC);

        assertNotNull(rA, "posA must survive NBT round-trip");
        assertNotNull(rB, "posB must survive NBT round-trip");
        assertNotNull(rC, "posC must survive NBT round-trip");

        assertEquals(eA_pre, rA.getExtent(), TOLERANCE, "E_A must survive NBT round-trip");
        assertEquals(eB_pre, rB.getExtent(), TOLERANCE, "E_B must survive NBT round-trip");
        assertEquals(eC_pre, rC.getExtent(), TOLERANCE, "E_C must survive NBT round-trip");

        // Critically: each chunk's E is independent after reload.
        assertNotEquals(rA.getExtent(), rB.getExtent(), "E_A and E_B must differ after reload");
        assertEquals(0.0, rC.getExtent(), TOLERANCE, "E_C must remain 0 after reload");

        System.out.printf("[SPATIAL-5] NBT round-trip: E_A=%.8f, E_B=%.8f, E_C=%.8f%n",
            rA.getExtent(), rB.getExtent(), rC.getExtent());
    }

    // -----------------------------------------------------------------------
    // SPATIAL-6: Determinism under identical initial conditions
    // -----------------------------------------------------------------------
    @Test
    void spatial6_determinism() {
        ParameterSet params = new ParameterSet();

        // Run 1.
        SubstrateState run1A = new SubstrateState();
        SubstrateState run1B = new SubstrateState();
        SubstrateState run1C = new SubstrateState();
        run1A.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 1000.0);
        run1B.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 5000.0);
        advanceQuiet(run1A, 100, params);
        advanceQuiet(run1B, 100, params);
        advanceQuiet(run1C, 100, params);

        // Run 2 — identical sequence.
        SubstrateState run2A = new SubstrateState();
        SubstrateState run2B = new SubstrateState();
        SubstrateState run2C = new SubstrateState();
        run2A.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 1000.0);
        run2B.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0,
            new SpatialStencil(), params, null, null, 5000.0);
        advanceQuiet(run2A, 100, params);
        advanceQuiet(run2B, 100, params);
        advanceQuiet(run2C, 100, params);

        assertEquals(run1A.getExtent(), run2A.getExtent(), 0.0, "E_A must be deterministic");
        assertEquals(run1B.getExtent(), run2B.getExtent(), 0.0, "E_B must be deterministic");
        assertEquals(run1C.getExtent(), run2C.getExtent(), 0.0, "E_C must be deterministic");
        assertEquals(run1A.getFieldDepth(), run2A.getFieldDepth(), 0.0, "D_A must be deterministic");
        assertEquals(run1B.getFieldDepth(), run2B.getFieldDepth(), 0.0, "D_B must be deterministic");

        System.out.printf("[SPATIAL-6] Run1 E_A=%.8f Run2 E_A=%.8f (must match)%n",
            run1A.getExtent(), run2A.getExtent());
    }

    // -----------------------------------------------------------------------
    // SPATIAL-7: ChunkTensionData map isolation (pendingExtentBlocks per chunk)
    // -----------------------------------------------------------------------
    @Test
    void spatial7_pendingExtentBlocksPerChunk() {
        ChunkPos posA = new ChunkPos(10, 10);
        ChunkPos posB = new ChunkPos(11, 10);
        ChunkPos posC = new ChunkPos(12, 10);

        ChunkTensionData data = new ChunkTensionData();

        // Create substrate states so pending extent has somewhere to go.
        data.getOrCreateSubstrateState(posA);
        data.getOrCreateSubstrateState(posB);
        data.getOrCreateSubstrateState(posC);

        // Add extent to A and B via addPhysicalExtent.
        data.addPhysicalExtent(posA, 1000.0);
        data.addPhysicalExtent(posB, 5000.0);
        // posC: none added.

        // Consume — verify correct per-chunk isolation.
        double consumedA = data.consumePendingExtent(posA);
        double consumedB = data.consumePendingExtent(posB);
        double consumedC = data.consumePendingExtent(posC);

        assertEquals(1000.0, consumedA, 1e-9, "A must consume exactly 1000 blocks");
        assertEquals(5000.0, consumedB, 1e-9, "B must consume exactly 5000 blocks");
        assertEquals(0.0,    consumedC, 1e-9, "C must consume 0 (no extent added)");

        // A second consume must return 0 (already consumed).
        assertEquals(0.0, data.consumePendingExtent(posA), 1e-9, "second consume of A must be 0");

        System.out.printf("[SPATIAL-7] Pending consumed: A=%.1f B=%.1f C=%.1f%n",
            consumedA, consumedB, consumedC);
    }

    // -----------------------------------------------------------------------
    // SPATIAL-8: Full disturbance-to-D production path summary
    // -----------------------------------------------------------------------
    @Test
    void spatial8_fullProductionPathSummary() {
        ParameterSet params = new ParameterSet();
        ChunkPos posA = new ChunkPos(20, 20);
        ChunkPos posB = new ChunkPos(21, 20);
        ChunkPos posC = new ChunkPos(22, 20);

        // ---- Step 1: ChunkTensionData accumulates disturbance per chunk ----
        ChunkTensionData data = new ChunkTensionData();
        data.getOrCreateSubstrateState(posA);
        data.getOrCreateSubstrateState(posB);
        data.getOrCreateSubstrateState(posC);

        data.addPhysicalExtent(posA, 1000.0);
        data.addPhysicalExtent(posB, 5000.0);

        // ---- Step 2: Consume and integrate (reproducing ProductionEpochScheduler.captureExtent
        //              + computeNext + install) ----
        double extA = data.consumePendingExtent(posA);
        double extB = data.consumePendingExtent(posB);
        double extC = data.consumePendingExtent(posC);

        SubstrateState ssA = data.getSubstrateState(posA);
        SubstrateState ssB = data.getSubstrateState(posB);
        SubstrateState ssC = data.getSubstrateState(posC);

        // Apply extent accrual via production integrateCopy.
        Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
        snapshot.put(posA, ssA.snapshotCopy());
        snapshot.put(posB, ssB.snapshotCopy());
        snapshot.put(posC, ssC.snapshotCopy());

        SubstrateState nextA = integrateOnce(ssA, posA, snapshot, params, extA);
        SubstrateState nextB = integrateOnce(ssB, posB, snapshot, params, extB);
        SubstrateState nextC = integrateOnce(ssC, posC, snapshot, params, extC);

        // ---- Step 3: Install results (mirrors ProductionEpochScheduler.install) ----
        ssA.restoreFromPersistence(
            nextA.getActivation(), nextA.getMemory(), nextA.getTransport(), nextA.getFieldDepth(),
            nextA.getBaseline(), nextA.getExternalInput(), nextA.getReadiness(), nextA.getRadius(),
            nextA.getCapacity(), nextA.getPeakActivation(), nextA.getConvergence(),
            nextA.getStructuralResistance(), nextA.getMemoryTimerSeconds(),
            nextA.getStabilityTimerSeconds(), nextA.getBurstEwma(),
            nextA.getActivationExposure(), nextA.getFlowExposure(), nextA.getExtent());
        ssB.restoreFromPersistence(
            nextB.getActivation(), nextB.getMemory(), nextB.getTransport(), nextB.getFieldDepth(),
            nextB.getBaseline(), nextB.getExternalInput(), nextB.getReadiness(), nextB.getRadius(),
            nextB.getCapacity(), nextB.getPeakActivation(), nextB.getConvergence(),
            nextB.getStructuralResistance(), nextB.getMemoryTimerSeconds(),
            nextB.getStabilityTimerSeconds(), nextB.getBurstEwma(),
            nextB.getActivationExposure(), nextB.getFlowExposure(), nextB.getExtent());
        ssC.restoreFromPersistence(
            nextC.getActivation(), nextC.getMemory(), nextC.getTransport(), nextC.getFieldDepth(),
            nextC.getBaseline(), nextC.getExternalInput(), nextC.getReadiness(), nextC.getRadius(),
            nextC.getCapacity(), nextC.getPeakActivation(), nextC.getConvergence(),
            nextC.getStructuralResistance(), nextC.getMemoryTimerSeconds(),
            nextC.getStabilityTimerSeconds(), nextC.getBurstEwma(),
            nextC.getActivationExposure(), nextC.getFlowExposure(), nextC.getExtent());

        double eA = ssA.getExtent();
        double eB = ssB.getExtent();
        double eC = ssC.getExtent();

        double expectedA = 1.0 - Math.exp(-1000.0 / K);
        double expectedB = 1.0 - Math.exp(-5000.0 / K);

        System.out.printf("[SPATIAL-8] After full production path:%n");
        System.out.printf("  Chunk A: E=%.8f (expected=%.8f)%n", eA, expectedA);
        System.out.printf("  Chunk B: E=%.8f (expected=%.8f)%n", eB, expectedB);
        System.out.printf("  Chunk C: E=%.8f (expected=0.0)%n", eC);

        assertEquals(expectedA, eA, TOLERANCE, "Full path: E_A must equal 1-exp(-0.1)");
        assertEquals(expectedB, eB, TOLERANCE, "Full path: E_B must equal 1-exp(-0.5)");
        assertEquals(0.0,       eC, TOLERANCE, "Full path: E_C must be 0");

        // ---- Step 4: Let D develop and verify ordering ----
        int steps90d = (int)(90 * INGAME_DAY_STEPS);
        advanceQuiet(ssA, steps90d, params);
        advanceQuiet(ssB, steps90d, params);
        advanceQuiet(ssC, steps90d, params);

        double dA = ssA.getFieldDepth();
        double dB = ssB.getFieldDepth();
        double dC = ssC.getFieldDepth();

        System.out.printf("  After 90 days: D_A=%.8f D_B=%.8f D_C=%.8f%n", dA, dB, dC);

        assertTrue(dB > dA, "D_B must exceed D_A through the full production path");
        assertTrue(dA > dC, "D_A must exceed D_C through the full production path");
        assertEquals(eA, ssA.getExtent(), TOLERANCE, "E_A permanent after 90 days");
        assertEquals(eB, ssB.getExtent(), TOLERANCE, "E_B permanent after 90 days");
        assertEquals(0.0, ssC.getExtent(), TOLERANCE, "E_C remains 0 after 90 days");
    }
}
