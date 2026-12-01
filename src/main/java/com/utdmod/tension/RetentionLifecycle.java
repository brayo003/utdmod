package com.utdmod.tension;

/**
 * A5 — explicit lifecycle classification for retained substrate states.
 *
 * <p>The three existing boundary classes ({@link SubstrateMutationBoundary.RetentionClass#TRANSIENT},
 * {@link SubstrateMutationBoundary.RetentionClass#LIVE}, {@link
 * SubstrateMutationBoundary.RetentionClass#DORMANT}) describe <em>how</em> a state currently exists.
 * This enum describes <em>what the retention policy intends to do with it</em>, which is a strictly
 * finer classification:
 *
 * <ul>
 *   <li>{@link #ACTIVE} — participating in normal simulation (loaded, or freshly created). Must never
 *       be archived or expired.</li>
 *   <li>{@link #DORMANT} — retained for historical continuity but not loaded; still eligible to
 *       become active again on reload.</li>
 *   <li>{@link #EXPIRED} — dormant beyond {@code dormantExpirationTicks}; eligible for archival. Not
 *       yet removed from the working set.</li>
 *   <li>{@link #ARCHIVED} — moved out of the working set into the lossless archive; its history is
 *       preserved and it can be restored to dormant.</li>
 * </ul>
 */
public enum RetentionLifecycle {
    /** Loaded or freshly created; participating in simulation. */
    ACTIVE,
    /** Retained, not loaded, still within the dormancy window; restorable to active. */
    DORMANT,
    /** Dormant beyond the expiration window; eligible for archival. */
    EXPIRED,
    /** Preserved in the archive; no longer resident in the working set. */
    ARCHIVED
}
