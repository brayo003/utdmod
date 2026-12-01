package com.utdmod.api;

import java.util.Collection;
import java.util.Optional;

import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

/**
 * Read-only, server-thread state provider for companion mods.
 *
 * <p>This is the provider half of the companion architecture: it exposes <em>immutable</em>
 * snapshots of UTD state without leaking mutable internals and without ever force-loading a chunk.
 *
 * <p>Contract:
 * <ul>
 *   <li>Every method is server-thread only. An off-thread call throws {@link IllegalStateException}
 *       (the check is skipped for worlds with no owning server, which exist only in headless
 *       harnesses).</li>
 *   <li>An unloaded chunk is signalled with {@link Optional#empty()}; the chunk is never
 *       force-loaded to answer a query.</li>
 *   <li>A loaded chunk with no stored state of the requested family is a present snapshot carrying
 *       {@link SnapshotAvailability#UNINITIALIZED}, not a synthetic zero record.</li>
 *   <li>Returned snapshots are immutable records; reading them never mutates world or substrate
 *       state.</li>
 * </ul>
 *
 * <p>API version is explicit so a companion can refuse an incompatible UTD build instead of
 * guessing. Additive snapshot fields do not bump {@link #API_VERSION}; a breaking contract change
 * does.
 */
public interface UTDStateProvider {

    /** Bumped only when an existing method's contract changes; additive fields do not bump. */
    int API_VERSION = 1;

    /** Capability id of {@link #getSubstrate}. */
    String CAPABILITY_SUBSTRATE = "substrate";
    /** Capability id of {@link #getSemantics}. */
    String CAPABILITY_SEMANTICS = "semantics";
    /** Capability id of {@link #getModal}. */
    String CAPABILITY_MODAL = "modal";
    /** Capability id of {@link #getEcology}. */
    String CAPABILITY_ECOLOGY = "ecology";
    /** Capability id of {@link #getEndogenousCoupling}. */
    String CAPABILITY_ENDOGENOUS_COUPLING = "endogenous_coupling";
    /** Capability id of {@link #getRegion}. */
    String CAPABILITY_REGION = "region";
    /** Capability id of {@link #getGlobal}. */
    String CAPABILITY_GLOBAL = "global";

    /** @return this provider's contract version; compare against {@link #API_VERSION}. */
    int getApiVersion();

    /**
     * Raw substrate state for one chunk: A, M, D, T, S, B, local tension and traversal exposure.
     *
     * @return {@code Optional.empty()} for an unloaded chunk or a null argument; otherwise a
     *         present snapshot, {@link SnapshotAvailability#UNINITIALIZED} when the chunk has no
     *         stored substrate state
     */
    Optional<SubstrateSnapshot> getSubstrate(ServerWorld world, ChunkPos pos);

    /**
     * Semantic interpretation for one chunk.
     *
     * @return {@code Optional.empty()} for an unloaded chunk or a null argument; otherwise a present
     *         snapshot, {@link SnapshotAvailability#UNINITIALIZED} when the chunk has no stored
     *         interpretation
     */
    Optional<SemanticSnapshot> getSemantics(ServerWorld world, ChunkPos pos);

    /**
     * Modal aspect state for one chunk.
     *
     * <p>Returns a present snapshot with {@link SnapshotAvailability#UNAVAILABLE} when modal is
     * disabled in this UTD configuration; never returns {@code Optional.empty()} for a loaded
     * chunk. Returns {@code Optional.empty()} only for an unloaded chunk or null argument.
     *
     * @return {@code Optional.empty()} for an unloaded chunk or null; otherwise a present
     *         snapshot (AVAILABLE, UNINITIALIZED, or UNAVAILABLE)
     */
    Optional<ModalSnapshot> getModal(ServerWorld world, ChunkPos pos);

    /**
     * Ecological state for one chunk.
     *
     * @return {@code Optional.empty()} for an unloaded chunk or a null argument; otherwise a present
     *         snapshot, {@link SnapshotAvailability#UNINITIALIZED} when the chunk has no local unit
     */
    Optional<EcologySnapshot> getEcology(ServerWorld world, ChunkPos pos);

    /**
     * Endogenous ecological-to-substrate coupling for one chunk.
     *
     * <p>Exposes the two forcing signals (organic memory forcing and structural depth forcing) that
     * the ecological layer contributes to substrate integration. Useful for observing whether a
     * mature ecosystem is actively sustaining substrate state.
     *
     * @return {@code Optional.empty()} for an unloaded chunk or null; otherwise a present snapshot,
     *         {@link SnapshotAvailability#UNINITIALIZED} when the chunk has no ecology state
     */
    Optional<EndogenousCouplingSnapshot> getEndogenousCoupling(ServerWorld world, ChunkPos pos);

    /**
     * Region owning one chunk.
     *
     * @return {@code Optional.empty()} for an unloaded chunk or a null argument; otherwise a present
     *         snapshot, {@link SnapshotAvailability#NO_REGION} when the chunk is loaded with valid
     *         substrate but below the region-formation threshold
     */
    Optional<RegionSnapshot> getRegion(ServerWorld world, ChunkPos pos);

    /**
     * World-wide global state.
     *
     * @return {@code Optional.empty()} when no world is supplied; otherwise a present snapshot
     */
    Optional<GlobalSnapshot> getGlobal(ServerWorld world);

    /** The snapshot families this provider supports, with their contract versions. */
    Collection<CapabilityDescriptor> getCapabilities();

    /** @return the default read-only provider backing this API version. */
    static UTDStateProvider serverThreadProvider() {
        return DefaultUTDStateProvider.INSTANCE;
    }
}
