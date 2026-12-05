package com.utdmod.ecology;

import net.minecraft.nbt.NbtCompound;

/**
 * Persistent progression variables for one ecological unit (a region today, a chunk-level unit in
 * the spatial layer). All values are validated and clamped on write, so no caller can place the
 * state outside its documented range and no corrupt save can do so on load.
 *
 * <p>Field roles (kept deliberately non-redundant):
 * <ul>
 *   <li>{@code degradationProgress} — accumulated degradation severity index, {@code [0, 4]}. The
 *       primary driver of the degradation ladder.</li>
 *   <li>{@code recoveryProgress} — accumulated recovery index, {@code [0, 4]}. The primary driver
 *       of the recovery ladder; reset to 0 whenever recovery is interrupted.</li>
 *   <li>{@code groundDisturbance} — how physically disturbed the ground is, {@code [0, 1]}. Drives
 *       exposed-dirt / coarse-dirt style visible effects.</li>
 *   <li>{@code vegetationCondition} — how much vegetation is present, {@code [0, 1]}; 1 is fully
 *       vegetated, 0 is barren. Drives grass / tall-grass / flower / dead-bush composition.</li>
 *   <li>{@code regenerationPotential} — how readily the unit recovers, {@code [0, 1]}. Modulates
 *       the recovery increment (a trampled, exhausted unit recovers slowly).</li>
 *   <li>{@code ecologicalStability} — resistance to renewed degradation, {@code [0, 1]}. Modulates
 *       the degradation increment (a mature, established unit resists disturbance).</li>
 *   <li>{@code stage} — the derived, hysteresis-smoothed succession stage (see {@link SuccessionModel}).</li>
 *   <li>{@code lastSuccessionUpdate} — server tick of the last succession step.</li>
 * </ul>
 *
 * <p>Migration: {@link #fromNbt(NbtCompound)} treats every field as optional. A record written
 * before succession existed loads as a healthy default, and any out-of-range or non-finite value
 * is clamped rather than trusted.
 */
public final class SuccessionState {

    private SuccessionModel.Stage stage;
    private double degradationProgress;
    private double recoveryProgress;
    private double groundDisturbance;
    private double vegetationCondition;
    private double regenerationPotential;
    private double ecologicalStability;
    /**
     * AWE-2.5 soil development / ecological legacy index, {@code [0,1]}. It integrates organic
     * matter accumulation and is reduced by severe disturbance, so a previously developed site
     * retains a durable recovery advantage that a genuinely undeveloped site does not have. It is
     * not a timer: it only changes when organic matter is actually present or disturbance occurs.
     */
    private double soilMaturity;
    private long lastDisturbanceTick;
    private long lastSuccessionUpdate;
    /**
     * Disturbance history H in [0,1] following the B recurrence:
     * H_{t+1} = a * (H_t + (1 - H_t) * b), where a = exp(-dt/tau_H), b = 1 - exp(-eta_H * U_event).
     * Tracks cumulative leaky disturbance history, gating recovery eligibility (q = clamp(1 - H/H_q, 0, 1),
     * H_q = 0.30). Resets when H is updated with new event energy. Persisted with the ecology state.
     */
    private double history;
    /**
     * Tick at which H was last updated, used to compute the actual elapsed timestep dt.
     * When dt is available (scheduler supports it), a = exp(-dt/tau_H); otherwise the nominal
     * Δt = 0.8 s is used as the design default.
     */
    private long historyUpdateTick;

    /** A freshly created unit is healthy: no degradation, full vegetation and regeneration. */
    public SuccessionState() {
        this.stage = SuccessionModel.Stage.HEALTHY;
        this.degradationProgress = 0.0;
        this.recoveryProgress = 0.0;
        this.history = 0.0;
        this.historyUpdateTick = 0L;
        this.groundDisturbance = 0.0;
        this.vegetationCondition = 1.0;
        this.regenerationPotential = 1.0;
        this.ecologicalStability = SuccessionModel.DEFAULT_STABILITY;
        this.soilMaturity = 0.0;
        this.lastSuccessionUpdate = 0L;
        this.lastDisturbanceTick = 0L;
    }

    public SuccessionState copy() {
        SuccessionState copy = new SuccessionState();
        copy.stage = this.stage;
        copy.degradationProgress = this.degradationProgress;
        copy.recoveryProgress = this.recoveryProgress;
        copy.history = this.history;
        copy.historyUpdateTick = this.historyUpdateTick;
        copy.groundDisturbance = this.groundDisturbance;
        copy.vegetationCondition = this.vegetationCondition;
        copy.regenerationPotential = this.regenerationPotential;
        copy.ecologicalStability = this.ecologicalStability;
        copy.soilMaturity = this.soilMaturity;
        copy.lastSuccessionUpdate = this.lastSuccessionUpdate;
        copy.lastDisturbanceTick = this.lastDisturbanceTick;
        return copy;
    }

    /** Reset to the healthy default in place. */
    public void reset() {
        this.stage = SuccessionModel.Stage.HEALTHY;
        this.degradationProgress = 0.0;
        this.recoveryProgress = 0.0;
        this.history = 0.0;
        this.historyUpdateTick = 0L;
        this.groundDisturbance = 0.0;
        this.vegetationCondition = 1.0;
        this.regenerationPotential = 1.0;
        this.ecologicalStability = SuccessionModel.DEFAULT_STABILITY;
        this.soilMaturity = 0.0;
        this.lastSuccessionUpdate = 0L;
        this.lastDisturbanceTick = 0L;
    }

    public SuccessionModel.Stage stage() {
        return stage;
    }

    public SuccessionModel.Family family() {
        return stage.family();
    }

    public boolean isDegrading() {
        return stage.isDegradation();
    }

    public boolean isRecovering() {
        return stage.isRecovery();
    }

    public boolean isMature() {
        return stage.isMature();
    }

    public double degradationProgress() {
        return degradationProgress;
    }

    public double recoveryProgress() {
        return recoveryProgress;
    }

    public double groundDisturbance() {
        return groundDisturbance;
    }

    public double vegetationCondition() {
        return vegetationCondition;
    }

    public double regenerationPotential() {
        return regenerationPotential;
    }

    public double ecologicalStability() {
        return ecologicalStability;
    }

    /** AWE-2.5 soil development / ecological legacy index, {@code [0,1]}. */
    public double soilMaturity() {
        return soilMaturity;
    }

    public long lastSuccessionUpdate() {
        return lastSuccessionUpdate;
    }

    /** Null-safe: a null stage falls back to HEALTHY rather than leaving the state unusable. */
    public void setStage(SuccessionModel.Stage stage) {
        this.stage = stage == null ? SuccessionModel.Stage.HEALTHY : stage;
    }

    public void setDegradationProgress(double value) {
        this.degradationProgress = SuccessionModel.clamp(value, 0.0, SuccessionModel.MAX_PROGRESS);
    }

    public void setRecoveryProgress(double value) {
        this.recoveryProgress = SuccessionModel.clamp(value, 0.0, SuccessionModel.MAX_PROGRESS);
    }

    public void setGroundDisturbance(double value) {
        this.groundDisturbance = SuccessionModel.clamp(value, 0.0, 1.0);
    }

    public void setVegetationCondition(double value) {
        this.vegetationCondition = SuccessionModel.clamp(value, 0.0, 1.0);
    }

    public void setRegenerationPotential(double value) {
        this.regenerationPotential = SuccessionModel.clamp(value, 0.0, 1.0);
    }

    public void setEcologicalStability(double value) {
        this.ecologicalStability = SuccessionModel.clamp(value, 0.0, 1.0);
    }

    public void setSoilMaturity(double value) {
        this.soilMaturity = SuccessionModel.clamp(value, 0.0, 1.0);
    }

    public void setLastSuccessionUpdate(long tick) {
        this.lastSuccessionUpdate = Math.max(0L, tick);
    }

    /** Tick of the most recent active disturbance, or {@code 0} when none was recorded. */
    public long lastDisturbanceTick() {
        return lastDisturbanceTick;
    }

    /** Record the tick at which active disturbance was applied. Never moves backwards. */
    public void setLastDisturbanceTick(long tick) {
        this.lastDisturbanceTick = Math.max(this.lastDisturbanceTick, Math.max(0L, tick));
    }

    /** Disturbance history H in [0,1] following the B recurrence. */
    public double history() {
        return history;
    }

    /** Set disturbance history H, clamped to [0,1]. */
    public void setHistory(double value) {
        this.history = SuccessionModel.clamp(value, 0.0, 1.0);
    }

    /** Tick at which H was last updated, used to compute the elapsed timestep dt. */
    public long historyUpdateTick() {
        return historyUpdateTick;
    }

    /** Set the tick at which H was last updated. */
    public void setHistoryUpdateTick(long tick) {
        this.historyUpdateTick = Math.max(0L, tick);
    }

    // ---------------------------------------------------------------------------------------------
    // Persistence.
    // ---------------------------------------------------------------------------------------------

    private static final String KEY_STAGE = "stage";
    private static final String KEY_DEGRADATION = "degrade";
    private static final String KEY_RECOVERY = "recover";
    private static final String KEY_GROUND = "ground";
    private static final String KEY_VEGETATION = "veg";
    private static final String KEY_REGENERATION = "regen";
    private static final String KEY_STABILITY = "stability";
    private static final String KEY_SOIL = "soil";
    private static final String KEY_UPDATED = "updated";
    private static final String KEY_HISTORY = "history";
    private static final String KEY_HISTORY_TICK = "historyTick";
    private static final String KEY_LAST_DISTURBANCE = "lastDisturbance";

    /**
     * Serialise the progression variables. Bounded and small: eight scalar fields, no lists. A
     * default healthy state still emits its stage so a reader can distinguish "present but
     * healthy" from "absent (pre-succession record)".
     */
    public NbtCompound toNbt() {
        NbtCompound nbt = new NbtCompound();
        nbt.putString(KEY_STAGE, stage.name());
        nbt.putDouble(KEY_DEGRADATION, degradationProgress);
        nbt.putDouble(KEY_RECOVERY, recoveryProgress);
        nbt.putDouble(KEY_GROUND, groundDisturbance);
        nbt.putDouble(KEY_VEGETATION, vegetationCondition);
        nbt.putDouble(KEY_REGENERATION, regenerationPotential);
        nbt.putDouble(KEY_STABILITY, ecologicalStability);
        nbt.putDouble(KEY_SOIL, soilMaturity);
        nbt.putLong(KEY_UPDATED, lastSuccessionUpdate);
        nbt.putLong(KEY_LAST_DISTURBANCE, lastDisturbanceTick);
        nbt.putDouble(KEY_HISTORY, history);
        nbt.putLong(KEY_HISTORY_TICK, historyUpdateTick);
        return nbt;
    }

    /**
     * Read progression variables, treating every field as optional and clamping every value. An
     * empty or absent compound yields a healthy default, which is the correct migration for a
     * record written before succession existed.
     */
    public static SuccessionState fromNbt(NbtCompound nbt) {
        SuccessionState state = new SuccessionState();
        if (nbt == null) {
            return state;
        }
        if (nbt.contains(KEY_DEGRADATION)) {
            state.setDegradationProgress(nbt.getDouble(KEY_DEGRADATION));
        }
        if (nbt.contains(KEY_RECOVERY)) {
            state.setRecoveryProgress(nbt.getDouble(KEY_RECOVERY));
        }
        if (nbt.contains(KEY_GROUND)) {
            state.setGroundDisturbance(nbt.getDouble(KEY_GROUND));
        }
        if (nbt.contains(KEY_VEGETATION)) {
            state.setVegetationCondition(nbt.getDouble(KEY_VEGETATION));
        }
        if (nbt.contains(KEY_REGENERATION)) {
            state.setRegenerationPotential(nbt.getDouble(KEY_REGENERATION));
        }
        if (nbt.contains(KEY_STABILITY)) {
            state.setEcologicalStability(nbt.getDouble(KEY_STABILITY));
        }
        if (nbt.contains(KEY_SOIL)) {
            state.setSoilMaturity(nbt.getDouble(KEY_SOIL));
        }
        if (nbt.contains(KEY_UPDATED)) {
            state.setLastSuccessionUpdate(nbt.getLong(KEY_UPDATED));
        }
        if (nbt.contains(KEY_LAST_DISTURBANCE)) {
            state.setLastDisturbanceTick(nbt.getLong(KEY_LAST_DISTURBANCE));
        }
        if (nbt.contains(KEY_HISTORY)) {
            state.history = nbt.getDouble(KEY_HISTORY);
        }
        if (nbt.contains(KEY_HISTORY_TICK)) {
            state.historyUpdateTick = nbt.getLong(KEY_HISTORY_TICK);
        }
        if (nbt.contains(KEY_STAGE)) {
            String name = nbt.getString(KEY_STAGE);
            SuccessionModel.Stage parsed = null;
            try {
                parsed = SuccessionModel.Stage.valueOf(name);
            } catch (IllegalArgumentException ignored) {
                // Unknown stage name (e.g. a newer schema). Fall through to derivation.
            }
            if (parsed != null) {
                state.stage = parsed;
            } else {
                state.stage = deriveStage(state);
            }
        } else {
            state.stage = deriveStage(state);
        }
        return state;
    }

    /** Derive a stage from the progress variables when the stored stage is missing or unknown. */
    private static SuccessionModel.Stage deriveStage(SuccessionState state) {
        if (state.recoveryProgress > 0.0) {
            return SuccessionModel.recoveryStageFor(state.recoveryProgress);
        }
        return SuccessionModel.degradationStageFor(state.degradationProgress);
    }

    @Override
    public String toString() {
        return "SuccessionState{" + stage
            + ", degrade=" + degradationProgress
            + ", recover=" + recoveryProgress
            + ", ground=" + groundDisturbance
            + ", veg=" + vegetationCondition
            + ", regen=" + regenerationPotential
            + ", stability=" + ecologicalStability
            + ", soil=" + soilMaturity
            + ", lastDisturbance=" + lastDisturbanceTick
            + '}';
    }
}
