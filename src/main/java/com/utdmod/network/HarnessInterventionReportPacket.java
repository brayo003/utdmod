package com.utdmod.network;

import com.utdmod.UTDMod;
import com.utdmod.experiment.harness.HarnessInterventionRegistry;
import com.utdmod.experiment.harness.HarnessInterventionState;
import io.netty.buffer.Unpooled;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.PacketByteBuf;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;

/**
 * Client → server harness intervention report.
 *
 * <p>Carries the correlation id back, whether the client can actually execute (Baritone available),
 * the current {@link HarnessInterventionState}, a human-readable detail and the agent position. The
 * server treats these as the only source of execution truth — a missing report never becomes a
 * success.
 */
public final class HarnessInterventionReportPacket {
  public static final Identifier ID = new Identifier(UTDMod.MOD_ID, "harness_intervention_report");

  private HarnessInterventionReportPacket() {}

  public static void registerServer() {
    ServerPlayNetworking.registerGlobalReceiver(ID, (server, player, handler, buf, responseSender) -> {
      String interventionId = buf.readString();
      String experimentId = buf.readString();
      HarnessInterventionState state = HarnessInterventionState.fromId(buf.readVarInt());
      boolean baritoneAvailable = buf.readBoolean();
      String detail = buf.readString();
      BlockPos pos = buf.readBlockPos();
      server.execute(() -> HarnessInterventionRegistry.onReport(
          player, interventionId, experimentId, state, baritoneAvailable, detail, pos));
    });
  }

  public static void send(
      String interventionId,
      String experimentId,
      HarnessInterventionState state,
      boolean baritoneAvailable,
      String detail,
      BlockPos pos) {
    PacketByteBuf buf = new PacketByteBuf(Unpooled.buffer());
    buf.writeString(interventionId == null ? "" : interventionId);
    buf.writeString(experimentId == null ? "" : experimentId);
    buf.writeVarInt(state.id());
    buf.writeBoolean(baritoneAvailable);
    buf.writeString(detail == null ? "" : detail);
    buf.writeBlockPos(pos == null ? BlockPos.ORIGIN : pos);
    ClientPlayNetworking.send(ID, buf);
  }
}
