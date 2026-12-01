package com.utdmod.integration.jade;

import com.utdmod.api.SnapshotAvailability;
import com.utdmod.api.UTDEnvironmentApi.Availability;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Companion-free, Minecraft-free presentation policy for the UTD Jade tooltip (Phase G, G-E).
 *
 * <p>It turns a {@link JadeSnapshotView} into the ordered list of tooltip lines, so the exact
 * presentation is unit-testable without Jade or a live client. The adapters own only the
 * translation: the server packs a view onto the wire, the client wraps these strings in
 * {@code Text} and appends them.
 *
 * <p>Missing state is never shown as a fabricated zero: {@code UNAVAILABLE},
 * {@code CHUNK_UNLOADED} and {@code UNINITIALIZED} are stated explicitly, and an uninitialized
 * ecology family is labelled rather than printed as {@code 0.000}.
 *
 * <p>G-03 / S5-C addition: when substrate and ecology are both available, the AWE-3 endogenous
 * coupling section is appended showing GM/GD/GS alongside substrate M/D/S for cross-reference.
 */
public final class JadeTooltipModel {

    static final String HEADER = "UTD";

    private JadeTooltipModel() {}

    /** @return the tooltip lines in display order; never {@code null}. A {@code null} view is
     *          rendered as the explicit unavailable state. */
    public static List<String> lines(JadeSnapshotView view) {
        JadeSnapshotView v = view == null ? JadeSnapshotView.unavailable() : view;
        List<String> out = new ArrayList<>();
        out.add(HEADER);

        Availability substrate = v.substrateAvailability();
        if (substrate == Availability.UNAVAILABLE) {
            out.add("  State: unavailable");
            return out;
        }
        if (substrate == Availability.CHUNK_UNLOADED) {
            out.add("  State: chunk not loaded");
            return out;
        }
        if (substrate == Availability.UNINITIALIZED) {
            out.add("  Substrate: uninitialized");
        } else {
            appendRegion(out, v, substrate);
            appendSubstrate(out, v);
        }
        appendEcology(out, v);
        appendCoupling(out, v);
        return out;
    }

    private static void appendRegion(List<String> out, JadeSnapshotView v, Availability substrate) {
        if (substrate == Availability.NO_REGION) {
            out.add("  Region: none");
            return;
        }
        out.add("  Region: " + v.regionState());
        out.add("  Identity: " + v.regionIdentity());
        out.add("  Age: " + v.regionAge());
        out.add("  Maturity: " + fmt(v.regionMaturity()));
        out.add("  Chunks: " + v.regionChunks());
    }

    private static void appendSubstrate(List<String> out, JadeSnapshotView v) {
        out.add("  Substrate");
        out.add("    Tension: " + fmt(v.localTension()));
        out.add("    Activation: " + fmt(v.activation()));
        out.add("    Memory: " + fmt(v.memory()));
        out.add("    Field depth: " + fmt(v.fieldDepth()));
        out.add("    Structural resistance: " + fmt(v.structuralResistance()));
    }

    private static void appendEcology(List<String> out, JadeSnapshotView v) {
        SnapshotAvailability ecology = v.ecologyAvailability();
        out.add("  Ecology");
        if (ecology == SnapshotAvailability.AVAILABLE) {
            out.add("    Succession: " + v.successionStage());
            out.add("    Stability: " + fmt(v.ecologicalStability()));
            out.add("    Vegetation: " + fmt(v.vegetationCondition()));
            out.add("    Degradation: " + fmt(v.degradationProgress()));
            out.add("    Recovery: " + fmt(v.recoveryProgress()));
        } else if (ecology == SnapshotAvailability.UNINITIALIZED) {
            out.add("    State: uninitialized");
        } else {
            out.add("    State: unavailable");
        }
    }

    /** Append AWE-3 endogenous coupling section when both substrate and ecology are available. */
    private static void appendCoupling(List<String> out, JadeSnapshotView v) {
        Availability substrate = v.substrateAvailability();
        SnapshotAvailability ecology = v.ecologyAvailability();
        if (substrate != Availability.AVAILABLE || ecology != SnapshotAvailability.AVAILABLE) {
            return;
        }
        out.add("  Endogenous coupling");
        out.add("    Organic memory forcing (GM): " + fmt(v.organicMemoryForcing()));
        out.add("    Structural depth forcing (GD): " + fmt(v.structuralDepthForcing()));
        out.add("    Structural resistance forcing (GS): " + fmt(v.structuralResistanceForcing()));
    }

    private static String fmt(double value) {
        return String.format(Locale.ROOT, "%.3f", value);
    }
}
