package com.utdmod.marl;

import com.utdmod.core.TensionTraceClock;
import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.marl.phase2.Phase2CombatFeatures;
import com.utdmod.marl.phase2.Phase2MlpSkeletonPolicy;
import com.utdmod.marl.phase2.Phase2Observation;
import com.utdmod.marl.phase2.Phase2ObservationAdapter;
import com.utdmod.marl.phase2.Phase2PolicyModel;
import com.utdmod.tension.ChunkTensionData;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.item.Items;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Runtime facade for the separate MARL skeleton controller. Default disabled. */
public final class MarlSkeletonService {
    private static MarlTelemetry telemetry = new MarlTelemetry();
    private static MarlSkeletonController controller;

    private MarlSkeletonService() {}

    public static synchronized MarlSkeletonController controller() {
        if (controller == null) {
            controller = buildController();
        }
        return controller;
    }

    private static MarlSkeletonController buildController() {
        if (MarlSkeletonConfig.isPhase2Enabled()) {
            try {
                Phase2PolicyModel model = Phase2PolicyModel.loadBundled();
                Phase2MlpSkeletonPolicy policy = new Phase2MlpSkeletonPolicy(model);
                return MarlSkeletonController.forPhase2(policy, telemetry,
                    MarlSkeletonConfig.decisionCooldownTicks);
            } catch (Throwable failure) {
                // Fail closed: an opt-in Phase 2 request with a missing/broken model
                // still yields a schema-gated HOLD-only controller.
                return MarlSkeletonController.forPhase2(null, telemetry,
                    MarlSkeletonConfig.decisionCooldownTicks);
            }
        }
        try {
            MarlModel model = MarlModel.loadBundled();
            RecoveredSkeletonPolicy policy = new RecoveredSkeletonPolicy(model);
            return new MarlSkeletonController(policy, telemetry,
                MarlSkeletonConfig.decisionCooldownTicks);
        } catch (Throwable failure) {
            return new MarlSkeletonController(null, telemetry,
                MarlSkeletonConfig.decisionCooldownTicks);
        }
    }

    public static synchronized MarlTelemetry telemetry() { return telemetry; }

    public static void registerLifecycle() {
        ServerEntityEvents.ENTITY_UNLOAD.register((Entity entity, ServerWorld world) -> {
            if (entity != null) controller().removeEntity(entity.getUuid());
        });
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> clear());
    }

    public static void clear() {
        synchronized (MarlSkeletonService.class) {
            if (controller != null) controller.clear();
        }
    }

    /** Test seam: rebuild controller after config changes. Does not enable the feature. */
    public static synchronized void resetForTests() {
        telemetry = new MarlTelemetry();
        controller = buildController();
    }

    public static ActuatorOutcome actuateChunk(ServerWorld world, ChunkInterpretation interpretation) {
        if (!MarlSkeletonConfig.enabled) return ActuatorOutcome.NO_CHANGE;
        if (world == null || interpretation == null || interpretation.chunkPos == null
            || interpretation.semantics == null) {
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        ChunkPos chunkPos = interpretation.chunkPos;
        if (!SpatialBehaviorHelper.isChunkLoaded(world, chunkPos)) {
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        long tick = TensionTraceClock.getServerTick();
        Box area = new Box(chunkPos.getStartX(), world.getBottomY(), chunkPos.getStartZ(),
            chunkPos.getStartX() + 16, world.getTopY(), chunkPos.getStartZ() + 16);
        List<MobEntity> skeletons = new ArrayList<>();
        for (MobEntity mob : world.getEntitiesByClass(MobEntity.class, area,
                e -> e != null && e.isAlive() && e.getType() == EntityType.SKELETON)) {
            skeletons.add(mob);
        }
        if (skeletons.isEmpty()) return ActuatorOutcome.NO_TARGET;
        skeletons.sort(Comparator.comparing(e -> e.getUuid().toString()));
        int limit = Math.min(skeletons.size(), MarlSkeletonConfig.maxEntitiesPerChunk);
        MarlSkeletonController c = controller();
        boolean applied = false;
        for (int i = 0; i < limit; i++) {
            MobEntity mob = skeletons.get(i);
            if (c.isPhase2()) {
                LivingEntity target = mob.getTarget();
                boolean hasTarget = target != null && target.isAlive();
                boolean hasLos = hasTarget && mob.canSee(target);
                boolean hasBow = mob.isHolding(Items.BOW);
                boolean navAvailable = mob.getNavigation() != null;
                boolean vanillaOwnsNav = navAvailable && !mob.getNavigation().isIdle();
                boolean vanillaUsingItem = mob.isUsingItem();
                SkeletonActionContext ctx = new SkeletonActionContext(hasTarget, hasLos,
                    hasBow, navAvailable, vanillaOwnsNav, vanillaUsingItem, tick,
                    Long.MIN_VALUE, Long.MIN_VALUE);
                MarlSkeletonController.StateSnapshot state = c.stateSnapshot(mob.getUuid());
                long nextDecisionTick = state == null ? Long.MIN_VALUE : state.nextDecisionTick();
                long nextFireTick = state == null ? Long.MIN_VALUE : state.nextFireTick();
                Phase2Observation p2obs;
                try {
                    double[] combat = Phase2CombatFeatures.sample(mob, target, tick,
                        nextDecisionTick, nextFireTick);
                    p2obs = Phase2ObservationAdapter.sample(data, chunkPos.x, chunkPos.z,
                        mob.getX(), mob.getZ(), tick, combat);
                } catch (RuntimeException invalid) {
                    c.decidePhase2(mob.getUuid(), mob.getType().toString(), tick,
                        chunkPos.x, chunkPos.z, null, ctx);
                    continue;
                }
                SkeletonDecision decision = c.decidePhase2(mob.getUuid(),
                    mob.getType().toString(), tick, chunkPos.x, chunkPos.z, p2obs, ctx);
                if (decision.status() == DecisionStatus.APPLIED) {
                    boolean ok = VanillaSkeletonActionExecutor.apply(mob,
                        decision.effectiveAction(), target);
                    telemetry.recordExecution(ok);
                    if (ok) applied = true;
                }
                continue;
            }
            MinecraftObservation obs;
            try {
                obs = MinecraftObservationAdapter.sample(data, chunkPos.x, chunkPos.z,
                    mob.getX(), mob.getZ(), tick);
            } catch (ObservationContractException invalid) {
                SkeletonActionContext ctx = new SkeletonActionContext(false, false, false,
                    false, false, false, tick, Long.MIN_VALUE, Long.MIN_VALUE);
                c.decide(mob.getUuid(), mob.getType().toString(), tick, chunkPos.x, chunkPos.z,
                    null, ctx);
                continue;
            }
            LivingEntity target = mob.getTarget();
            boolean hasTarget = target != null && target.isAlive();
            boolean hasLos = hasTarget && mob.canSee(target);
            boolean hasBow = mob.isHolding(Items.BOW);
            boolean navAvailable = mob.getNavigation() != null;
            boolean vanillaOwnsNav = navAvailable && !mob.getNavigation().isIdle();
            boolean vanillaUsingItem = mob.isUsingItem();
            SkeletonActionContext ctx = new SkeletonActionContext(hasTarget, hasLos, hasBow,
                navAvailable, vanillaOwnsNav, vanillaUsingItem, tick, Long.MIN_VALUE, Long.MIN_VALUE);
            SkeletonDecision decision = c.decide(mob.getUuid(), mob.getType().toString(), tick,
                chunkPos.x, chunkPos.z, obs, ctx);
            if (decision.status() == DecisionStatus.APPLIED) {
                boolean ok = VanillaSkeletonActionExecutor.apply(mob, decision.effectiveAction(),
                    target);
                if (ok) applied = true;
            }
        }
        return applied ? ActuatorOutcome.SUCCESS : ActuatorOutcome.NO_CHANGE;
    }
}
