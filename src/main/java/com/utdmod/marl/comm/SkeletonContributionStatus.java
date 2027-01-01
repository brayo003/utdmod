package com.utdmod.marl.comm;

/** Lifecycle status of a skeleton contribution ledger entry. */
public enum SkeletonContributionStatus {
    /** Accepted into the working ledger by the authoritative sink; not yet published. */
    PROCESSED,
    /** Published atomically with a completed substrate epoch. */
    PUBLISHED,
    /** Expired or decayed below the retention threshold; no longer observable. */
    EXPIRED,
    /** Rejected at the authoritative sink boundary. */
    REJECTED
}
