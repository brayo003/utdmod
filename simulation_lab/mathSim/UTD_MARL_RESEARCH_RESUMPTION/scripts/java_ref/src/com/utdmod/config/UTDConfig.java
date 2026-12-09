package com.utdmod.config;

/**
 * Minimal offline stub of UTDConfig for the reference harness.
 *
 * Production defaults: gameplay tuning DISABLED, so ParameterSet.applyConfigOverrides() is never
 * invoked and every value below is inert. They are provided only so ParameterSet compiles and so
 * runtime() resolves the two ecological-S extension flags (both disabled by default).
 */
public final class UTDConfig {
    private UTDConfig() {}

    public static boolean substrateGameplayTuningEnabled = false;
    public static boolean substrateEcologicalStructuralResistanceEnabled = false;
    public static double substrateEcologicalStructuralResistanceGain = 0.0002;

    public static double substrateTransportGain = 0.08;
    public static double substrateActivationDecay = 0.45;
    public static double substrateMemoryGain = 0.02;
    public static double substrateMemoryDecay = 0.001;
    public static double substrateMemoryInfluence = 2.0;
    public static double substrateMemoryEffectK = 0.1;
    public static double substrateFieldDepthGain = 0.005;
    public static double substrateFieldDepthDecay = 0.0001;
    public static double substrateFieldDepthRadius = 0.0;
    public static double substrateFieldDepthEffectK = 0.1;
    public static double substrateTransportDistanceDecay = 1.0;
    public static double substrateClampMax = 4.0;
    public static double substrateReadinessScale = 1.0;
    public static double substrateFieldDepthReadinessScale = 1.0;
    public static double substrateLocalTensionBias = 0.0;
}
