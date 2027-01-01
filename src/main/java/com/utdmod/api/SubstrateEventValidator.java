package com.utdmod.api;

import com.utdmod.marl.comm.ContributionKind;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.marl.comm.SkeletonContributionPayload;
import com.utdmod.marl.comm.SkeletonContributionProtocol;
import com.utdmod.tension.AspectType;

/**
 * Boundary validation for {@link SubstrateEvent}. Rejects malformed / unknown inputs;
 * does not mutate field state.
 */
public final class SubstrateEventValidator {
    private SubstrateEventValidator() {}

    public enum RejectReason {
        NULL_EVENT,
        MISSING_SOURCE,
        MISSING_EVENT_TYPE,
        MISSING_CHUNK,
        BAD_MAPPING_VERSION,
        NON_FINITE_MAGNITUDE,
        NEGATIVE_MAGNITUDE,
        MAGNITUDE_OVER_CAP,
        UNKNOWN_ASPECT_KEY,
        BAD_ASPECT_VALUE,
        DIMENSION_MISMATCH,
        WRONG_THREAD,
        UNREGISTERED_SOURCE,
        RATE_LIMITED,
        INVALID_CONTRIBUTION
    }

    public static final class Result {
        public final boolean accepted;
        public final RejectReason reason;
        public final String detail;

        private Result(boolean accepted, RejectReason reason, String detail) {
            this.accepted = accepted;
            this.reason = reason;
            this.detail = detail;
        }

        public static Result ok() {
            return new Result(true, null, null);
        }

        public static Result reject(RejectReason reason, String detail) {
            return new Result(false, reason, detail);
        }
    }

    public static Result validate(SubstrateEvent event) {
        if (event == null) {
            return Result.reject(RejectReason.NULL_EVENT, "event is null");
        }
        if (event.sourceId == null) {
            return Result.reject(RejectReason.MISSING_SOURCE, "sourceId required");
        }
        if (event.eventType == null) {
            return Result.reject(RejectReason.MISSING_EVENT_TYPE, "eventType required");
        }
        if (event.chunk == null) {
            return Result.reject(RejectReason.MISSING_CHUNK, "chunk required");
        }
        if (event.mappingVersion < 1) {
            return Result.reject(RejectReason.BAD_MAPPING_VERSION, "mappingVersion must be >= 1");
        }
        if (!Double.isFinite(event.disturbanceMagnitude)) {
            return Result.reject(RejectReason.NON_FINITE_MAGNITUDE, "magnitude must be finite");
        }
        if (event.disturbanceMagnitude < 0.0) {
            return Result.reject(RejectReason.NEGATIVE_MAGNITUDE, "magnitude must be >= 0");
        }
        if (event.disturbanceMagnitude > SubstrateEvent.MAX_DISTURBANCE) {
            return Result.reject(RejectReason.MAGNITUDE_OVER_CAP, "magnitude exceeds API cap");
        }
        for (var entry : event.aspectInputs.entrySet()) {
            if (entry.getKey() == null) {
                return Result.reject(RejectReason.UNKNOWN_ASPECT_KEY, "null aspect key");
            }
            Double v = entry.getValue();
            if (v == null || !Double.isFinite(v) || v < 0.0 || v > SubstrateEvent.MAX_ASPECT_INPUT) {
                return Result.reject(RejectReason.BAD_ASPECT_VALUE,
                    "aspect " + entry.getKey().contractId + " out of range");
            }
        }
        if (event.skeletonContribution != null) {
            return validateSkeletonContribution(event, event.skeletonContribution);
        }
        return Result.ok();
    }

    private static Result validateSkeletonContribution(SubstrateEvent event,
                                                       SkeletonContributionPayload payload) {
        if (!SkeletonContributionProtocol.EVENT_TYPE.equals(event.eventType)) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION,
                "skeleton payload requires eventType " + SkeletonContributionProtocol.EVENT_TYPE);
        }
        if (event.mappingVersion != SkeletonContributionProtocol.MAPPING_VERSION) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION,
                "unsupported skeleton contribution mapping version");
        }
        if (payload.contributorId() == null) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION, "contributorId required");
        }
        if (payload.contributorType() == null || payload.contributorType().isBlank()) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION, "contributorType required");
        }
        if (payload.kind() == null) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION, "kind required");
        }
        if (payload.originChunk() == null || !payload.originChunk().equals(event.chunk)) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION,
                "origin chunk must match event chunk");
        }
        if (event.sourceId == null
            || !SkeletonContributionProtocol.sourceId(payload.contributorId())
                .equals(event.sourceId.toString())) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION,
                "sourceId must be the per-contributor skeleton source id");
        }
        if (event.gameTime != payload.createdTick()) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION,
                "event gameTime must equal contribution createdTick");
        }
        if (!Double.isFinite(payload.magnitude()) || payload.magnitude() <= 0.0
            || payload.magnitude() > 1.0) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION,
                "contribution magnitude must be finite in (0,1]");
        }
        if (payload.expiresAtTick() <= payload.createdTick()) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION,
                "expiry must be after creation tick");
        }
        if (!event.aspectInputs.isEmpty()) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION,
                "skeleton contributions must not submit arbitrary aspect inputs");
        }
        double expected = SkeletonContributionConfig.disturbanceMagnitude(
            payload.kind(), payload.magnitude());
        if (!Double.isFinite(event.disturbanceMagnitude)
            || Math.abs(event.disturbanceMagnitude - expected) > 1e-9) {
            return Result.reject(RejectReason.INVALID_CONTRIBUTION,
                "disturbance magnitude must equal deterministic category mapping");
        }
        return Result.ok();
    }

    /** Resolve a string aspect id; unknown → null (caller should reject). */
    public static AspectType resolveAspectId(String id) {
        return AspectType.fromId(id);
    }
}
