package com.utdmod.interpretation;

import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.SpatialStencil;
import net.minecraft.util.math.ChunkPos;

/**
 * Complete read-only interpretation bundle for one chunk tick.
 */
public final class ChunkInterpretation {
  public final ChunkPos chunkPos;
  public final SubstrateState substrate;
  public final SpatialStencil stencil;
  public final SubstrateSemantics semantics;
  public final GameplayIntent primaryIntent;
  public final ModalSemantics modalSemantics;  // Nullable; null when modal disabled or neutral
  /**
   * Persisted traversal-exposure ledger for this chunk (block-distance units).
   * Not part of the A/M/D/B/S field contract; used only by wear/path actuation.
   */
  public final double traversalExposure;
  public final double traversalAxisX;
  public final double traversalAxisZ;

  public ChunkInterpretation(ChunkPos chunkPos, SubstrateState substrate, SpatialStencil stencil,
                             SubstrateSemantics semantics, GameplayIntent primaryIntent,
                             ModalSemantics modalSemantics) {
    this(chunkPos, substrate, stencil, semantics, primaryIntent, modalSemantics, 0.0, 0.0, 0.0);
  }

  public ChunkInterpretation(ChunkPos chunkPos, SubstrateState substrate, SpatialStencil stencil,
                             SubstrateSemantics semantics, GameplayIntent primaryIntent,
                             ModalSemantics modalSemantics,
                             double traversalExposure, double traversalAxisX, double traversalAxisZ) {
    this.chunkPos = chunkPos;
    this.substrate = substrate;
    this.stencil = stencil;
    this.semantics = semantics;
    this.primaryIntent = primaryIntent;
    this.modalSemantics = modalSemantics;
    this.traversalExposure = Math.max(0.0, traversalExposure);
    this.traversalAxisX = Math.max(0.0, traversalAxisX);
    this.traversalAxisZ = Math.max(0.0, traversalAxisZ);
  }

  /**
   * Backward-compatible constructor for code not yet providing modalSemantics.
   * Sets modalSemantics to null and traversal exposure to zero.
   */
  public ChunkInterpretation(ChunkPos chunkPos, SubstrateState substrate, SpatialStencil stencil,
                             SubstrateSemantics semantics, GameplayIntent primaryIntent) {
    this(chunkPos, substrate, stencil, semantics, primaryIntent, null);
  }
}
