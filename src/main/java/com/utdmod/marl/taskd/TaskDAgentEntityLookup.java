package com.utdmod.marl.taskd;

import com.utdmod.entity.TaskDAgentEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.UUID;
import java.util.function.Predicate;

/** Bounded, server-authoritative lookup for Task D entities in the contract's loaded chunks. */
public final class TaskDAgentEntityLookup {
    private TaskDAgentEntityLookup() { }

    public static <T extends TaskDAgentEntity> List<T> inCandidateChunks(
            ServerWorld world, Class<T> type, Predicate<T> predicate) {
        if (world == null || type == null || predicate == null) {
            throw new IllegalArgumentException("world, entity type, and predicate are required");
        }
        LinkedHashMap<UUID, T> unique = new LinkedHashMap<>();
        for (ChunkPos chunk : TaskDContract.CANDIDATE_CHUNKS) {
            Box bounds = new Box(chunk.getStartX(), world.getBottomY(), chunk.getStartZ(),
                chunk.getStartX() + 16.0, world.getTopY(), chunk.getStartZ() + 16.0);
            for (T entity : world.getEntitiesByClass(type, bounds, predicate)) {
                unique.put(entity.getUuid(), entity);
            }
        }
        return List.copyOf(new ArrayList<>(unique.values()));
    }
}
