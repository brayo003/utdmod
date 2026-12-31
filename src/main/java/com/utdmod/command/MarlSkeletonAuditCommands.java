package com.utdmod.command;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.marl.MarlSkeletonController;
import com.utdmod.marl.MarlSkeletonService;
import com.utdmod.marl.SkeletonDecision;
import com.utdmod.tension.ChunkTensionData;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.List;

/** Status and bounded production-actuator probe for disposable skeleton audits. */
public final class MarlSkeletonAuditCommands {
    private MarlSkeletonAuditCommands() { }

    public static void register() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registry, environment) ->
            dispatcher.register(CommandManager.literal("utdmarl")
                .requires(source -> source.hasPermissionLevel(2))
                .then(CommandManager.literal("status").executes(MarlSkeletonAuditCommands::status))
                .then(CommandManager.literal("probe")
                    .then(CommandManager.argument("chunkX", IntegerArgumentType.integer())
                        .then(CommandManager.argument("chunkZ", IntegerArgumentType.integer())
                            .executes(MarlSkeletonAuditCommands::probe))))));
    }

    private static int status(CommandContext<ServerCommandSource> context) {
        MarlSkeletonController controller = MarlSkeletonService.controller();
        var snapshot = MarlSkeletonService.telemetry().snapshot();
        context.getSource().sendFeedback(() -> Text.literal("[utdmarl] enabled="
            + com.utdmod.marl.MarlSkeletonConfig.enabled + ", policy=" + controller.policyId()
            + ", compatible=" + controller.compatibility().compatible() + ", reason="
            + controller.compatibility().reasonSummary() + ", decisions=" + snapshot.decisions()
            + ", applied=" + snapshot.applied() + ", hold=" + snapshot.hold()
            + ", fallback_incompatible=" + snapshot.fallbackPolicyIncompatible()
            + ", executed=" + snapshot.executed() + ", execution_failed="
            + snapshot.executionFailed()), false);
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
