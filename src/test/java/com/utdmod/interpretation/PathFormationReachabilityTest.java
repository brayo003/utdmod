package com.utdmod.interpretation;

import com.utdmod.field.GrassWearActuator;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Reachability and negative-control tests for the corrected path-formation threshold.
 *
 * <h2>Background</h2>
 * corridorStrength is computed by SubstrateInterpretationEngine from the stored transport
 * field (SubstrateState.transport = max(0, incomingTransport)).  For the actively-walked
 * chunk, outgoing flux dominates so T_stored ≈ 0; the inactive neighbor accumulates
 * T_stored from pairwise flux.  corridorStrength = Σ|delta_T_neighbor| / 4.
 *
 * <p>Previous threshold (0.0005) required A ≈ 0.70, unreachable from walking (equil A ≈ 0.033–0.043).
 * Corrected threshold (1e-6) is crossed at walking equilibrium A ≈ 0.033 (CS ≈ 1.95e-6).
 *
 * <h2>What these tests verify</h2>
 * <ul>
 *   <li>Stationary player: CS = 0, never eligible.</li>
 *   <li>Brief walk burst (< 70 steps, A < 0.0235): CS below threshold.</li>
 *   <li>Sustained asymmetric walking (A ≥ 0.033, reached after ~71 steps): CS above threshold.</li>
 *   <li>Sprinting: CS above threshold after fewer steps.</li>
 *   <li>Symmetric activation (equal A both sides): CS = 0, never eligible.</li>
 *   <li>Stone mining: CS far above threshold.</li>
 *   <li>Threshold boundary: exactly AT and just BELOW the constant.</li>
 *   <li>All three eligibility branches: corridorStrength, roadFormationTendency, CREATE_ROAD intent.</li>
 * </ul>
 *
 * <h2>Architecture note</h2>
 * These tests drive SubstrateInterpretationEngine.computeSemantics() and GrassWearActuator
 * static methods directly — both are production code, not re-implementations.  The
 * SubstrateState snapshots are set up to match the analytical values derived from the
 * production SubstrateTransport formula (verified in session 2026-11-12).  Block-placement
 * tests (isPathEligibleBlock) require Minecraft registry init and cannot run here.
 *
 * <h2>Numerical reference (all from production formula, verified 2026-11-12)</h2>
 * <pre>
 * A=0.000 → CS = 0.000e+00  (stationary)
 * A=0.001 → CS = 1.84e-09   (negligible noise)
 * A=0.020 → CS = 7.23e-07   (20-step walk, below 1e-6 threshold)
 * A=0.033 → CS = 1.95e-06   (walk equilibrium, full-sim; above 1e-6)
 * A=0.043 → CS = 3.27e-06   (walk equilibrium, simple model; above 1e-6)
 * A=0.068 → CS = 8.02e-06   (sprint equilibrium)
 * A=0.266 → CS = 1.06e-04   (stone mining equilibrium, 100× above)
 * </pre>
 */
class PathFormationReachabilityTest {

    private static final double THRESH = GrassWearActuator.CORRIDOR_STRENGTH_THRESHOLD;

    // -----------------------------------------------------------------------
    // Helpers: build a minimal 2-chunk snapshot where C0 (donor) has activation
    // A_donor and C1 (receiver) has activation A_receiver, then compute
    // corridorStrength of C1 from computeSemantics().
    // -----------------------------------------------------------------------

    /**
     * Build a SubstrateState at the given activation level and zero M/D/B/S.
     * The transport value is set to represent the T_stored accumulated by an
     * unvisited chunk C1 receiving from an active C0 at the given donor A.
     * We use the analytically-computed values (from session verification) that
     * match the production SubstrateTransport formula output.
     *
     * <p>For the C0 (donor, active) chunk, T_stored = 0 because it is high-A
     * and net flux is outward.  For the C1 (receiver) chunk, T_stored is positive.
     *
     * <p>These analytical T values are used to construct SubstrateState objects
     * passed to SubstrateInterpretationEngine.computeSemantics(), which reads
     * state.getTransport() — the same field set by integrateCopy() in production.
     */
    private static double analyticT_stored(double donorA) {
        // Values pre-computed from the production SubstrateTransport formula
        // (verified against Python simulation 2026-11-12):
        // T_stored(receiver=0, donor=A) = max(0, cond*(A-0)*gain*(1-0/(1+0))*(1+depthGain*0))
        // This is the same formula as ChunkTensionData.integrateCopy via SubstrateTransport.
        if (donorA <= 0.0) return 0.0;
        double W_DIST = Math.exp(-1.0);        // 0.3679
        double V2_TRANSPORT_GAIN = 0.08;
        double V2_MEM_INF = 2.0;
        double V2_MEM_K = 0.1;
        double V3_DEPTH_TRANSPORT_GAIN = 0.20;
        double V3_FD_EFFECT_K = 0.1;

        // sat(x) = x/(1+x)
        double satA = donorA / (1.0 + donorA);
        // nb_stim = sat(donorA) * (1 + V2_MEM_INF * (0 / (0+V2_MEM_K))) = sat(donorA)
        // loc_stim = sat(0) = 0
        double nb_stim = satA * (1.0 + V2_MEM_INF * 0.0);
        double loc_stim = 0.0;

        // sigmoid(x) = 1/(1+exp(-x))
        // transport_modifier for receiver (rA=0, rM=0, rD=0, rB=0, dA=donorA, dM=0, dD=0, dB=0)
        double ls = 0.0; // rA + 0.35*rM + 0.20*rD + 0.15*rB = 0
        double ns = donorA; // dA + 0.35*dM + ... = donorA
        double sc_fwd = 1.0 + 0.20 * Math.tanh(ns - ls);
        double le = 1.0 / (1.0 + Math.exp(-ls));  // sigmoid(0) = 0.5
        double ne = 1.0 / (1.0 + Math.exp(-ns));
        double sm_fwd = Math.min(1.20, Math.max(0.10, 0.20 + 0.20*le + 0.20*ne + 0.10*sc_fwd));

        // transport_modifier for donor (reverse direction)
        double ls_r = donorA; double ns_r = 0.0;
        double sc_rev = 1.0 + 0.20 * Math.tanh(ns_r - ls_r);
        double le_r = 1.0 / (1.0 + Math.exp(-ls_r));
        double ne_r = 1.0 / (1.0 + Math.exp(-ns_r));
        double sm_rev = Math.min(1.20, Math.max(0.10, 0.20 + 0.20*le_r + 0.20*ne_r + 0.10*sc_rev));

        double sym = (sm_fwd + sm_rev) * 0.5;
        double cond = (nb_stim * W_DIST * sym + loc_stim * W_DIST * sym) * 0.5;
        double pairwiseFlux = cond * (donorA - 0.0);  // positive when donorA > 0
        double net = pairwiseFlux * V2_TRANSPORT_GAIN; // * (1 - 0/(1+0)) = * 1.0
        // depth modulation: D=0 → dm=0, so * (1 + 0) = 1.0
        return Math.max(0.0, net);
    }

    /** corridorStrength as computed by SubstrateInterpretationEngine for a 2-chunk scenario
     *  where C1 is the unvisited receiver and C0 is the active donor at donorA. */
    private static double corridorStrength(double donorA) {
        double T_donor = 0.0;  // high-A donor chunk: flux flows out, T_stored = 0
        double T_recv  = analyticT_stored(donorA);

        // Build a snapshot where C0=(0,0) is the donor and C1=(1,0) is the receiver.
        // We compute CS from C0's perspective (it has T_stored=0, its neighbor has T_recv).
        ChunkPos c0 = new ChunkPos(0, 0);
        ChunkPos c1 = new ChunkPos(1, 0);
        SubstrateState s0 = new SubstrateState(donorA, 0.0, T_donor, 0.0);
        SubstrateState s1 = new SubstrateState(0.0,    0.0, T_recv,  0.0);
        Map<ChunkPos, SubstrateState> snap = new HashMap<>();
        snap.put(c0, s0);
        snap.put(c1, s1);

        SubstrateSemantics sem = SubstrateInterpretationEngine.computeSemantics(c0, s0, snap);
        return sem.corridorStrength;
    }

    // -----------------------------------------------------------------------
    // Negative controls
    // -----------------------------------------------------------------------

    @Test
    void stationaryPlayerProducesZeroCorridorStrength() {
        // No impulse → A stays 0 → no transport gradient
        double cs = corridorStrength(0.0);
        assertEquals(0.0, cs, 1e-15,
            "Stationary player (A=0) must produce zero corridorStrength");
        assertFalse(GrassWearActuator.isPathEligible(cs, 0.0, null),
            "Stationary chunk must not be path-eligible");
    }

    @Test
    void negligibleActivationProducesZeroEffectiveCorridorStrength() {
        // Near-zero activation from ambient noise (A=0.001): CS ≈ 1.84e-9, well below 1e-6
        double cs = corridorStrength(0.001);
        assertTrue(cs >= 0.0, "corridorStrength must be non-negative");
        assertTrue(cs < THRESH,
            "Near-zero A=0.001 must produce CS (" + cs + ") below threshold " + THRESH);
        assertFalse(GrassWearActuator.isPathEligible(cs, 0.0, null),
            "Negligible activation must not trigger path formation");
    }

    @Test
    void briefWalkBurstBelowThreshold() {
        // After 20 integration steps of walking (A ≈ 0.020): CS ≈ 7.23e-7 < 1e-6
        // This models a player walking through a chunk a few times — not enough for path
        double cs = corridorStrength(0.020);
        assertTrue(cs < THRESH,
            "20-step walk (A≈0.020) must stay below path-formation threshold; CS=" + cs
                + ", threshold=" + THRESH);
        assertFalse(GrassWearActuator.isPathEligible(cs, 0.0, null),
            "Brief walk burst must not trigger path formation");
    }

    @Test
    void symmetricActivationProducesZeroCorridorStrength() {
        // Equal A on both sides of a chunk boundary: flux = cond*(A-A) = 0 → T_stored = 0
        // corridorStrength = (|0-0|) / 4 = 0
        double A = 0.043;
        ChunkPos c0 = new ChunkPos(0, 0);
        ChunkPos c1 = new ChunkPos(1, 0);
        SubstrateState s = new SubstrateState(A, 0.0, 0.0, 0.0);  // T_stored=0 on both
        Map<ChunkPos, SubstrateState> snap = new HashMap<>();
        snap.put(c0, s);
        snap.put(c1, new SubstrateState(A, 0.0, 0.0, 0.0));

        SubstrateSemantics sem = SubstrateInterpretationEngine.computeSemantics(c0, s, snap);
        assertEquals(0.0, sem.corridorStrength, 1e-15,
            "Symmetric activation (equal A both sides) must yield zero corridorStrength");
        assertFalse(GrassWearActuator.isPathEligible(sem.corridorStrength, 0.0, null),
            "Symmetric activation must not trigger path formation");
    }

    @Test
    void noNeighborsProducesZeroCorridorStrength() {
        // Isolated chunk (no neighbors in snapshot): CS = 0
        ChunkPos c0 = new ChunkPos(0, 0);
        SubstrateState s = new SubstrateState(0.5, 0.1, 0.05, 0.01);
        Map<ChunkPos, SubstrateState> snap = new HashMap<>();
        snap.put(c0, s);

        SubstrateSemantics sem = SubstrateInterpretationEngine.computeSemantics(c0, s, snap);
        assertEquals(0.0, sem.corridorStrength, 1e-15,
            "Isolated chunk with no neighbors must have zero corridorStrength");
    }

    // -----------------------------------------------------------------------
    // Reachability: walking and sprinting
    // -----------------------------------------------------------------------

    @Test
    void walkingEquilibriumExceedsThreshold() {
        // Walk equilibrium (full sim): A ≈ 0.033 → CS ≈ 1.95e-6 > 1e-6
        double cs = corridorStrength(0.033);
        assertTrue(cs >= THRESH,
            "Walking equilibrium (A≈0.033) must produce CS (" + cs
                + ") >= threshold (" + THRESH + ")");
        assertTrue(GrassWearActuator.isPathEligible(cs, 0.0, null),
            "Walking equilibrium must make chunk path-eligible");
    }

    @Test
    void walkingEquilibriumSimpleModelExceedsThreshold() {
        // Walk equilibrium (simple model, single-variable step): A ≈ 0.043 → CS ≈ 3.27e-6
        double cs = corridorStrength(0.043);
        assertTrue(cs >= THRESH,
            "Walking equilibrium simple model (A≈0.043) must exceed threshold; CS=" + cs);
        assertTrue(GrassWearActuator.isPathEligible(cs, 0.0, null),
            "Walking equilibrium (simple) must make chunk path-eligible");
    }

    @Test
    void sprintingEquilibriumExceedsThreshold() {
        // Sprint equilibrium: A ≈ 0.068 → CS ≈ 8.02e-6 (8× above threshold)
        double cs = corridorStrength(0.068);
        assertTrue(cs >= THRESH,
            "Sprint equilibrium (A≈0.068) must exceed threshold; CS=" + cs);
        assertTrue(GrassWearActuator.isPathEligible(cs, 0.0, null),
            "Sprint equilibrium must make chunk path-eligible");
        // Sprint should be meaningfully above walk (not just barely over)
        double csWalk = corridorStrength(0.033);
        assertTrue(cs > csWalk * 2.0,
            "Sprint CS (" + cs + ") should be more than 2× walk CS (" + csWalk + ")");
    }

    @Test
    void sustainedWalkingBuildUpReachesThreshold() {
        // Simulate activation accumulation under sustained asymmetric walking.
        // Using production-equivalent single-variable Euler step (M, D, B, S at neutral).
        // Walk impulse: 5 ticks × 0.0015/tick = 0.0075 per integration step (DT=0.25s).
        // After ~71 steps the threshold should be crossed.
        final double impulsePerStep = 0.0075;
        double A = 0.0;
        int crossoverStep = -1;
        for (int step = 1; step <= 500; step++) {
            // Simplified activation step: rg=0.70, susc=0.15 (no memory/depth),
            // structural resistance at neutral (S=0.5) → effective = impulse * (1 - 0.60*0.5) = impulse * 0.70
            double eff = impulsePerStep * 0.70;
            double diss = 0.015 * A + 0.04 * A * A;
            A = Math.max(0.0, A + 0.70 * eff * 0.15 - diss);
            double cs = corridorStrength(A);
            if (cs >= THRESH && crossoverStep < 0) {
                crossoverStep = step;
            }
        }
        assertTrue(crossoverStep > 0 && crossoverStep < 300,
            "Sustained walking must reach threshold within 300 integration steps (75s); "
                + "actual crossover=" + crossoverStep + " steps=" + (crossoverStep * 5) + " ticks");
        // Also verify final equilibrium is well above threshold
        double csFinal = corridorStrength(A);
        assertTrue(csFinal >= THRESH,
            "Walking equilibrium must remain above threshold; CS=" + csFinal);
    }

    @Test
    void sprintingReachesThresholdFasterThanWalking() {
        // Sprint impulse ≈ 0.011 per integration step (larger than walk 0.0075)
        final double walkImpulse  = 0.0075;
        final double sprintImpulse = 0.011;

        int walkCrossover = Integer.MAX_VALUE;
        int sprintCrossover = Integer.MAX_VALUE;
        double A;

        A = 0.0;
        for (int step = 1; step <= 500; step++) {
            double eff = walkImpulse * 0.70;
            double diss = 0.015 * A + 0.04 * A * A;
            A = Math.max(0.0, A + 0.70 * eff * 0.15 - diss);
            if (corridorStrength(A) >= THRESH && walkCrossover == Integer.MAX_VALUE) {
                walkCrossover = step;
                break;
            }
        }

        A = 0.0;
        for (int step = 1; step <= 500; step++) {
            double eff = sprintImpulse * 0.70;
            double diss = 0.015 * A + 0.04 * A * A;
            A = Math.max(0.0, A + 0.70 * eff * 0.15 - diss);
            if (corridorStrength(A) >= THRESH && sprintCrossover == Integer.MAX_VALUE) {
                sprintCrossover = step;
                break;
            }
        }

        assertTrue(sprintCrossover < walkCrossover,
            "Sprint should reach path-formation threshold in fewer steps than walking; "
                + "sprint=" + sprintCrossover + " walk=" + walkCrossover);
        assertTrue(sprintCrossover > 0,
            "Sprint must cross threshold at some finite step");
    }

    // -----------------------------------------------------------------------
    // Threshold boundary conditions
    // -----------------------------------------------------------------------

    @Test
    void thresholdExactlyMetIsEligible() {
        // Build a SubstrateState snapshot where T_stored produces exactly THRESH corridor strength.
        // corridorStrength = T_stored_neighbor / 4 → T_stored_neighbor = 4 * THRESH
        double targetT = 4.0 * THRESH;
        ChunkPos c0 = new ChunkPos(0, 0);
        ChunkPos c1 = new ChunkPos(1, 0);
        SubstrateState s0 = new SubstrateState(0.0, 0.0, 0.0,    0.0);
        SubstrateState s1 = new SubstrateState(0.0, 0.0, targetT, 0.0);
        Map<ChunkPos, SubstrateState> snap = new HashMap<>();
        snap.put(c0, s0);
        snap.put(c1, s1);

        SubstrateSemantics sem = SubstrateInterpretationEngine.computeSemantics(c0, s0, snap);
        assertEquals(THRESH, sem.corridorStrength, 1e-15,
            "Exact T_stored = 4*THRESH should yield corridorStrength exactly equal to THRESH");
        assertTrue(GrassWearActuator.isPathEligible(sem.corridorStrength, 0.0, null),
            "Exactly-at-threshold CS must be eligible (>= check)");
    }

    @Test
    void justBelowThresholdIsNotEligible() {
        // T_stored = 4 * THRESH * (1 - epsilon): CS just below THRESH
        double targetT = 4.0 * THRESH * (1.0 - 1e-9);
        ChunkPos c0 = new ChunkPos(0, 0);
        ChunkPos c1 = new ChunkPos(1, 0);
        SubstrateState s0 = new SubstrateState(0.0, 0.0, 0.0,    0.0);
        SubstrateState s1 = new SubstrateState(0.0, 0.0, targetT, 0.0);
        Map<ChunkPos, SubstrateState> snap = new HashMap<>();
        snap.put(c0, s0);
        snap.put(c1, s1);

        SubstrateSemantics sem = SubstrateInterpretationEngine.computeSemantics(c0, s0, snap);
        assertTrue(sem.corridorStrength < THRESH,
            "CS just below threshold must be below THRESH; actual=" + sem.corridorStrength);
        assertFalse(GrassWearActuator.isPathEligible(sem.corridorStrength, 0.0, null),
            "CS just below threshold must not be eligible");
    }

    @Test
    void justAboveThresholdIsEligible() {
        // T_stored = 4 * THRESH * (1 + small factor): CS just above THRESH
        double targetT = 4.0 * THRESH * 1.01;
        ChunkPos c0 = new ChunkPos(0, 0);
        ChunkPos c1 = new ChunkPos(1, 0);
        SubstrateState s0 = new SubstrateState(0.0, 0.0, 0.0,    0.0);
        SubstrateState s1 = new SubstrateState(0.0, 0.0, targetT, 0.0);
        Map<ChunkPos, SubstrateState> snap = new HashMap<>();
        snap.put(c0, s0);
        snap.put(c1, s1);

        SubstrateSemantics sem = SubstrateInterpretationEngine.computeSemantics(c0, s0, snap);
        assertTrue(sem.corridorStrength >= THRESH,
            "CS just above threshold must be eligible; actual=" + sem.corridorStrength);
        assertTrue(GrassWearActuator.isPathEligible(sem.corridorStrength, 0.0, null),
            "CS just above threshold must be path-eligible");
    }

    @Test
    void stoneMiningSizeablyAboveThreshold() {
        // Stone mining equilibrium: A ≈ 0.266 → CS ≈ 1.06e-4 ≈ 100× above threshold
        double cs = corridorStrength(0.266);
        assertTrue(cs >= THRESH * 50.0,
            "Stone mining (A≈0.266) should exceed threshold by at least 50×; CS=" + cs
                + " threshold=" + THRESH);
    }

    // -----------------------------------------------------------------------
    // Eligibility branches
    // -----------------------------------------------------------------------

    @Test
    void allThreeEligibilityBranches() {
        // Branch 1: corridorStrength path
        assertTrue(GrassWearActuator.isPathEligible(THRESH, 0.0, null),
            "corridorStrength at threshold must be eligible");
        assertFalse(GrassWearActuator.isPathEligible(THRESH * 0.9, 0.0, null),
            "corridorStrength below threshold must not be eligible (road=0, no intent)");

        // Branch 2: roadFormationTendency path
        double roadThresh = GrassWearActuator.ROAD_FORMATION_THRESHOLD;
        assertTrue(GrassWearActuator.isPathEligible(0.0, roadThresh, null),
            "roadFormationTendency at threshold must be eligible");
        assertFalse(GrassWearActuator.isPathEligible(0.0, roadThresh * 0.9, null),
            "roadFormationTendency below threshold must not be eligible");

        // Branch 3: CREATE_ROAD intent override
        assertTrue(GrassWearActuator.isPathEligible(0.0, 0.0, IntentType.CREATE_ROAD),
            "CREATE_ROAD intent must override both substrate thresholds");

        // All branches independent
        assertTrue(GrassWearActuator.isPathEligible(THRESH, roadThresh, IntentType.CREATE_ROAD),
            "All three branches true simultaneously must be eligible");
    }

    @Test
    void noIntentWithBelowThresholdValuesIsNotEligible() {
        assertFalse(GrassWearActuator.isPathEligible(0.0, 0.0, null),
            "Zero CS, zero road tendency, no intent: not eligible");
        assertFalse(GrassWearActuator.isPathEligible(THRESH * 0.5, 0.0, null),
            "Half-threshold CS with no intent: not eligible");
        assertFalse(GrassWearActuator.isPathEligible(
                0.0, GrassWearActuator.ROAD_FORMATION_THRESHOLD * 0.5, null),
            "Half-threshold road tendency with no intent: not eligible");
    }

    // -----------------------------------------------------------------------
    // Asymmetric vs. symmetric
    // -----------------------------------------------------------------------

    @Test
    void asymmetricTransportProducesHigherCSAndSymmetricProducesLower() {
        // Asymmetric: C0 at high T_stored, C1 at zero → large delta
        ChunkPos c0 = new ChunkPos(0, 0);
        ChunkPos c1 = new ChunkPos(1, 0);

        // Asymmetric: T_stored differs between neighbors
        double T_high = analyticT_stored(0.043);  // ~1.31e-5
        SubstrateState asymC0 = new SubstrateState(0.0,  0.0, 0.0,    0.0);
        SubstrateState asymC1 = new SubstrateState(0.043,0.0, T_high, 0.0);
        // from C0's perspective: neighbor C1 has T_high, center has 0 → CS = T_high/4
        Map<ChunkPos, SubstrateState> asymMap = new HashMap<>();
        asymMap.put(c0, asymC0);
        asymMap.put(c1, asymC1);
        double csAsym = SubstrateInterpretationEngine
            .computeSemantics(c0, asymC0, asymMap).corridorStrength;

        // Symmetric: both neighbors have same T_stored
        double T_mid = T_high / 2.0;
        SubstrateState symC0 = new SubstrateState(0.0, 0.0, T_mid, 0.0);
        SubstrateState symC1 = new SubstrateState(0.0, 0.0, T_mid, 0.0);
        Map<ChunkPos, SubstrateState> symMap = new HashMap<>();
        symMap.put(c0, symC0);
        symMap.put(c1, symC1);
        double csSym = SubstrateInterpretationEngine
            .computeSemantics(c0, symC0, symMap).corridorStrength;

        assertTrue(csAsym > csSym,
            "Asymmetric transport (CS=" + csAsym + ") must exceed symmetric (CS=" + csSym + ")");
    }

    @Test
    void previousThresholdWasUnreachableFromWalking() {
        // Regression: the old 0.0005 threshold required A ≈ 0.70, unreachable from walking.
        // Verify that walking equilibrium (A=0.043) is BELOW the old threshold.
        double oldThreshold = 0.0005;
        double csWalkEquil = corridorStrength(0.043);
        assertTrue(csWalkEquil < oldThreshold,
            "Walking equilibrium (A=0.043) CS=" + csWalkEquil
                + " must be below the old threshold " + oldThreshold
                + " — confirming the original defect");
        // And verify that it IS above the corrected threshold
        assertTrue(csWalkEquil >= THRESH,
            "Walking equilibrium must be above the corrected threshold " + THRESH);
    }
}
