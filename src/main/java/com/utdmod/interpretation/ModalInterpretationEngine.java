package com.utdmod.interpretation;

import com.utdmod.tension.AspectType;
import com.utdmod.tension.ModalState;

import java.util.EnumMap;
import java.util.Map;

/**
 * Derives multi-aspect semantics from {@link ModalState}.
 * Preserves the full vector; does not collapse to a single sum for consumers.
 */
public class ModalInterpretationEngine {

    private static final double DOMINANCE_MIN = 0.05;

    public static ModalSemantics compute(ModalState modal) {
        if (modal == null) {
            return null;
        }

        EnumMap<AspectType, Double> signature = new EnumMap<>(AspectType.class);
        AspectType dominant = null;
        AspectType secondary = null;
        double dominantVal = 0.0;
        double secondaryVal = 0.0;
        boolean any = false;

        for (AspectType aspect : AspectType.values()) {
            double v = modal.getIntensity(aspect);
            signature.put(aspect, v);
            if (v > 0.0) {
                any = true;
            }
            if (v > dominantVal) {
                secondary = dominant;
                secondaryVal = dominantVal;
                dominant = aspect;
                dominantVal = v;
            } else if (v > secondaryVal) {
                secondary = aspect;
                secondaryVal = v;
            }
        }

        if (!any) {
            return new ModalSemantics(0.0, 0.0, null, 0.0, null, signature);
        }

        AspectType reportedDominant = dominantVal > DOMINANCE_MIN ? dominant : null;
        double dominanceMag = reportedDominant == null ? 0.0
            : Math.max(0.0, dominantVal - secondaryVal);
        AspectType reportedSecondary = (secondaryVal > DOMINANCE_MIN
            && secondary != reportedDominant) ? secondary : null;

        return new ModalSemantics(
            signature.get(AspectType.EXTRACTIVE),
            signature.get(AspectType.COMBATIVE),
            reportedDominant,
            dominanceMag,
            reportedSecondary,
            signature);
    }

    /** Equal-total vectors must remain distinguishable by signature, not only by sum. */
    public static boolean signaturesDistinguishable(Map<AspectType, Double> a,
                                                    Map<AspectType, Double> b,
                                                    double eps) {
        if (a == null || b == null) {
            return a != b;
        }
        for (AspectType aspect : AspectType.values()) {
            double va = a.getOrDefault(aspect, 0.0);
            double vb = b.getOrDefault(aspect, 0.0);
            if (Math.abs(va - vb) > eps) {
                return true;
            }
        }
        return false;
    }
}
