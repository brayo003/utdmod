package com.utdmod.api;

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
        BAD_ASPECT_VALUE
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
        if (!Double.isFinite(event.disturbanceMagnitude) || !Double.isFinite(event.burstMagnitude)) {
            return Result.reject(RejectReason.NON_FINITE_MAGNITUDE, "magnitudes must be finite");
        }
        if (event.disturbanceMagnitude < 0.0 || event.burstMagnitude < 0.0) {
            return Result.reject(RejectReason.NEGATIVE_MAGNITUDE, "magnitudes must be >= 0");
        }
        if (event.disturbanceMagnitude > SubstrateEvent.MAX_DISTURBANCE
            || event.burstMagnitude > SubstrateEvent.MAX_BURST) {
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
        return Result.ok();
    }

    /** Resolve a string aspect id; unknown → null (caller should reject). */
    public static AspectType resolveAspectId(String id) {
        return AspectType.fromId(id);
    }
}
