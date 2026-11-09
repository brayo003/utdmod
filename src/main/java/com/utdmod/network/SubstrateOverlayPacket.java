package com.utdmod.network;

import com.utdmod.UTDMod;
import com.utdmod.tension.ChunkTensionManager;
import io.netty.buffer.Unpooled;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PacketSender;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayNetworkHandler;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;

import java.util.Collections;
import java.util.HashMap;
import java.util.Map;

public class SubstrateOverlayPacket {

    public static final Identifier SUBSTRATE_OVERLAY_ID = new Identifier(UTDMod.MOD_ID, "substrate_overlay");

    /**
     * Client-side overlay data: chunk position → tier (1/2/3).
     * Written only on the client thread via client.execute().
     * Read only on the client render/tick thread.
     *
     * NOT annotated @Environment(EnvType.CLIENT) because the field must exist
     * in the class bytecode on both server and client JVMs — the server references
     * this class (to call sendToPlayer) which triggers class initialisation,
     * and a missing field causes NoSuchFieldError on the server.
     * The server never reads or writes this field; it is always null/empty there.
     */
    public static volatile Map<ChunkPos, Byte> CLIENT_OVERLAY = Collections.emptyMap();

    // Tier thresholds
    private static final double TIER_3_THRESHOLD = 0.35; // CHUNK_STRAINED_THRESHOLD
    private static final double TIER_2_THRESHOLD = 0.10;
    private static final double TIER_1_THRESHOLD = 0.03;

    public static void sendToPlayer(ServerPlayerEntity player, ServerWorld world) {
        if (player == null || world == null) return;

        ChunkPos playerChunk = new ChunkPos(player.getBlockPos());
        Map<ChunkPos, Byte> overlayData = new HashMap<>();

        // Iterate 5x5 grid around player
        for (int dx = -2; dx <= 2; dx++) {
            for (int dz = -2; dz <= 2; dz++) {
                ChunkPos pos = new ChunkPos(playerChunk.x + dx, playerChunk.z + dz);
                double localTension = ChunkTensionManager.getLocalTension(world, pos);
                byte tier = classifyTier(localTension);
                if (tier > 0) {
                    overlayData.put(pos, tier);
                }
            }
        }

        if (overlayData.isEmpty()) return;

        PacketByteBuf buf = new PacketByteBuf(Unpooled.buffer());
        buf.writeByte(overlayData.size());
        for (Map.Entry<ChunkPos, Byte> entry : overlayData.entrySet()) {
            ChunkPos pos = entry.getKey();
            buf.writeInt(pos.x);
            buf.writeInt(pos.z);
            buf.writeByte(entry.getValue());
        }

        ServerPlayNetworking.send(player, SUBSTRATE_OVERLAY_ID, buf);
    }

    private static byte classifyTier(double localTension) {
        if (localTension >= TIER_3_THRESHOLD) return 3;
        if (localTension >= TIER_2_THRESHOLD) return 2;
        if (localTension >= TIER_1_THRESHOLD) return 1;
        return 0;
    }

    @Environment(EnvType.CLIENT)
    public static void registerReceiver() {
        ClientPlayNetworking.registerGlobalReceiver(SUBSTRATE_OVERLAY_ID, SubstrateOverlayPacket::onClientPacket);
    }

    @Environment(EnvType.CLIENT)
    private static void onClientPacket(MinecraftClient client, ClientPlayNetworkHandler handler, PacketByteBuf buf, PacketSender responseSender) {
        int count = buf.readByte();
        Map<ChunkPos, Byte> overlay = new HashMap<>();
        for (int i = 0; i < count; i++) {
            int x = buf.readInt();
            int z = buf.readInt();
            byte tier = buf.readByte();
            overlay.put(new ChunkPos(x, z), tier);
        }
        client.execute(() -> CLIENT_OVERLAY = overlay);
    }
}
