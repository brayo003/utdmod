package com.utdmod.reference;

import com.utdmod.tension.ModalState;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

/**
 * One synthetic chunk cell. Holds the real production {@link SubstrateState} and
 * {@link ModalState}; it never re-implements their equations.
 *
 * <p>{@code loaded} controls whether the cell participates in integration and inputs.
 * {@code materialized} controls whether a persisted substrate state exists at all. A loaded
 * chunk with no recorded activity remains unmaterialized, mirroring production's lazy
 * {@code substrateStates.computeIfAbsent}.
 */
public final class SyntheticChunk {
    public final ChunkPos pos;
    public boolean loaded;
    public boolean materialized;
    public SubstrateState state;
    public ModalState modal;

    SyntheticChunk(ChunkPos pos) {
        this.pos = pos;
    }
}
