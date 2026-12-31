package com.utdmod.marl.taskd;

import com.utdmod.core.TensionTraceClock;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerWorldEvents;

import java.util.concurrent.atomic.AtomicBoolean;

/** Production runtime backed by a live ServerWorld's authoritative ChunkTensionData. */
public final class TaskDLiveRuntime implements TaskDSubstrateRuntime {
    private static final AtomicBoolean LIFECYCLE_REGISTERED = new AtomicBoolean();
    private final ServerWorld world;
    private final ChunkTensionData data;

    public TaskDLiveRuntime(ServerWorld world) {
        if (world == null) throw new IllegalArgumentException("world is null");
        this.world = world;
        this.data = ChunkTensionData.getServerState(world);
        if (this.data == null) throw new IllegalStateException("ChunkTensionData unavailable");
    }

    @Override public ChunkTensionData data() { return data; }
    @Override public long tick() { return TensionTraceClock.getServerTick() + 1L; }

    @Override
    public void integrate(Iterable<ChunkPos> candidates, long atTick) {
        if (atTick != tick()) {
            throw new IllegalStateException("Task D integration tick does not match the server tick clock");
        }
        data.integrateAllSubstrateStates(world, candidates);
    }

    @Override
    public boolean isChunkLoaded(int chunkX, int chunkZ) {
        return world.isChunkLoaded(chunkX, chunkZ);
    }

    public static void registerLifecycle() {
        if (!LIFECYCLE_REGISTERED.compareAndSet(false, true)) return;
        ServerTickEvents.END_WORLD_TICK.register(TaskDServerCoordinator::tick);
        ServerEntityEvents.ENTITY_UNLOAD.register(TaskDServerCoordinator::entityUnloaded);
        ServerWorldEvents.UNLOAD.register((server, world) ->
            TaskDServerCoordinator.stop(world, "world_unload"));
        ServerLifecycleEvents.SERVER_STARTED.register(server ->
            TaskDTelemetry.getInstance().markUnfinishedTrialsInterrupted(
                "server_restart_detected_abort_not_resume"));
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> {
            TaskDServerCoordinator.stopAll("server_stopping");
            com.utdmod.command.TaskDCommands.clearSpawnRegistry();
            TaskDTelemetry.getInstance().clear();
        });
    }
}
