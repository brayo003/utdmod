package com.utdmod.marl.comm;

import com.utdmod.api.SubstrateEvent;
import com.utdmod.api.SubstrateEventSink;
import com.utdmod.tension.ChunkTensionData;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Live skeleton adapter for the authoritative contribution pathway. Skeleton observation/
 * action state produces a category payload; the payload is submitted as a versioned
 * {@link SubstrateEvent} through {@link SubstrateEventSink#apply}. Nothing here writes
 * published substrate or ledger state directly.
 */
public final class SkeletonContributionService {
    private static final Map<UUID, Long> LAST_SUBMITTED_TICK = new HashMap<>();
    private static final Map<UUID, Boolean> LAST_HAD_TARGET = new HashMap<>();

    private SkeletonContributionService() {}

    public static void registerLifecycle() {
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> clear());
    }

    public static void clear() {
        LAST_SUBMITTED_TICK.clear();
        LAST_HAD_TARGET.clear();
    }

    public static void resetForTests() { clear(); }

    /** Pure category derivation from skeleton observation/action context. */
    public static ContributionKind deriveKind(boolean hasTarget, boolean hasLos,
                                              boolean targetVisible, boolean engaged,
                                              double healthFraction, boolean previouslyHadTarget) {
        if (hasTarget && healthFraction <= 0.5) return ContributionKind.LOCAL_DANGER;
        if (hasTarget && (engaged || (hasLos && targetVisible))) {
            return previouslyHadTarget ? ContributionKind.ENGAGEMENT_ACTIVE
                : ContributionKind.THREAT_DETECTED;
        }
        if (hasTarget) return ContributionKind.TARGET_INFORMATION;
        if (previouslyHadTarget) return ContributionKind.ENGAGEMENT_RELEASED;
        return ContributionKind.TARGET_INFORMATION;
    }

    /**
     * Submit a contribution payload through the authoritative sink. Ensures the
     * per-contributor source id is registered; validation remains inside the sink.
     */
    public static SubstrateEventSink.ApplyResult submit(ServerWorld world,
                                                        SkeletonContributionPayload payload) {
        if (world == null || payload == null) {
            return SubstrateEventSink.ApplyResult.skipped("world or payload null");
        }
        SkeletonContributionProtocol.ensureRegistered(payload.contributorId());
        double disturbance = SkeletonContributionConfig.disturbanceMagnitude(
            payload.kind(), payload.magnitude());
        SubstrateEvent event = new SubstrateEvent(
            net.minecraft.util.Identifier.tryParse(
                SkeletonContributionProtocol.sourceId(payload.contributorId())),
            SkeletonContributionProtocol.MAPPING_VERSION,
            SkeletonContributionProtocol.EVENT_TYPE,
            world.getRegistryKey().getValue(),
            payload.originChunk(),
            payload.createdTick(),
            Map.of(),
            disturbance,
            payload);
        SubstrateEventSink.ApplyResult result = SubstrateEventSink.apply(world, event);
        Map<String, Object> fields = MarlPhase8Telemetry.fields(
            "tick", payload.createdTick(),
            "contributor_id", payload.contributorId().toString(),
            "contributor_type", payload.contributorType(),
            "kind", payload.kind().name(),
            "chunk_x", payload.originChunk().x,
            "chunk_z", payload.originChunk().z,
            "magnitude", payload.magnitude(),
            "disturbance_magnitude", disturbance,
            "expires_at_tick", payload.expiresAtTick(),
            "receiver_id", payload.receiverId() == null ? null : payload.receiverId().toString(),
            "source_id", SkeletonContributionProtocol.sourceId(payload.contributorId()),
            "event_type", SkeletonContributionProtocol.EVENT_TYPE.toString(),
            "applied", result.applied,
            "ledger_id", result.ledgerId,
            "reject_reason", result.rejectReason == null ? null : result.rejectReason.name(),
            "detail", result.detail
        );
        MarlPhase8Telemetry.event(result.applied
            ? "contribution_accepted" : "contribution_rejected", fields);
        return result;
    }

    /**
     * Emit at most one contribution per skeleton per configured cooldown window, derived
     * from the skeleton's own observation/action state. Returns null when disabled or
     * cooldown has not elapsed.
     */
    public static SubstrateEventSink.ApplyResult maybeContribute(ServerWorld world, MobEntity mob,
                                                                 LivingEntity target,
                                                                 long tick,
                                                                 boolean actionEngaged) {
        if (!SkeletonContributionConfig.enabled || world == null || mob == null) return null;
        UUID id = mob.getUuid();
        Long last = LAST_SUBMITTED_TICK.get(id);
        int cooldown = SkeletonContributionConfig.cooldownTicks;
        if (last != null && cooldown > 0 && tick - last < cooldown) return null;
        boolean hasTarget = target != null && target.isAlive();
        boolean hasLos = hasTarget && mob.canSee(target);
        boolean targetVisible = hasTarget;
        double healthFraction;
        try {
            double max = mob.getMaxHealth();
            healthFraction = max > 1e-9 ? Math.max(0.0, Math.min(1.0, mob.getHealth() / max)) : 1.0;
        } catch (RuntimeException ignored) {
            healthFraction = 1.0;
        }
        boolean previouslyHadTarget = LAST_HAD_TARGET.getOrDefault(id, false);
        ContributionKind kind = deriveKind(hasTarget, hasLos, targetVisible, actionEngaged,
            healthFraction, previouslyHadTarget);
        double magnitude = kind == ContributionKind.LOCAL_DANGER ? 1.0
            : kind == ContributionKind.ENGAGEMENT_RELEASED ? 0.5 : 0.8;
        ChunkPos chunk = new ChunkPos(mob.getBlockPos());
        long expires = tick + SkeletonContributionConfig.ttlTicks;
        SkeletonContributionPayload payload = new SkeletonContributionPayload(
            id, mob.getType().toString(), kind, chunk, tick, expires, magnitude, null);
        SubstrateEventSink.ApplyResult result = submit(world, payload);
        LAST_SUBMITTED_TICK.put(id, tick);
        LAST_HAD_TARGET.put(id, hasTarget);
        return result;
    }

    public static void onEntityUnload(UUID id) {
        if (id != null) {
            LAST_SUBMITTED_TICK.remove(id);
            LAST_HAD_TARGET.remove(id);
        }
    }
}
