package com.utdmod.api;

import com.utdmod.integration.UTDIntegrationActuation;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

/**
 * Default {@link UTDActuationProvider} implementation.
 *
 * <p>This class is the public contract's thin adapter over the existing bounded actuation mechanism
 * ({@link UTDIntegrationActuation}). It does not re-implement the seven-step chain: {@link #submit}
 * delegates to the gate's {@code submit} and {@link #validate} delegates to its read-only
 * {@code validate}. Both share the gate's registered-source table, per-chunk rate limiter and the
 * core sink, so there is exactly one place where substrate actuation is authorised.
 *
 * <p>Recorded outcomes live in a bounded, insertion-ordered map ({@value #MAX_RECORDED_OUTCOMES}
 * entries, oldest evicted first) so an ill-behaved caller cannot grow the store without bound. The
 * store is dropped on SERVER_STOPPING via {@link UTDActuationProvider#clearOutcomes()}.
 */
final class DefaultUTDActuationProvider implements UTDActuationProvider {

    static final DefaultUTDActuationProvider INSTANCE = new DefaultUTDActuationProvider();

    /** Maximum outcomes retained for retrieval; oldest are evicted first. */
    static final int MAX_RECORDED_OUTCOMES = 256;

    private final Map<String, ActuationOutcome> outcomes = Collections.synchronizedMap(
        new LinkedHashMap<>() {
            @Override
            protected boolean removeEldestEntry(Map.Entry<String, ActuationOutcome> eldest) {
                return size() > MAX_RECORDED_OUTCOMES;
            }
        });

    private DefaultUTDActuationProvider() {}

    @Override
    public int getApiVersion() {
        return API_VERSION;
    }

    @Override
    public ActuationValidation validate(ActuationRequest request) {
        if (request == null) {
            return ActuationValidation.rejected(ActuationRejectReason.NO_WORLD, "request is null");
        }
        UTDIntegrationActuation.Result result = UTDIntegrationActuation.validate(
            request.world(), request.sourceId(), request.eventType(), request.target(),
            request.aspectInputs(), request.disturbanceMagnitude(), tickOf(request.world()));
        return mapValidation(result);
    }

    @Override
    public ActuationOutcome submit(ActuationRequest request) {
        if (request == null) {
            return ActuationOutcome.rejected(null, null, ActuationRejectReason.NO_WORLD,
                "request is null");
        }
        String requestId = request.requestId() != null
            ? request.requestId()
            : UUID.randomUUID().toString();

        UTDIntegrationActuation.Result result = UTDIntegrationActuation.submit(
            request.world(), request.sourceId(), request.eventType(), request.target(),
            request.aspectInputs(), request.disturbanceMagnitude(), tickOf(request.world()));

        ActuationOutcome outcome = result.accepted()
            ? ActuationOutcome.ok(requestId, result.sourceId())
            : ActuationOutcome.rejected(requestId, result.sourceId(),
                mapReason(result.reason()), result.detail());
        outcomes.put(requestId, outcome);
        return outcome;
    }

    @Override
    public Optional<ActuationOutcome> getOutcome(String requestId) {
        if (requestId == null) {
            return Optional.empty();
        }
        return Optional.ofNullable(outcomes.get(requestId));
    }

    /** Drop the recorded-outcome history. Called on SERVER_STOPPING. */
    void clearOutcomes() {
        outcomes.clear();
    }

    /** Test seam: number of retained outcomes. */
    int recordedOutcomeCount() {
        return outcomes.size();
    }

    private static long tickOf(net.minecraft.server.world.ServerWorld world) {
        return world == null ? 0L : world.getTime();
    }

    private static ActuationValidation mapValidation(UTDIntegrationActuation.Result result) {
        return result.accepted()
            ? ActuationValidation.ok()
            : ActuationValidation.rejected(mapReason(result.reason()), result.detail());
    }

    /** Total, deterministic one-to-one mapping onto the public reason enum. */
    private static ActuationRejectReason mapReason(UTDIntegrationActuation.RejectReason reason) {
        if (reason == null) {
            return ActuationRejectReason.SINK_REJECTED;
        }
        return switch (reason) {
            case NO_WORLD -> ActuationRejectReason.NO_WORLD;
            case OFF_THREAD -> ActuationRejectReason.OFF_THREAD;
            case NO_CHUNK -> ActuationRejectReason.NO_CHUNK;
            case CHUNK_UNLOADED -> ActuationRejectReason.CHUNK_UNLOADED;
            case UNREGISTERED_SOURCE -> ActuationRejectReason.UNREGISTERED_SOURCE;
            case RATE_LIMITED -> ActuationRejectReason.RATE_LIMITED;
            case SINK_REJECTED -> ActuationRejectReason.SINK_REJECTED;
        };
    }
}
