package com.utdmod.api;

import org.junit.jupiter.api.Test;

import java.lang.reflect.Modifier;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

import net.minecraft.util.math.ChunkPos;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase F coverage for the read-only {@link UTDStateProvider} and its snapshot DTOs.
 *
 * <p>Split by what can be proven headlessly:
 * <ul>
 *   <li><b>Behavioural</b>: DTO immutability, availability semantics, the uninitialized/no-region
 *       factories, capability reporting and the null-world (unavailable) contract are exercised
 *       directly.</li>
 *   <li><b>Structural</b>: the per-chunk read paths require a live {@code ServerWorld}/server
 *       thread, which this test source set does not have, so the "never force-loads / empty for
 *       unloaded / server-thread only" contract is anchored to the implementation source — the
 *       same approach used by {@code ApiBoundaryRegressionTest} and
 *       {@code RegionEcologyVisualWiringTest}. Their runtime acceptance belongs to the server
 *       stage.</li>
 * </ul>
 */
class UTDStateProviderTest {

    private static final Path PROVIDER_IMPL =
        Path.of("src/main/java/com/utdmod/api/DefaultUTDStateProvider.java");

    private static final List<Class<?>> SNAPSHOT_RECORDS = List.of(
        SemanticSnapshot.class, EcologySnapshot.class, RegionSnapshot.class,
        GlobalSnapshot.class, CapabilityDescriptor.class);

    // ---- Immutability ----------------------------------------------------------------------

    @Test
    void snapshotDtosAreImmutableRecords() {
        for (Class<?> type : SNAPSHOT_RECORDS) {
            assertTrue(type.isRecord(), type.getSimpleName() + " must be a record");
            assertTrue(Modifier.isFinal(type.getModifiers()), type.getSimpleName() + " must be final");
            for (var field : type.getDeclaredFields()) {
                assertTrue(Modifier.isFinal(field.getModifiers()),
                    type.getSimpleName() + "." + field.getName() + " must be final");
                assertTrue(Modifier.isPrivate(field.getModifiers()),
                    type.getSimpleName() + "." + field.getName() + " must be private");
            }
            for (var method : type.getDeclaredMethods()) {
                boolean setterShaped = method.getName().startsWith("set") && method.getParameterCount() == 1;
                assertFalse(setterShaped,
                    type.getSimpleName() + " must not expose a setter: " + method.getName());
            }
        }
    }

    @Test
    void snapshotsExposeTheirValuesWithoutCopies() {
        SemanticSnapshot semantic = SemanticSnapshot.uninitialized("minecraft:overworld", 3, 4, 100L);
        assertEquals("minecraft:overworld", semantic.worldId());
        assertEquals(3, semantic.chunkX());
        assertEquals(4, semantic.chunkZ());
        assertEquals(100L, semantic.worldTick());
        assertEquals(0.0, semantic.activation());
        assertEquals("NONE", semantic.intentType());
        assertEquals(semantic, SemanticSnapshot.uninitialized("minecraft:overworld", 3, 4, 100L));
    }

    // ---- Availability semantics ------------------------------------------------------------

    @Test
    void availabilityStatesAreDistinct() {
        SnapshotAvailability[] values = SnapshotAvailability.values();
        assertEquals(4, values.length);
        assertEquals(4, Set.of(values).size());
        assertNotEquals(SnapshotAvailability.AVAILABLE, SnapshotAvailability.UNINITIALIZED);
        assertNotEquals(SnapshotAvailability.AVAILABLE, SnapshotAvailability.NO_REGION);
        assertNotEquals(SnapshotAvailability.UNINITIALIZED, SnapshotAvailability.NO_REGION);
        assertNotEquals(SnapshotAvailability.UNAVAILABLE, SnapshotAvailability.UNINITIALIZED);
    }

    @Test
    void uninitializedFactoriesNeverReportAvailable() {
        SemanticSnapshot semantics = SemanticSnapshot.uninitialized("minecraft:overworld", 3, 4, 100L);
        assertEquals(SnapshotAvailability.UNINITIALIZED, semantics.availability());

        EcologySnapshot ecology = EcologySnapshot.uninitialized("minecraft:overworld", 3, 4, 100L);
        assertEquals(SnapshotAvailability.UNINITIALIZED, ecology.availability());
        assertNull(ecology.dominantType(), "an uninitialized ecology snapshot has no dominant type");
        assertFalse(ecology.environmentInitialized());

        RegionSnapshot noRegion = RegionSnapshot.noRegion("minecraft:overworld", 3, 4, 100L);
        assertEquals(SnapshotAvailability.NO_REGION, noRegion.availability());
        assertEquals(0, noRegion.identityId());

        RegionSnapshot uninitialized = RegionSnapshot.uninitialized("minecraft:overworld", 3, 4, 100L);
        assertEquals(SnapshotAvailability.UNINITIALIZED, uninitialized.availability(),
            "a loaded chunk with no substrate must be UNINITIALIZED, not NO_REGION");
    }

    // ---- Provider reporting ----------------------------------------------------------------

    @Test
    void providerReportsVersionAndCapabilities() {
        UTDStateProvider provider = UTDStateProvider.serverThreadProvider();
        assertEquals(UTDStateProvider.API_VERSION, provider.getApiVersion());

        Set<String> ids = provider.getCapabilities().stream()
            .map(CapabilityDescriptor::id)
            .collect(Collectors.toSet());
        assertEquals(Set.of("substrate", "semantics", "modal", "ecology",
            "endogenous_coupling", "region", "global"), ids);
        for (CapabilityDescriptor descriptor : provider.getCapabilities()) {
            assertTrue(descriptor.version() >= 1, "capability versions start at 1");
        }
    }

    @Test
    void serverThreadProviderIsASingleton() {
        assertSame(UTDStateProvider.serverThreadProvider(), UTDStateProvider.serverThreadProvider());
    }

    // ---- Unavailable (null-world) contract -------------------------------------------------

    @Test
    void nullWorldYieldsEmptyForEveryFamily() {
        UTDStateProvider provider = UTDStateProvider.serverThreadProvider();
        ChunkPos pos = new ChunkPos(1, 2);
        assertTrue(provider.getSemantics(null, pos).isEmpty());
        assertTrue(provider.getEcology(null, pos).isEmpty());
        assertTrue(provider.getRegion(null, pos).isEmpty());
        assertTrue(provider.getGlobal(null).isEmpty());
    }

    @Test
    void nullChunkPositionYieldsEmpty() {
        UTDStateProvider provider = UTDStateProvider.serverThreadProvider();
        assertTrue(provider.getSemantics(null, null).isEmpty());
        assertTrue(provider.getEcology(null, null).isEmpty());
        assertTrue(provider.getRegion(null, null).isEmpty());
    }

    // ---- Capability descriptor validation --------------------------------------------------

    @Test
    void capabilityDescriptorValidatesItsInput() {
        assertThrows(IllegalArgumentException.class, () -> new CapabilityDescriptor("", 1));
        assertThrows(IllegalArgumentException.class, () -> new CapabilityDescriptor(null, 1));
        assertThrows(IllegalArgumentException.class, () -> new CapabilityDescriptor("x", 0));
        assertEquals(1, new CapabilityDescriptor("x", 1).version());
    }

    // ---- Structural: never force-loads, empty for unloaded, server-thread only -------------

    @Test
    void providerNeverForceLoadsChunks() throws Exception {
        String source = Files.readString(PROVIDER_IMPL);
        assertTrue(source.contains("isChunkLoaded"),
            "the provider must test chunk-loaded state before reading");
        assertFalse(source.contains("getChunk("),
            "the provider must never force-load a chunk to answer a query");
        assertFalse(source.contains("getChunkNow"),
            "the provider must never force-load a chunk to answer a query");
        assertTrue(source.contains("return Optional.empty();"),
            "an unloaded chunk or missing world must be signalled with Optional.empty()");
    }

    @Test
    void providerEnforcesServerThread() throws Exception {
        String source = Files.readString(PROVIDER_IMPL);
        assertTrue(source.contains("isOnThread()"),
            "the provider must assert the authoritative server-thread predicate");
        assertTrue(source.contains("IllegalStateException"),
            "an off-thread call must fail loudly rather than racing the tick loop");
    }
}
