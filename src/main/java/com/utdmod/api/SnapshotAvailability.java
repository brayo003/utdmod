package com.utdmod.api;

/**
 * Availability of one {@link UTDStateProvider} snapshot family.
 *
 * <p>Mirrors the semantics already established by {@link UTDEnvironmentApi.Availability}, but is
 * independent of it: a missing state is never reported as a genuine zero.
 *
 * <ul>
 *   <li>{@link #AVAILABLE} — the queried state exists and every numeric field is valid.</li>
 *   <li>{@link #UNINITIALIZED} — the chunk is loaded but has no stored state of this family. The
 *       numeric fields are 0, which is deliberately distinct from a real zero-valued record.</li>
 *   <li>{@link #NO_REGION} — the chunk has stored substrate state but no active region; region
 *       fields are 0 while the chunk is otherwise valid.</li>
 *   <li>{@link #UNAVAILABLE} — no world was supplied.</li>
 * </ul>
 *
 * <p>An <em>unloaded chunk</em> is never represented by a snapshot with one of these values: the
 * provider signals it with {@code Optional.empty()} and never force-loads the chunk.
 */
public enum SnapshotAvailability {
    AVAILABLE,
    UNINITIALIZED,
    NO_REGION,
    UNAVAILABLE
}
