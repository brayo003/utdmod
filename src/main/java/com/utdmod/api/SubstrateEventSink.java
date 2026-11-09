package com.utdmod.api;

import com.utdmod.config.UTDConfig;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.server.world.ServerWorld;

/**
 * Server-thread sink that applies validated aspect inputs into modal state
 * and optional bounded disturbance impulse. Never force-loads chunks.
 */
public final class SubstrateEventSink {
    private SubstrateEventSink() {}

    public static final class ApplyResult {
        public final boolean applied;
        public final SubstrateEventValidator.RejectReason rejectReason;
        public final String detail;

        private ApplyResult(boolean applied, SubstrateEventValidator.RejectReason rejectReason, String detail) {
            this.applied = applied;
            this.rejectReason = rejectReason;
            this.detail = detail;
        }

        public static ApplyResult ok() {
            return new ApplyResult(true, null, null);
        }

        public static ApplyResult rejected(SubstrateEventValidator.Result v) {
            return new ApplyResult(false, v.reason, v.detail);
        }

        public static ApplyResult skipped(String detail) {
            return new ApplyResult(false, null, detail);
        }
    }

    /**
     * Validate and apply. When {@code modalEnabled} is false, aspect channels are skipped
     * but a positive disturbance still injects into the substrate impulse buffer.
     */
    public static ApplyResult apply(ServerWorld world, SubstrateEvent event) {
        SubstrateEventValidator.Result validation = SubstrateEventValidator.validate(event);
        if (!validation.accepted) {
            return ApplyResult.rejected(validation);
        }
        if (world == null) {
            return ApplyResult.skipped("world is null");
        }

        ChunkTensionData data = ChunkTensionData.getServerState(world);
        if (UTDConfig.modalEnabled) {
            for (var entry : event.aspectInputs.entrySet()) {
                AspectType aspect = entry.getKey();
                double v = entry.getValue();
                if (v > 0.0) {
                    data.addModalContribution(event.chunk, aspect, v);
                }
            }
        }

        if (event.disturbanceMagnitude > 0.0) {
            data.addInstantaneousImpulse(event.chunk, event.disturbanceMagnitude);
        }
        return ApplyResult.ok();
    }
}
