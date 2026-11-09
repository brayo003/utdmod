package com.utdmod.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.utdmod.experiment.harness.ClientLinkedHarnessInterventionRunner;
import com.utdmod.experiment.harness.ConstructionProtocol;
import com.utdmod.experiment.harness.ExperimentHarness;
import com.utdmod.experiment.harness.ExperimentHarnessManager;
import com.utdmod.experiment.harness.HarnessInterventionRunner;
import com.utdmod.experiment.harness.HarnessMetadata;
import com.utdmod.experiment.harness.HarnessObservation;
import com.utdmod.experiment.harness.HarnessProtocol;
import com.utdmod.experiment.harness.HarnessProtocolType;
import com.utdmod.experiment.harness.HarnessProvenance;
import com.utdmod.experiment.harness.HarnessRecord;
import com.utdmod.experiment.harness.MiningProtocol;
import com.utdmod.experiment.harness.MovementProtocol;
import com.utdmod.experiment.harness.NoOpHarnessInterventionRunner;
import com.utdmod.experiment.harness.ServerHarnessObservationSource;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.List;

/**
 * {@code /utdharness} — controlled gameplay experiment commands.
 *
 * <ul>
 *   <li>{@code /utdharness start mining <block> <count> [controlDx controlDz]}
 *   <li>{@code /utdharness start movement <steps>}
 *   <li>{@code /utdharness start construction <block> <count>}
 *   <li>{@code /utdharness list | status [id] | cancel <id> | report <id>}
 * </ul>
 */
public final class HarnessCommands {

  private HarnessCommands() {}

  public static void register() {
    CommandRegistrationCallback.EVENT.register((dispatcher, registry, env) ->
        dispatcher.register(CommandManager.literal("utdharness")
            .then(CommandManager.literal("start")
                .then(CommandManager.literal("mining")
                    .executes(ctx -> startMining(ctx, "minecraft:stone", 64, 4, 0))
                    .then(CommandManager.argument("block", StringArgumentType.string())
                        .then(CommandManager.argument("count", IntegerArgumentType.integer(1))
                            .executes(ctx -> startMining(ctx,
                                StringArgumentType.getString(ctx, "block"),
                                IntegerArgumentType.getInteger(ctx, "count"), 4, 0))
                            .then(CommandManager.argument("controlDx", IntegerArgumentType.integer())
                                .then(CommandManager.argument("controlDz", IntegerArgumentType.integer())
                                    .executes(ctx -> startMining(ctx,
                                        StringArgumentType.getString(ctx, "block"),
                                        IntegerArgumentType.getInteger(ctx, "count"),
                                        IntegerArgumentType.getInteger(ctx, "controlDx"),
                                        IntegerArgumentType.getInteger(ctx, "controlDz"))))))))
                .then(CommandManager.literal("movement")
                    .then(CommandManager.argument("steps", IntegerArgumentType.integer(1))
                        .executes(ctx -> startMovement(ctx, IntegerArgumentType.getInteger(ctx, "steps")))))
                .then(CommandManager.literal("construction")
                    .then(CommandManager.argument("block", StringArgumentType.string())
                        .then(CommandManager.argument("count", IntegerArgumentType.integer(1))
                            .executes(ctx -> startConstruction(ctx,
                                StringArgumentType.getString(ctx, "block"),
                                IntegerArgumentType.getInteger(ctx, "count")))))))
            .then(CommandManager.literal("list")
                .executes(HarnessCommands::list))
            .then(CommandManager.literal("status")
                .executes(ctx -> status(ctx, null))
                .then(CommandManager.argument("id", StringArgumentType.word())
                    .executes(ctx -> status(ctx, StringArgumentType.getString(ctx, "id")))))
            .then(CommandManager.literal("cancel")
                .then(CommandManager.argument("id", StringArgumentType.word())
                    .executes(HarnessCommands::cancel)))
            .then(CommandManager.literal("report")
                .then(CommandManager.argument("id", StringArgumentType.word())
                    .executes(HarnessCommands::report)))));
  }

  private static int startMining(
      CommandContext<ServerCommandSource> ctx, String block, int count, int controlDx, int controlDz) {
    ServerCommandSource source = ctx.getSource();
    ServerPlayerEntity player = source.getPlayer();
    if (player == null) {
      source.sendError(Text.literal("[UTD] /utdharness start must be run by a player"));
      return 0;
    }
    ServerWorld world = source.getWorld();
    ChunkPos target = new ChunkPos(player.getBlockPos());
    MiningProtocol protocol = new MiningProtocol(target, count, block);
    String id = launch(source, world, target, protocol, protocol.spec().type,
        neighbourRing(target), controlChunk(target, controlDx, controlDz), player.getBlockPos());
    return id == null ? 0 : 1;
  }

  private static int startMovement(
      CommandContext<ServerCommandSource> ctx, int steps) {
    ServerCommandSource source = ctx.getSource();
    ServerPlayerEntity player = source.getPlayer();
    if (player == null) {
      source.sendError(Text.literal("[UTD] /utdharness start must be run by a player"));
      return 0;
    }
    ServerWorld world = source.getWorld();
    ChunkPos start = new ChunkPos(player.getBlockPos());
    List<ChunkPos> route = new ArrayList<>();
    for (int i = 1; i <= steps; i++) {
      route.add(new ChunkPos(start.x + i, start.z));
    }
    MovementProtocol protocol = new MovementProtocol(route);
    ChunkPos target = route.isEmpty() ? start : route.get(route.size() - 1);
    String id = launch(source, world, target, protocol, protocol.spec().type,
        neighbourRing(target), null, player.getBlockPos());
    return id == null ? 0 : 1;
  }

  private static int startConstruction(
      CommandContext<ServerCommandSource> ctx, String block, int count) {
    ServerCommandSource source = ctx.getSource();
    ServerPlayerEntity player = source.getPlayer();
    if (player == null) {
      source.sendError(Text.literal("[UTD] /utdharness start must be run by a player"));
      return 0;
    }
    ServerWorld world = source.getWorld();
    ChunkPos target = new ChunkPos(player.getBlockPos());
    ConstructionProtocol protocol = new ConstructionProtocol(target, count, block);
    String id = launch(source, world, target, protocol, protocol.spec().type,
        neighbourRing(target), controlChunk(target, 4, 0), player.getBlockPos());
    if (id != null) {
      source.sendFeedback(() -> Text.literal(
          "[UTD] WARNING: construction has no reliable automated executor; this run will be "
              + "recorded as NOT_EXECUTED. See HarnessCommands limitations."), false);
    }
    return id == null ? 0 : 1;
  }

  private static String launch(
      ServerCommandSource source,
      ServerWorld world,
      ChunkPos target,
      HarnessProtocol protocol,
      HarnessProtocolType type,
      List<ChunkPos> observation,
      ChunkPos control,
      BlockPos startPos) {
    String id = ExperimentHarnessManager.nextId(type.name());
    HarnessMetadata.Builder mb = HarnessMetadata.builder(id, type)
        .worldSeed(String.valueOf(world.getSeed()))
        .dimensionId(world.getRegistryKey().getValue().toString())
        .minecraftVersion(HarnessProvenance.minecraftVersion())
        .fabricLoaderVersion(HarnessProvenance.fabricLoaderVersion())
        .fabricApiVersion(HarnessProvenance.fabricApiVersion())
        .utdVersion(HarnessProvenance.utdVersion())
        .provenanceId(HarnessProvenance.provenanceId())
        .startCoordinates(startPos.getX(), startPos.getY(), startPos.getZ())
        .startTick(com.utdmod.core.TensionServerTick.getTickCounter())
        .addTargetChunk(target)
        .addTelemetryRef("logs/utd_experiments");
    for (ChunkPos p : observation) {
      mb.addObservationChunk(p);
    }
    if (control != null) {
      mb.addControlChunk(control);
    }
    for (var e : protocol.spec().parameters.entrySet()) {
      mb.interventionParameter(e.getKey(), e.getValue());
    }

    HarnessInterventionRunner runner = buildRunner(world, source.getPlayer(), id);
    ExperimentHarnessManager.start(
        mb.build(), protocol, new ServerHarnessObservationSource(world), runner);

    source.sendFeedback(() -> Text.literal("[UTD] Started experiment " + id
        + " (" + type.name() + ") target=(" + target.x + "," + target.z + ")"
        + " operator=" + runner.describe()), false);
    return id;
  }

  /**
   * Builds the operator for an intervention.
   *
   * <p>The harness dispatches to the client that issued the command over the harness bridge; that
   * client resolves Baritone locally. The server never constructs a client-only Baritone class. When
   * no player is available (e.g. console) the safe no-op operator is used and the intervention is
   * recorded as requested-but-not-executed.
   */
  private static HarnessInterventionRunner buildRunner(
      ServerWorld world, ServerPlayerEntity player, String experimentId) {
    if (player == null) {
      return NoOpHarnessInterventionRunner.INSTANCE;
    }
    return ClientLinkedHarnessInterventionRunner.forPlayer(player, experimentId);
  }

  private static List<ChunkPos> neighbourRing(ChunkPos target) {
    List<ChunkPos> ring = new ArrayList<>();
    ring.add(new ChunkPos(target.x + 1, target.z));
    ring.add(new ChunkPos(target.x - 1, target.z));
    ring.add(new ChunkPos(target.x, target.z + 1));
    ring.add(new ChunkPos(target.x, target.z - 1));
    return ring;
  }

  private static ChunkPos controlChunk(ChunkPos target, int dx, int dz) {
    if (dx == 0 && dz == 0) {
      dx = 4;
    }
    return new ChunkPos(target.x + dx, target.z + dz);
  }

  private static int list(CommandContext<ServerCommandSource> ctx) {
    ServerCommandSource source = ctx.getSource();
    source.sendFeedback(() -> Text.literal(
        "[UTD] active experiments: " + ExperimentHarnessManager.active().size()
            + ", completed: " + ExperimentHarnessManager.completed().size()), false);
    for (ExperimentHarness h : ExperimentHarnessManager.active()) {
      source.sendFeedback(() -> Text.literal(
          "  - " + h.id() + " [" + h.state() + "] " + h.protocol().protocolId()), false);
    }
    for (HarnessRecord r : ExperimentHarnessManager.completed()) {
      source.sendFeedback(() -> Text.literal(
          "  * " + r.experimentId() + " [" + r.finalState + "] " + r.protocolId()), false);
    }
    return 1;
  }

  private static int status(CommandContext<ServerCommandSource> ctx, String id) {
    ServerCommandSource source = ctx.getSource();
    if (id == null) {
      List<ExperimentHarness> active = ExperimentHarnessManager.active();
      if (active.isEmpty()) {
        source.sendFeedback(() -> Text.literal("[UTD] no active experiments"), false);
        return 0;
      }
      for (ExperimentHarness h : active) {
        source.sendFeedback(() -> Text.literal(
            "[UTD] " + h.id() + " state=" + h.state()
                + " chunks=" + h.observedChunkCount()
                + " phase=" + h.record().finalState), false);
      }
      return active.size();
    }
    ExperimentHarness h = ExperimentHarnessManager.get(id);
    if (h != null) {
      source.sendFeedback(() -> Text.literal("[UTD] " + id + " state=" + h.state()
          + " observations=" + h.record().observations.size()), false);
      source.sendFeedback(() -> Text.literal("[UTD] last observations:"), false);
      List<HarnessObservation> obs = h.record().observations;
      int from = Math.max(0, obs.size() - 6);
      for (int i = from; i < obs.size(); i++) {
        HarnessObservation o = obs.get(i);
        source.sendFeedback(() -> Text.literal("  " + o), false);
      }
      return 1;
    }
    HarnessRecord r = ExperimentHarnessManager.completedById(id);
    if (r != null) {
      source.sendFeedback(() -> Text.literal("[UTD] " + id + " FINAL=" + r.finalState
          + " reason=" + r.metadata.completionReason), false);
      return 1;
    }
    source.sendError(Text.literal("[UTD] unknown experiment id " + id));
    return 0;
  }

  private static int cancel(CommandContext<ServerCommandSource> ctx) {
    String id = StringArgumentType.getString(ctx, "id");
    boolean ok = ExperimentHarnessManager.cancel(id);
    ctx.getSource().sendFeedback(() -> Text.literal(
        ok ? "[UTD] cancel requested for " + id : "[UTD] no active experiment " + id), false);
    return ok ? 1 : 0;
  }

  private static int report(CommandContext<ServerCommandSource> ctx) {
    String id = StringArgumentType.getString(ctx, "id");
    HarnessRecord r = ExperimentHarnessManager.completedById(id);
    if (r == null) {
      ctx.getSource().sendError(Text.literal(
          "[UTD] no completed record for " + id + " (report is written on completion)"));
      return 0;
    }
    ctx.getSource().sendFeedback(() -> Text.literal("[UTD] report for " + id
        + " written to " + com.utdmod.experiment.harness.HarnessArtifacts.directory(id)), false);
    ctx.getSource().sendFeedback(() -> Text.literal("[UTD] final=" + r.finalState
        + " reason=" + r.metadata.completionReason
        + " observations=" + r.observations.size()), false);
    for (String w : r.missingDataWarnings) {
      ctx.getSource().sendFeedback(() -> Text.literal("[UTD] warning: " + w), false);
    }
    return 1;
  }
}
