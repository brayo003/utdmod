package com.utdmod.interpretation;

import com.utdmod.tension.AspectType;

import java.util.Collections;
import java.util.EnumMap;
import java.util.Map;

/**
 * Aspect-aware modal semantics: full vector plus dominant / secondary channels.
 * Legacy {@link #extractiveIntensity} / {@link #combativeIntensity} fields remain for actuators.
 */
public final class ModalSemantics {
    public final double extractiveIntensity;
    public final double combativeIntensity;
    public final AspectType dominantAspect;
    public final double dominanceMagnitude;
    public final AspectType secondaryAspect;
    public final Map<AspectType, Double> aspectSignature;
    public final double totalIntensity;

    public ModalSemantics(double extractiveIntensity, double combativeIntensity,
                          AspectType dominantAspect, double dominanceMagnitude) {
        this(extractiveIntensity, combativeIntensity, dominantAspect, dominanceMagnitude,
            null, buildLegacySignature(extractiveIntensity, combativeIntensity));
    }

    public ModalSemantics(double extractiveIntensity, double combativeIntensity,
                          AspectType dominantAspect, double dominanceMagnitude,
                          AspectType secondaryAspect,
                          Map<AspectType, Double> aspectSignature) {
        this.extractiveIntensity = extractiveIntensity;
        this.combativeIntensity = combativeIntensity;
        this.dominantAspect = dominantAspect;
        this.dominanceMagnitude = dominanceMagnitude;
        this.secondaryAspect = secondaryAspect;
        EnumMap<AspectType, Double> copy = new EnumMap<>(AspectType.class);
        if (aspectSignature != null) {
            copy.putAll(aspectSignature);
        }
        this.aspectSignature = Collections.unmodifiableMap(copy);
        double sum = 0.0;
        for (double v : copy.values()) {
            sum += v;
        }
        this.totalIntensity = sum;
    }

    public double intensity(AspectType aspect) {
        if (aspect == null) {
            return 0.0;
        }
        return aspectSignature.getOrDefault(aspect, 0.0);
    }

    private static Map<AspectType, Double> buildLegacySignature(double extractive, double combative) {
        EnumMap<AspectType, Double> m = new EnumMap<>(AspectType.class);
        m.put(AspectType.EXTRACTIVE, extractive);
        m.put(AspectType.COMBATIVE, combative);
        return m;
    }
}
