package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

/**
 * Read-only source of substrate observations for the harness.
 *
 * <p>Deliberately free of Minecraft server types so the lifecycle can be exercised headlessly with a
 * fake source. The production implementation is {@link ServerHarnessObservationSource}.
 */
public interface HarnessObservationSource {

  /** @return whether the underlying world/substrate is available for observation. */
  boolean isReady();

  /** Human-readable description for diagnostics. */
  String describe();

  /**
   * Capture one observation for {@code chunk} at the requested tick. Implementations MUST return a
   * {@link HarnessObservation#missing missing} observation rather than throwing when telemetry is
   * unavailable.
   */
  HarnessObservation observe(ChunkPos chunk, String role, String phase, long tick);
}
