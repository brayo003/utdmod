package com.utdmod.integration.jade;

import com.utdmod.api.EcologySnapshot;
import com.utdmod.api.SnapshotAvailability;
import com.utdmod.api.UTDEnvironmentApi.Availability;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;
import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.ecology.EcologicalEndogenousCoupling;
import com.utdmod.ecology.LocalEcologyState;
import com.utdmod.api.UTDStateProvider;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;

/**
 * Wire codec between a {@link JadeSnapshotView} and the {@code NbtCompound} Jade synchronizes from
 * the server to the client (Phase G, G-E).
 *
 * <p>The state is written under a single namespaced child compound so UTD never collides with
 * another provider's keys, and only the fields the tooltip needs are written
 * (blaac §22: avoid excessive network synchronization).
 *
 * <p>Reading is total: a missing, empty or malformed payload yields {@code null} (the client then
 * renders no UTD section), while a complete payload yields the exact view. Enum values are parsed
 * defensively — an unknown name degrades to the explicit unavailable state rather than throwing.
 *
 * <p>G-03 / S5-C addition: the view now includes AWE-3 endogenous coupling fields (GM, GD, GS)
 * so the tooltip can cross-reference them against substrate Memory, Depth and Structural Resistance.
 */
public final class JadeSnapshotCodec {

    /** Root key of the UTD child compound inside Jade's shared server-data compound. */
    public static final String KEY = "utdmod";

    private static final String K_SUBSTRATE = "subA";
    private static final String K_TENSION = "t";
    private static final String K_ACTIVATION = "a";
    private static final String K_MEMORY = "m";
    private static final String K_DEPTH = "d";
    private static final String K_RESISTANCE = "res";
    private static final String K_REGION_ID = "rid";
    private static final String K_REGION_STATE = "rstate";
    private static final String K_REGION_AGE = "rage";
    private static final String K_REGION_MATURITY = "rmat";
    private static final String K_REGION_CHUNKS = "rchunks";
    private static final String K_ECOLOGY = "ecoA";
    private static final String K_STAGE = "stage";
    private static final String K_STABILITY = "stab";
    private static final String K_VEGETATION = "veg";
    private static final String K_DEGRADATION = "deg";
    private static final String K_RECOVERY = "rec";
    private static final String K_GM = "gm";
    private static final String K_GD = "gd";
    private static final String K_GS = "gs";

    private JadeSnapshotCodec() {}

    /**
     * Project the authoritative server-side snapshots down to the tooltip view.
     *
     * @param env      substrate/region snapshot; {@code null} → unavailable
     * @param ecology  ecology snapshot; {@code null} → ecology reported unavailable (never a zero)
     */
    public static JadeSnapshotView fromEnvironment(EnvironmentSnapshot env, EcologySnapshot ecology) {
        if (env == null) {
            return JadeSnapshotView.unavailable();
        }
        EndogenousSource signal = EndogenousSource.NONE;
        if (ecology != null && ecology.environmentInitialized()) {
            // Reconstruct the local ecological state needed for the coupling signal.
            // The EcologySnapshot carries all required inputs: litter, soilMaturity, tree, shrub, habitatComplexity.
            signal = EcologicalEndogenousCoupling.signalFromInputs(
                ecology.litter(), ecology.soilMaturity(),
                ecology.tree(), ecology.shrub(), ecology.habitatComplexity());
        }
        if (ecology == null) {
            return new JadeSnapshotView(
                env.availability(),
                env.localTension(), env.activation(), env.memory(),
                env.fieldDepth(), env.structuralResistance(),
                env.regionIdentity(), env.regionState(), env.regionAge(),
                env.regionMaturity(), env.regionChunks(),
                SnapshotAvailability.UNAVAILABLE, "NONE", 0.0, 0.0, 0.0, 0.0,
                signal.organicMemoryForcing(), signal.structuralDepthForcing(), signal.structuralResistanceForcing());
        }
        return new JadeSnapshotView(
            env.availability(),
            env.localTension(), env.activation(), env.memory(),
            env.fieldDepth(), env.structuralResistance(),
            env.regionIdentity(), env.regionState(), env.regionAge(),
            env.regionMaturity(), env.regionChunks(),
            ecology.availability(), ecology.stage(),
            ecology.ecologicalStability(), ecology.vegetationCondition(),
            ecology.degradationProgress(), ecology.recoveryProgress(),
            signal.organicMemoryForcing(), signal.structuralDepthForcing(), signal.structuralResistanceForcing());
    }

    /** Write the view into Jade's shared server-data compound under {@link #KEY}. */
    public static void write(NbtCompound root, JadeSnapshotView view) {
        if (root == null || view == null) {
            return;
        }
        NbtCompound c = new NbtCompound();
        c.putString(K_SUBSTRATE, view.substrateAvailability().name());
        c.putDouble(K_TENSION, view.localTension());
        c.putDouble(K_ACTIVATION, view.activation());
        c.putDouble(K_MEMORY, view.memory());
        c.putDouble(K_DEPTH, view.fieldDepth());
        c.putDouble(K_RESISTANCE, view.structuralResistance());
        c.putInt(K_REGION_ID, view.regionIdentity());
        c.putString(K_REGION_STATE, view.regionState() == null ? "NONE" : view.regionState());
        c.putInt(K_REGION_AGE, view.regionAge());
        c.putDouble(K_REGION_MATURITY, view.regionMaturity());
        c.putInt(K_REGION_CHUNKS, view.regionChunks());
        c.putString(K_ECOLOGY, view.ecologyAvailability().name());
        c.putString(K_STAGE, view.successionStage() == null ? "NONE" : view.successionStage());
        c.putDouble(K_STABILITY, view.ecologicalStability());
        c.putDouble(K_VEGETATION, view.vegetationCondition());
        c.putDouble(K_DEGRADATION, view.degradationProgress());
        c.putDouble(K_RECOVERY, view.recoveryProgress());
        c.putDouble(K_GM, view.organicMemoryForcing());
        c.putDouble(K_GD, view.structuralDepthForcing());
        c.putDouble(K_GS, view.structuralResistanceForcing());
        root.put(KEY, c);
    }

    /** @return the decoded view, or {@code null} when no complete UTD payload is present. */
    public static JadeSnapshotView read(NbtCompound root) {
        if (root == null || !root.contains(KEY)) {
            return null;
        }
        NbtCompound c = root.getCompound(KEY);
        if (c.isEmpty()) {
            return null;
        }
        return new JadeSnapshotView(
            parse(Availability.class, c.getString(K_SUBSTRATE), Availability.UNAVAILABLE),
            c.getDouble(K_TENSION), c.getDouble(K_ACTIVATION), c.getDouble(K_MEMORY),
            c.getDouble(K_DEPTH), c.getDouble(K_RESISTANCE),
            c.getInt(K_REGION_ID), c.getString(K_REGION_STATE), c.getInt(K_REGION_AGE),
            c.getDouble(K_REGION_MATURITY), c.getInt(K_REGION_CHUNKS),
            parse(SnapshotAvailability.class, c.getString(K_ECOLOGY), SnapshotAvailability.UNAVAILABLE),
            c.getString(K_STAGE), c.getDouble(K_STABILITY), c.getDouble(K_VEGETATION),
            c.getDouble(K_DEGRADATION), c.getDouble(K_RECOVERY),
            c.getDouble(K_GM), c.getDouble(K_GD), c.getDouble(K_GS));
    }

    private static <E extends Enum<E>> E parse(Class<E> type, String name, E fallback) {
        if (name == null || name.isEmpty()) {
            return fallback;
        }
        try {
            return Enum.valueOf(type, name);
        } catch (IllegalArgumentException unknown) {
            return fallback;
        }
    }
}
