package com.utdmod.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.DoubleArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.marl.MarlSkeletonController;
import com.utdmod.marl.MarlSkeletonService;
import com.utdmod.marl.SkeletonDecision;
import com.utdmod.marl.comm.MarlPhase8Telemetry;
import com.utdmod.marl.comm.SkeletonContribution;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Status and bounded production-actuator probe for disposable skeleton audits. */
public final class MarlSkeletonAuditCommands {
    private MarlSkeletonAuditCommands() { }

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registry, environment) ->
            dispatcher.register(CommandManager.literal("utdmarl")
                .requires(source -> source.hasPermissionLevel(2))
                .then(CommandManager.literal("status").executes(MarlSkeletonAuditCommands::status))
                .then(CommandManager.literal("reciprocal")
                    .then(CommandManager.literal("start")
                        .then(CommandManager.argument("experimentId", StringArgumentType.word())
                            .then(CommandManager.argument("agentA", StringArgumentType.word())
                                .then(CommandManager.argument("agentB", StringArgumentType.word())
                                    .then(CommandManager.argument("cueA", DoubleArgumentType.doubleArg(0.0, 1.0))
                                        .then(CommandManager.argument("cueB", DoubleArgumentType.doubleArg(0.0, 1.0))
                                            .executes(MarlSkeletonAuditCommands::startReciprocal)))))))
                    .then(CommandManager.literal("stop")
                        .then(CommandManager.argument("episodeId", StringArgumentType.greedyString())
                            .executes(MarlSkeletonAuditCommands::stopReciprocal))))
                .then(CommandManager.literal("probe")
                    .then(CommandManager.argument("chunkX", IntegerArgumentType.integer())
                        .then(CommandManager.argument("chunkZ", IntegerArgumentType.integer())
                            .executes(MarlSkeletonAuditCommands::probe))))
                .then(CommandManager.literal("ledger")
                    .then(CommandManager.argument("chunkX", IntegerArgumentType.integer())
                        .then(CommandManager.argument("chunkZ", IntegerArgumentType.integer())
                            .executes(MarlSkeletonAuditCommands::ledger))))
                .then(CommandManager.literal("snapshot")
                    .then(CommandManager.argument("chunkX", IntegerArgumentType.integer())
                        .then(CommandManager.argument("chunkZ", IntegerArgumentType.integer())
                            .executes(MarlSkeletonAuditCommands::snapshot))))));
    }

    private static int startReciprocal(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        try {
            UUID a = UUID.fromString(StringArgumentType.getString(context, "agentA"));
            UUID b = UUID.fromString(StringArgumentType.getString(context, "agentB"));
            String path = com.utdmod.marl.phase10.Phase10ObservationConfig.modelPath;
            String sha = com.utdmod.marl.phase10.Phase10ObservationConfig.modelSha256;
            if (path == null || path.isBlank() || sha == null || sha.isBlank()) {
                source.sendError(Text.literal("[utdmarl] reciprocal activation refused: configure explicit Phase 10 candidate path and SHA-256"));
                return 0;
            }
            var model = com.utdmod.marl.phase10.Phase10PolicyModel.loadVerified(
                java.nio.file.Path.of(path), sha);
            ChunkPos origin = new ChunkPos(
                Math.floorDiv((int)Math.floor(source.getPosition().x), 16),
                Math.floorDiv((int)Math.floor(source.getPosition().z), 16));
            double x = origin.getStartX() + 8.0;
            double z = origin.getStartZ() + 8.0;
            var result = MarlSkeletonService.activateReciprocalExperiment(source.getWorld(),
                StringArgumentType.getString(context, "experimentId"), model.modelId(),
                java.nio.file.Path.of(path), sha, a, b,
                DoubleArgumentType.getDouble(context, "cueA"),
                DoubleArgumentType.getDouble(context, "cueB"), x,
                source.getPosition().y, z, 16.0);
            if (!result.active()) {
                source.sendError(Text.literal("[utdmarl] reciprocal activation refused: " + result.reason()));
                return 0;
            }
            source.sendFeedback(() -> Text.literal("[utdmarl] reciprocal episode active: "
                + result.episodeId() + " candidate=" + result.candidateId()
                + " sha256=" + result.verifiedSha256()), false);
            return 1;
        } catch (RuntimeException invalid) {
            source.sendError(Text.literal("[utdmarl] reciprocal activation refused: " + invalid.getMessage()));
            return 0;
        }
    }

    private static int stopReciprocal(CommandContext<ServerCommandSource> context) {
        String episodeId = StringArgumentType.getString(context, "episodeId");
        boolean stopped = com.utdmod.marl.phase10.Phase10ReciprocalRuntime
            .abortEpisode(episodeId, "OPERATOR_ABORT");
        if (stopped) {
            context.getSource().sendFeedback(() -> Text.literal(
                "[utdmarl] reciprocal episode aborted: " + episodeId), false);
            return 1;
        }
        context.getSource().sendError(Text.literal("[utdmarl] no active reciprocal episode " + episodeId));
        return 0;
    }

    private static int status(CommandContext<ServerCommandSource> context) {
        MarlSkeletonController controller = MarlSkeletonService.controller();
        var snapshot = MarlSkeletonService.telemetry().snapshot();
        boolean compatible;
        String reason;
        if (controller.isPhase9()) {
            compatible = controller.phase9Compatibility() != null
                && controller.phase9Compatibility().compatible();
            reason = controller.phase9Compatibility() == null ? "PHASE9_COMPATIBILITY_NULL"
                : controller.phase9Compatibility().reasonSummary();
        } else if (controller.isPhase2()) {
            compatible = controller.phase2Compatibility() != null
                && controller.phase2Compatibility().compatible();
            reason = controller.phase2Compatibility() == null ? "PHASE2_COMPATIBILITY_NULL"
                : controller.phase2Compatibility().reasonSummary();
        } else {
            compatible = controller.compatibility().compatible();
            reason = controller.compatibility().reasonSummary();
        }
        context.getSource().sendFeedback(() -> Text.literal("[utdmarl] enabled="
            + com.utdmod.marl.MarlSkeletonConfig.enabled + ", policy=" + controller.policyId()
            + ", compatible=" + compatible + ", reason="
            + (reason.isEmpty() ? "OK" : reason) + ", decisions=" + snapshot.decisions()
            + ", applied=" + snapshot.applied() + ", hold=" + snapshot.hold()
            + ", fallback_incompatible=" + snapshot.fallbackPolicyIncompatible()
            + ", executed=" + snapshot.executed() + ", execution_failed="
            + snapshot.executionFailed() + ", contribution_enabled="
            + SkeletonContributionConfig.enabled + ", coordination_enabled="
            + SkeletonContributionConfig.coordinationEnabled + ", telemetry_enabled="
            + MarlPhase8Telemetry.isEnabled() + ", telemetry_lines="
            + MarlPhase8Telemetry.linesWritten() + ", phase9_mode="
            + com.utdmod.marl.MarlSkeletonConfig.isPhase9Enabled()
            + ", phase9_channels=" + com.utdmod.marl.phase9.Phase9ObservationConfig.channels().label()
            + ", phase9_coordination_override=DISABLED_IN_PHASE9"
            + ", phase9_telemetry_enabled="
            + com.utdmod.marl.phase9.Phase9Telemetry.isEnabled()
            + ", phase9_telemetry_lines="
            + com.utdmod.marl.phase9.Phase9Telemetry.linesWritten()), false);
        return 1;
    }

    private static String describe(SkeletonContribution c) {
        return "id=" + c.ledgerId() + ",origin=" + c.originId() + ",contributor="
            + c.contributorId() + ",type=" + c.contributorType() + ",kind=" + c.kind()
            + ",originChunk=" + c.originChunk().x + "," + c.originChunk().z
            + ",chunk=" + c.chunk().x + "," + c.chunk().z
            + ",createdTick=" + c.createdTick() + ",propagatedTick=" + c.propagatedTick()
            + ",magnitude=" + c.magnitude() + ",status=" + c.status()
            + ",epoch=" + c.epochId() + ",expiresAt=" + c.expiresAtTick()
            + ",receiver=" + c.receiverId() + ",hop=" + c.hop();
    }

    private static int ledger(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        ServerWorld world = source.getWorld();
        ChunkPos pos = new ChunkPos(IntegerArgumentType.getInteger(context, "chunkX"),
            IntegerArgumentType.getInteger(context, "chunkZ"));
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        if (data == null) {
            source.sendError(Text.literal("[utdmarl] ledger refused: substrate unavailable"));
            return 0;
        }
        var ledger = data.getSkeletonContributionLedger();
        List<SkeletonContribution> published = data.getPublishedSkeletonContributions(pos);
        long tick = com.utdmod.core.TensionTraceClock.getServerTick();
        StringBuilder out = new StringBuilder();
        out.append("[utdmarl] ledger chunk=").append(pos.x).append(',').append(pos.z)
            .append(" tick=").append(tick)
            .append(" published_epoch=").append(ledger.publishedEpoch())
            .append(" working_total=").append(ledger.workingSize())
            .append(" published_total=").append(ledger.publishedSize())
            .append(" expired=").append(ledger.expiredCount());
        out.append(" published_for_chunk=[");
        for (SkeletonContribution c : published) out.append(describe(c)).append("; ");
        out.append("] working_for_chunk=[");
        for (SkeletonContribution c : ledger.workingForChunk(pos)) {
            out.append(describe(c)).append("; ");
        }
        out.append("] neighbors={");
        for (ChunkPos neighbor : List.of(new ChunkPos(pos.x - 1, pos.z),
                new ChunkPos(pos.x + 1, pos.z), new ChunkPos(pos.x, pos.z - 1),
                new ChunkPos(pos.x, pos.z + 1))) {
            out.append(neighbor.x).append(',').append(neighbor.z).append("=[");
            for (SkeletonContribution c : data.getPublishedSkeletonContributions(neighbor)) {
                out.append(describe(c)).append("; ");
            }
            out.append("] ");
        }
        out.append("}");
        source.sendFeedback(() -> Text.literal(out.toString()), false);
        return 1;
    }

    private static int snapshot(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        ServerWorld world = source.getWorld();
        ChunkPos pos = new ChunkPos(IntegerArgumentType.getInteger(context, "chunkX"),
            IntegerArgumentType.getInteger(context, "chunkZ"));
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        if (data == null) {
            source.sendError(Text.literal("[utdmarl] snapshot refused: substrate unavailable"));
            return 0;
        }
        SubstrateState working = data.getSubstrateState(pos);
        SubstrateState published = data.getPublishedSubstrateView() == null
            ? null : data.getPublishedSubstrateView().get(pos);
        StringBuilder out = new StringBuilder();
        out.append("[utdmarl] snapshot chunk=").append(pos.x).append(',').append(pos.z)
            .append(" tick=").append(com.utdmod.core.TensionTraceClock.getServerTick())
            .append(" published_epoch=").append(data.getPublishedEpochId())
            .append(" published_tick=").append(data.getPublishedTick());
        if (working != null) {
            out.append(" working[A=").append(working.getActivation())
                .append(",M=").append(working.getMemory())
                .append(",T=").append(working.getTransport())
                .append(",E=").append(working.getExternalInput())
                .append(",R=").append(working.getReadiness()).append("]");
        } else {
            out.append(" working=null");
        }
        if (published != null) {
            out.append(" published[A=").append(published.getActivation())
                .append(",M=").append(published.getMemory())
                .append(",T=").append(published.getTransport())
                .append(",E=").append(published.getExternalInput())
                .append(",R=").append(published.getReadiness()).append("]");
        } else {
            out.append(" published=null");
        }
        List<String> recentDecisions = new ArrayList<>();
        for (SkeletonDecision d : MarlSkeletonService.telemetry().events()) {
            if (d.chunkX() == pos.x && d.chunkZ() == pos.z) {
                recentDecisions.add(d.entityId() + ":" + d.tick() + ":req="
                    + d.requestedAction() + ":eff=" + d.effectiveAction() + ":status="
                    + d.status() + ":coord=" + d.coordinationApplied() + ":reason="
                    + d.coordinationReason());
            }
        }
        if (recentDecisions.size() > 8) {
            recentDecisions = recentDecisions.subList(recentDecisions.size() - 8,
                recentDecisions.size());
        }
        out.append(" contributions=").append(data.getPublishedSkeletonContributions(pos).size())
            .append(" recent_decisions=").append(recentDecisions);
        source.sendFeedback(() -> Text.literal(out.toString()), false);
        return 1;
    }

    /** Invokes the registered production skeleton actuator against real world/entity/substrate state. */
    private static int probe(CommandContext<ServerCommandSource> context) {
        ServerCommandSource source = context.getSource();
        ServerWorld world = source.getWorld();
        ChunkPos pos = new ChunkPos(IntegerArgumentType.getInteger(context, "chunkX"),
            IntegerArgumentType.getInteger(context, "chunkZ"));
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            source.sendError(Text.literal("[utdmarl] probe refused: target chunk is not loaded"));
            return 0;
        }
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        if (data == null) {
            source.sendError(Text.literal("[utdmarl] probe refused: authoritative substrate is unavailable"));
            return 0;
        }
        List<ChunkPos> observationChunks = List.of(pos, new ChunkPos(pos.x - 1, pos.z),
            new ChunkPos(pos.x + 1, pos.z), new ChunkPos(pos.x, pos.z - 1),
            new ChunkPos(pos.x, pos.z + 1));
        for (ChunkPos candidate : observationChunks) {
            if (!world.isChunkLoaded(candidate.x, candidate.z)) {
                source.sendError(Text.literal("[utdmarl] probe refused: observation chunk is not loaded: "
                    + candidate.x + "," + candidate.z));
                return 0;
            }
        }
        data.integrateAllSubstrateStates(world, observationChunks);
        var substrate = data.getSubstrateState(pos);
        if (substrate == null) {
            source.sendError(Text.literal("[utdmarl] probe refused: substrate state was not initialized"));
            return 0;
        }
        SubstrateSemantics neutral = new SubstrateSemantics(0, 0, 0, 0, 0, 0, 0,
            0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
        ChunkInterpretation interpretation = new ChunkInterpretation(pos, substrate,
            null, neutral, null, null);
        long before = MarlSkeletonService.telemetry().snapshot().decisions();
        ActuatorOutcome outcome = new com.utdmod.marl.MarlSkeletonActuator().actuate(world, interpretation);
        List<String> recent = new ArrayList<>();
        for (SkeletonDecision decision : MarlSkeletonService.telemetry().events()) {
            if (decision.tick() >= com.utdmod.core.TensionTraceClock.getServerTick() - 1L) {
                recent.add(decision.entityId() + ":" + decision.status() + ":"
                    + decision.effectiveAction() + ":" + decision.reason());
            }
        }
        var snapshot = MarlSkeletonService.telemetry().snapshot();
        long added = snapshot.decisions() - before;
        source.sendFeedback(() -> Text.literal("[utdmarl] probe chunk=" + pos.x + "," + pos.z
            + " actuator_outcome=" + outcome + " new_decisions=" + added
            + " telemetry=" + snapshot + " recent=" + recent), false);
        return 1;
    }
}
