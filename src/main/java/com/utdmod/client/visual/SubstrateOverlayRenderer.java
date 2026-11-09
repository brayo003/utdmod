package com.utdmod.client.visual;

import com.utdmod.network.SubstrateOverlayPacket;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.MinecraftClient;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.util.math.ChunkPos;

import java.util.Map;

@Environment(EnvType.CLIENT)
public final class SubstrateOverlayRenderer {

    private static final int SEA_LEVEL = 62; // Default sea level
    private static final int RENDER_DISTANCE_CHUNKS = 8;

    private SubstrateOverlayRenderer() {}

    public static void tick(MinecraftClient client) {
        if (client.player == null || client.world == null) return;

        Map<ChunkPos, Byte> overlay = SubstrateOverlayPacket.CLIENT_OVERLAY;
        if (overlay == null || overlay.isEmpty()) return;

        ChunkPos playerChunk = new ChunkPos(client.player.getBlockPos());
        long worldTime = client.world.getTime();

        for (Map.Entry<ChunkPos, Byte> entry : overlay.entrySet()) {
            ChunkPos pos = entry.getKey();
            byte tier = entry.getValue();

            // Distance check: only render within 8 chunks
            int dx = Math.abs(pos.x - playerChunk.x);
            int dz = Math.abs(pos.z - playerChunk.z);
            if (dx > RENDER_DISTANCE_CHUNKS || dz > RENDER_DISTANCE_CHUNKS) continue;

            // Throttle: spread spawns across ticks using chunk-based hash
            if (worldTime % 20 != ((pos.x * 31 + pos.z) & 19)) continue;

            // Compute world position for particle
            double x = pos.x * 16 + 8;
            double y = SEA_LEVEL + 2;
            double z = pos.z * 16 + 8;

            // Spawn particles based on tier
            switch (tier) {
                case 3: // Red - FLAME
                    for (int i = 0; i < 3; i++) {
                        double offsetX = (Math.random() - 0.5) * 4;
                        double offsetZ = (Math.random() - 0.5) * 4;
                        double vy = 0.05 + Math.random() * 0.03;
                        client.world.addParticle(ParticleTypes.FLAME, x + offsetX, y, z + offsetZ, 0, vy, 0);
                    }
                    break;
                case 2: // Orange - LAVA
                    double offsetX = (Math.random() - 0.5) * 4;
                    double offsetZ = (Math.random() - 0.5) * 4;
                    double vy = 0.02 + Math.random() * 0.01;
                    client.world.addParticle(ParticleTypes.LAVA, x + offsetX, y, z + offsetZ, 0, vy, 0);
                    break;
                case 1: // Yellow - END_ROD
                    double ox = (Math.random() - 0.5) * 4;
                    double oz = (Math.random() - 0.5) * 4;
                    double vy1 = 0.01 + Math.random() * 0.005;
                    client.world.addParticle(ParticleTypes.END_ROD, x + ox, y, z + oz, 0, vy1, 0);
                    break;
            }
        }
    }
}
