package com.utdmod.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.utdmod.entity.TaskDProducerEntity;
import com.utdmod.entity.TaskDReceiverEntity;
import com.utdmod.entity.TaskDRelayEntity;
import com.utdmod.entity.TaskDAgentEntity;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.taskd.TaskDConfig;
import com.utdmod.marl.taskd.TaskDPolicyModel;
import com.utdmod.marl.taskd.TaskDRole;
import com.utdmod.marl.taskd.TaskDAgentEntityLookup;
import com.utdmod.marl.taskd.TaskDServerCoordinator;
import com.utdmod.marl.taskd.TaskDTelemetry;
import com.utdmod.registry.ModEntities;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.registry.Registries;
import net.minecraft.text.Text;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.Heightmap;

import java.util.List;
import java.util.Map;
import java.util.IdentityHashMap;
import java.util.UUID;

/** Validated operator entry points for the independently gated Task D experiment. */
public final class TaskDCommands {
    private static final Map<ServerWorld, List<UUID>> PENDING_SPAWNS = new IdentityHashMap<>();
    private TaskDCommands() { }

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registry, environment) ->
            dispatcher.register(CommandManager.literal("utdtaskd")
                .requires(source -> source.hasPermissionLevel(2))
                .then(CommandManager.literal("status").executes(TaskDCommands::status))
                .then(CommandManager.literal("spawn").executes(TaskDCommands::spawn))
                .then(CommandManager.literal("ready").executes(TaskDCommands::ready))
                .then(CommandManager.literal("assign")
                    .then(CommandManager.argument("trialId", StringArgumentType.word())
                        .then(CommandManager.argument("condition", StringArgumentType.word())
                            .then(CommandManager.argument("seed", IntegerArgumentType.integer(4101, 4110))
                                .executes(TaskDCommands::assign)))))
                .then(CommandManager.literal("start")
                    .then(CommandManager.argument("trialId", StringArgumentType.word())
                        .executes(TaskDCommands::start)))
                .then(CommandManager.literal("inspect")
                    .then(CommandManager.argument("trialId", StringArgumentType.word())
                        .executes(TaskDCommands::inspect)))
                .then(CommandManager.literal("stop").executes(TaskDCommands::stop))
                .then(CommandManager.literal("retire")
                    .then(CommandManager.argument("trialId", StringArgumentType.word())
                        .executes(TaskDCommands::retire)))
                .then(CommandManager.literal("export").executes(TaskDCommands::export))));
    }

    private static int status(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        String message = "enabled=" + TaskDConfig.enabled + ", activation="
            + TaskDConfig.taskActivationEnabled + ", telemetry=" + TaskDConfig.telemetryEnabled
            + ", experiment=" + TaskDConfig.experimentId + ", modelSeed=" + TaskDConfig.policySeed
            + ", relayPlacement=" + TaskDConfig.relayPlacement + ", episode="
            + TaskDServerCoordinator.status(source.getWorld()) + ", telemetry="
            + TaskDTelemetry.getInstance().telemetryPath().toAbsolutePath();
        source.sendFeedback(() -> Text.literal("[utdtaskd] " + message), false);
        return 1;
    }

    private static int spawn(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        ServerWorld world = source.getWorld();
        try {
            requireCandidateChunksLoaded(world);
            if (PENDING_SPAWNS.containsKey(world)) {
                throw new IllegalStateException("a Task D spawn group is already pending in this world; retry would duplicate entities");
            }
            int existing = TaskDAgentEntityLookup.inCandidateChunks(world, TaskDAgentEntity.class,
                entity -> entity.isAlive()).size();
            if (existing != 0) {
                throw new IllegalStateException("Task D entities already exist in candidate chunks (count="
                    + existing + "); refusing duplicate spawn");
            }
            int y = BlockPos.ofFloored(source.getPosition()).getY();
            BlockPos producerPos = surface(world, 8, 8, y);
            BlockPos relayPos = surface(world, 9, 8, y);
            BlockPos receiverPos = surface(world, 184, 8, y);
            TaskDProducerEntity producer = ModEntities.TASKD_PRODUCER.create(world);
            TaskDRelayEntity relay = ModEntities.TASKD_RELAY.create(world);
            TaskDReceiverEntity receiver = ModEntities.TASKD_RECEIVER.create(world);
            if (producer == null || relay == null || receiver == null) {
                throw new IllegalStateException("Minecraft failed to construct one or more Task D entity types");
            }
            place(producer, producerPos);
            place(relay, relayPos);
            place(receiver, receiverPos);
            // Keep each insertion as a separate statement: boolean OR short-circuits after the
            // first successful spawn, which previously left the relay and receiver uncreated.
            boolean producerSpawned = world.spawnEntity(producer);
            boolean relaySpawned = world.spawnEntity(relay);
            boolean receiverSpawned = world.spawnEntity(receiver);
            if (!producerSpawned || !relaySpawned || !receiverSpawned) {
                producer.discard(); relay.discard(); receiver.discard();
                throw new IllegalStateException("server rejected one or more Task D entities");
            }
            PENDING_SPAWNS.put(world, List.of(producer.getUuid(), relay.getUuid(), receiver.getUuid()));
            for (TaskDAgentEntity entity : List.of(producer, relay, receiver)) {
                recordEntityDiagnostic(world, entity, true, "immediate_after_spawn", null);
                TaskDTelemetry.getInstance().recordEvent("entity_spawned", Map.of(
                    "entity_uuid", entity.getUuidAsString(), "role", entity.taskRole().name(),
                    "position", List.of(entity.getBlockX(), entity.getBlockY(), entity.getBlockZ()),
                    "server_tick", TensionTraceClock.getServerTick() + 1L));
            }
            auditOperator(source, "spawn", "roles=A0,A1,A2");
            source.sendFeedback(() -> Text.literal("[utdtaskd] spawned A0, A1, and A2 at their contract sites"), false);
            return 1;
        } catch (RuntimeException error) {
            source.sendError(Text.literal("[utdtaskd] spawn refused: " + error.getMessage()));
            return 0;
        }
    }

    private static int assign(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        String trialId = StringArgumentType.getString(context, "trialId");
        String condition = StringArgumentType.getString(context, "condition").toUpperCase(java.util.Locale.ROOT);
        int seed = IntegerArgumentType.getInteger(context, "seed");
        if (!com.utdmod.marl.taskd.TaskDContract.isValidCondition(condition)) {
            source.sendError(Text.literal("[utdtaskd] condition must be one of "
                + String.join(", ", com.utdmod.marl.taskd.TaskDContract.CONDITIONS)));
            return 0;
        }
        try {
            requireCandidateChunksLoaded(source.getWorld());
            TaskDProducerEntity producer = unassigned(source.getWorld(), TaskDProducerEntity.class);
            TaskDRelayEntity relay = unassigned(source.getWorld(), TaskDRelayEntity.class);
            TaskDReceiverEntity receiver = unassigned(source.getWorld(), TaskDReceiverEntity.class);
            List<UUID> pending = PENDING_SPAWNS.get(source.getWorld());
            if (pending != null && (pending.size() != 3
                    || !pending.contains(producer.getUuid())
                    || !pending.contains(relay.getUuid())
                    || !pending.contains(receiver.getUuid()))) {
                throw new IllegalStateException("visible role entities do not match the pending spawn UUIDs");
            }
            for (TaskDAgentEntity entity : List.of(producer, relay, receiver)) {
                recordEntityDiagnostic(source.getWorld(), entity, true, "before_assignment", trialId);
            }
            // Load both immutable checkpoints before assigning any entity.
            TaskDPolicyModel relayModel = TaskDPolicyModel.loadBundled(seed, TaskDRole.RELAY);
            TaskDPolicyModel receiverModel = TaskDPolicyModel.loadBundled(seed, TaskDRole.DECIDER);
            String experimentId = TaskDConfig.experimentId;
            producer.assign(experimentId, trialId, condition, producer.getBlockPos());
            relay.assign(experimentId, trialId, condition, relay.getBlockPos());
            receiver.assign(experimentId, trialId, condition, receiver.getBlockPos());
            relay.setModelIdentity(relayModel.policyId());
            receiver.setModelIdentity(receiverModel.policyId());
            TaskDConfig.setPolicySeed(seed);
            TaskDConfig.setRelayPlacement("D_RELAY_WRONG".equals(condition)
                ? TaskDConfig.PLACEMENT_WRONG : TaskDConfig.PLACEMENT_CORRECT);
            PENDING_SPAWNS.remove(source.getWorld());
            Map<String, Object> assigned = new java.util.LinkedHashMap<>();
            assigned.put("trial_id", trialId);
            assigned.put("condition", condition);
            assigned.put("seed", seed);
            assigned.put("producer_uuid", producer.getUuidAsString());
            assigned.put("relay_uuid", relay.getUuidAsString());
            assigned.put("receiver_uuid", receiver.getUuidAsString());
            assigned.put("producer_position", List.of(producer.getBlockX(), producer.getBlockY(), producer.getBlockZ()));
            assigned.put("relay_position", List.of(relay.getBlockX(), relay.getBlockY(), relay.getBlockZ()));
            assigned.put("receiver_position", List.of(receiver.getBlockX(), receiver.getBlockY(), receiver.getBlockZ()));
            assigned.put("relay_model", relay.modelIdentity());
            assigned.put("receiver_model", receiver.modelIdentity());
            assigned.put("server_tick", TensionTraceClock.getServerTick() + 1L);
            TaskDTelemetry.getInstance().recordEvent("trial_assigned", assigned);
            auditOperator(source, "assign", "trial=" + trialId + " condition=" + condition + " seed=" + seed);
            source.sendFeedback(() -> Text.literal("[utdtaskd] assigned exactly one producer, relay, and receiver; "
                + "condition=" + condition + " seed=" + seed), false);
            return 1;
        } catch (RuntimeException error) {
            source.sendError(Text.literal("[utdtaskd] assignment refused: " + error.getMessage()));
            return 0;
        }
    }

    /** Reports readiness only after each spawned UUID resolves to its same live typed world entity. */
    private static int ready(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        ServerWorld world = source.getWorld();
        List<UUID> pending = PENDING_SPAWNS.get(world);
        if (pending == null || pending.size() != 3) {
            source.sendError(Text.literal("[utdtaskd] ready=false reason=no-pending-spawn-group"));
            return 0;
        }
        List<Class<? extends TaskDAgentEntity>> types = List.of(
            TaskDProducerEntity.class, TaskDRelayEntity.class, TaskDReceiverEntity.class);
        List<TaskDAgentEntity> typed = new java.util.ArrayList<>();
        for (Class<? extends TaskDAgentEntity> type : types) {
            List<? extends TaskDAgentEntity> matches = TaskDAgentEntityLookup.inCandidateChunks(
                world, type, entity -> entity.isAlive());
            if (matches.size() != 1) {
                source.sendFeedback(() -> Text.literal("[utdtaskd] ready=false visible="
                    + typed.size() + "/3 missing=" + type.getSimpleName() + " count=" + matches.size()), false);
                return 1;
            }
            TaskDAgentEntity entity = matches.get(0);
            if (!pending.contains(entity.getUuid()) || world.getEntity(entity.getUuid()) != entity
                    || entity.isRemoved() || !entity.isAlive()) {
                source.sendFeedback(() -> Text.literal("[utdtaskd] ready=false visible="
                    + typed.size() + "/3 identity-or-uuid-lookup-mismatch=" + entity.getUuidAsString()), false);
                return 1;
            }
            typed.add(entity);
        }
        for (TaskDAgentEntity entity : typed) {
            recordEntityDiagnostic(world, entity, true, "pending_spawn_ready", null);
        }
        source.sendFeedback(() -> Text.literal("[utdtaskd] ready=true entities=3/3 uuid_lookup=true"), false);
        return 1;
    }

    private static int start(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        String trialId = StringArgumentType.getString(context, "trialId");
        try {
            TaskDProducerEntity producer = exactlyAssigned(source.getWorld(), TaskDProducerEntity.class, trialId);
            TaskDRelayEntity relay = exactlyAssigned(source.getWorld(), TaskDRelayEntity.class, trialId);
            TaskDReceiverEntity receiver = exactlyAssigned(source.getWorld(), TaskDReceiverEntity.class, trialId);
            String condition = producer.conditionId();
            if (condition.isBlank() || !condition.equals(relay.conditionId())
                    || !condition.equals(receiver.conditionId())) {
                throw new IllegalStateException("all three entities must carry the same assigned corrected condition");
            }
            TaskDServerCoordinator.start(source.getWorld(), trialId, condition, TaskDConfig.policySeed);
            auditOperator(source, "start", "trial=" + trialId + " condition=" + condition);
            source.sendFeedback(() -> Text.literal("[utdtaskd] started trial=" + trialId + " condition=" + condition), false);
            return 1;
        } catch (RuntimeException error) {
            source.sendError(Text.literal("[utdtaskd] start refused: " + error.getMessage()));
            return 0;
        }
    }

    private static int stop(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        TaskDServerCoordinator.stop(source.getWorld(), "operator_stop");
        auditOperator(source, "stop", "world=" + source.getWorld().getRegistryKey().getValue());
        source.sendFeedback(() -> Text.literal("[utdtaskd] stop requested"), false);
        return 1;
    }

    private static int inspect(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        String trialId = StringArgumentType.getString(context, "trialId");
        try {
            List<TaskDAgentEntity> agents = List.of(
                exactlyAssigned(source.getWorld(), TaskDProducerEntity.class, trialId),
                exactlyAssigned(source.getWorld(), TaskDRelayEntity.class, trialId),
                exactlyAssigned(source.getWorld(), TaskDReceiverEntity.class, trialId));
            List<String> details = new java.util.ArrayList<>();
            for (TaskDAgentEntity entity : agents) {
                recordEntityDiagnostic(source.getWorld(), entity, true, "inspect", trialId);
                details.add(entity.taskRole().name() + " uuid=" + entity.getUuidAsString()
                    + " type=" + Registries.ENTITY_TYPE.getId(entity.getType())
                    + " condition=" + entity.conditionId() + " pos=" + entity.getBlockPos()
                    + " model=" + entity.modelIdentity() + " operations=" + entity.completedOperations().size());
            }
            source.sendFeedback(() -> Text.literal("[utdtaskd] trial=" + trialId + " "
                + String.join(" | ", details)), false);
            return 1;
        } catch (RuntimeException error) {
            source.sendError(Text.literal("[utdtaskd] inspect refused: " + error.getMessage()));
            return 0;
        }
    }

    public static synchronized void clearSpawnRegistry() { PENDING_SPAWNS.clear(); }

    private static int retire(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        String trialId = StringArgumentType.getString(context, "trialId");
        try {
            if (TaskDServerCoordinator.activeTrial(source.getWorld(), trialId)) {
                throw new IllegalStateException("cannot retire entities while their trial is active");
            }
            if (!TaskDTelemetry.getInstance().hasTrialOutcome(trialId)) {
                throw new IllegalStateException("only a trial with a durable outcome can be retired");
            }
            TaskDProducerEntity producer = exactlyAssigned(source.getWorld(), TaskDProducerEntity.class, trialId);
            TaskDRelayEntity relay = exactlyAssigned(source.getWorld(), TaskDRelayEntity.class, trialId);
            TaskDReceiverEntity receiver = exactlyAssigned(source.getWorld(), TaskDReceiverEntity.class, trialId);
            List<String> uuids = List.of(producer.getUuidAsString(), relay.getUuidAsString(),
                receiver.getUuidAsString());
            producer.discard();
            relay.discard();
            receiver.discard();
            TaskDTelemetry.getInstance().recordEvent("entities_retired", Map.of(
                "trial_id", trialId, "entity_uuids", uuids,
                "server_tick", TensionTraceClock.getServerTick() + 1L));
            auditOperator(source, "retire", "trial=" + trialId + " entities=" + uuids);
            source.sendFeedback(() -> Text.literal("[utdtaskd] retired completed trial " + trialId), false);
            return 1;
        } catch (RuntimeException error) {
            source.sendError(Text.literal("[utdtaskd] retire refused: " + error.getMessage()));
            return 0;
        }
    }

    private static int export(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        try {
            TaskDTelemetry.getInstance().flush();
            auditOperator(source, "export", "path=" + TaskDTelemetry.getInstance().telemetryPath().toAbsolutePath());
            source.sendFeedback(() -> Text.literal("[utdtaskd] telemetry flushed to "
                + TaskDTelemetry.getInstance().telemetryPath().toAbsolutePath()), false);
            return 1;
        } catch (RuntimeException error) {
            source.sendError(Text.literal("[utdtaskd] export failed: " + error.getMessage()));
            return 0;
        }
    }

    private static <T extends TaskDAgentEntity> T unassigned(ServerWorld world, Class<T> type) {
        List<T> all = TaskDAgentEntityLookup.inCandidateChunks(world, type, entity -> true);
        List<T> found = TaskDAgentEntityLookup.inCandidateChunks(world, type,
            entity -> entity.isAlive() && entity.trialId().isBlank());
        if (found.size() != 1) {
            throw new IllegalStateException("exactly one unassigned " + type.getSimpleName()
                + " is required; found " + found.size() + "; visible=" + all.size()
                + "; states=" + all.stream().map(entity -> entity.getUuidAsString()
                    + ":alive=" + entity.isAlive() + ":trial=" + entity.trialId())
                    .collect(java.util.stream.Collectors.joining(",")));
        }
        return found.get(0);
    }

    private static <T extends TaskDAgentEntity> T exactlyAssigned(ServerWorld world,
                                                                  Class<T> type,
                                                                  String trialId) {
        List<T> found = TaskDAgentEntityLookup.inCandidateChunks(world, type,
            entity -> entity.isAlive() && trialId.equals(entity.trialId()));
        if (found.size() != 1) {
            throw new IllegalStateException("exactly one assigned " + type.getSimpleName()
                + " is required for " + trialId + "; found " + found.size());
        }
        return found.get(0);
    }

    private static void recordEntityDiagnostic(ServerWorld world, TaskDAgentEntity entity,
                                               boolean spawnReturn, String stage, String trialId) {
        Map<String, Object> diagnostic = new java.util.LinkedHashMap<>();
        diagnostic.put("stage", stage);
        if (trialId != null && !trialId.isBlank()) diagnostic.put("trial_id", trialId);
        diagnostic.put("entity_type", Registries.ENTITY_TYPE.getId(entity.getType()).toString());
        diagnostic.put("java_class", entity.getClass().getName());
        diagnostic.put("entity_uuid", entity.getUuidAsString());
        diagnostic.put("world_key", world.getRegistryKey().getValue().toString());
        diagnostic.put("position", List.of(entity.getBlockX(), entity.getBlockY(), entity.getBlockZ()));
        diagnostic.put("chunk", List.of(entity.getChunkPos().x, entity.getChunkPos().z));
        diagnostic.put("spawn_entity_return", spawnReturn);
        diagnostic.put("alive", entity.isAlive());
        diagnostic.put("removed", entity.isRemoved());
        diagnostic.put("uuid_lookup_same_object", world.getEntity(entity.getUuid()) == entity);
        diagnostic.put("typed_lookup_count", TaskDAgentEntityLookup.inCandidateChunks(world,
            TaskDAgentEntity.class, candidate -> entity.getClass().isInstance(candidate)).size());
        diagnostic.put("chunk_loaded", world.isChunkLoaded(entity.getChunkPos().x, entity.getChunkPos().z));
        diagnostic.put("server_tick", TensionTraceClock.getServerTick() + 1L);
        TaskDTelemetry.getInstance().recordEvent("entity_lifecycle_diagnostic", diagnostic);
    }

    private static void requireCandidateChunksLoaded(ServerWorld world) {
        for (ChunkPos chunk : com.utdmod.marl.taskd.TaskDContract.CANDIDATE_CHUNKS) {
            if (!world.isChunkLoaded(chunk.x, chunk.z)) {
                throw new IllegalStateException("required chunk not loaded: " + chunk.x + "," + chunk.z
                    + "; load all Task D geometry before spawn/assign");
            }
        }
    }

    private static BlockPos surface(ServerWorld world, int x, int z, int fallbackY) {
        int top = world.getTopY(Heightmap.Type.MOTION_BLOCKING_NO_LEAVES, x, z);
        int y = Math.max(world.getBottomY() + 1, Math.min(world.getTopY() - 2,
            top > world.getBottomY() ? top : fallbackY));
        return new BlockPos(x, y, z);
    }

    private static void place(TaskDAgentEntity entity, BlockPos pos) {
        entity.refreshPositionAndAngles(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, 0.0f, 0.0f);
    }

    private static void auditOperator(ServerCommandSource source, String action, String details) {
        TaskDTelemetry.getInstance().recordEvent("operator_action", Map.of(
            "action", action, "operator", source.getName(), "details", details,
            "server_tick", source.getWorld().getTime()));
    }
}
