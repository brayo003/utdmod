package com.utdmod.config;

public class UTDConfig {
    public static final int SIGNAL_SMOOTHING = 10;
    public static final boolean ENABLE_PROFILING = true;
    public static final double regionActiveTensionThreshold = 0.35;

    /**
     * When false (default), substrate integration uses validated laboratory ParameterSet defaults only.
     * When true, {@link com.utdmod.tension.ParameterSet#applyConfigOverrides()} may replace exposed knobs.
     */
    public static boolean substrateGameplayTuningEnabled = false;

    // Gameplay-tuning overrides (inactive unless substrateGameplayTuningEnabled is true)
    public static double substrateTransportGain = 0.08;
    public static double substrateActivationDecay = 0.45;
    public static double substrateMemoryGain = 0.02;
    public static double substrateMemoryDecay = 0.0002;  // tuned 2026-10-24: 5x slower for gameplay persistence
    public static double substrateMemoryInfluence = 2.0;
    public static double substrateReadinessScale = 1.0;
    public static double substrateTransportDistanceDecay = 1.0;
    public static double substrateMemoryEffectK = 0.1;
    public static double substrateLocalTensionBias = 0.04;
    
    // Field depth tuning overrides (laboratory defaults: gain=0.005, decay=0.0005, radius=0.0)
    public static double substrateFieldDepthGain = 0.005;
    public static double substrateFieldDepthDecay = 0.0001;  // tuned 2026-10-24: 5x slower for gameplay persistence
    public static double substrateFieldDepthRadius = 0.0;
    public static double substrateFieldDepthEffectK = 0.1;

    // Clamp (gameplay-tuning override, inactive unless substrateGameplayTuningEnabled is true)
    // Laboratory/safety default in ParameterSet is 4.0; this is a gameplay override value
    public static double substrateClampMax = 1.5;
    
    // Readiness: field-depth scale for variant_5_combined_memory_field_depth.
    // Currently unused because computeReadiness uses variant_1 (memory-only).
    // Set to a positive value and uncomment the field-depth term in
    // SubstrateState.computeReadiness to enable combined readiness.
    public static double substrateFieldDepthReadinessScale = 1.0;

    // Modal substrate configuration
    public static boolean modalEnabled = false;
    public static double modalExtractiveDecayRate = 0.001;  // half-life ~3 min at 20 TPS
    public static double modalCombativeDecayRate = 0.002;   // half-life ~1.5 min at 20 TPS

    /**
     * Opt-in Stage D semantic telemetry buffer ({@link com.utdmod.replay.SemanticTelemetry}).
     * Default false: no semantic buffer writes. Experiment JSONL remains separate.
     */
    public static boolean semanticTelemetryEnabled = false;

    /**
     * When true (and {@link #semanticTelemetryEnabled}), append semantic records to
     * {@code utd_logs/semantic_telemetry/<session>/semantic.jsonl}. Default false.
     * I/O failures never abort field simulation.
     */
    public static boolean semanticTelemetryPersist = false;
}
