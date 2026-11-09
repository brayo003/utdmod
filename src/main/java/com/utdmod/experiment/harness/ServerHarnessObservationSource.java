package com.utdmod.experiment.harness;

import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.InterpretationService;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.HarnessFieldMetrics;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.List;
import java.util.Map;

/**
 * Production {@link HarnessObservationSource}: reads the substrate field and interpretation layer
 * for a single chunk, read-only.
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

    double stress = 0.0;
    double stability = 0.0;
    Map<ChunkPos, ChunkInterpretation> interpretations =
        InterpretationService.interpretWorld(world, List.of(chunk));
    ChunkInterpretation interpretation = interpretations.get(chunk);
    if (interpretation != null && interpretation.semantics != null) {
      stress = interpretation.semantics.ecologicalStress;
      stability = interpretation.semantics.environmentalStability;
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
