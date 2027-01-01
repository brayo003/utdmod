package com.utdmod.api;

import com.utdmod.config.UTDConfig;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;

/**
 * Server-thread sink that applies validated aspect inputs into modal state
 * and optional bounded disturbance impulse. Never force-loads chunks.
 *
 * <p>Entry points reject an event that targets a different dimension than the
 * supplied world, and reject a call that is not made on the owning server thread.
 */
public final class SubstrateEventSink {
    private SubstrateEventSink() {}

    public static final class ApplyResult {
        public final boolean applied;
        public final SubstrateEventValidator.RejectReason rejectReason;
        public final String detail;
        /** Ledger id for an accepted skeleton contribution, or -1 for ordinary events. */
        public final long ledgerId;

        private ApplyResult(boolean applied, SubstrateEventValidator.RejectReason rejectReason,
                            String detail, long ledgerId) {
            this.applied = applied;
            this.rejectReason = rejectReason;
            this.detail = detail;
            this.ledgerId = ledgerId;
        }

        public static ApplyResult ok() {
            return new ApplyResult(true, null, null, -1L);
        }

        public static ApplyResult ok(long ledgerId) {
            return new ApplyResult(true, null, null, ledgerId);
        }

        public static ApplyResult rejected(SubstrateEventValidator.Result v) {
            return new ApplyResult(false, v.reason, v.detail, -1L);
        }

        public static ApplyResult skipped(String detail) {
            return new ApplyResult(false, null, detail, -1L);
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

        MinecraftServer server = world.getServer();
        if (server != null && !server.isOnThread()) {
            return ApplyResult.rejected(SubstrateEventValidator.Result.reject(
                SubstrateEventValidator.RejectReason.WRONG_THREAD,
                "sink must be called on the server thread"));
        }

        Identifier eventDimension = event.dimension;
        if (eventDimension == null || !eventDimension.equals(world.getRegistryKey().getValue())) {
            return ApplyResult.rejected(SubstrateEventValidator.Result.reject(
                SubstrateEventValidator.RejectReason.DIMENSION_MISMATCH,
                "event dimension does not match the target world"));
        }

        ChunkTensionData data = ChunkTensionData.getServerState(world);

        // Source registration and rate-limit check (enforced when registry is in enforcement mode).
        if (!SubstrateSourceRegistry.tryAccept(
                event.sourceId.toString(), event.chunk.x, event.chunk.z, world.getTime())) {
            return ApplyResult.rejected(SubstrateEventValidator.Result.reject(
                SubstrateEventValidator.RejectReason.UNREGISTERED_SOURCE,
                "source not registered or rate limit exceeded: " + event.sourceId));
        }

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
            UTDEventProvider.emit(UTDEvent.substratDisturbed(
                world.getRegistryKey().getValue().toString(),
                world.getTime(),
                event.chunk.x, event.chunk.z,
                event.disturbanceMagnitude));
        }
        long ledgerId = -1L;
        if (event.skeletonContribution != null) {
            var accepted = data.getSkeletonContributionLedger().accept(
                event.skeletonContribution, event.gameTime);
            if (accepted != null) ledgerId = accepted.ledgerId();
        }
        return ApplyResult.ok(ledgerId);
    }
}
