package com.utdmod.integration.jade;

import com.utdmod.api.EcologySnapshot;
import com.utdmod.api.SnapshotAvailability;
import com.utdmod.api.UTDEnvironmentApi.Availability;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.ecology.EcologicalEndogenousCoupling;
import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;

import net.minecraft.nbt.NbtCompound;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase G (G-E) proof for the Jade integration.
 *
 * <p>Split by what can be proven headlessly, mirroring {@code ScriptorActuationTest}:
 * <ul>
 *   <li><b>Behavioural</b>: the companion-free presentation ({@link JadeTooltipModel}) and the wire
 *       codec ({@link JadeSnapshotCodec}) are exercised directly. The {@code modCompileOnly} Jade jar
 *       is on the test <em>compile</em> classpath but not the test <em>runtime</em> classpath, so the
 *       Jade-typed adapters cannot be instantiated here.</li>
 *   <li><b>Structural</b>: the plugin, its entrypoint wiring and its client/server separation are
 *       anchored to their source contract.</li>
 * </ul>
 */
class JadeIntegrationTest {

    private static final Path PLUGIN =
        Path.of("src/main/java/com/utdmod/integration/jade/UTDJadePlugin.java");
    private static final Path SERVER_PROVIDER =
        Path.of("src/main/java/com/utdmod/integration/jade/UTDServerDataProvider.java");
    private static final Path CLIENT_TOOLTIP =
        Path.of("src/main/java/com/utdmod/integration/jade/UTDClientTooltip.java");
    private static final Path FABRIC_MOD = Path.of("src/main/resources/fabric.mod.json");
    private static final Path MAIN_ENTRYPOINT = Path.of("src/main/java/com/utdmod/UTDMod.java");

    // ---- presentation: available ----------------------------------------------------------

    @Test
    void tooltipRendersFullAuthoritativeState() {
        JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
            env(Availability.AVAILABLE, 0.3, 0.2, 0.1, 0.5, 0.4, 7, "ANCIENT", 120, 0.75, 9),
            eco(SnapshotAvailability.AVAILABLE, "MATURE", 0.6, 0.8, 0.2, 0.5));

        List<String> lines = JadeTooltipModel.lines(view);

        assertEquals("UTD", lines.get(0));
        for (String expected : List.of(
            "  Region: ANCIENT",
            "  Identity: 7",
            "  Age: 120",
            "  Maturity: 0.750",
            "  Chunks: 9",
            "  Substrate",
            "    Tension: 0.300",
            "    Activation: 0.200",
            "    Memory: 0.100",
            "    Field depth: 0.500",
            "    Structural resistance: 0.400",
            "  Ecology",
            "    Succession: MATURE",
            "    Stability: 0.600",
            "    Vegetation: 0.800",
            "    Degradation: 0.200",
            "    Recovery: 0.500")) {
            assertTrue(lines.contains(expected), "tooltip must contain '" + expected + "'");
        }
    }

    @Test
    void tooltipMarksNoRegionWithoutFabricatingRegionFields() {
        JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
            env(Availability.NO_REGION, 0.3, 0.2, 0.1, 0.5, 0.4, 0, "NONE", 0, 0.0, 0),
            null);

        List<String> lines = JadeTooltipModel.lines(view);

        assertTrue(lines.contains("  Region: none"), "a below-threshold chunk has no region");
        assertTrue(lines.contains("    Tension: 0.300"), "substrate is still valid");
        assertFalse(lines.contains("  Identity: 0"), "no region → no fabricated identity line");
        assertTrue(lines.contains("    State: unavailable"),
            "an absent ecology family is stated, never printed as zeros");
    }

    // ---- presentation: explicit missing state ----------------------------------------------

    @Test
    void tooltipStatesUninitializedSubstrateExplicitly() {
        JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
            env(Availability.UNINITIALIZED, 0.0, 0.0, 0.0, 0.0, 0.0, 0, "NONE", 0, 0.0, 0),
            null);

        List<String> lines = JadeTooltipModel.lines(view);

        assertTrue(lines.contains("  Substrate: uninitialized"));
        assertFalse(lines.stream().anyMatch(l -> l.contains("Tension")),
            "missing state must never appear as a fabricated zero substrate");
    }

    @Test
    void tooltipStatesUnavailableAndUnloadedExplicitly() {
        assertTrue(JadeTooltipModel.lines(JadeSnapshotView.unavailable()).contains("  State: unavailable"));
        assertTrue(JadeTooltipModel.lines(JadeSnapshotView.chunkUnloaded()).contains("  State: chunk not loaded"));

        List<String> nullView = JadeTooltipModel.lines(null);
        assertEquals("UTD", nullView.get(0));
        assertTrue(nullView.contains("  State: unavailable"));
        assertFalse(nullView.stream().anyMatch(l -> l.contains("Tension")));
    }

    @Test
    void tooltipStatesUninitializedEcologyExplicitly() {
        JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
            env(Availability.AVAILABLE, 0.3, 0.2, 0.1, 0.5, 0.4, 7, "ANCIENT", 120, 0.75, 9),
            eco(SnapshotAvailability.UNINITIALIZED, "NONE", 0.0, 0.0, 0.0, 0.0));

        List<String> lines = JadeTooltipModel.lines(view);

        assertTrue(lines.contains("  Ecology"));
        assertTrue(lines.contains("    State: uninitialized"),
            "a chunk with no local ecological unit must be labelled, not printed as zero ecology");
        assertFalse(lines.stream().anyMatch(l -> l.contains("Succession")),
            "an uninitialized ecology family must not fabricate a succession stage");
        assertFalse(lines.stream().anyMatch(l -> l.contains("Stability")),
            "an uninitialized ecology family must not fabricate stability");
    }

    // ---- wire codec ------------------------------------------------------------------------

    @Test
    void codecRoundTripsEveryField() {
        JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
            env(Availability.AVAILABLE, 0.3, 0.2, 0.1, 0.5, 0.4, 7, "ANCIENT", 120, 0.75, 9),
            eco(SnapshotAvailability.AVAILABLE, "MATURE", 0.6, 0.8, 0.2, 0.5));

        NbtCompound root = new NbtCompound();
        JadeSnapshotCodec.write(root, view);
        JadeSnapshotView back = JadeSnapshotCodec.read(root);

        assertEquals(view, back, "the server→client payload must reproduce the view exactly");
    }

    @Test
    void codecIsNullSafeAndRejectsMissingPayload() {
        JadeSnapshotCodec.write(null, JadeSnapshotView.unavailable());
        JadeSnapshotCodec.write(new NbtCompound(), null);

        assertNull(JadeSnapshotCodec.read(null));
        assertNull(JadeSnapshotCodec.read(new NbtCompound()), "no UTD key → nothing to render");

        NbtCompound emptyChild = new NbtCompound();
        emptyChild.put(JadeSnapshotCodec.KEY, new NbtCompound());
        assertNull(JadeSnapshotCodec.read(emptyChild), "an empty child compound is not a payload");
    }

    @Test
    void codecReportsEcologyUnavailableWhenTheSnapshotIsAbsent() {
        JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
            env(Availability.AVAILABLE, 0.3, 0.2, 0.1, 0.5, 0.4, 7, "ANCIENT", 120, 0.75, 9),
            null);

        assertEquals(SnapshotAvailability.UNAVAILABLE, view.ecologyAvailability());
        NbtCompound root = new NbtCompound();
        JadeSnapshotCodec.write(root, view);
        assertEquals(SnapshotAvailability.UNAVAILABLE, JadeSnapshotCodec.read(root).ecologyAvailability());
    }

    @Test
    void codecDegradesUnknownEnumNamesToUnavailable() {
        NbtCompound child = new NbtCompound();
        child.putString("subA", "NOT_A_REAL_STATE");
        child.putString("ecoA", "ALSO_BOGUS");
        NbtCompound root = new NbtCompound();
        root.put(JadeSnapshotCodec.KEY, child);

        JadeSnapshotView view = JadeSnapshotCodec.read(root);
        assertNotNull(view);
        assertEquals(Availability.UNAVAILABLE, view.substrateAvailability());
        assertEquals(SnapshotAvailability.UNAVAILABLE, view.ecologyAvailability());
    }

    // ---- structural: plugin, entrypoint and isolation ---------------------------------------

    @Test
    void fabricMetadataDeclaresTheJadeEntrypoint() throws Exception {
        String json = Files.readString(FABRIC_MOD);
        assertTrue(json.contains("\"jade\""), "fabric.mod.json must declare the jade entrypoint");
        assertTrue(json.contains("com.utdmod.integration.jade.UTDJadePlugin"),
            "the jade entrypoint must point at the isolated plugin class");
        assertTrue(json.contains("\"suggests\""),
            "companion mods must be declared as soft suggestions, never hard dependencies");
    }

    @Test
    void pluginRegistersAgainstTheEntityTargetOnTheCorrectLifecycles() throws Exception {
        String source = Files.readString(PLUGIN);
        assertTrue(source.contains("implements IWailaPlugin"));
        assertTrue(source.contains("registerEntityDataProvider"),
            "the server side must install the data provider");
        assertTrue(source.contains("registerEntityComponent"),
            "the client side must install the tooltip component");
        assertTrue(source.contains("snownee.jade.api.WailaPlugin") || source.contains("@WailaPlugin"));
    }

    @Test
    void pluginRegistersBlockEntityProviderAndPlainBlockComponent() throws Exception {
        String source = Files.readString(PLUGIN);
        assertTrue(source.contains("registerBlockDataProvider"),
            "the server side must install a block-entity data provider");
        assertTrue(source.contains("UTDBlockServerDataProvider"));
        assertTrue(source.contains("BlockEntity.class"));
        assertTrue(source.contains("registerBlockComponent"),
            "the client side must install a plain-block tooltip component");
        assertTrue(source.contains("UTDBlockClientTooltip"));
        assertTrue(source.contains("Block.class"));
    }

    @Test
    void serverProviderNeverForceLoadsAndReadsOnlyAuthoritativeApis() throws Exception {
        String source = Files.readString(SERVER_PROVIDER);
        assertTrue(source.contains("isChunkLoaded"), "the provider must check the chunk is loaded");
        assertFalse(source.contains("getChunk("), "the provider must never force-load a chunk");
        assertTrue(source.contains("UTDEnvironmentApi.snapshot"));
        assertTrue(source.contains("getEcology"));
    }

    @Test
    void clientTooltipIsAnIsolatedClassReadingOnlySynchronizedData() throws Exception {
        assertTrue(Files.exists(CLIENT_TOOLTIP),
            "client-only Jade types must live in their own class (blaac §19)");
        String source = Files.readString(CLIENT_TOOLTIP);
        assertTrue(source.contains("IEntityComponentProvider"));
        assertTrue(source.contains("getServerData"),
            "the client must render synchronized server data, not query UTD itself");
        assertFalse(source.contains("UTDEnvironmentApi"),
            "the client tooltip must not read server-authoritative state directly");
    }

    @Test
    void mainEntrypointDoesNotReferenceJadeTypes() throws Exception {
        String source = Files.readString(MAIN_ENTRYPOINT);
        assertFalse(source.contains("snownee.jade"),
            "UTD's main entrypoint must not statically reference Jade");
        assertFalse(source.contains("UTDJadePlugin"),
            "Jade is discovered through its own entrypoint, not the mod initializer");
    }

    // ---- G-03 coupling fields ---------------------------------------------------------------

    @Test
    void codecComputesCouplingForcingFromAuthoritativeEcologyInputs() {
        EcologySnapshot ecology = ecoWithCouplingInputs(0.62, 0.48, 0.41, 0.33, 0.72);
        JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
            env(Availability.AVAILABLE, 0.3, 0.2, 0.1, 0.5, 0.4, 7, "GROWING", 120, 0.75, 9),
            ecology);

        EndogenousSource expected = EcologicalEndogenousCoupling.signalFromInputs(
            0.62, 0.48, 0.41, 0.33, 0.72);
        assertEquals(expected.organicMemoryForcing(), view.organicMemoryForcing(), 1e-12);
        assertEquals(expected.structuralDepthForcing(), view.structuralDepthForcing(), 1e-12);
        assertEquals(expected.structuralResistanceForcing(), view.structuralResistanceForcing(), 1e-12);
    }

    @Test
    void tooltipRendersCouplingSectionAgainstSubstrateAndEcology() {
        EcologySnapshot ecology = ecoWithCouplingInputs(0.62, 0.48, 0.41, 0.33, 0.72);
        JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
            env(Availability.AVAILABLE, 0.3, 0.2, 0.1, 0.5, 0.4, 7, "GROWING", 120, 0.75, 9),
            ecology);
        EndogenousSource expected = EcologicalEndogenousCoupling.signalFromInputs(
            0.62, 0.48, 0.41, 0.33, 0.72);

        List<String> lines = JadeTooltipModel.lines(view);

        assertTrue(lines.contains("  Endogenous coupling"));
        assertTrue(lines.contains("    Organic memory forcing (GM): " + fmt3(expected.organicMemoryForcing())));
        assertTrue(lines.contains("    Structural depth forcing (GD): " + fmt3(expected.structuralDepthForcing())));
        assertTrue(lines.contains("    Structural resistance forcing (GS): "
            + fmt3(expected.structuralResistanceForcing())));
    }

    @Test
    void tooltipOmitsCouplingSectionWhenEcologyIsUnavailable() {
        JadeSnapshotView view = JadeSnapshotCodec.fromEnvironment(
            env(Availability.AVAILABLE, 0.3, 0.2, 0.1, 0.5, 0.4, 7, "GROWING", 120, 0.75, 9),
            null);
        List<String> lines = JadeTooltipModel.lines(view);
        assertFalse(lines.contains("  Endogenous coupling"),
            "coupling must not be fabricated when the ecology family is absent");
    }

    // ---- fixtures --------------------------------------------------------------------------

    private static String fmt3(double value) {
        return String.format(Locale.ROOT, "%.3f", value);
    }

    private static EcologySnapshot ecoWithCouplingInputs(
        double litter, double soilMaturity, double tree, double shrub, double habitat) {
        return new EcologySnapshot(
            SnapshotAvailability.AVAILABLE, "minecraft:overworld", 0, 0, 0L,
            "MATURE", 2, "MATURE",
            0.2, 0.5, 0.0, 0.8, 0.0, 0.6, soilMaturity, 0L,
            true,
            0.0, 0.0, shrub, tree, 0.0, litter, habitat,
            0.0, "NONE", 0L, 0L);
    }

    private static EnvironmentSnapshot env(
        Availability availability, double tension, double activation, double memory,
        double depth, double resistance, int regionId, String regionState, int age,
        double maturity, int chunks) {
        return new EnvironmentSnapshot(
            availability, "minecraft:overworld", 0, 0,
            tension, activation, memory, depth, 0.0, resistance, 0.0,
            regionId, regionState, age, maturity, chunks,
            0L, 0L, 0L, 0L, 0L, 0L);
    }

    private static EcologySnapshot eco(
        SnapshotAvailability availability, String stage, double stability,
        double vegetation, double degradation, double recovery) {
        return new EcologySnapshot(
            availability, "minecraft:overworld", 0, 0, 0L,
            stage, 0, "NONE",
            degradation, recovery, 0.0, vegetation, 0.0, stability, 0.0, 0L,
            true,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, null, 0L, 0L);
    }
}
