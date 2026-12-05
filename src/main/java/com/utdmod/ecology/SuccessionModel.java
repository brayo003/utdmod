package com.utdmod.ecology;

import org.joml.Vector3d;

/**
 * Progressive ecological succession model: the pure (world-free, block-free) decision layer that
 * turns accumulated disturbance and recovery support into a measurable succession stage.
 *
 * <p>This class deliberately does <em>not</em> replace {@link EcologyPolicy}. The existing policy
 * remains the coarse "broad ecological condition" (GROWING / STRAINED / FRACTURED / ANCIENT /
 * RECOVERY). The succession model adds the finer distinction the specification requires between:
 * <ol>
 *   <li>broad ecological condition — {@link EcologyPolicy};</li>
 *   <li>local ecological succession stage — {@link Stage} (this class);</li>
 *   <li>accumulated disturbance — {@link SuccessionState#groundDisturbance()};</li>
 *   <li>recovery progress — {@link SuccessionState#recoveryProgress()};</li>
 *   <li>visible environmental composition — derived from {@link Stage} at mutation time.</li>
 * </ol>
 *
 * <h2>Two ladders, one mature condition</h2>
 * Degradation runs HEALTHY → EARLY_DISTURBANCE → DEGRADED → SEVERELY_DEGRADED → FRACTURED.
 * Recovery runs EARLY_RECOVERY → DEVELOPING_RECOVERY → ESTABLISHED_RECOVERY → MATURE_RECOVERY.
 * {@link Stage#ANCIENT} is a distinct, mature, stable condition that is <em>not</em> part of either
 * ladder: it is never entered by disturbance and never left by progression (see {@link #markMature}).
 *
 * <h2>No forced staging</h2>
 * Because disturbance is applied as a continuous increment, a region is <em>not</em> forced through
 * every intermediate stage: a large increment can lift the severity index past several bands at
 * once, while a small increment moves a fraction of a band. Disturbance intensity and duration
 * therefore produce genuinely different progression speeds and outcomes.
 *
 * <h2>Determinism</h2>
 * Every transition is a pure function of the previous state and the supplied inputs. There is no
 * randomness: the same state and inputs always produce the same next state.
 *
 * <h2>H recurrence (Decision B)</h2>
 * Disturbance history H follows the inject-then-decay recurrence:
 * H_{t+1} = a * (H_t + (1 - H_t) * b), where a = exp(-dt/tau_H), b = 1 - exp(-eta_H * U_event).
 * tau_H = 90 s, eta_H = 1.5, H ∈ [0,1]. The step's disturbance energy U_event is the accepted
 * disturbance energy for the step. Event ordering: inject at step boundary, then apply full-step
 * decay. Multiple events in one step are combined b_combined = 1 - exp(-eta_H * Σ U_i) before the
 * single decay application. H gates the recovery gate q = clamp(1 - H/H_q, 0, 1), H_q = 0.30.
 * H is persisted with the ecology state and survives save/load, chunk unload/reload, restart, and
 * copy. The actual elapsed timestep dt should be used where the scheduler supports it; the nominal
 * design default is Δt = 0.8 s.
 *
 * <h2>Calibration status</h2>
 * The rates below are <em>provisional</em>. The specification requires controlled runtime
 * measurement before final calibration, which belongs to the explicitly deferred gameplay
 * campaign. They are documented here so the values are auditable and testable, not asserted as
 * final gameplay values.
 */
public final class SuccessionModel {
    private SuccessionModel() {}

    /** Progression family. {@code MATURE} is a stable condition outside both ladders. */
    public enum Family {
        DEGRADATION,
        RECOVERY,
        MATURE
    }

    /**
     * Unified succession stage.
     *
     * <p>{@link #index()} is the ladder index within the family: degradation severity 0..4
     * (HEALTHY = 0), recovery index 1..4. ANCIENT carries index 0 because it is not ordered
     * against the ladders.
     */
    public enum Stage {
        HEALTHY(Family.DEGRADATION, 0),
        EARLY_DISTURBANCE(Family.DEGRADATION, 1),
        DEGRADED(Family.DEGRADATION, 2),
        SEVERELY_DEGRADED(Family.DEGRADATION, 3),
        FRACTURED(Family.DEGRADATION, 4),
        EARLY_RECOVERY(Family.RECOVERY, 1),
        DEVELOPING_RECOVERY(Family.RECOVERY, 2),
        ESTABLISHED_RECOVERY(Family.RECOVERY, 3),
        MATURE_RECOVERY(Family.RECOVERY, 4),
        ANCIENT(Family.MATURE, 0);

        private final Family family;
        private final int index;

        Stage(Family family, int index) {
            this.family = family;
            this.index = index;
        }

        public Family family() {
            return family;
        }

        /** Ladder index within the family (degradation 0..4, recovery 1..4, ANCIENT 0). */
        public int index() {
            return index;
        }

        public boolean isDegradation() {
            return family == Family.DEGRADATION;
        }

        public boolean isRecovery() {
            return family == Family.RECOVERY;
        }

        public boolean isMature() {
            return family == Family.MATURE;
        }
    }

    /**
     * The branch actually selected by one {@link #update} call.
     *
     * <p>This enum exists solely so the observation layer can record <em>which</em> branch ran at
     * the exact point the model selects it, instead of inferring it from before/after state
     * snapshots. Returning it changes no decision: the branch taken and every state mutation are
     * byte-for-byte identical to the previous {@code void} behaviour.
     */
    public enum Transition {
        RECOVER,
        DEGRADE,
        HOLD,
        MATURE,
        NULL_STATE
    }

    // ---------------------------------------------------------------------------------------------
    // Progression variables: ranges and cadence.
    // ---------------------------------------------------------------------------------------------

    /**
     * Upper bound of {@code degradationProgress} and {@code recoveryProgress}. Progress is
     * validated against {@code [0, MAX_PROGRESS]} on every write.
     *
     * <p>Degradation progress is read as a severity index: {@code [0,1)} HEALTHY,
     * {@code [1,2)} EARLY_DISTURBANCE, {@code [2,3)} DEGRADED, {@code [3,4)} SEVERELY_DEGRADED,
     * {@code >= 4} FRACTURED. Recovery progress is read as a recovery index with the analogous
     * bands for the four recovery stages.
     */
    public static final double MAX_PROGRESS = 4.0;
    public static final double D_COMPLETE = 1e-3;
    public static final double R_COMPLETE = 4.0 - 1e-3;
    /**
     * The interval between succession model steps, in server ticks.
     * One step is processed per {@code REGION_STEP} refresh.
     */
    public static final int UPDATE_INTERVAL_TICKS = 4;

    /**
     * A stage only downgrades (less severe / less recovered) once the driving progress has fallen
     * this far below the current stage's floor. Prevents stage flicker on a threshold boundary.
     */
    public static final double STAGE_HYSTERESIS = 0.25;

    // ---------------------------------------------------------------------------------------------
    // Degradation response.
    // ---------------------------------------------------------------------------------------------

    /** Degradation progress units added per unit of disturbance energy at zero ecological stability. */
    public static final double DEGRADATION_RATE = 1.0;
    /** Fraction of incoming disturbance absorbed by full ecological stability (0 = none, 1 = all). */
    public static final double STABILITY_RESISTANCE = 0.6;

    /** Ground-disturbance gained per unit disturbance energy. */
    public static final double GROUND_DISTURBANCE_RATE = 0.35;
    /** Vegetation condition lost per unit disturbance energy. */
    public static final double VEGETATION_LOSS_RATE = 0.45;
    /** Regeneration potential lost per unit disturbance energy. */
    public static final double REGENERATION_LOSS_RATE = 0.30;
    /** Ecological stability lost per unit disturbance energy. */
    public static final double STABILITY_LOSS_RATE = 0.10;

    // ---------------------------------------------------------------------------------------------
    // Recovery response.
    // ---------------------------------------------------------------------------------------------

    /** Recovery progress units added per step at full support and full regeneration potential. */
    public static final double RECOVERY_RATE = 0.25;
    /** Degradation progress removed per unit of recovery progress. */
    public static final double RECOVERY_DEGRADATION_RELIEF = 0.7;
    /** Ground disturbance restored per unit of recovery progress. */
    public static final double GROUND_RESTORE_RATE = 0.20;
    /** Vegetation condition restored per unit of recovery progress. */
    public static final double VEGETATION_RESTORE_RATE = 0.30;
    /** Regeneration potential restored per unit of recovery progress. */
    public static final double REGENERATION_RESTORE_RATE = 0.25;
    /** Ecological stability restored per unit of recovery progress. */
    public static final double STABILITY_RESTORE_RATE = 0.08;

    // ---------------------------------------------------------------------------------------------
    // Recovery qualification: disturbance-recency latency.
    //
    // The measured S3-B Run 1 defect was not that recovery was too fast in isolation, but that
    // recovery ran continuously between isolated disturbance impulses. At 0.140 trees/s a tree
    // arrives every ~143 ticks while the local unit steps every >=20 ticks, so the old model
    // performed ~7 recovery steps for every disturbance impulse and the steady-state severity was
    // ~0.1. Lowering RECOVERY_RATE alone cannot fix this: the same factor would make recovery from
    // SEVERELY_DEGRADED exceed the 2000-tick recovery criterion.
    //
    // The correction is therefore a temporal one. Recovery is not permitted to *start* until the
    // unit has been free of disturbance for a damage-scaled latency. This separates the
    // disturbance-impulse timescale from the recovery timescale without changing any rate,
    // weight, cap or stage threshold:
    //
    //   latency(severity) = BASE + PER_PROGRESS * severity        [ticks]
    //
    // Consequences (Minecraft 20 TPS):
    //   * one isolated tree (severity ~0.12) waits ~330 ticks (16.5 s) before recovering;
    //   * sustained forestry at 0.140 trees/s (interval ~143 ticks) never satisfies the latency
    //     while it continues, so impulses accumulate instead of being drained between them;
    //   * light selective logging (< ~0.07 trees/s, interval > ~330 ticks) is absorbed because
    //     recovery starts between trees;
    //   * after cessation, recovery starts within BASE + PER_PROGRESS*4 = 1300 ticks (65 s), well
    //     inside the 2000-tick recovery-acceptance window, and remains unchanged thereafter.
    //
    // The latency is expressed in simulation ticks, not update steps, so it is invariant to the
    // region round-robin cadence and to whether a chunk was temporarily unloaded.
    // ---------------------------------------------------------------------------------------------

    /** Minimum disturbance-free ticks before any recovery may start. */
    public static final long RECOVERY_LATENCY_BASE_TICKS = 300L;
    /** Additional disturbance-free ticks required per unit of accumulated degradation severity. */
    public static final double RECOVERY_LATENCY_TICKS_PER_PROGRESS = 250.0;

    /**
     * Damage-scaled delay before recovery may begin, in simulation ticks. Bounded by the maximum
     * severity so a FRACTURED unit requires {@link #RECOVERY_LATENCY_BASE_TICKS} +
     * {@link #RECOVERY_LATENCY_TICKS_PER_PROGRESS} * 4 ticks of quiet.
     */
    public static long recoveryLatencyTicks(double degradationProgress) {
        double severity = sanitize(degradationProgress, 0.0, MAX_PROGRESS, 0.0);
        return RECOVERY_LATENCY_BASE_TICKS
            + Math.round(severity * RECOVERY_LATENCY_TICKS_PER_PROGRESS);
    }

    /** Ticks since the unit last received active disturbance (never negative). */
    public static long disturbanceFreeTicks(SuccessionState state, long tick) {
        if (state == null) {
            return 0L;
        }
        return Math.max(0L, tick - state.lastDisturbanceTick());
    }

    /**
     * Whether this unit has been disturbance-free long enough for recovery support to be applied.
     * A unit with no degradation needs no recovery and is trivially qualified. This is a pure
     * predicate: it never mutates state and never changes a rate or threshold.
     */
    public static boolean recoveryQualified(SuccessionState state, long tick) {
        if (state == null || state.degradationProgress() <= 0.0) {
            return true;
        }
        return disturbanceFreeTicks(state, tick) >= recoveryLatencyTicks(state.degradationProgress());
    }

    /** ecologicalStability assigned to a freshly created (healthy) state. */
    public static final double DEFAULT_STABILITY = 0.5;

    // ---------------------------------------------------------------------------------------------
    // Stage ladder mapping.
    // ---------------------------------------------------------------------------------------------

    /** Degradation stage for a severity index, without hysteresis. */
    public static Stage degradationStageFor(double progress) {
        if (progress >= 4.0) return Stage.FRACTURED;
        if (progress >= 3.0) return Stage.SEVERELY_DEGRADED;
        if (progress >= 2.0) return Stage.DEGRADED;
        if (progress >= 1.0) return Stage.EARLY_DISTURBANCE;
        return Stage.HEALTHY;
    }

    /** Recovery stage for a recovery index, without hysteresis. */
    public static Stage recoveryStageFor(double progress) {
        if (progress >= 3.0) return Stage.MATURE_RECOVERY;
        if (progress >= 2.0) return Stage.ESTABLISHED_RECOVERY;
        if (progress >= 1.0) return Stage.DEVELOPING_RECOVERY;
        return Stage.EARLY_RECOVERY;
    }

    /**
     * Degradation stage with downgrade hysteresis: a lower stage is only adopted once the severity
     * index has fallen {@link #STAGE_HYSTERESIS} below the current stage's floor.
     */
    public static Stage degradationStageFor(double progress, Stage previous) {
        Stage raw = degradationStageFor(progress);
        if (previous == null || previous.family() != Family.DEGRADATION) {
            return raw;
        }
        if (raw.index() >= previous.index()) {
            return raw;
        }
        return progress >= previous.index() - STAGE_HYSTERESIS ? previous : raw;
    }

    /**
     * Recovery stage with downgrade hysteresis: a lower recovery stage is only adopted once the
     * recovery index has fallen {@link #STAGE_HYSTERESIS} below the current stage's floor.
     */
    public static Stage recoveryStageFor(double progress, Stage previous) {
        Stage raw = recoveryStageFor(progress);
        if (previous == null || previous.family() != Family.RECOVERY) {
            return raw;
        }
        if (raw.index() >= previous.index()) {
            return raw;
        }
        return progress >= previous.index() - STAGE_HYSTERESIS ? previous : raw;
    }

    // ---------------------------------------------------------------------------------------------
    // Transition rules.
    // ---------------------------------------------------------------------------------------------

    // H recurrence design constants.
    // tau_H = 90 s, eta_H = 1.5, H_q = 0.30, nominal local step Δt = 0.8 s.
    static final double TAU_H = 90.0;
    static final double ETAN_H = 1.5;
    static final double H_Q = 0.30;
    static final double NOMINAL_DT = 0.8;

    /**
     * Advance one succession step, incorporating the B recurrence for disturbance history H.
     *
     * <p>H update ordering (per the ratified design B):
     * 1. Read the current H from state.history.
     * 2. Collect the disturbance energy accepted for this timestep (the {@code disturbance}
     *    parameter).
     * 3. Apply the event injection: H_injected = H_t + (1 - H_t) * b, where b = 1 - exp(-eta_H * U_event).
     * 4. Apply exponential decay: H_{t+1} = a * H_injected, where a = exp(-dt/tau_H).
     * 5. Clamp H_{t+1} to [0,1] for numerical safety.
     * 6. Persist the resulting H and update the update tick.
     * 7. Compute the recovery gate q = clamp(1 - H/H_q, 0, 1), H_q = 0.30.
     * 8. Use q to gate degrade/recover as per the existing logic.
     *
     * <p>Multiple events in one step are combined before injection: b_combined = 1 - exp(-eta_H *
     * Σ U_i), and a single decay is applied. This is equivalent to sequential composition of event
     * injection factors before the single timestep decay.
     *
     * @param state           the state to mutate (validated/clamped on every write)
     * @param disturbance     normalized accumulated disturbance energy accrued since the last step,
     *                        {@code >= 0}; {@code 1.0} denotes a substantial localized disturbance
     * @param recoverySupport normalised environmental recovery support in {@code [0, 1]}; derived
     *                        from substrate pressure and (later) bounded neighbour influence.
     *                        {@code 0} means no recovery can occur this step
     * @param tick            current server tick; used to compute the elapsed timestep dt
     * @return the branch selected by this call ({@link Transition}); inspection-only, the state
     *         mutation is unchanged from the former {@code void} behaviour
     */
    public static Transition update(SuccessionState state, double disturbance, double recoverySupport, long tick) {
        if (state == null) {
            return Transition.NULL_STATE;
        }
        state.setLastSuccessionUpdate(tick);

        if (state.stage().isMature()) {
            // ANCIENT is a mature, stable condition. It is never degraded by age (the model has no
            // age term at all) and is never entered or left by progression; any future response to
            // disturbance for this state must be introduced explicitly, not assumed.
            return Transition.MATURE;
        }

        // -------------------------------------------------------------------
        // H recurrence B: inject-then-decay for disturbance history.
        // -------------------------------------------------------------------
        double hPrev = state.history(); // H_t in [0,1]

        // Compute the elapsed timestep dt.
        // Use the actual tick difference; the nominal design default is Δt = 0.8 s per region step
        // (4 ticks). If the scheduler supports actual elapsed time, compute dt from the tick difference.
        long dtTicks = tick - state.historyUpdateTick();
        double dt = NOMINAL_DT; // default: assume one region step = 0.8 s
        if (dtTicks > 0) {
            // Design: 4 ticks per region step at the design TPS gives dt = 0.8 s.
            // Compute dt proportionally: dt = 0.8 * (dtTicks / 4).
            dt = NOMINAL_DT * (dtTicks / 4.0);
        }
        // Apply the B recurrence.
        // b = 1 - exp(-eta_H * U_event), where U_event = disturbance (the accepted energy for the step).
        double b = 1.0 - Math.exp(-ETAN_H * disturbance);
        // H_injected = H_t + (1 - H_t) * b
        double hInjected = hPrev + (1.0 - hPrev) * b;
        // a = exp(-dt/tau_H), H_{t+1} = a * H_injected
        double a = Math.exp(-dt / TAU_H);
        double hNext = a * hInjected;
        // Clamp to [0,1] for numerical safety.
        hNext = SuccessionModel.clamp(hNext, 0.0, 1.0);
        // Persist the updated H and the tick at which it was updated.
        state.setHistory(hNext);
        state.setHistoryUpdateTick(tick);

        // Recovery gate: q = clamp(1 - H / H_q, 0, 1), H_q = 0.30.
        // Full recovery suppression when H >= H_q; recovery eligibility increases as H decays below H_q.
        double q = SuccessionModel.clamp(1.0 - hNext / H_Q, 0.0, 1.0);

        // -------------------------------------------------------------------
        // Existing degradation/recovery logic, gated by q.
        // -------------------------------------------------------------------
        double energy = sanitize(disturbance, 0.0, Double.MAX_VALUE, 0.0);
        double support = sanitize(recoverySupport, 0.0, 1.0, 0.0);

        if (energy > 0.0) {
            degrade(state, energy, tick);
            // Renewed disturbance interrupts recovery: reset recovery progress and H injection
            // carry. H is updated above; recoveryProgress is reset here.
            state.setRecoveryProgress(0.0);
            return Transition.DEGRADE;
        } else if (support > 0.0 && state.degradationProgress() > 0.0) {
            // Recovery is only possible when q > 0 (i.e., H < H_q).
            if (q > 0.0) {
                recover(state, support);
                return Transition.RECOVER;
            } else {
                // Recovery suppressed because H >= H_q fully suppresses recovery.
                // Do NOT change the stage to a recovery stage; keep the current degradation
                // family stage since the material scar persists beneath the saturated recovery
                // counter. The recovery ladder may advance internally for telemetry, but the
                // visible stage must remain in the degradation family.
                // Do not call state.setStage() here; stage remains unchanged.
                return Transition.HOLD;
            }
        }
        // Otherwise: hold. A state with no disturbance and no support is ecologically dormant;
        // progression neither decays nor advances, which is deliberate (hysteresis, not decay).
        // H has been updated above; q has been computed.
        if (support > 0.0 && state.degradationProgress() > 0.0 && q <= 0.0) {
            // Support present but recovery suppressed; track for telemetry.
            state.setStage(recoveryStageFor(state.recoveryProgress(), state.stage()));
        }
        return Transition.HOLD;
    }

    /**
     * Transition-zone neighbour-pressure gate — <b>spread-into-undisturbed</b> rule
     * (owner-authorized S3-B uniform-recovery correction).
     *
     * <p>Neighbour disturbance may propagate only into a unit that is still ecologically
     * undisturbed ({@code ownSeverity <= TRANSITION_DELTA}) and strictly healthier than its
     * neighbourhood ({@code ownSeverity < neighbourMeanSeverity - TRANSITION_DELTA}). Already
     * degraded or recovering units never receive the neighbour term.
     *
     * <p>History:
     * <ul>
     *   <li>Addendum C (contrast): suppressed pressure only when {@code own > mean + Δ}. Failed
     *       inside a uniform clearing where {@code own == mean}.</li>
     *   <li>Rule N (spread-only into any healthier unit): suppressed when {@code own >= mean}.
     *       Opened recovery in a uniform interior, but as soon as one unit advanced and became
     *       slightly healthier than its still-degraded neighbours, pressure returned, {@code
     *       degrade()} reset {@code recoveryProgress}, and the clearing ping-ponged — residual
     *       post-implementation lock.</li>
     *   <li>This rule: neighbour pressure is an infection of <em>undisturbed</em> ground only.
     *       Uniform and partially recovered interiors keep {@code 0} neighbour pressure so
     *       endogenous recovery support can advance without a healthy/degraded contrast seed.
     *       Healthy perimeter next to a clearing still receives spread.</li>
     * </ul>
     *
     * <p>Only the <em>neighbour</em> term is affected. Fresh own disturbance still degrades.
     * Recovery still requires positive recovery support. No coefficient, rate, or threshold is
     * changed by this gate.
     *
     * @param ownSeverity           the unit's own severity, {@code [0, MAX_PROGRESS]}
     * @param neighbourMeanSeverity mean severity of the owned cardinal neighbours, {@code [0, MAX_PROGRESS]}
     * @param neighbourPressure     the bounded neighbour disturbance pressure to gate
     * @return {@code neighbourPressure} only when the unit is undisturbed and strictly healthier
     *         than its neighbourhood, otherwise {@code 0.0}
     */
    public static double transitionZoneNeighbourPressure(double ownSeverity, double neighbourMeanSeverity,
                                                         double neighbourPressure) {
        double own = sanitize(ownSeverity, 0.0, MAX_PROGRESS, 0.0);
        double mean = sanitize(neighbourMeanSeverity, 0.0, MAX_PROGRESS, 0.0);
        // Already-degraded / recovering units are never held by neighbour pressure. Spread is
        // reserved for undisturbed ground at a healthier/degraded boundary.
        if (own > SpatialEcology.TRANSITION_DELTA) {
            return 0.0;
        }
        if (own < mean - SpatialEcology.TRANSITION_DELTA) {
            return sanitize(neighbourPressure, 0.0, SpatialEcology.NEIGHBOUR_INFLUENCE_MAX, 0.0);
        }
        return 0.0;
    }

    private static void degrade(SuccessionState state, double energy, long tick) {
        double resistance = 1.0 - STABILITY_RESISTANCE * state.ecologicalStability();
        double increment = energy * DEGRADATION_RATE * resistance;

        state.setLastDisturbanceTick(tick);
        state.setDegradationProgress(state.degradationProgress() + increment);
        state.setGroundDisturbance(state.groundDisturbance() + energy * GROUND_DISTURBANCE_RATE);
        state.setVegetationCondition(state.vegetationCondition() - energy * VEGETATION_LOSS_RATE);
        state.setRegenerationPotential(state.regenerationPotential() - energy * REGENERATION_LOSS_RATE);
        state.setEcologicalStability(state.ecologicalStability() - energy * STABILITY_LOSS_RATE);

        // Renewed disturbance interrupts recovery: any accumulated recovery progress is lost.
        state.setRecoveryProgress(0.0);
        state.setStage(degradationStageFor(state.degradationProgress(), state.stage()));
    }

    private static void recover(SuccessionState state, double support) {
        // How far the unit advances along the recovery ladder is modulated by its capacity to
        // regenerate: an exhausted unit recovers slowly.
        double increment = RECOVERY_RATE * support * state.regenerationPotential();
        state.setRecoveryProgress(state.recoveryProgress() + increment);
        state.setDegradationProgress(
            state.degradationProgress() - increment * RECOVERY_DEGRADATION_RELIEF);
        state.setGroundDisturbance(state.groundDisturbance() - increment * GROUND_RESTORE_RATE);
        state.setVegetationCondition(state.vegetationCondition() + increment * VEGETATION_RESTORE_RATE);

        // Regeneration capacity is rebuilt from environmental support directly, NOT only from the
        // regen-modulated increment. Otherwise a unit whose regenerationPotential has been driven
        // to zero (which sustained disturbance guarantees) could never recover: regeneration would
        // be an absorbing state and FRACTURED would be permanent, contrary to the specification's
        // explicit FRACTURED recovery rules. Support represents recolonisation from surviving
        // vegetation and external seed sources, so it can rebuild capacity even at zero regen.
        state.setRegenerationPotential(state.regenerationPotential()
            + support * REGENERATION_RESTORE_RATE + increment * REGENERATION_RESTORE_RATE);
        state.setEcologicalStability(state.ecologicalStability() + increment * STABILITY_RESTORE_RATE);

        if (state.recoveryProgress() >= MAX_PROGRESS || state.degradationProgress() <= 0.0) {
            // Recovery complete: settle back to an appropriate healthy condition.
            // D-authoritative completion (Decision 1): complete only when degradation is within
            // tolerance. Never erase material D just because recovery progress is high.
            if (state.degradationProgress() <= D_COMPLETE) {
                state.setRecoveryProgress(0.0);
                state.setDegradationProgress(0.0);
                state.setStage(Stage.HEALTHY);
            } else {
                // R has reached R_COMPLETE but D is still material (D > D_COMPLETE).
                // Saturate R and continue repair; do not complete, do not erase D.
                // D-authoritative completion (Decision 1): HEALTHY is set only by the first branch
                // when D <= D_COMPLETE. Here D is still material so we must not set HEALTHY.
                // Keep the stage in the recovery family at MATURE_RECOVERY so callers can observe
                // that the unit is still repairing. The degradation scar persists internally (D
                // is non-zero) but the unit is at the peak of the recovery ladder, not done yet.
                state.setRecoveryProgress(R_COMPLETE);
                state.setStage(Stage.MATURE_RECOVERY);
            }
        } else {
            state.setStage(recoveryStageFor(state.recoveryProgress(), state.stage()));
        }
    }

    /**
     * Mark a state as the mature {@link Stage#ANCIENT} condition. This is the only way a state
     * enters MATURE; progression never enters it. Recovery progress and degradation progress are
     * cleared so the state carries no contradictory history.
     */
    public static void markMature(SuccessionState state) {
        if (state == null) {
            return;
        }
        state.setRecoveryProgress(0.0);
        state.setDegradationProgress(0.0);
        state.setStage(Stage.ANCIENT);
    }

    static double clamp(double value, double lo, double hi) {
        if (Double.isNaN(value)) {
            return lo;
        }
        if (value < lo) return lo;
        return Math.min(value, hi);
    }

    /** Clamp with a fallback for non-finite input (used where NaN must not silently become lo). */
    static double sanitize(double value, double lo, double hi, double fallback) {
        if (!Double.isFinite(value)) {
            return fallback;
        }
        if (value < lo) return lo;
        return Math.min(value, hi);
    }
}
