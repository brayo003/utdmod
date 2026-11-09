package com.utdmod.network;

import com.utdmod.UTDMod;
import com.utdmod.experiment.harness.HarnessInterventionAction;
import com.utdmod.experiment.harness.HarnessProtocolType;
import io.netty.buffer.Unpooled;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.client.MinecraftClient;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.Identifier;

/**
 * Server → client harness intervention request.
 *
 * <p>The server-side experimental harness never touches a client-only Baritone class. It dispatches
 * a request with a unique {@code interventionId} correlated to the originating {@code experimentId};
 * the physical client decides whether it can execute it (Baritone present) and reports back via
 * {@link HarnessInterventionReportPacket}.
 *
 * <p>Both START and CANCEL travel on this channel so that cancellation is propagated to the actual
 * client-side Baritone task rather than being handled only on the server.
 */
public final class HarnessInterventionRequestPacket {
  public static final Identifier ID = new Identifier(UTDMod.MOD_ID, "harness_intervention_request");

  private HarnessInterventionRequestPacket() {}

  public static void send(
      ServerPlayerEntity player,
      HarnessInterventionAction action,
      String interventionId,
      String experimentId,
      HarnessProtocolType protocolType,
      String blockId,
      int targetCount,
      int chunkX,
      int chunkZ,
      int centerX,
      int centerZ) {
    if (player == null || interventionId == null) {
      return;
    }
    PacketByteBuf buf = new PacketByteBuf(Unpooled.buffer());
    buf.writeVarInt(action.id());
    buf.writeString(interventionId);
    buf.writeString(experimentId == null ? "" : experimentId);
    buf.writeVarInt(protocolType == null ? 0 : protocolType.ordinal());
    buf.writeString(blockId == null ? "" : blockId);
    buf.writeVarInt(targetCount);
    buf.writeVarInt(chunkX);
    buf.writeVarInt(chunkZ);
    buf.writeVarInt(centerX);
    buf.writeVarInt(centerZ);
    ServerPlayNetworking.send(player, ID, buf);
  }

  public static void registerClient(Handler handler) {
    ClientPlayNetworking.registerGlobalReceiver(ID, (client, networkHandler, buf, responseSender) -> {
      HarnessInterventionAction action = HarnessInterventionAction.fromId(buf.readVarInt());
      String interventionId = buf.readString();
      String experimentId = buf.readString();
      int typeOrdinal = buf.readVarInt();
      HarnessProtocolType type = HarnessProtocolType.values()[
          Math.max(0, Math.min(typeOrdinal, HarnessProtocolType.values().length - 1))];
      String blockId = buf.readString();
      int targetCount = buf.readVarInt();
      int chunkX = buf.readVarInt();
      int chunkZ = buf.readVarInt();
      int centerX = buf.readVarInt();
      int centerZ = buf.readVarInt();
      client.execute(() -> handler.onRequest(
          client, action, interventionId, experimentId, type, blockId, targetCount,
          chunkX, chunkZ, centerX, centerZ));
    });
  }

  @FunctionalInterface
  public interface Handler {
    void onRequest(
        MinecraftClient client,
        HarnessInterventionAction action,
        String interventionId,
        String experimentId,
        HarnessProtocolType type,
        String blockId,
        int targetCount,
        int chunkX,
        int chunkZ,
        int centerX,
        int centerZ);
  }
}
