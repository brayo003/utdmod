package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentalState;
import net.minecraft.nbt.NbtCompound;

/**
 * Chunk-level ecological state: the local unit the spatial-ecology workstream (spec PART IV C1)
 * introduces so one region can contain several different ecological conditions instead of a single
 * region-wide condition.
 *
 * <p>It deliberately reuses {@link SuccessionState} for the progression variables (stage,
 * degradation, recovery, ground disturbance, vegetation, regeneration, timestamp) rather than
 * duplicating the succession model. What it adds over a bare {@link SuccessionState} is the
 * <em>local</em> bookkeeping the spatial layer needs and the region layer does not:
 * <ul>
 *   <li>{@code localDisturbance} — recent disturbance energy attributed to this specific chunk,
 *       accumulated when an event is observed in the chunk and decayed on every local step. This
 *       is a single bounded accumulator, not a copy of the six regional counters (spec C1: "do not
 *       duplicate all RegionHistory counters into every local unit"). It is the decaying
 *       <em>historical memory</em> of disturbance and is deliberately <b>not</b> the active
 *       disturbance energy fed to the succession ladder.</li>
 *   <li>{@code freshDisturbance} — the <em>active</em> portion of the accumulator: disturbance
 *       energy observed since the unit's last local step. It is consumed (read and reset to zero)
 *       at the local succession update boundary, so only genuinely active disturbance — never
 *       decaying memory — drives the ladder. Its magnitude matches the per-event contribution that
 *       {@code localDisturbance} accumulates, because every observed event feeds both.</li>
 *   <li>{@code dominantType} — the type of the most significant recent local disturbance, used to
 *       select the local surface treatment so different disturbances leave distinguishable marks
 *       (spec PART III B1) <em>locally</em>, not just region-wide.</li>
 *   <li>{@code lastUpdateTick} — when this unit was last stepped, so a persisted unit can resume
 *       progression rather than restarting (spec B11 "progression timestamps").</li>
 * </ul>
 *
 * <p>The state is keyed by world + chunk position by its owner, so it survives region identity
 * changes (split/merge) — the local condition belongs to the place, not to an ephemeral region id.
 *
 * <p>All values are validated and clamped on write, and {@link #fromNbt} treats every field as
 * optional, so a corrupt or pre-local-ecology save loads as a healthy default rather than
 * propagating bad data.
 */
public final class LocalEcologyState {

    private final SuccessionState succession;
    private final EnvironmentalState environment;
    private double localDisturbance;
    private double freshDisturbance;
    private DisturbanceInterpreter.EventType dominantType;
    private long lastUpdateTick;
    private long environmentLastStepTick;
    /**
     * AWE-6 clock-base marker for {@link #environmentLastStepTick}.
     *
     * <p>{@code 1} means the timestamp is Minecraft world simulation time
     * ({@code ServerWorld.getTime()}), which survives a server restart. A legacy unit written by
     * AWE-2..AWE-5 has no marker: its timestamp came from the session-scoped
     * {@code TensionServerTick} counter, so the two clocks are not comparable. During migration the
     * legacy timestamp is cleared to {@code 0} (never advanced from a guessed interval); the next
     * live step establishes a fresh baseline. New units are written with the marker.
     */
    private static final int TIME_BASE_WORLD = 1;
    private int timeBase;

    /** A freshly created unit is healthy with no accumulated local disturbance and no AWE seed yet. */
    public LocalEcologyState() {
        this.succession = new SuccessionState();
        this.environment = new EnvironmentalState();
        this.localDisturbance = 0.0;
        this.freshDisturbance = 0.0;
        this.dominantType = null;
        this.lastUpdateTick = 0L;
        this.environmentLastStepTick = 0L;
        this.timeBase = TIME_BASE_WORLD;
    }

    /** The reusable progression variables for this local unit. */
    public SuccessionState succession() {
        return succession;
    }

    /**
     * AWE-1 environmental process state for this chunk. It starts uninitialized and is seeded once
     * by {@link com.utdmod.environment.EnvironmentalInitialization#ensureInitialized}. Ownership
     * stays here so it is persisted with the existing local ecological unit rather than in a
     * parallel store.
     */
    public EnvironmentalState environment() {
        return environment;
    }

    /** Recent, undecayed local disturbance energy in {@code [0, MAX_PER_STEP]}. */
    public double localDisturbance() {
        return localDisturbance;
    }

    /**
     * Active local disturbance energy observed since the unit's last local step, in
     * {@code [0, MAX_PER_STEP]}. This is the value the local succession step feeds to the ladder;
     * it deliberately excludes the decaying {@link #localDisturbance()} memory.
     */
    public double freshDisturbance() {
        return freshDisturbance;
    }

    /**
     * Read and clear the active disturbance accumulator at the local succession update boundary.
     * The returned value is the disturbance energy observed since the previous consumption (or the
     * previous save); the accumulator is reset to zero so an already-applied event is never applied
     * twice and decaying memory never leaks into the active energy input.
     *
     * @return the active disturbance energy since the last consumption
     */
    public double consumeFreshDisturbance() {
        double consumed = freshDisturbance;
        freshDisturbance = 0.0;
        return consumed;
    }

    /** The most significant recent local disturbance type, or {@code null} if none. */
    public DisturbanceInterpreter.EventType dominantType() {
        return dominantType;
    }

    public long lastUpdateTick() {
        return lastUpdateTick;
    }

    public void setLastUpdateTick(long tick) {
        this.lastUpdateTick = Math.max(0L, tick);
    }

    /** Tick of the last AWE-2 environmental process step for this chunk; {@code 0} = never. */
    public long environmentLastStepTick() {
        return environmentLastStepTick;
    }

    public void setEnvironmentLastStepTick(long tick) {
        this.environmentLastStepTick = Math.max(0L, tick);
    }

    /**
     * True when {@link #environmentLastStepTick()} uses Minecraft world simulation time and can be
     * compared across a server restart. A legacy unit is migrated to this base on load.
     */
    public boolean usesWorldTimeBase() {
        return timeBase >= TIME_BASE_WORLD;
    }

    /**
     * Accumulate one locally observed disturbance event. The energy is clamped to
     * {@link DisturbanceInterpreter#MAX_PER_STEP} so a burst cannot drive the local accumulator
     * without bound. The dominant type keeps the higher-weight type of a burst (a fire dominates a
     * felled tree), which is deterministic and does not depend on event ordering.
     *
     * <p>The same energy feeds both the decaying {@link #localDisturbance()} memory and the
     * {@link #freshDisturbance()} active accumulator: every observed event is active until the next
     * local step consumes it, and also leaves a decaying historical trace. This method is the single
     * entry point for locally observed disturbance, so no event source can reach the memory without
     * also reaching the active accumulator.
     */
    public void addDisturbance(double energy, DisturbanceInterpreter.EventType type) {
        if (energy > 0.0 && !Double.isNaN(energy)) {
            this.localDisturbance = DisturbanceInterpreter.clamp(
                this.localDisturbance + energy, 0.0, DisturbanceInterpreter.MAX_PER_STEP);
            this.freshDisturbance = DisturbanceInterpreter.clamp(
                this.freshDisturbance + energy, 0.0, DisturbanceInterpreter.MAX_PER_STEP);
        }
        if (type != null && energy > 0.0) {
            if (this.dominantType == null || type.weight() >= this.dominantType.weight()) {
                this.dominantType = type;
            }
        }
    }

    /** Decay the recent-disturbance accumulator by {@code factor} in {@code [0, 1]}. */
    public void decayDisturbance(double factor) {
        double f = DisturbanceInterpreter.clamp(factor, 0.0, 1.0);
        this.localDisturbance = DisturbanceInterpreter.clamp(this.localDisturbance * f, 0.0,
            DisturbanceInterpreter.MAX_PER_STEP);
    }

    /** Reset to the healthy default in place, clearing local disturbance memory. */
    public void reset() {
        this.succession.reset();
        this.environment.reset();
        this.localDisturbance = 0.0;
        this.freshDisturbance = 0.0;
        this.dominantType = null;
        this.lastUpdateTick = 0L;
        this.environmentLastStepTick = 0L;
        this.timeBase = TIME_BASE_WORLD;
    }

    public LocalEcologyState copy() {
        LocalEcologyState copy = new LocalEcologyState();
        copy.succession.setStage(this.succession.stage());
        copy.succession.setDegradationProgress(this.succession.degradationProgress());
        copy.succession.setRecoveryProgress(this.succession.recoveryProgress());
        copy.succession.setGroundDisturbance(this.succession.groundDisturbance());
        copy.succession.setVegetationCondition(this.succession.vegetationCondition());
        copy.succession.setRegenerationPotential(this.succession.regenerationPotential());
        copy.succession.setEcologicalStability(this.succession.ecologicalStability());
        copy.succession.setSoilMaturity(this.succession.soilMaturity());
        copy.succession.setLastSuccessionUpdate(this.succession.lastSuccessionUpdate());
        // SuccessionState is the canonical model for this field (it drives recovery qualification
        // and is serialized as "lastDisturbance"); a copy must never silently drop it.
        copy.succession.setLastDisturbanceTick(this.succession.lastDisturbanceTick());
        copy.environment.apply(this.environment);
        copy.localDisturbance = this.localDisturbance;
        copy.freshDisturbance = this.freshDisturbance;
        copy.dominantType = this.dominantType;
        copy.lastUpdateTick = this.lastUpdateTick;
        copy.environmentLastStepTick = this.environmentLastStepTick;
        copy.timeBase = this.timeBase;
        return copy;
    }

    // ---------------------------------------------------------------------------------------------
    // Persistence.
    // ---------------------------------------------------------------------------------------------

    private static final String KEY_SUCCESSION = "s";
    private static final String KEY_DISTURBANCE = "dist";
    private static final String KEY_FRESH_DISTURBANCE = "fresh";
    private static final String KEY_TYPE = "type";
    private static final String KEY_TICK = "tick";
    private static final String KEY_ENVIRONMENT = "env";
    private static final String KEY_ENVIRONMENT_TICK = "envtick";
    private static final String KEY_TIME_BASE = "tbase";

    /** Serialise the local unit. Small and bounded: two nested compounds plus six scalars. */
    public NbtCompound toNbt() {
        NbtCompound nbt = new NbtCompound();
        nbt.put(KEY_SUCCESSION, succession.toNbt());
        nbt.put(KEY_ENVIRONMENT, environment.toNbt());
        nbt.putDouble(KEY_DISTURBANCE, localDisturbance);
        nbt.putDouble(KEY_FRESH_DISTURBANCE, freshDisturbance);
        nbt.putString(KEY_TYPE, dominantType == null ? "" : dominantType.label());
        nbt.putLong(KEY_TICK, lastUpdateTick);
        nbt.putLong(KEY_ENVIRONMENT_TICK, environmentLastStepTick);
        nbt.putInt(KEY_TIME_BASE, TIME_BASE_WORLD);
        return nbt;
    }

    /**
     * Read a local unit, treating every field as optional and clamping every value. An empty or
     * absent compound yields a healthy default, which is the correct migration for a save written
     * before local ecological state existed.
     */
    public static LocalEcologyState fromNbt(NbtCompound nbt) {
        LocalEcologyState state = new LocalEcologyState();
        if (nbt == null) {
            return state;
        }
        boolean worldTimeBase = nbt.contains(KEY_TIME_BASE,
            net.minecraft.nbt.NbtElement.INT_TYPE)
            && nbt.getInt(KEY_TIME_BASE) >= TIME_BASE_WORLD;
        if (nbt.contains(KEY_SUCCESSION, net.minecraft.nbt.NbtElement.COMPOUND_TYPE)) {
            SuccessionState loaded = SuccessionState.fromNbt(nbt.getCompound(KEY_SUCCESSION));
            state.succession.setStage(loaded.stage());
            state.succession.setDegradationProgress(loaded.degradationProgress());
            state.succession.setRecoveryProgress(loaded.recoveryProgress());
            state.succession.setGroundDisturbance(loaded.groundDisturbance());
            state.succession.setVegetationCondition(loaded.vegetationCondition());
            state.succession.setRegenerationPotential(loaded.regenerationPotential());
            state.succession.setEcologicalStability(loaded.ecologicalStability());
            state.succession.setSoilMaturity(loaded.soilMaturity());
            state.succession.setLastSuccessionUpdate(loaded.lastSuccessionUpdate());
            // Symmetric with copy(): the canonical SuccessionState field survives the round trip.
            state.succession.setLastDisturbanceTick(loaded.lastDisturbanceTick());
        }
        if (nbt.contains(KEY_DISTURBANCE)) {
            state.localDisturbance = DisturbanceInterpreter.clamp(
                nbt.getDouble(KEY_DISTURBANCE), 0.0, DisturbanceInterpreter.MAX_PER_STEP);
        }
        // Backward-compatible migration: a save written before the active-disturbance accumulator
        // existed has no "fresh" key. Absent activity must initialise to zero (never fabricate
        // pending disturbance from the decaying memory value).
        if (nbt.contains(KEY_FRESH_DISTURBANCE)) {
            state.freshDisturbance = DisturbanceInterpreter.clamp(
                nbt.getDouble(KEY_FRESH_DISTURBANCE), 0.0, DisturbanceInterpreter.MAX_PER_STEP);
        }
        if (nbt.contains(KEY_ENVIRONMENT, net.minecraft.nbt.NbtElement.COMPOUND_TYPE)) {
            state.environment.apply(EnvironmentalState.fromNbt(nbt.getCompound(KEY_ENVIRONMENT)));
        }
        if (nbt.contains(KEY_TYPE)) {
            state.dominantType = parseType(nbt.getString(KEY_TYPE));
        }
        if (nbt.contains(KEY_TICK)) {
            state.setLastUpdateTick(nbt.getLong(KEY_TICK));
        }
        if (worldTimeBase && nbt.contains(KEY_ENVIRONMENT_TICK)) {
            state.setEnvironmentLastStepTick(nbt.getLong(KEY_ENVIRONMENT_TICK));
        } else if (!worldTimeBase) {
            // AWE-6 migration: a pre-AWE-6 timestamp came from the session-scoped tick counter and
            // is not comparable with world simulation time. Clearing it establishes a new baseline
            // on the next live step instead of fabricating a dormant interval from two clocks.
            state.setEnvironmentLastStepTick(0L);
        }
        state.timeBase = TIME_BASE_WORLD;
        return state;
    }

    private static DisturbanceInterpreter.EventType parseType(String label) {
        if (label == null || label.isEmpty()) {
            return null;
        }
        for (DisturbanceInterpreter.EventType type : DisturbanceInterpreter.EventType.values()) {
            if (type.label().equals(label)) {
                return type;
            }
        }
        return null;
    }

    @Override
    public String toString() {
        return "LocalEcologyState{" + succession
            + ", localDisturbance=" + localDisturbance
            + ", freshDisturbance=" + freshDisturbance
            + ", type=" + (dominantType == null ? "none" : dominantType.label())
            + ", tick=" + lastUpdateTick
            + '}';
    }
}
