package com.utdmod.coupling;

import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

/**
 * Supplies the current endogenous forcing for one chunk.
 *
 * <p>The production implementation is installed by
 * {@link com.utdmod.ecology.RegionEcologyManager#register()} and reads the already-owned local
 * ecological unit. It must never create ecological state: sampling is observational and must
 * return {@link EndogenousSource#NONE} when no ecological state exists for the chunk.
 *
 * <p>The provider is invoked exactly once per chunk per substrate integration step. It must be
 * deterministic and free of side effects.
 */
@FunctionalInterface
public interface EndogenousProvider {

    /** @return the bounded endogenous signal for this chunk, or {@link EndogenousSource#NONE}. */
    EndogenousSource sample(ServerWorld world, ChunkPos pos);
}
