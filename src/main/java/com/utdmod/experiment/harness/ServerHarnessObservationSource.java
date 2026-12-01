package com.utdmod.experiment.harness;

import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.InterpretationService;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.HarnessFieldMetrics;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.Map;

/**
 * Production {@link HarnessObservationSource}: reads the substrate field for a single chunk,
 * read-only.
 *
 * <p>A4-remediation: the previous implementation called
 * {@link InterpretationService#interpretWorld}, which mutates the per-world
 * {@link com.utdmod.interpretation.BehaviorSelector} persistence counter, writes to the
 * {@code LATEST} static cache, and calls {@code ExperimentLogger.logInterpretationSnapshot}.
 * Observation must not advance intent-persistence state, trigger logging, or change any
 * production state.
 *
 * <p>The read-only path derives ecological stress and environmental stability from the already-
 * computed {@link InterpretationService#get} cache (the last value written by the production
 * integration tick) rather than by re-running interpretation.  When no cached interpretation
 * exists for the chunk the semantics fields default to 0.0 — the observation is still valid; it
 * simply lacks semantic decoration for that tick.
 *
 * <p>Missing telemetry (world absent, chunk unloaded, no substrate state) yields an invalid
 * observation with a reason, never a zero-valued observation and never a silently created chunk
 * state.
 */
public final class ServerHarnessObservationSource implements HarnessObservationSource {

  private final ServerWorld world;

  public ServerHarnessObservationSource(ServerWorld world) {
    this.world = world;
  }

  @Override
  public boolean isReady() {
    return world != null;
  }

  @Override
  public String describe() {
    if (world == null) {
      return "no server world";
    }
    return "server world " + world.getRegistryKey().getValue();
  }

  @Override
  public HarnessObservation observe(ChunkPos chunk, String role, String phase, long tick) {
    if (world == null) {
      return HarnessObservation.missing(tick, chunk, role, phase, "no server world");
    }
    if (!world.isChunkLoaded(chunk.x, chunk.z)) {
      return HarnessObservation.missing(tick, chunk, role, phase, "chunk not loaded");
    }
    ChunkTensionData data = ChunkTensionData.getServerState(world);
    SubstrateState state = data.getSubstrateState(chunk);
    if (state == null) {
      return HarnessObservation.missing(tick, chunk, role, phase, "no substrate state at chunk");
    }

    SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(
        chunk, state, data.getSubstrateStatesView());
    double organization = HarnessFieldMetrics.organization(state, stencil);
    double erosion = HarnessFieldMetrics.erosion(state, stencil);
    double diffusion = HarnessFieldMetrics.diffusion(state, stencil);

    // A4: read semantic values from the last cached interpretation produced by the production
    // integration tick.  This is a pure cache read — it does not call interpretWorld, does not
    // advance BehaviorSelector persistence counters, and does not trigger any logging.
    double stress = 0.0;
    double stability = 0.0;
    ChunkInterpretation cached = InterpretationService.get(world, chunk);
    if (cached != null && cached.semantics != null) {
      stress = cached.semantics.ecologicalStress;
      stability = cached.semantics.environmentalStability;
    }

    ChunkTensionData.ChunkState chunkState = data.getChunkState(chunk);

    return HarnessObservation.builder(tick, chunk, role, phase)
        .activation(state.getActivation())
        .memory(state.getMemory())
        .depth(state.getFieldDepth())
        .organization(organization)
        .transport(state.getTransport())
        .regionalBaseline(state.getBaseline())
        .structuralResistance(state.getStructuralResistance())
        .ecologicalStress(stress)
        .environmentalStability(stability)
        .diffusionContribution(diffusion)
        .erosionContribution(erosion)
        .chunkState(chunkState.name())
        .build();
  }
}
