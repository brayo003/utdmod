package com.utdmod.marl;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Deque;
import java.util.List;

/**
 * Bounded, server-thread telemetry for the skeleton controller. Observational only;
 * never changes a decision. Overflow drops oldest event and increments droppedEvents.
 */
public final class MarlTelemetry {
    public static final int DEFAULT_MAX_EVENTS = 512;

    public record Snapshot(long decisions, long applied, long hold, long fallback,
                           long fallbackPolicyIncompatible, long fallbackObservationInvalid,
                           long fallbackPolicyFailure, long fallbackActionValidation,
                           long inferenceFailures, long totalInferenceNanos,
                           long maxInferenceNanos, long droppedEvents, int bufferedEvents,
                           long executed, long executionFailed) {}

    private final int maxEvents;
    private final Deque<SkeletonDecision> events = new ArrayDeque<>();
    private long decisions;
    private long applied;
    private long hold;
    private long fallback;
    private long fallbackPolicyIncompatible;
    private long fallbackObservationInvalid;
    private long fallbackPolicyFailure;
    private long fallbackActionValidation;
    private long inferenceFailures;
    private long totalInferenceNanos;
    private long maxInferenceNanos;
    private long droppedEvents;
    private long executed;
    private long executionFailed;

    public MarlTelemetry() { this(DEFAULT_MAX_EVENTS); }

    public MarlTelemetry(int maxEvents) {
        if (maxEvents <= 0) throw new IllegalArgumentException("maxEvents must be positive");
        this.maxEvents = maxEvents;
    }

    public void record(SkeletonDecision decision) {
        if (decision == null) return;
        decisions++;
        switch (decision.status()) {
            case APPLIED -> applied++;
            case HOLD -> hold++;
            case FALLBACK -> fallback++;
        }
        String reason = decision.reason() == null ? "" : decision.reason();
        if (decision.status() == DecisionStatus.FALLBACK) {
            if (reason.startsWith("POLICY_INCOMPATIBLE")) fallbackPolicyIncompatible++;
            else if (reason.startsWith("OBSERVATION")) fallbackObservationInvalid++;
            else if (reason.startsWith("POLICY_FAILURE")) fallbackPolicyFailure++;
            else fallbackActionValidation++;
        }
        long nanos = Math.max(0L, decision.inferenceNanos());
        totalInferenceNanos += nanos;
        if (nanos > maxInferenceNanos) maxInferenceNanos = nanos;
        if (reason.contains("INFERENCE")) inferenceFailures++;
        if (events.size() == maxEvents) {
            events.removeFirst();
            droppedEvents++;
        }
        events.addLast(decision);
    }

    public void recordInferenceFailure() { inferenceFailures++; }

    /** Records whether the Java action executor actually applied an APPLIED decision. */
    public void recordExecution(boolean applied) {
        if (applied) executed++;
        else executionFailed++;
    }

    public Snapshot snapshot() {
        return new Snapshot(decisions, applied, hold, fallback, fallbackPolicyIncompatible,
            fallbackObservationInvalid, fallbackPolicyFailure, fallbackActionValidation,
            inferenceFailures, totalInferenceNanos, maxInferenceNanos, droppedEvents,
            events.size(), executed, executionFailed);
    }

    public List<SkeletonDecision> events() {
        return Collections.unmodifiableList(new ArrayList<>(events));
    }

    public void clear() {
        events.clear();
        decisions = applied = hold = fallback = 0L;
        fallbackPolicyIncompatible = fallbackObservationInvalid = fallbackPolicyFailure = 0L;
        fallbackActionValidation = 0L;
        inferenceFailures = totalInferenceNanos = maxInferenceNanos = droppedEvents = 0L;
        executed = executionFailed = 0L;
    }
}
