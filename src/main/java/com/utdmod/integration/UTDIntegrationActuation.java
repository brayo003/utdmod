package com.utdmod.integration;

import com.utdmod.api.SubstrateEvent;
import com.utdmod.api.SubstrateEventSink;
import com.utdmod.api.SubstrateEventValidator;
import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.tension.AspectType;

import java.util.Collections;
import java.util.Map;

import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;

/**
 * The single entry point through which companion integrations submit bounded substrate actuation.
 *
 * <p>The UTD core write API ({@code com.utdmod.api}) is frozen. This class is the integration-layer
 * gate that owns the registered-source check and the rate limit, then delegates the actual write to
 * the existing {@link SubstrateEventSink}. It never touches UTD internals, never force-loads a
 * chunk, and never mutates world state directly.
 *
 * <p>Order of checks (cheapest and most authoritative first):
 * <ol>
 *   <li>non-null world and server-thread execution;</li>
 *   <li>source registered ({@link IntegrationSourceRegistry});</li>
 *   <li>valid, loaded target chunk (no force-load);</li>
 *   <li>per-source / per-chunk rate limit ({@link ActuationRateLimiter});</li>
 *   <li>delegation to {@link SubstrateEventSink#apply}, whose own validator enforces dimension
 *       match, magnitude cap and aspect bounds.</li>
 * </ol>
 *
 * <p>Outcome is synchronous: a call returns {@link Status#ACCEPTED} only when the sink actually
 * applied the event. A rejected submission never reports success, and the rejection reason is
 * always populated.
 */
public final class UTDIntegrationActuation {

    public enum Status { ACCEPTED, REJECTED }

    public enum RejectReason {
        /** No world was supplied. */
        NO_WORLD,
        /** Called off the owning server thread. */
        OFF_THREAD,
        /** No target chunk supplied. */
        NO_CHUNK,
        /** The target chunk is not loaded (and is never force-loaded). */
        CHUNK_UNLOADED,
        /** The source id was never registered ({@link IntegrationSourceRegistry}). */
        UNREGISTERED_SOURCE,
        /** The per-source / per-chunk rate limit rejected the submission. */
        RATE_LIMITED,
        /** The core sink rejected the event (dimension mismatch, magnitude/aspect bounds, …). */
        SINK_REJECTED
    }

    /**
     * @param accepted whether the sink applied the event
     * @param reason   {@code null} when accepted, otherwise the rejection reason
     */
    public record Result(Status status, String sourceId, RejectReason reason, String detail) {
        public boolean accepted() {
            return status == Status.ACCEPTED;
        }
    }

    private static final ActuationRateLimiter LIMITER =
        new ActuationRateLimiter(ActuationRateLimiter.DEFAULT_INTERVAL_TICKS);

    private UTDIntegrationActuation() {}

    /**
     * Validate and submit one bounded perturbation.
     *
     * @param world               target world (must match {@code dimension} derived from it)
     * @param sourceId            a registered source id, e.g. {@link IntegrationSourceRegistry#SCRIPTOR_SPELL}
     * @param eventType           a non-null event-type identifier
     * @param chunk               target chunk
     * @param aspectInputs        optional aspect channel inputs, each in {@code [0, 1]}
     * @param disturbanceMagnitude bounded magnitude in {@code [0, }{@link SubstrateEvent#MAX_DISTURBANCE}{@code ]}
     * @param gameTime            current world game time, used for rate limiting and the event stamp
     */
    public static Result submit(ServerWorld world,
                                String sourceId,
                                Identifier eventType,
                                ChunkPos chunk,
                                Map<AspectType, Double> aspectInputs,
                                double disturbanceMagnitude,
                                long gameTime) {
        Result pre = preCheck(world, sourceId, chunk, gameTime, true);
        if (!pre.accepted()) {
            return pre;
        }

        Identifier dimension = world.getRegistryKey().getValue();
        SubstrateEvent event = buildEvent(sourceId, eventType, dimension, chunk,
            aspectInputs, disturbanceMagnitude, gameTime);

        SubstrateEventSink.ApplyResult applied = SubstrateEventSink.apply(world, event);
        if (applied.applied) {
            // G-01 / S2-E: an accepted companion actuation is also an ecological disturbance at
            // the chunk it targeted. Deposit the same bounded magnitude into the local ecological
            // unit's active disturbance accumulator. The sink above only drives modal/impulse
            // state; this call is the missing ecological-history half of the pathway. It is
            // untyped because the integration API carries no activity type, so no regional
            // counter is invented. Zero magnitude deposits nothing.
            RegionEcologyManager.recordIntegrationDisturbance(world, chunk, disturbanceMagnitude);
            return new Result(Status.ACCEPTED, sourceId, null, null);
        }
        String detail = applied.detail != null
            ? applied.detail
            : String.valueOf(applied.rejectReason);
        return reject(sourceId, RejectReason.SINK_REJECTED, detail);
    }

    /**
     * Dry-run the validation chain for one bounded perturbation: identical checks to
     * {@link #submit} through step 6, but nothing is applied and no rate-limit slot is consumed.
     * Used by the public {@code UTDActuationProvider.validate} contract.
     */
    public static Result validate(ServerWorld world,
                                  String sourceId,
                                  Identifier eventType,
                                  ChunkPos chunk,
                                  Map<AspectType, Double> aspectInputs,
                                  double disturbanceMagnitude,
                                  long gameTime) {
        Result pre = preCheck(world, sourceId, chunk, gameTime, false);
        if (!pre.accepted()) {
            return pre;
        }

        Identifier dimension = world.getRegistryKey().getValue();
        SubstrateEvent event = buildEvent(sourceId, eventType, dimension, chunk,
            aspectInputs, disturbanceMagnitude, gameTime);
        SubstrateEventValidator.Result validation = SubstrateEventValidator.validate(event);
        if (!validation.accepted) {
            return reject(sourceId, RejectReason.SINK_REJECTED,
                validation.detail != null ? validation.detail : String.valueOf(validation.reason));
        }
        return new Result(Status.ACCEPTED, sourceId, null, null);
    }

    /**
     * Steps 1–5 of the validation chain: source, world, server thread, loaded chunk (never
     * force-loaded) and rate limit. Returns an accepted sentinel when every check passes, or the
     * first rejection. {@code consumeRateLimit} selects the recording ({@link
     * ActuationRateLimiter#allow}) or read-only ({@link ActuationRateLimiter#wouldAllow}) check so
     * the dry-run never consumes a slot.
     */
    private static Result preCheck(ServerWorld world, String sourceId, ChunkPos chunk,
                                   long gameTime, boolean consumeRateLimit) {
        if (!IntegrationSourceRegistry.isRegistered(sourceId)) {
            return reject(sourceId, RejectReason.UNREGISTERED_SOURCE, "source is not registered: " + sourceId);
        }
        if (world == null) {
            return reject(sourceId, RejectReason.NO_WORLD, "world is null");
        }
        MinecraftServer server = world.getServer();
        if (server != null && !server.isOnThread()) {
            return reject(sourceId, RejectReason.OFF_THREAD,
                "the actuation gate must be called on the server thread");
        }
        if (chunk == null) {
            return reject(sourceId, RejectReason.NO_CHUNK, "chunk is null");
        }
        if (!world.isChunkLoaded(chunk.x, chunk.z)) {
            return reject(sourceId, RejectReason.CHUNK_UNLOADED, "target chunk is not loaded");
        }

        Identifier dimension = world.getRegistryKey().getValue();
        String dimId = dimension.toString();
        boolean allowed = consumeRateLimit
            ? LIMITER.allow(sourceId, dimId, chunk.x, chunk.z, gameTime)
            : LIMITER.wouldAllow(sourceId, dimId, chunk.x, chunk.z, gameTime);
        if (!allowed) {
            return reject(sourceId, RejectReason.RATE_LIMITED,
                "rate limit: one event per source per chunk per "
                    + ActuationRateLimiter.DEFAULT_INTERVAL_TICKS + " ticks");
        }
        return new Result(Status.ACCEPTED, sourceId, null, null);
    }

    private static SubstrateEvent buildEvent(String sourceId, Identifier eventType,
                                             Identifier dimension, ChunkPos chunk,
                                             Map<AspectType, Double> aspectInputs,
                                             double disturbanceMagnitude, long gameTime) {
        Identifier parsedSource = Identifier.tryParse(sourceId);
        Map<AspectType, Double> inputs = aspectInputs == null ? Collections.emptyMap() : aspectInputs;
        return new SubstrateEvent(
            parsedSource, SubstrateEvent.SCHEMA_VERSION, eventType, dimension, chunk,
            gameTime, inputs, disturbanceMagnitude);
    }

    /** Test seam: clear the rate-limit table. */
    public static void resetRateLimits() {
        LIMITER.reset();
    }

    private static Result reject(String sourceId, RejectReason reason, String detail) {
        return new Result(Status.REJECTED, sourceId, reason, detail);
    }
}
