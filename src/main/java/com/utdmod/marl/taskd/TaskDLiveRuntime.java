package com.utdmod.marl.taskd;

import com.utdmod.core.TensionTraceClock;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;

/** Production runtime backed by a live ServerWorld's authoritative ChunkTensionData. */
public final class TaskDLiveRuntime implements TaskDSubstrateRuntime {
    private final ServerWorld world;
    private final ChunkTensionData data;
    private long tick;

    public TaskDLiveRuntime(ServerWorld world) {
        if (world == null) throw new IllegalArgumentException("world is null");
        this.world = world;
        this.data = ChunkTensionData.getServerState(world);
        if (this.data == null) throw new IllegalStateException("ChunkTensionData unavailable");
        this.tick = TensionTraceClock.getServerTick();
    }

    @Override public ChunkTensionData data() { return data; }
    @Override public long tick() { return tick; }

    @Override
    public void integrate(Iterable<ChunkPos> candidates, long atTick) {
        tick = atTick;
        TensionTraceClock.setServerTick(atTick);
        data.integrateAllSubstrateStates(world, candidates);
    }

    @Override
    public boolean isChunkLoaded(int chunkX, int chunkZ) {
        return world.isChunkLoaded(chunkX, chunkZ);
    }

    public static void registerLifecycle() {
        ServerLifecycleEvents.SERVER_STARTED.register(server -> {
            // Task D lifecycle hook; no-op when disabled (gated by config at point of use)
        });
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> {
            // Cleanup: clear any retained task state
            TaskDTelemetry.getInstance().clear();
        });
    }
}
