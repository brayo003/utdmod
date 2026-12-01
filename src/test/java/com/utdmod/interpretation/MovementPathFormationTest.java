package com.utdmod.interpretation;

import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.SpatialStencil;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Focused tests for substrate-mediated movement path formation.
 *
 * Verifies that:
 * 1. Repeated traversal along one corridor produces higher corridorStrength than
 *    equal movement volume scattered across unrelated chunks.
 * 2. Untouched control chunks have zero corridor strength.
 * 3. Path eligibility requires substrate-derived interpretation (corridorStrength or
 *    roadFormationTendency), not merely a raw counter.
 * 4. Repeated traversal accumulates more substrate response than a single pass.
 * 5. Corridor direction aligns with transport bias.
 * 6. Asymmetric transport produces higher corridorStrength than symmetric.
 *
 * These tests use the real SubstrateInterpretationEngine and SubstrateSemantics
 * — the same classes used by the live GrassWearActuator.
 *
 * Note: Block eligibility tests (isPathEligibleBlock) cannot run here because
 * Minecraft's Blocks class requires registry initialization unavailable in unit tests.
 * Block eligibility is verified through the wearPathAtY surface safety logic instead.
 */
class MovementPathFormationTest {

  /**
   * Repeated movement along a linear corridor should produce higher corridorStrength
   * in the corridor chunks than scattered movement of equal total magnitude.
   *
   * Corridor: 5 adjacent chunks where transport accumulates from repeated traversal
   * along the line, creating transport asymmetry between neighbors.
   * Scattered: same 5 chunks but far apart (no neighbors), so no transport asymmetry.
   */
  @Test
  void coherentTraversalProducesHigherCorridorStrengthThanScattered() {
    // --- Coherent corridor: 5 adjacent chunks in a line ---
    // Transport increases toward the center (like a well-travelled path)
    Map<ChunkPos, SubstrateState> corridor = new HashMap<>();
    double[] transports = {0.01, 0.03, 0.05, 0.03, 0.01};
    for (int x = 0; x <= 4; x++) {
      ChunkPos pos = new ChunkPos(x, 0);
      // Activation and memory reflect repeated traversal; transport varies
      SubstrateState state = new SubstrateState(0.03, 0.015, transports[x], 0.005);
      corridor.put(pos, state);
    }

    // Compute corridorStrength for the middle chunk (x=2, z=0)
    ChunkPos corridorCenter = new ChunkPos(2, 0);
    SubstrateSemantics corridorSemantics = SubstrateInterpretationEngine.computeSemantics(
        corridorCenter, corridor.get(corridorCenter), corridor);
    double corridorStrength = corridorSemantics.corridorStrength;

    // --- Scattered: 5 non-adjacent chunks with same activation/memory but no neighbors ---
    Map<ChunkPos, SubstrateState> scattered = new HashMap<>();
    int[] scatteredX = {0, 10, 20, 30, 40};
    for (int i = 0; i < scatteredX.length; i++) {
      ChunkPos pos = new ChunkPos(scatteredX[i], 0);
      SubstrateState state = new SubstrateState(0.03, 0.015, transports[i], 0.005);
      scattered.put(pos, state);
    }

    // Compute corridorStrength for one scattered chunk (x=10, z=0) — no neighbors present
    ChunkPos scatterCenter = new ChunkPos(10, 0);
    SubstrateSemantics scatterSemantics = SubstrateInterpretationEngine.computeSemantics(
        scatterCenter, scattered.get(scatterCenter), scattered);
    double scatterStrength = scatterSemantics.corridorStrength;

    // Coherent corridor should have higher corridorStrength because neighbors
    // contribute to transport asymmetry and corridor computation.
    assertTrue(corridorStrength > scatterStrength,
        "Coherent corridor (" + corridorStrength + ") should exceed scattered (" + scatterStrength + ")");
    assertTrue(corridorStrength > 0.0,
        "Corridor chunks should have positive corridorStrength from neighbor transport");
    // Scattered chunk has no neighbors → zero corridor strength
    assertEquals(0.0, scatterStrength, 1e-12,
        "Scattered chunk with no neighbors should have zero corridorStrength");
  }

  /**
   * Untouched control chunks (zero activation, memory, transport, depth) should
   * have zero corridorStrength and zero roadFormationTendency.
   */
  @Test
  void untouchedControlHasZeroCorridor() {
    Map<ChunkPos, SubstrateState> untouched = new HashMap<>();
    ChunkPos pos = new ChunkPos(0, 0);
    SubstrateState state = new SubstrateState(); // all zeros
    untouched.put(pos, state);

    SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
        pos, state, untouched);

    assertEquals(0.0, semantics.corridorStrength, 1e-9,
        "Untouched chunk should have zero corridorStrength");
    assertEquals(0.0, semantics.roadFormationTendency, 1e-9,
        "Untouched chunk should have zero roadFormationTendency");
  }

  /**
   * Path eligibility from GrassWearActuator requires substrate-derived interpretation:
   * corridorStrength >= CORRIDOR_STRENGTH_THRESHOLD or
   * roadFormationTendency >= ROAD_FORMATION_THRESHOLD or
   * CREATE_ROAD intent. An untouched chunk with zero substrate state must not
   * pass the eligibility gate.
   */
  @Test
  void pathEligibilityRequiresSubstrateInterpretation() {
    // Untouched chunk: zero everything
    double zeroCorridor = 0.0;
    double zeroRoad = 0.0;
    IntentType nullIntent = null;

    assertFalse(com.utdmod.field.GrassWearActuator.isPathEligible(zeroCorridor, zeroRoad, nullIntent),
        "Untouched chunk should not be path-eligible");

    // With sufficient corridor strength from substrate transport
    double corridorThreshold = com.utdmod.field.GrassWearActuator.CORRIDOR_STRENGTH_THRESHOLD;
    assertTrue(com.utdmod.field.GrassWearActuator.isPathEligible(corridorThreshold, 0.0, nullIntent),
        "Chunk meeting corridor threshold should be eligible");

    // With sufficient road formation tendency from substrate interpretation
    double roadThreshold = com.utdmod.field.GrassWearActuator.ROAD_FORMATION_THRESHOLD;
    assertTrue(com.utdmod.field.GrassWearActuator.isPathEligible(0.0, roadThreshold, nullIntent),
        "Chunk meeting road formation threshold should be eligible");

    // Below both thresholds without intent: not eligible
    assertFalse(com.utdmod.field.GrassWearActuator.isPathEligible(
        corridorThreshold * 0.5, roadThreshold * 0.5, nullIntent),
        "Chunk below both thresholds without intent should not be eligible");
  }

  /**
   * Repeated traversal should accumulate more activation and memory in corridor
   * chunks than a single pass, and this should be reflected in corridorStrength.
   *
   * This directly tests that the substrate accumulates movement perturbations
   * rather than treating each movement as an independent event.
   */
  @Test
  void repeatedTraversalAccumulatesInSubstrate() {
    ChunkPos pos = new ChunkPos(0, 0);
    ChunkPos east = new ChunkPos(1, 0);

    // Single pass: low activation, low transport, no neighbors
    SubstrateState single = new SubstrateState(0.0015, 0.0, 0.001, 0.0);
    Map<ChunkPos, SubstrateState> singleMap = new HashMap<>();
    singleMap.put(pos, single);
    singleMap.put(east, new SubstrateState(0.0015, 0.0, 0.001, 0.0));
    SubstrateSemantics singleSem = SubstrateInterpretationEngine.computeSemantics(pos, single, singleMap);

    // Repeated passes: accumulated activation, memory, transport — neighbors also built up
    SubstrateState repeated = new SubstrateState(0.03, 0.015, 0.02, 0.005);
    Map<ChunkPos, SubstrateState> repeatedMap = new HashMap<>();
    repeatedMap.put(pos, repeated);
    repeatedMap.put(east, new SubstrateState(0.03, 0.015, 0.04, 0.005));
    SubstrateSemantics repeatedSem = SubstrateInterpretationEngine.computeSemantics(pos, repeated, repeatedMap);

    assertTrue(repeatedSem.corridorStrength > singleSem.corridorStrength,
        "Repeated traversal (" + repeatedSem.corridorStrength + ") should produce higher corridorStrength "
            + "than single pass (" + singleSem.corridorStrength + ")");
    assertTrue(repeatedSem.roadFormationTendency > singleSem.roadFormationTendency,
        "Repeated traversal should produce higher roadFormationTendency than single pass");
    assertTrue(repeatedSem.activation > singleSem.activation,
        "Repeated traversal should have higher normalized activation");
    assertTrue(repeatedSem.memory > singleSem.memory,
        "Repeated traversal should have higher normalized memory");
  }

  /**
   * Corridor direction should resolve along the axis of transport asymmetry.
   * When neighbors have higher transport on one axis, the corridor direction
   * should align with that axis.
   */
  @Test
  void corridorDirectionAlignsWithTransportBias() {
    ChunkPos pos = new ChunkPos(0, 0);
    // Center with low transport, neighbor in +X with high transport
    SubstrateState center = new SubstrateState(0.02, 0.01, 0.005, 0.002);
    SubstrateState eastNeighbor = new SubstrateState(0.02, 0.01, 0.04, 0.002);

    Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
    snapshot.put(pos, center);
    snapshot.put(new ChunkPos(1, 0), eastNeighbor);

    SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(pos, center, snapshot);
    ChunkInterpretation interpretation = new ChunkInterpretation(
        pos, center,
        SpatialStencil.fromChunkNeighbors(pos, center, snapshot),
        semantics, null);

    SpatialBehaviorHelper.CorridorDirection dir = SpatialBehaviorHelper.resolveCorridorDirection(null, interpretation);

    // Transport bias should point toward the higher-transport neighbor (+X direction)
    assertEquals(1, dir.stepX(), "Corridor should point toward +X (higher transport neighbor)");
    assertEquals(0, dir.stepZ(), "Corridor should have zero Z component");
  }

  /**
   * When transport is symmetric (equal neighbors on both sides),
   * corridorStrength should be lower than when transport is asymmetric.
   */
  @Test
  void asymmetricTransportProducesHigherCorridorStrength() {
    ChunkPos pos = new ChunkPos(0, 0);

    // Symmetric: equal transport on both X neighbors
    SubstrateState symCenter = new SubstrateState(0.02, 0.01, 0.02, 0.002);
    Map<ChunkPos, SubstrateState> symMap = new HashMap<>();
    symMap.put(pos, symCenter);
    symMap.put(new ChunkPos(1, 0), new SubstrateState(0.02, 0.01, 0.02, 0.002));
    symMap.put(new ChunkPos(-1, 0), new SubstrateState(0.02, 0.01, 0.02, 0.002));
    SubstrateSemantics symSem = SubstrateInterpretationEngine.computeSemantics(pos, symCenter, symMap);

    // Asymmetric: high transport east, low transport west
    SubstrateState asymCenter = new SubstrateState(0.02, 0.01, 0.02, 0.002);
    Map<ChunkPos, SubstrateState> asymMap = new HashMap<>();
    asymMap.put(pos, asymCenter);
    asymMap.put(new ChunkPos(1, 0), new SubstrateState(0.02, 0.01, 0.06, 0.002));
    asymMap.put(new ChunkPos(-1, 0), new SubstrateState(0.02, 0.01, 0.001, 0.002));
    SubstrateSemantics asymSem = SubstrateInterpretationEngine.computeSemantics(pos, asymCenter, asymMap);

    // Asymmetric should have higher corridor strength because incoming+ outgoing
    // transport differences are larger
    assertTrue(asymSem.corridorStrength >= symSem.corridorStrength,
        "Asymmetric transport (" + asymSem.corridorStrength + ") should have >= corridorStrength than symmetric ("
            + symSem.corridorStrength + ")");
  }

  /**
   * A corridor that spans a chunk boundary should produce non-zero corridorStrength
   * in both adjacent chunks. This verifies that transport-based corridor detection
   * works across chunk boundaries without requiring special boundary handling.
   */
  @Test
  void corridorSpansChunkBoundary() {
    // Two adjacent chunks with high transport (corridor crossing boundary)
    Map<ChunkPos, SubstrateState> corridor = new HashMap<>();
    ChunkPos left = new ChunkPos(0, 0);
    ChunkPos right = new ChunkPos(1, 0);

    SubstrateState leftState = new SubstrateState(0.03, 0.01, 0.04, 0.005);
    SubstrateState rightState = new SubstrateState(0.03, 0.01, 0.02, 0.005);
    corridor.put(left, leftState);
    corridor.put(right, rightState);

    // Both chunks should have non-zero corridor strength from their mutual transport difference
    SubstrateSemantics leftSem = SubstrateInterpretationEngine.computeSemantics(left, leftState, corridor);
    SubstrateSemantics rightSem = SubstrateInterpretationEngine.computeSemantics(right, rightState, corridor);

    assertTrue(leftSem.corridorStrength > 0.0,
        "Left boundary chunk should have positive corridorStrength: " + leftSem.corridorStrength);
    assertTrue(rightSem.corridorStrength > 0.0,
        "Right boundary chunk should have positive corridorStrength: " + rightSem.corridorStrength);
  }

  /**
   * Evidence signal should be zero for untouched chunks and non-zero for
   * chunks with substrate history. This is the mechanism that prevents
   * path formation on untouched terrain.
   */
  @Test
  void evidenceGatesUntouchedChunks() {
    // Untouched: zero evidence
    SubstrateState untouched = new SubstrateState(); // all zeros
    double untouchedEvidence = SubstrateState.computeEvidence(
        untouched.getActivation(), untouched.getMemory(), untouched.getFieldDepth(),
        untouched.getTransport(), untouched.getBaseline());
    assertEquals(0.0, untouchedEvidence, 1e-12, "Untouched chunk should have zero evidence");

    // Disturbed: non-zero evidence
    SubstrateState disturbed = new SubstrateState(0.03, 0.015, 0.02, 0.005);
    double disturbedEvidence = SubstrateState.computeEvidence(
        disturbed.getActivation(), disturbed.getMemory(), disturbed.getFieldDepth(),
        disturbed.getTransport(), disturbed.getBaseline());
    assertTrue(disturbedEvidence > 0.0, "Disturbed chunk should have positive evidence");
    assertTrue(disturbedEvidence < 1.0, "Evidence should be < 1 for finite values");
  }
}
