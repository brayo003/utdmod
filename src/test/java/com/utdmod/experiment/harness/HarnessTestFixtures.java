package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.ToDoubleBiFunction;

/** Shared headless fakes for harness tests (no Minecraft server, no Baritone). */
final class HarnessTestFixtures {

  private HarnessTestFixtures() {}

  /** Deterministic observation source with a configurable activation profile. */
  static final class FakeSource implements HarnessObservationSource {
    boolean ready = true;
    boolean allMissing;
    /** (chunk, phase) -> activation. Defaults to a baseline of 0.1 rising during intervention. */
    ToDoubleBiFunction<ChunkPos, String> activation = (chunk, phase) ->
        switch (phase) {
          case "BASELINE" -> 0.10;
          case "INTERVENTION" -> 0.60;
          case "OBSERVATION" -> 0.50;
          case "RECOVERY" -> 0.30;
          default -> 0.0;
        };
    int observeCalls;
    final Map<ChunkPos, Integer> callsByChunk = new ConcurrentHashMap<>();

    @Override
    public boolean isReady() {
      return ready;
    }

    @Override
    public String describe() {
      return "fake source";
    }

    @Override
    public HarnessObservation observe(ChunkPos chunk, String role, String phase, long tick) {
      observeCalls++;
      callsByChunk.merge(chunk, 1, Integer::sum);
      if (allMissing) {
        return HarnessObservation.missing(tick, chunk, role, phase, "fake missing telemetry");
      }
      double a = activation.applyAsDouble(chunk, phase);
      return HarnessObservation.builder(tick, chunk, role, phase)
          .activation(a)
          .memory(a * 0.5)
          .depth(a * 0.25)
          .organization(0.40)
          .transport(a * 0.10)
          .regionalBaseline(0.12)
          .structuralResistance(0.50)
          .ecologicalStress(a * 0.30)
          .environmentalStability(0.70)
          .diffusionContribution(0.01)
          .erosionContribution(0.02)
          .chunkState("STABLE")
          .build();
    }
  }

  /** Deterministic intervention runner with configurable completion behaviour. */
  static final class FakeRunner implements HarnessInterventionRunner {
    boolean available = true;
    /** Ticks after start before an outcome is returned; negative = never completes. */
    int completeAfterTicks = 5;
    HarnessInterventionOutcome terminalOutcome;
    boolean started;
    boolean cancelled;
    long startTick = -1;
    int startCalls;
    final List<HarnessInterventionSpec> specs = new ArrayList<>();

    @Override
    public boolean isAvailable() {
      return available;
    }

    @Override
    public String describe() {
      return "fake runner";
    }

    @Override
    public void start(HarnessInterventionSpec spec, long tick) {
      started = true;
      startCalls++;
      startTick = tick;
      specs.add(spec);
    }

    @Override
    public HarnessInterventionOutcome poll(long tick) {
      if (!started) {
        return null;
      }
      if (completeAfterTicks < 0) {
        return null;
      }
      if (tick - startTick < completeAfterTicks) {
        return null;
      }
      if (terminalOutcome != null) {
        return terminalOutcome;
      }
      return new HarnessInterventionOutcome(
          HarnessInterventionOutcome.Status.COMPLETED, true, true, 7, 0, 0,
          startTick, tick, null, List.of());
    }

    @Override
    public void cancel(long tick) {
      cancelled = true;
    }
  }

  /** Short-duration mining protocol so lifecycle tests finish quickly (10/20/10/10 ticks). */
  static MiningProtocol shortMining(ChunkPos target, int blocks, String blockId) {
    return new MiningProtocol(target, blocks, blockId, 10, 20, 10, 10);
  }

  /** Drives a harness one tick at a time until terminal or {@code maxTicks} elapsed. */
  static void drive(ExperimentHarness harness, long fromTick, long maxTicks) {
    long end = fromTick + maxTicks;
    for (long t = fromTick; t <= end && !harness.isTerminal(); t++) {
      harness.tick(t);
    }
  }

  /** Drives until the harness reaches {@code state}, or becomes terminal, or {@code maxTicks}. */
  static void driveUntil(
      ExperimentHarness harness, HarnessLifecycleState state, long fromTick, long maxTicks) {
    long end = fromTick + maxTicks;
    for (long t = fromTick; t <= end && !harness.isTerminal() && harness.state() != state; t++) {
      harness.tick(t);
    }
  }

  static HarnessMetadata metadata(
      String id, HarnessProtocolType type, ChunkPos target, List<ChunkPos> observation,
      List<ChunkPos> control) {
    HarnessMetadata.Builder b = HarnessMetadata.builder(id, type)
        .worldSeed("42")
        .dimensionId("minecraft:overworld")
        .minecraftVersion("1.20.4")
        .fabricLoaderVersion("0.15.10")
        .fabricApiVersion("0.92.1")
        .utdVersion("1.3")
        .provenanceId("test-provenance")
        .startCoordinates(8, 64, 8)
        .startTick(0);
    b.addTargetChunk(target);
    for (ChunkPos p : observation) {
      b.addObservationChunk(p);
    }
    for (ChunkPos p : control) {
      b.addControlChunk(p);
    }
    return b.build();
  }
}
