package com.utdmod.marl.comm;

import com.utdmod.marl.SkeletonAction;

import java.util.Collections;
import java.util.List;

/** Inspectable deterministic coordination evaluation from published substrate state only. */
public final class CoordinationEvaluation {
    private final boolean eligible;
    private final String reason;
    private final SkeletonAction recommendedAction;
    private final String dominantKind;
    private final double salience;
    private final double rawLedgerSalience;
    private final long publishedEpochId;
    private final long publishedTick;
    private final double publishedActivation;
    private final boolean publishedSubstratePresent;
    private final List<SkeletonContribution> observed;

    public CoordinationEvaluation(boolean eligible, String reason,
                                  SkeletonAction recommendedAction, String dominantKind,
                                  double salience, double rawLedgerSalience,
                                  long publishedEpochId, long publishedTick,
                                  double publishedActivation, boolean publishedSubstratePresent,
                                  List<SkeletonContribution> observed) {
        this.eligible = eligible;
        this.reason = reason;
        this.recommendedAction = recommendedAction;
        this.dominantKind = dominantKind;
        this.salience = salience;
        this.rawLedgerSalience = rawLedgerSalience;
        this.publishedEpochId = publishedEpochId;
        this.publishedTick = publishedTick;
        this.publishedActivation = publishedActivation;
        this.publishedSubstratePresent = publishedSubstratePresent;
        this.observed = observed == null ? List.of()
            : Collections.unmodifiableList(new java.util.ArrayList<>(observed));
    }

    public boolean eligible() { return eligible; }
    public String reason() { return reason; }
    public SkeletonAction recommendedAction() { return recommendedAction; }
    public String dominantKind() { return dominantKind; }
    public double salience() { return salience; }
    public double rawLedgerSalience() { return rawLedgerSalience; }
    public long publishedEpochId() { return publishedEpochId; }
    public long publishedTick() { return publishedTick; }
    public double publishedActivation() { return publishedActivation; }
    public boolean publishedSubstratePresent() { return publishedSubstratePresent; }
    public List<SkeletonContribution> observed() { return observed; }
}
