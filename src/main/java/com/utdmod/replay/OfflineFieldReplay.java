package com.utdmod.replay;

import com.utdmod.tension.AspectType;
import com.utdmod.tension.ModalParams;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.RegionalBaseline;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.SubstrateTransport;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Headless Euler replay of semantic events into {@link SubstrateState} (+ optional modal).
 * Does not require Minecraft networking or chunk force-loading.
 *
 * <p><b>Modes</b> (explicit — do not label partial modes as live-world parity):
 * <ul>
 *   <li>{@link Mode#SINGLE_CELL} — local equations only; zero stencil/transport (default).</li>
 *   <li>{@link Mode#SPATIAL_MOORE} — multi-cell grid using production transport, absolute
 *       throughput, spatial stencil, and Moore regional baseline.</li>
 * </ul>
 *
 * <p><b>Timing</b>: {@link Config#integrationEveryNTicks} defaults to 5 to match live
 * {@code TensionServerTick} cadence. Each integration uses
 * {@link ParameterSet#INTEGRATION_DT_SECONDS} (=0.25s). Replay "tick" is a logical index
 * (fixture step), not a wall-clock second and not automatically a Minecraft tick.
 *
 * <p><b>Event accounting policy</b>:
 * <ul>
 *   <li>Negative ticks → rejected (do not stall later events).</li>
 *   <li>Non-finite magnitude → rejected.</li>
 *   <li>Ticks {@code > totalTicks} → excluded_beyond_horizon.</li>
 *   <li>Spatial events outside the configured grid → rejected_out_of_grid.</li>
 *   <li>Duplicate ticks → all processed in deterministic sort order.</li>
 *   <li>Out-of-order input → sorted before processing.</li>
 * </ul>
 * {@link Result} reports input / processed / rejected / excluded counts. Success of the
 * numerical run does not imply every input event was applied.
 *
 * <p>Still <em>not</em> represented: world lifecycle, actuators, mining-rate decay coupling,
 * Minecraft event scheduling, unload/reload, multiplayer.
 */
public final class OfflineFieldReplay {

    public enum Mode {
        SINGLE_CELL,
        SPATIAL_MOORE
    }

    public static final class Config {
        public final Mode mode;
        public final boolean enableModal;
        public final int snapshotEvery;
        /** Live production integrates every 5 server ticks. */
        public final int integrationEveryNTicks;
        public final ParameterSet parameters;
        /** Grid half-extent for SPATIAL_MOORE (cells from -R..R in x and z). */
        public final int spatialRadius;

        public Config(Mode mode, boolean enableModal, int snapshotEvery,
                      int integrationEveryNTicks, ParameterSet parameters, int spatialRadius) {
            this.mode = mode == null ? Mode.SINGLE_CELL : mode;
            this.enableModal = enableModal;
            this.snapshotEvery = Math.max(0, snapshotEvery);
            this.integrationEveryNTicks = Math.max(1, integrationEveryNTicks);
            this.parameters = parameters == null ? new ParameterSet() : parameters;
            this.spatialRadius = Math.max(0, spatialRadius);
        }

        public static Config singleCell(boolean enableModal, int snapshotEvery) {
            return new Config(Mode.SINGLE_CELL, enableModal, snapshotEvery, 1,
                new ParameterSet(), 0);
        }

        /** Production-like cadence: integrate every 5 logical ticks. */
        public static Config singleCellLiveCadence(boolean enableModal, int snapshotEvery) {
            return new Config(Mode.SINGLE_CELL, enableModal, snapshotEvery, 5,
                new ParameterSet(), 0);
        }

        public static Config spatialMoore(boolean enableModal, int snapshotEvery, int radius) {
            return new Config(Mode.SPATIAL_MOORE, enableModal, snapshotEvery, 5,
                new ParameterSet(), radius);
        }
    }

    public static final class Result {
        public final List<SemanticFieldSnapshot> trajectory;
        public final SubstrateState finalState;
        public final ModalState finalModal;
        public final Mode mode;
        public final int integrationEveryNTicks;
        public final double integrationDtSeconds;
        public final Map<ChunkPos, SubstrateState> finalGrid;
        public final List<SemanticReplayEvent> appliedEvents;
        public final int inputEventCount;
        public final int processedEventCount;
        public final int rejectedEventCount;
        public final int excludedBeyondHorizonCount;
        public final List<String> rejectionReasons;

        Result(List<SemanticFieldSnapshot> trajectory, SubstrateState finalState, ModalState finalModal,
               Mode mode, int integrationEveryNTicks, Map<ChunkPos, SubstrateState> finalGrid,
               List<SemanticReplayEvent> appliedEvents,
               int inputEventCount, int processedEventCount, int rejectedEventCount,
               int excludedBeyondHorizonCount, List<String> rejectionReasons) {
            this.trajectory = List.copyOf(trajectory);
            this.finalState = finalState;
            this.finalModal = finalModal;
            this.mode = mode;
            this.integrationEveryNTicks = integrationEveryNTicks;
            this.integrationDtSeconds = ParameterSet.INTEGRATION_DT_SECONDS;
            this.finalGrid = finalGrid == null ? Map.of() : Map.copyOf(finalGrid);
            this.appliedEvents = List.copyOf(appliedEvents);
            this.inputEventCount = inputEventCount;
            this.processedEventCount = processedEventCount;
            this.rejectedEventCount = rejectedEventCount;
            this.excludedBeyondHorizonCount = excludedBeyondHorizonCount;
            this.rejectionReasons = List.copyOf(rejectionReasons);
        }

        /** True when every input event was processed, rejected, or intentionally excluded. */
        public boolean allEventsAccountedFor() {
            return inputEventCount == processedEventCount + rejectedEventCount + excludedBeyondHorizonCount;
        }
    }

    private OfflineFieldReplay() {}

    /**
     * Backward-compatible single-cell replay: one Euler step per logical tick
     * (historical Stage D behaviour — not live 5-tick cadence).
     */
    public static Result run(List<SemanticReplayEvent> events, long totalTicks,
                             int snapshotEvery, boolean enableModal) {
        return run(events, totalTicks, Config.singleCell(enableModal, snapshotEvery));
    }

    public static Result run(List<SemanticReplayEvent> events, long totalTicks, Config config) {
        if (config.mode == Mode.SPATIAL_MOORE) {
            return runSpatial(events, totalTicks, config);
        }
        return runSingleCell(events, totalTicks, config);
    }

    private static final class EventPartition {
        final List<SemanticReplayEvent> schedulable = new ArrayList<>();
        final List<String> rejectionReasons = new ArrayList<>();
        int rejected;
        int excludedBeyondHorizon;
        int inputCount;
    }

    private static EventPartition partitionEvents(List<SemanticReplayEvent> events, long end) {
        EventPartition p = new EventPartition();
        List<SemanticReplayEvent> raw = events == null ? List.of() : events;
        p.inputCount = raw.size();
        for (SemanticReplayEvent ev : raw) {
            if (ev == null) {
                p.rejected++;
                p.rejectionReasons.add("null_event");
                continue;
            }
            if (ev.tick < 0) {
                p.rejected++;
                p.rejectionReasons.add("negative_tick:" + ev.tick);
                continue;
            }
            if (!Double.isFinite(ev.disturbanceMagnitude)) {
                p.rejected++;
                p.rejectionReasons.add("non_finite_magnitude@" + ev.tick);
                continue;
            }
            if (ev.tick > end) {
                p.excludedBeyondHorizon++;
                p.rejectionReasons.add("beyond_horizon:" + ev.tick);
                continue;
            }
            p.schedulable.add(ev);
        }
        p.schedulable.sort(Comparator
            .comparingLong((SemanticReplayEvent e) -> e.tick)
            .thenComparingInt(e -> e.chunkX)
            .thenComparingInt(e -> e.chunkZ)
            .thenComparing(e -> e.eventType)
            .thenComparing(e -> e.sourceId));
        return p;
    }

    private static Result runSingleCell(List<SemanticReplayEvent> events, long totalTicks, Config config) {
        ParameterSet params = config.parameters;
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        ModalState modal = new ModalState();
        ModalParams modalParams = new ModalParams();

        long end = Math.max(0L, totalTicks);
        EventPartition part = partitionEvents(events, end);
        List<SemanticReplayEvent> sorted = part.schedulable;

        List<SemanticReplayEvent> applied = new ArrayList<>();
        List<SemanticFieldSnapshot> trajectory = new ArrayList<>();
        int eventIdx = 0;
        double pendingImpulse = 0.0;

        for (long tick = 0; tick <= end; tick++) {
            while (eventIdx < sorted.size() && sorted.get(eventIdx).tick == tick) {
                SemanticReplayEvent ev = sorted.get(eventIdx++);
                pendingImpulse += Math.max(0.0, ev.disturbanceMagnitude);
                applied.add(ev);
                SemanticTelemetry.recordPerturbation(ev);
                if (config.enableModal) {
                    for (var entry : ev.aspectInputs.entrySet()) {
                        AspectType aspect = entry.getKey();
                        Double v = entry.getValue();
                        if (aspect != null && v != null && Double.isFinite(v) && v > 0.0) {
                            modal.addInput(aspect, v);
                        }
                    }
                }
            }

            boolean integrate = (tick % config.integrationEveryNTicks == 0) || tick == end;
            if (integrate) {
                double aspectExposure = config.enableModal ? modal.meanExposure() : 0.0;
                double impulse = pendingImpulse;
                pendingImpulse = 0.0;
                state.applyUnifiedFieldStep(impulse, 0.0, 0.0,
                    RegionalBaseline.persistentContribution(state),
                    aspectExposure, stencil, params);
                if (config.enableModal) {
                    modal.integrateStep(modalParams);
                }
            }

            boolean snap = config.snapshotEvery > 0 && (tick % config.snapshotEvery == 0 || tick == end);
            if (snap) {
                SemanticFieldSnapshot shot = SemanticFieldSnapshot.from(
                    tick, 0, 0, state, config.enableModal ? modal : null,
                    SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL);
                trajectory.add(shot);
                SemanticTelemetry.recordFieldSnapshot(shot);
            }
        }

        // Any leftover schedulable events would indicate a loop bug; treat as rejected.
        while (eventIdx < sorted.size()) {
            part.rejected++;
            part.rejectionReasons.add("unconsumed_schedulable@" + sorted.get(eventIdx).tick);
            eventIdx++;
        }

        Map<ChunkPos, SubstrateState> grid = new LinkedHashMap<>();
        grid.put(new ChunkPos(0, 0), state);
        return new Result(trajectory, state, modal, Mode.SINGLE_CELL,
            config.integrationEveryNTicks, grid, applied,
            part.inputCount, applied.size(), part.rejected, part.excludedBeyondHorizon,
            part.rejectionReasons);
    }

    private static Result runSpatial(List<SemanticReplayEvent> events, long totalTicks, Config config) {
        ParameterSet params = config.parameters;
        int R = config.spatialRadius;
        Map<ChunkPos, SubstrateState> states = new HashMap<>();
        Map<ChunkPos, ModalState> modals = new HashMap<>();
        Map<ChunkPos, Double> pending = new HashMap<>();

        for (int x = -R; x <= R; x++) {
            for (int z = -R; z <= R; z++) {
                ChunkPos p = new ChunkPos(x, z);
                states.put(p, new SubstrateState());
                modals.put(p, new ModalState());
            }
        }

        long end = Math.max(0L, totalTicks);
        EventPartition part = partitionEvents(events, end);
        List<SemanticReplayEvent> sorted = part.schedulable;

        List<SemanticReplayEvent> applied = new ArrayList<>();
        List<SemanticFieldSnapshot> trajectory = new ArrayList<>();
        ModalParams modalParams = new ModalParams();
        int eventIdx = 0;

        for (long tick = 0; tick <= end; tick++) {
            while (eventIdx < sorted.size() && sorted.get(eventIdx).tick == tick) {
                SemanticReplayEvent ev = sorted.get(eventIdx++);
                ChunkPos cp = new ChunkPos(ev.chunkX, ev.chunkZ);
                if (!states.containsKey(cp)) {
                    part.rejected++;
                    part.rejectionReasons.add("out_of_grid:" + ev.chunkX + "," + ev.chunkZ + "@" + ev.tick);
                    continue;
                }
                pending.merge(cp, Math.max(0.0, ev.disturbanceMagnitude), Double::sum);
                applied.add(ev);
                SemanticTelemetry.recordPerturbation(ev);
                if (config.enableModal) {
                    ModalState modal = modals.get(cp);
                    for (var entry : ev.aspectInputs.entrySet()) {
                        AspectType aspect = entry.getKey();
                        Double v = entry.getValue();
                        if (aspect != null && v != null && Double.isFinite(v) && v > 0.0) {
                            modal.addInput(aspect, v);
                        }
                    }
                }
            }

            boolean integrate = (tick % config.integrationEveryNTicks == 0) || tick == end;
            if (integrate) {
                Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
                for (var e : states.entrySet()) {
                    snapshot.put(e.getKey(), e.getValue().snapshotCopy());
                }
                Map<ChunkPos, SubstrateState> next = new HashMap<>();
                for (ChunkPos pos : states.keySet()) {
                    SubstrateState current = snapshot.get(pos);
                    SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, current, snapshot);
                    double incoming = SubstrateTransport.computeIncoming(pos, current, params, snapshot);
                    double absFlow = SubstrateTransport.computeAbsoluteThroughput(pos, current, params, snapshot);
                    RegionalBaseline.AspectHistoryLookup aspectLookup = samplePos -> {
                        ModalState m = modals.get(samplePos);
                        return m == null ? 0.0 : m.meanExposure();
                    };
                    double regional = RegionalBaseline.mooreNeighborhoodTarget(
                        pos, current, snapshot::get, aspectLookup,
                        params.baselineAspectHistoryWeight, params.baselineRegionRadius);
                    double aspectExposure = config.enableModal ? modals.get(pos).meanExposure() : 0.0;
                    double impulse = pending.getOrDefault(pos, 0.0);
                    pending.put(pos, 0.0);
                    next.put(pos, current.integrateCopy(
                        impulse, incoming, absFlow, regional, aspectExposure, stencil, params));
                }
                states.putAll(next);
                if (config.enableModal) {
                    for (ModalState m : modals.values()) {
                        m.integrateStep(modalParams);
                    }
                }
            }

            boolean snap = config.snapshotEvery > 0 && (tick % config.snapshotEvery == 0 || tick == end);
            if (snap) {
                ChunkPos origin = new ChunkPos(0, 0);
                SemanticFieldSnapshot shot = SemanticFieldSnapshot.from(
                    tick, 0, 0, states.get(origin),
                    config.enableModal ? modals.get(origin) : null,
                    SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL);
                trajectory.add(shot);
                SemanticTelemetry.recordFieldSnapshot(shot);
            }
        }

        while (eventIdx < sorted.size()) {
            part.rejected++;
            part.rejectionReasons.add("unconsumed_schedulable@" + sorted.get(eventIdx).tick);
            eventIdx++;
        }

        ChunkPos origin = new ChunkPos(0, 0);
        return new Result(trajectory, states.get(origin), modals.get(origin), Mode.SPATIAL_MOORE,
            config.integrationEveryNTicks, states, applied,
            part.inputCount, applied.size(), part.rejected, part.excludedBeyondHorizon,
            part.rejectionReasons);
    }
}
