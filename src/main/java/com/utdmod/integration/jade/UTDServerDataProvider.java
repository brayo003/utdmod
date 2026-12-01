package com.utdmod.integration.jade;

import com.utdmod.api.EcologySnapshot;
import com.utdmod.api.UTDEnvironmentApi;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;
import com.utdmod.api.UTDStateProvider;

import net.minecraft.entity.Entity;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import snownee.jade.api.EntityAccessor;
import snownee.jade.api.IServerDataProvider;

/**
 * Jade server-data provider for the UTD tooltip (Phase G, G-E).
 *
 * <p>Registered for {@link Entity} so hovering any entity surfaces the UTD state of the chunk it
 * stands in. Jade invokes this on the server thread while assembling the tooltip payload, which is
 * exactly the context the read-only UTD APIs require; the gathered view is serialized into the
 * server-data compound Jade then synchronizes to the client, so the client never guesses at
 * server-authoritative values.
 *
 * <p>It never force-loads a chunk: an unloaded chunk is reported as an explicit
 * {@code CHUNK_UNLOADED} view. Any read failure degrades to the explicit unavailable view rather
 * than throwing into Jade's collection loop, and is logged (never silently swallowed).
 */
public final class UTDServerDataProvider implements IServerDataProvider<EntityAccessor> {

    /** Provider id; shared with the client component so Jade pairs them. */
    public static final Identifier UID = new Identifier("utdmod", "entity_state");

    public static final UTDServerDataProvider INSTANCE = new UTDServerDataProvider();

    private UTDServerDataProvider() {}

    @Override
    public void appendServerData(NbtCompound data, EntityAccessor accessor) {
        Entity entity = accessor == null ? null : accessor.getEntity();
        World world = entity == null ? null : entity.getWorld();
        if (!(world instanceof ServerWorld serverWorld)) {
            // Client-side or unresolved target: nothing authoritative to report.
            JadeSnapshotCodec.write(data, JadeSnapshotView.unavailable());
            return;
        }
        ChunkPos pos = entity.getChunkPos();
        if (!serverWorld.isChunkLoaded(pos.x, pos.z)) {
            JadeSnapshotCodec.write(data, JadeSnapshotView.chunkUnloaded());
            return;
        }
        try {
            EnvironmentSnapshot env = UTDEnvironmentApi.snapshot(serverWorld, pos);
            EcologySnapshot ecology = UTDStateProvider.serverThreadProvider()
                .getEcology(serverWorld, pos).orElse(null);
            JadeSnapshotCodec.write(data, JadeSnapshotCodec.fromEnvironment(env, ecology));
        } catch (RuntimeException e) {
            com.utdmod.UTDMod.LOGGER.debug(
                "[UTD] Jade server-data read failed at {}: {}", pos, e.toString());
            JadeSnapshotCodec.write(data, JadeSnapshotView.unavailable());
        }
    }

    @Override
    public Identifier getUid() {
        return UID;
    }
}
