package com.utdmod.marl.phase10;

import java.util.List;
import java.util.Objects;
import java.util.UUID;

public final class Phase10StageScheduler {
    public static final int A_PRIVATE_SEND = 0;
    public static final int A_RETURN = 1;
    public static final int B_RECEIVE_A = 2;
    public static final int B_RETURN = 3;
    public static final int B_PRIVATE_SEND = 4;
    public static final int A_RECEIVE_B = 5;

    public record StageContext(String episodeId, int stageId, String stageName,
                               UUID eligibleAgentId, long publishedEpochId) {}

    /** Evidence supplied by the environment after measurement; never contains a cue/action hint. */
    public record StageEvidence(String decisionId, String executionId, boolean commandAccepted,
                                boolean physicalResponseObserved, boolean destinationReached,
                                boolean contributionAccepted, boolean contributionPublished,
                                long contributionPublicationEpoch, long receiverObservationEpoch,
                                boolean receiverObservedContribution) {}

    private static final List<String> NAMES = List.of(Phase10ObservationContract.STAGE_NAMES);
    private final String episodeId;
    private final UUID agentA;
    private final UUID agentB;
    private int stageId;
    private long publishedEpochId;
    private boolean failed;

    public Phase10StageScheduler(String episodeId, UUID agentA, UUID agentB,
                                 long initialPublishedEpochId) {
        this.episodeId = Objects.requireNonNull(episodeId, "episodeId");
        this.agentA = Objects.requireNonNull(agentA, "agentA");
        this.agentB = Objects.requireNonNull(agentB, "agentB");
        if (agentA.equals(agentB)) throw new IllegalArgumentException("agent UUIDs must differ");
        this.publishedEpochId = initialPublishedEpochId;
    }

    public synchronized StageContext context() {
        if (stageId >= NAMES.size() || failed) return null;
        UUID eligible = (stageId == B_RECEIVE_A || stageId == B_RETURN || stageId == B_PRIVATE_SEND)
            ? agentB : agentA;
        return new StageContext(episodeId, stageId, NAMES.get(stageId), eligible, publishedEpochId);
    }

    /** Advance only after the caller verifies stage evidence and (for receive stages) provenance. */
    public synchronized boolean completeStage(StageEvidence evidence) {
        if (context() == null || evidence == null) return false;
        if (evidence.decisionId() == null || evidence.executionId() == null
            || !evidence.commandAccepted() || !evidence.physicalResponseObserved()
            || !evidence.destinationReached()) {
            failed = true;
            return false;
        }
        boolean sendStage = stageId == A_PRIVATE_SEND || stageId == B_PRIVATE_SEND;
        boolean receiveStage = stageId == B_RECEIVE_A || stageId == A_RECEIVE_B;
        if (sendStage && (!evidence.contributionAccepted() || !evidence.contributionPublished()
            || evidence.contributionPublicationEpoch() <= publishedEpochId)) {
            failed = true;
            return false;
        }
        if (receiveStage && (!evidence.receiverObservedContribution()
            || evidence.receiverObservationEpoch() < evidence.contributionPublicationEpoch())) {
            failed = true;
            return false;
        }
        if (sendStage) publishedEpochId = evidence.contributionPublicationEpoch();
        else publishedEpochId = Math.max(publishedEpochId, evidence.receiverObservationEpoch());
        stageId++;
        return true;
    }

    public synchronized boolean complete() { return !failed && stageId == NAMES.size(); }
    public synchronized boolean failed() { return failed; }
    public synchronized int stageId() { return stageId; }
    public synchronized long publishedEpochId() { return publishedEpochId; }
}
