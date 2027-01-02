package com.utdmod.marl.phase10;

import java.util.Objects;
import java.util.UUID;

/** Server-owned, fail-closed lifecycle state for one explicitly assigned reciprocal episode. */
public final class Phase10ReciprocalCoordinator {
    public enum State { ACTIVE, COMPLETE, FAILED }
    public enum Role { A, B }
    public record Stage(String experimentId, String episodeId, int stageId, String name,
                        UUID agentId, Role role, double privateCue,
                        double destinationX, double destinationZ, long minimumEpoch) {}
    public record Evidence(boolean decisionRecorded, boolean commandAccepted,
                           boolean physicalResponse, boolean destinationReached,
                           boolean contributionAccepted, boolean contributionPublished,
                           long publicationEpoch, boolean receiverObservedContribution,
                           long receiverObservationEpoch, Long expectedLedgerId,
                           boolean expectedLedgerIdObserved) {}

    private final String experimentId;
    private final String episodeId;
    private final UUID agentA;
    private final UUID agentB;
    private final double cueA;
    private final double cueB;
    private final double[][] destinations;
    private int stageId;
    private long publishedEpoch;
    private State state = State.ACTIVE;
    private String failureReason;

    public Phase10ReciprocalCoordinator(String experimentId, String episodeId,
            UUID agentA, UUID agentB, double cueA, double cueB, double[][] destinations,
            long initialPublishedEpoch) {
        this.experimentId = requireText(experimentId, "experimentId");
        this.episodeId = requireText(episodeId, "episodeId");
        this.agentA = Objects.requireNonNull(agentA, "agentA");
        this.agentB = Objects.requireNonNull(agentB, "agentB");
        if (agentA.equals(agentB)) throw new IllegalArgumentException("agent UUIDs must differ");
        if (!Double.isFinite(cueA) || !Double.isFinite(cueB)
            || cueA < 0.0 || cueA > 1.0 || cueB < 0.0 || cueB > 1.0) {
            throw new IllegalArgumentException("private cues must be finite values in [0,1]");
        }
        if (destinations == null || destinations.length != 6) {
            throw new IllegalArgumentException("six stage destinations required");
        }
        this.destinations = new double[6][2];
        for (int i = 0; i < 6; i++) {
            if (destinations[i] == null || destinations[i].length != 2
                || !Double.isFinite(destinations[i][0]) || !Double.isFinite(destinations[i][1])) {
                throw new IllegalArgumentException("invalid destination at stage " + i);
            }
            this.destinations[i] = destinations[i].clone();
        }
        this.cueA = cueA;
        this.cueB = cueB;
        this.publishedEpoch = initialPublishedEpoch;
    }

    public synchronized Stage current() {
        if (state != State.ACTIVE) return null;
        Role role = stageId == 2 || stageId == 3 || stageId == 4 ? Role.B : Role.A;
        UUID agent = role == Role.A ? agentA : agentB;
        double cue = stageId == 0 ? cueA : stageId == 4 ? cueB : 0.5;
        double[] dest = destinations[stageId];
        return new Stage(experimentId, episodeId, stageId,
            Phase10ObservationContract.STAGE_NAMES[stageId], agent, role, cue,
            dest[0], dest[1], publishedEpoch);
    }

    /** Stage evidence is single-use; any missing required fact fails the episode closed. */
    public synchronized boolean completeStage(Evidence e) {
        if (state != State.ACTIVE || e == null) return false;
        Stage stage = current();
        if (!e.decisionRecorded() || !e.commandAccepted() || !e.physicalResponse()
            || !e.destinationReached()) return fail("physical_stage_evidence_incomplete");
        if (stageId == 0 || stageId == 4) {
            if (!e.contributionAccepted() || !e.contributionPublished()
                || e.publicationEpoch() <= publishedEpoch || e.expectedLedgerId() == null) {
                return fail("send_contribution_not_published");
            }
            publishedEpoch = e.publicationEpoch();
        }
        if (stageId == 2 || stageId == 5) {
            if (!e.receiverObservedContribution() || !e.expectedLedgerIdObserved()
                || e.expectedLedgerId() == null || e.receiverObservationEpoch() < publishedEpoch) {
                return fail("receiver_provenance_not_observed");
            }
        }
        stageId++;
        if (stageId == Phase10ObservationContract.STAGE_DIMENSION) state = State.COMPLETE;
        return true;
    }

    public synchronized boolean abort(String reason) {
        if (state != State.ACTIVE) return false;
        return fail(requireText(reason, "reason"));
    }
    private boolean fail(String reason) { state = State.FAILED; failureReason = reason; return false; }
    public synchronized State state() { return state; }
    public synchronized String failureReason() { return failureReason; }
    public synchronized int stageId() { return stageId; }
    public synchronized long publishedEpochId() { return publishedEpoch; }
    public UUID agentA() { return agentA; }
    public UUID agentB() { return agentB; }
    private static String requireText(String value, String field) {
        if (value == null || value.isBlank()) throw new IllegalArgumentException(field + " is required");
        return value;
    }
}
