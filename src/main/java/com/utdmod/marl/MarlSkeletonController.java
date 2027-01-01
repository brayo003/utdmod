package com.utdmod.marl;

import com.utdmod.marl.phase2.Phase2InferenceException;
import com.utdmod.marl.phase2.Phase2Observation;
import com.utdmod.marl.phase2.Phase2ObservationContract;
import com.utdmod.marl.phase2.Phase2PolicyCompatibilityReport;
import com.utdmod.marl.phase2.Phase2PolicyOutput;
import com.utdmod.marl.phase2.Phase2SkeletonPolicy;
import com.utdmod.marl.comm.CoordinationEvaluation;
import com.utdmod.marl.comm.SkeletonContribution;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Separate per-entity skeleton controller.
 *
 * <p>No policy state is shared between entities: each UUID has its own small cooldown/
 * outcome latch, and the injected policy is treated as stateless. The recovered historical
 * policy fails the explicit compatibility gate and therefore always produces HOLD.
 *
 * <p>Phase 2 adds a separate {@code decidePhase2} entry point and {@code forPhase2}
 * factory. Phase 1 constructors/behavior are preserved unchanged; the opt-in Phase 2 policy
 * uses the exact 55-D schema gate and the same validation/cooldown/telemetry path.
 */
public final class MarlSkeletonController {
    private static final UUID FALLBACK_ID = new UUID(0L, 0L);

    public record StateSnapshot(long lastTick, SkeletonAction lastAction, DecisionStatus lastStatus,
                                String lastReason, long nextDecisionTick, long nextFireTick,
                                long decisions, long fallbacks) {}

    private static final class EntityState {
        long lastTick = Long.MIN_VALUE;
        SkeletonAction lastAction = SkeletonAction.HOLD;
        DecisionStatus lastStatus = DecisionStatus.HOLD;
        String lastReason = "NO_DECISION";
        long nextDecisionTick = Long.MIN_VALUE;
        long nextFireTick = Long.MIN_VALUE;
        long decisions;
        long fallbacks;
    }

    private final MinecraftSkeletonPolicy policy;
    private final PolicyCompatibilityReport compatibility;
    private final Phase2SkeletonPolicy phase2Policy;
    private final Phase2PolicyCompatibilityReport phase2Compatibility;
    private final MarlTelemetry telemetry;
    private final int decisionCooldownTicks;
    private final Map<UUID, EntityState> states = new HashMap<>();

    public MarlSkeletonController(MinecraftSkeletonPolicy policy, MarlTelemetry telemetry,
                                  int decisionCooldownTicks) {
        if (telemetry == null) throw new NullPointerException("telemetry");
        if (decisionCooldownTicks < 0) {
            throw new IllegalArgumentException("decisionCooldownTicks must be >= 0");
        }
        this.policy = policy;
        this.compatibility = PolicyCompatibilityReport.check(policy);
        this.phase2Policy = null;
        this.phase2Compatibility = null;
        this.telemetry = telemetry;
        this.decisionCooldownTicks = decisionCooldownTicks;
    }

    public MarlSkeletonController(MinecraftSkeletonPolicy policy, MarlTelemetry telemetry) {
        this(policy, telemetry, SkeletonActionContract.DEFAULT_DECISION_COOLDOWN_TICKS);
    }

    private MarlSkeletonController(Phase2SkeletonPolicy policy, MarlTelemetry telemetry,
                                   int decisionCooldownTicks, boolean phase2Marker) {
        if (telemetry == null) throw new NullPointerException("telemetry");
        if (decisionCooldownTicks < 0) {
            throw new IllegalArgumentException("decisionCooldownTicks must be >= 0");
        }
        this.policy = null;
        this.compatibility = PolicyCompatibilityReport.check(null);
        this.phase2Policy = policy;
        this.phase2Compatibility = Phase2PolicyCompatibilityReport.check(policy);
        this.telemetry = telemetry;
        this.decisionCooldownTicks = decisionCooldownTicks;
    }

    /** Separate factory so overload resolution stays unambiguous for Phase 1 callers. */
    public static MarlSkeletonController forPhase2(Phase2SkeletonPolicy policy,
                                                   MarlTelemetry telemetry,
                                                   int decisionCooldownTicks) {
        return new MarlSkeletonController(policy, telemetry, decisionCooldownTicks, true);
    }

    public static MarlSkeletonController forPhase2(Phase2SkeletonPolicy policy,
                                                   MarlTelemetry telemetry) {
        return forPhase2(policy, telemetry, SkeletonActionContract.DEFAULT_DECISION_COOLDOWN_TICKS);
    }

    public PolicyCompatibilityReport compatibility() { return compatibility; }
    public Phase2PolicyCompatibilityReport phase2Compatibility() { return phase2Compatibility; }
    public boolean isPhase2() { return phase2Policy != null || phase2Compatibility != null; }
    public MarlTelemetry telemetry() { return telemetry; }
    public int stateCount() { return states.size(); }
    public String policyId() {
        if (phase2Policy != null) return phase2Policy.policyId();
        return policy == null ? "none" : policy.policyId();
    }

    public SkeletonDecision decide(UUID entityId, String entityType, long tick,
                                   int chunkX, int chunkZ, MinecraftObservation observation,
                                   SkeletonActionContext context) {
        UUID id = entityId == null ? FALLBACK_ID : entityId;
        String type = entityType == null ? "unknown" : entityType;
        EntityState state = states.computeIfAbsent(id, ignored -> new EntityState());
        state.decisions++;
        state.lastTick = tick;
        long epoch = observation == null ? 0L : observation.publishedEpochId();
        String schema = observation == null ? "none" : observation.schemaId();

        if (!compatibility.compatible()) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "POLICY_INCOMPATIBLE: " + compatibility.reasonSummary(),
                0L, state, true);
        }
        if (observation == null) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "OBSERVATION_NULL", 0L, state, false);
        }
        if (!MinecraftObservationContract.SCHEMA_ID.equals(observation.schemaId())) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "OBSERVATION_SCHEMA_MISMATCH: " + observation.schemaId(),
                0L, state, false);
        }
        if (!observation.finite()) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "OBSERVATION_NON_FINITE", 0L, state, false);
        }
        if (context == null) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "ACTION_CONTEXT_NULL", 0L, state, false);
        }

        MinecraftPolicyOutput output;
        try {
            output = policy.decide(observation, tick);
            if (output == null) {
                return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                    SkeletonAction.HOLD, "POLICY_FAILURE_NULL_OUTPUT", 0L, state, false);
            }
        } catch (Throwable failure) {
            String label = failure instanceof MarlInferenceException
                ? "POLICY_FAILURE_INFERENCE: " : "POLICY_FAILURE: ";
            String message = failure.getMessage() == null
                ? failure.getClass().getSimpleName() : failure.getMessage();
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, label + message, 0L, state, false);
        }

        SkeletonActionContract.Validation validation = validateWithState(
            output.requestedAction(), context, tick, state);
        return finalizeDecision(id, type, tick, chunkX, chunkZ, epoch, schema,
            output.requestedAction(), output.requestedAction(), validation,
            output.inferenceNanos(), state, null, false, null, null, 0.0, java.util.List.of());
    }

    /**
     * Phase 2 decision entry point. Uses the exact 55-D observation schema gate and the
     * same validation/cooldown/per-entity state/telemetry semantics as Phase 1.
     */
    public SkeletonDecision decidePhase2(UUID entityId, String entityType, long tick,
                                         int chunkX, int chunkZ, Phase2Observation observation,
                                         SkeletonActionContext context) {
        return decidePhase2Coordinated(entityId, entityType, tick, chunkX, chunkZ,
            observation, context, null);
    }

    /**
     * Phase 2 decision with an optional deterministic coordination evaluation. Ordinary
     * policy inference always runs and is preserved on the returned decision; coordination
     * may only override the validated requested action and is explicitly recorded.
     */
    public SkeletonDecision decidePhase2Coordinated(UUID entityId, String entityType, long tick,
                                                    int chunkX, int chunkZ,
                                                    Phase2Observation observation,
                                                    SkeletonActionContext context,
                                                    CoordinationEvaluation coordination) {
        UUID id = entityId == null ? FALLBACK_ID : entityId;
        String type = entityType == null ? "unknown" : entityType;
        EntityState state = states.computeIfAbsent(id, ignored -> new EntityState());
        state.decisions++;
        state.lastTick = tick;
        long epoch = observation == null ? 0L : observation.publishedEpochId();
        String schema = observation == null ? "none" : observation.schemaId();

        if (phase2Compatibility == null || !phase2Compatibility.compatible()) {
            String reasons = phase2Compatibility == null
                ? "PHASE2_CONTROLLER_NOT_CONFIGURED" : phase2Compatibility.reasonSummary();
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "POLICY_INCOMPATIBLE: " + reasons, 0L, state, true);
        }
        if (observation == null) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "OBSERVATION_NULL", 0L, state, false);
        }
        if (!Phase2ObservationContract.SCHEMA_FULL.equals(observation.schemaId())) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "OBSERVATION_SCHEMA_MISMATCH: " + observation.schemaId(),
                0L, state, false);
        }
        if (!observation.finite()) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "OBSERVATION_NON_FINITE", 0L, state, false);
        }
        if (context == null) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, "ACTION_CONTEXT_NULL", 0L, state, false);
        }

        Phase2PolicyOutput output;
        try {
            output = phase2Policy.decide(observation, tick);
            if (output == null) {
                return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                    SkeletonAction.HOLD, "POLICY_FAILURE_NULL_OUTPUT", 0L, state, false);
            }
        } catch (Throwable failure) {
            String label = failure instanceof Phase2InferenceException
                ? "POLICY_FAILURE_INFERENCE: " : "POLICY_FAILURE: ";
            String message = failure.getMessage() == null
                ? failure.getClass().getSimpleName() : failure.getMessage();
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema,
                SkeletonAction.HOLD, label + message, 0L, state, false);
        }

        SkeletonAction policyAction = output.requestedAction();
        SkeletonAction actionToValidate = policyAction;
        boolean coordApplied = false;
        String coordReason = null;
        SkeletonAction coordRecommended = null;
        double coordSalience = 0.0;
        java.util.List<Long> observedIds = java.util.List.of();
        if (coordination != null) {
            coordRecommended = coordination.recommendedAction();
            coordSalience = coordination.salience();
            java.util.List<Long> ids = new java.util.ArrayList<>();
            for (SkeletonContribution c : coordination.observed()) ids.add(c.ledgerId());
            observedIds = ids;
            if (coordination.eligible() && coordRecommended != null) {
                if (coordRecommended != policyAction) {
                    actionToValidate = coordRecommended;
                    coordApplied = true;
                    coordReason = coordination.reason();
                } else {
                    coordReason = "SAME_AS_POLICY";
                }
            } else {
                coordReason = coordination.reason();
            }
        }
        SkeletonActionContract.Validation validation = validateWithState(
            actionToValidate, context, tick, state);
        return finalizeDecision(id, type, tick, chunkX, chunkZ, epoch, schema,
            policyAction, actionToValidate, validation, output.inferenceNanos(), state,
            output.actionProbabilities(), coordApplied, coordReason, coordRecommended,
            coordSalience, observedIds);
    }

    private SkeletonActionContract.Validation validateWithState(SkeletonAction requested,
                                                                 SkeletonActionContext context,
                                                                 long tick, EntityState state) {
        SkeletonActionContext effectiveCtx = new SkeletonActionContext(
            context.hasTarget(), context.hasLineOfSight(), context.hasBow(),
            context.navigationAvailable(), context.vanillaGoalOwnsNavigation(),
            context.vanillaUsingItem(), tick, state.nextDecisionTick, state.nextFireTick);
        return SkeletonActionContract.validate(requested, effectiveCtx);
    }

    private SkeletonDecision finalizeDecision(UUID id, String type, long tick, int chunkX,
                                              int chunkZ, long epoch, String schema,
                                              SkeletonAction requested,
                                              SkeletonAction actionToValidate,
                                              SkeletonActionContract.Validation validation,
                                              long inferenceNanos, EntityState state,
                                              double[] probabilities,
                                              boolean coordApplied, String coordReason,
                                              SkeletonAction coordRecommended,
                                              double coordSalience,
                                              java.util.List<Long> observedIds) {
        if (!validation.allowed()) {
            return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema, requested,
                validation.reason().name(), inferenceNanos, state, false,
                probabilities, coordApplied, coordReason, coordRecommended,
                coordSalience, observedIds);
        }
        SkeletonAction effective = validation.effectiveAction();
        DecisionStatus status = effective == SkeletonAction.HOLD
            ? DecisionStatus.HOLD : DecisionStatus.APPLIED;
        String reason = validation.reason().name();
        if (status == DecisionStatus.APPLIED) {
            state.nextDecisionTick = tick + decisionCooldownTicks;
            if (effective == SkeletonAction.FIRE) {
                state.nextFireTick = tick + SkeletonActionContract.FIRE_COOLDOWN_TICKS;
            }
        }
        state.lastAction = effective;
        state.lastStatus = status;
        state.lastReason = reason;
        SkeletonDecision decision = new SkeletonDecision(id, type, tick, chunkX, chunkZ,
            epoch, schema, policyId(), requested, effective, status, reason, inferenceNanos,
            probabilities, coordApplied, coordReason, coordRecommended, coordSalience,
            observedIds);
        telemetry.record(decision);
        return decision;
    }

    private SkeletonDecision recordFallback(UUID id, String type, long tick, int chunkX, int chunkZ,
                                            long epoch, String schema, SkeletonAction requested,
                                            String reason, long inferenceNanos, EntityState state,
                                            boolean policyIncompatible) {
        return recordFallback(id, type, tick, chunkX, chunkZ, epoch, schema, requested,
            reason, inferenceNanos, state, policyIncompatible, null, false, null, null,
            0.0, java.util.List.of());
    }

    private SkeletonDecision recordFallback(UUID id, String type, long tick, int chunkX, int chunkZ,
                                            long epoch, String schema, SkeletonAction requested,
                                            String reason, long inferenceNanos, EntityState state,
                                            boolean policyIncompatible,
                                            double[] probabilities,
                                            boolean coordApplied, String coordReason,
                                            SkeletonAction coordRecommended,
                                            double coordSalience,
                                            java.util.List<Long> observedIds) {
        state.fallbacks++;
        state.lastAction = SkeletonAction.HOLD;
        state.lastStatus = DecisionStatus.FALLBACK;
        state.lastReason = reason;
        if (!policyIncompatible) {
            state.nextDecisionTick = tick + decisionCooldownTicks;
        }
        SkeletonDecision decision = new SkeletonDecision(id, type, tick, chunkX, chunkZ, epoch,
            schema, policyId(), requested, SkeletonAction.HOLD, DecisionStatus.FALLBACK,
            reason, inferenceNanos, probabilities, coordApplied, coordReason,
            coordRecommended, coordSalience, observedIds);
        telemetry.record(decision);
        return decision;
    }

    public void removeEntity(UUID entityId) {
        if (entityId != null) states.remove(entityId);
    }

    public void clear() { states.clear(); }

    public StateSnapshot stateSnapshot(UUID entityId) {
        EntityState s = entityId == null ? null : states.get(entityId);
        if (s == null) return null;
        return new StateSnapshot(s.lastTick, s.lastAction, s.lastStatus, s.lastReason,
            s.nextDecisionTick, s.nextFireTick, s.decisions, s.fallbacks);
    }
}
