package com.utdmod.integration.jade;

import com.utdmod.api.EcologySnapshot;
import com.utdmod.api.UTDEnvironmentApi;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;
import com.utdmod.api.UTDStateProvider;

import net.minecraft.block.BlockState;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import snownee.jade.api.BlockAccessor;
import snownee.jade.api.IServerDataProvider;

/**
 * Jade server-data provider for block-entity targets (G-03 / S5-C).
 *
 * <p>Registered for {@link BlockEntity.class} so hovering a block with a block entity surfaces the
 * UTD state of the chunk the block entity sits in. Jade invokes this on the server thread while
 * assembling the tooltip payload; the gathered view is serialized into the server-data compound
 * Jade then synchronizes to the client, so the client never guesses at server-authoritative
 * values.
 *
 * <p>It never force-loads a chunk: an unloaded chunk is reported as an explicit
 * {@code CHUNK_UNLOADED} view. Any read failure degrades to the explicit unavailable view rather
 * than throwing into Jade's collection loop.
 *
 * <p>Note: Jade's block data provider path is keyed on a {@code BlockEntity} class. Plain terrain
 * blocks without a block entity cannot receive server-authoritative data through this path. The
 * client-side block component ({@link UTDBlockClientTooltip}) registered for {@code Block.class}
 * works for both block-entity and plain blocks, but it can only display whatever server data was
 * synchronized — for plain blocks without a block entity, no UTD data will be sent unless a
 * block entity is present at that position.
 */
public final class UTDBlockServerDataProvider implements IServerDataProvider<BlockAccessor> {

    /** Provider id; shared with the client component so Jade pairs them. */
    public static final Identifier UID = new Identifier("utdmod", "block_state");

    public static final UTDBlockServerDataProvider INSTANCE = new UTDBlockServerDataProvider();

    private UTDBlockServerDataProvider() {}

    @Override
    public void appendServerData(NbtCompound data, BlockAccessor accessor) {
        if (accessor == null) {
            JadeSnapshotCodec.write(data, JadeSnapshotView.unavailable());
            return;
        }
        BlockEntity blockEntity = accessor.getBlockEntity();
        World world = blockEntity == null ? null : blockEntity.getWorld();
        if (!(world instanceof ServerWorld serverWorld)) {
            JadeSnapshotCodec.write(data, JadeSnapshotView.unavailable());
            return;
        }
        BlockPos pos = accessor.getPosition();
        ChunkPos chunkPos = new ChunkPos(pos);
        if (!serverWorld.isChunkLoaded(chunkPos.x, chunkPos.z)) {
            JadeSnapshotCodec.write(data, JadeSnapshotView.chunkUnloaded());
            return;
        }
        try {
            EnvironmentSnapshot env = UTDEnvironmentApi.snapshot(serverWorld, chunkPos);
            EcologySnapshot ecology = UTDStateProvider.serverThreadProvider()
                .getEcology(serverWorld, chunkPos).orElse(null);
            JadeSnapshotCodec.write(data, JadeSnapshotCodec.fromEnvironment(env, ecology));
        } catch (RuntimeException e) {
            com.utdmod.UTDMod.LOGGER.debug(
                "[UTD] Jade block server-data read failed at {}: {}", chunkPos, e.toString());
            JadeSnapshotCodec.write(data, JadeSnapshotView.unavailable());
        }
    }

    @Override
    public Identifier getUid() {
        return UID;
    }
}