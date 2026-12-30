package com.utdmod.marl.taskd;

import com.utdmod.tension.ChunkTensionData;
import net.minecraft.util.math.ChunkPos;

/** Runtime boundary for authoritative Task D substrate integration and chunk availability. */
public interface TaskDSubstrateRuntime {
    ChunkTensionData data();
    long tick();
    void integrate(Iterable<ChunkPos> candidates, long atTick);
    boolean isChunkLoaded(int chunkX, int chunkZ);
}
