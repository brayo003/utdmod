package com.utdmod.tension;

import com.utdmod.config.UTDConfig;

import java.util.ArrayList;
import java.util.List;

/**
 * Validated field parameters — ported from simulation_lab ParameterSet.
 */
public class ParameterSet {
    public static final double DEFAULT_D = 0.012;
    public static final double DEFAULT_LAMBDA = 0.0006;
    public static final double DEFAULT_STORM_DRAIN = 0.002;
    public static final double DEFAULT_STORM_THRESHOLD = 0.95;
    public static final double DEFAULT_STORM_END_THRESHOLD = 0.25;
    public static final double DEFAULT_REGION_ACTIVE_TENSION_THRESHOLD = 0.35;
    // Legacy defaults retained for backward compatibility; use TensionThresholds for current values
    public static final double DEFAULT_T1 = 0.95;
    public static final double DEFAULT_T2 = 1.28;
    public static final double DEFAULT_T3 = 3.0;

    public double D;
    public double lambda;
    public double stormDrain;
    public double stormThreshold;
    public double stormEndThreshold;
    public double regionActiveThreshold;
    public double t1;
    public double t2;
    public double t3;
    public boolean stormEnabled;
    public boolean clampEnabled;
    public double v2TransportGain;
    public double v2ActivationDecay;
    @Deprecated
    public double v2MemoryGain;
    @Deprecated
    public double v2MemoryDecay;
    public double v2MemoryInfluence;
    public double v2MemoryEffectK;
    public double memoryFormationGain;
    public double memoryMaximum;
    public double depthMaximum;
    public double depthCapacityFromMemory;
    public double memoryFormationThreshold;
    public double memoryDiffusionGain;
    public double memoryDepthRetentionGain;
    public double memoryDecayRate;
    public double v2ClampMax;
    public double v3FieldDepthGain;
    public double depthGrowthGain;
    public double depthErosionGain;
    public double v3FieldDepthDecay;
    public double v3FieldDepthRadius;
    public double v3DistanceDecay;
    public double v3FieldDepthEffectK;
    public double v3FieldDepthDiffusionGain;
    public double v3DepthSensitivity;
    public double v3DepthRecoveryGain;
    public double v3DepthMemoryRetentionGain;
    public double v3DepthTransportGain;
    public double v3DepthGradientGain;
    public double v3ActivationBistabilityGain;
    public double v3MemorySynchronizationGain;
    public double v3TransportStateGain;
    public boolean v2AdaptiveRelaxationEnabled;
    public double v2RelaxationLambdaMin;
    public double v2RelaxationLambdaGain;
    public double v2RelaxationK;
    public double v2RelaxationTc;
    public double v2RelaxationMemoryBeta;
    public double v2RelaxationDepthGamma;
    public double v2ActivationFastGain;
    public double v2BaselineGain;
    public double v2BaselineRelaxation;
    public double v2BaselineResting;
    public double v2ActivationRelaxationGain;
    public double v2BaselineAdaptationRate;
    public double v2BaselineHealingRate;
    public double v2DepthGain;
    public double v2DepthRelaxation;
    public String transportBalanceMode;
    public double readinessMemoryScale;
    public double readinessFieldScale;
    public double readinessTransitionWidth;
    // Tension metric weights (used by SubstrateState.computeLocalTension)
    public double tensionActivationWeight;
    public double tensionMemoryWeight;
    public double tensionDepthWeight;
    public double tensionReadinessWeight;
    public double tensionCapacityWeight;
    public long seed;
    public double validationMaxHotspotRadius;
    public CouplingMatrix couplingMatrix;
    
    // Structural resistance parameters
    public double sResistanceRho = 0.60;
    /** @deprecated Prefer sBuildGain / sImpulseGain / sBurstGain / sRecenterRate (field contract). */
    @Deprecated
    public double sGrowthTimescale = 2000.0;
    /** @deprecated Prefer sImpulseThreshold. */
    @Deprecated
    public double sDamageTimescale = 50.0;
    /** @deprecated Prefer sImpulseThreshold. */
    @Deprecated
    public double sDamageThreshold = 0.05;
    /** @deprecated Prefer sRecenterRate (passive return to neutral 0.5). */
    @Deprecated
    public double sDecayRate = 0.00005;
    public double depthSelfDamping = 0.0001;  // tuned: was hardcoded 0.008 (80x stronger)

    /**
     * Game seconds represented by one substrate Euler step.
     * Integration runs every 5 server ticks at 20 TPS → 0.25 s.
     */
    public static final double INTEGRATION_DT_SECONDS = 0.25;

    /** Continuous above-threshold A required before Memory formation begins (game seconds). */
    public double memoryQualificationSeconds = 10.0;
    /** Smooth ramp duration after qualification before full Memory formation gain (game seconds). */
    public double memoryFormationRampSeconds = 5.0;

    /** Neutral structural resistance (contract: 0.5). */
    public double sNeutral = 0.5;
    /** Per-step gain for elevated S formation under stable coherent conditions. */
    public double sBuildGain = 0.0015;
    /** Impulse damage gain: loss ∝ max(0, impulse − threshold)². */
    public double sImpulseGain = 12.0;
    public double sImpulseThreshold = 0.060;
    /** Burst-rate EWMA damage gain (per step). */
    public double sBurstGain = 1.5;
    public double sBurstRateThreshold = 0.04;
    /** EWMA time constant for burst rate (game seconds). */
    public double sBurstEwmaTauSeconds = 5.0;
    /** Passive recenter rate toward sNeutral (fraction of gap closed per step). */
    public double sRecenterRate = 1.0 / (6.0 * 3600.0 / INTEGRATION_DT_SECONDS); // ~6h game time
    /** Continuous stable-condition time before elevated S may form (game seconds). */
    public double sStabilityQualificationSeconds = 120.0;
    public double sStabilityRampSeconds = 180.0;
    public double sStableActivationMin = 0.08;
    public double sStableActivationMax = 1.0;
    public double sStableMemoryMin = 0.03;
    public double sStableDepthMin = 0.05;

    // ---- AWE-3 direct ecological reinforcement of Structural Resistance (S) ----
    /**
     * Enables the optional endogenous ecological contribution to S. Disabled by default so the
     * existing calibrated S balance law remains the production behaviour. Independent of the
     * Memory/Depth ecological coupling, which is always active when a provider supplies a signal.
     */
    public boolean substrateEcologicalStructuralResistanceEnabled = false;
    /**
     * Per-integration-step gain for the ecological S contribution: {@code gS = gain·F_S·(1-S)}.
     * Safe documented range {@code [0, 0.01]}; values outside it are still clamped by the
     * coupling arithmetic (non-finite or negative gains contribute zero). Default is 0.0002,
     * roughly 13% of the maximum intrinsic organisation build per step.
     */
    public double substrateEcologicalStructuralResistanceGain =
        com.utdmod.coupling.EndogenousCoupling.STRUCTURAL_RESISTANCE_GAIN_PER_STEP;

    // ---- Depth ledger (field contract B2) ----
    /** Low-pass time constant for Activation → exposure filter (game seconds). */
    public double activationExposureTauSeconds = 30.0;
    /** Low-pass time constant for absolute transport throughput → exposure (game seconds). */
    public double flowExposureTauSeconds = 20.0;
    /** Ledger gain on saturating filtered Activation exposure. */
    public double depthLedgerActivationGain = 0.00020;
    /** Ledger gain on saturating Memory gate M/(1+M). */
    public double depthLedgerMemoryGain = 0.00005;
    /** Ledger gain on saturating filtered absolute flow exposure. */
    public double depthLedgerFlowGain = 0.00010;
    /** Bounded organization×activity modifier retained from the spatial engine. */
    public double depthLedgerOrganizationGain = 0.0020;
    /** Weak baseline persistence contribution to the Depth ledger. */
    public double depthLedgerBaselineGain = 0.00005;
    /** Filtered multi-aspect exposure contribution to the Depth ledger (Stage C). */
    public double depthLedgerAspectGain = 0.00008;
    /**
     * Extent-ledger contribution to Depth (D-4 fix, 2026-12-03; nonlinear recalibration 2026-12-04).
     * D_eq ≈ extentGain * E / (v3FieldDepthDecay + depthSelfDamping)
     * = 1.5E-4 * E / 1.2E-4 ≈ 1.25·E  (approach timescale ~1.7 in-game days).
     * E=0.1 (950 blocks) → D_eq≈0.125 (above deepHistory authorization gate 0.10).
     * Evidence: analysis/NONLINEAR_EXTENT_LEDGER_2026-12/E_DESIGN_SPECIFICATION.md
     */
    public double depthLedgerExtentGain = 1.5e-4;
    /**
     * Characteristic scale K for the nonlinear (saturating exponential) extent ledger.
     * E_new = 1 - (1 - E_old) * exp(-deltaX / K).
     * Equivalent cumulative form: E = 1 - exp(-X / K).
     *
     * K = 10000 block-equivalents means:
     *   100 blocks  → E ≈ 0.010 (small session)
     *   500 blocks  → E ≈ 0.049 (sustained shift)
     *   1000 blocks → E ≈ 0.095 (substantial session)
     *   5000 blocks → E ≈ 0.394 (extensive excavation)
     *  10000 blocks → E ≈ 0.632 (characteristic scale)
     *  20000 blocks → E ≈ 0.865 (very large excavation)
     *  40000 blocks → E ≈ 0.982 (near-total chunk excavation)
     *
     * Replaces the previous linear extentSaturationBlocks=500 model.
     * Evidence: analysis/NONLINEAR_EXTENT_LEDGER_2026-12/E_DESIGN_SPECIFICATION.md
     */
    public double extentK = 10000.0;
    /**
     * Bounded A susceptibility boost from mean aspect exposure.
     * Kept small so idle/zero-aspect fixtures remain unchanged at exposure=0.
     */
    public double aspectSusceptibilityGain = 0.05;
    /** Weight of mean aspect history inside {@code B_region} blend (Stage C). */
    public double baselineAspectHistoryWeight = 0.15;

    // ---- Baseline local / regional (field contract B3) ----
    /** Scales local B drive from saturating A/M/D (per Euler step). */
    public double baselineLocalDriveGain = 0.02;
    /** Weight of A/(1+A) inside local B drive (must remain small vs M/D). */
    public double baselineLocalActivationWeight = 0.25;
    public double baselineLocalMemoryWeight = 0.45;
    public double baselineLocalDepthWeight = 0.30;
    /**
     * Per-step pull of B_local toward B_region.
     * Structural default (visible in tests); gameplay may later map toward hour-scale TAU_B.
     */
    public double baselineRegionalPullRate = 0.002;
    /** Extra linear damping on B_local. */
    public double baselineSelfDamping = 0.01;
    /** Chebyshev radius for Moore-neighborhood B_region estimate (1 → 3×3). */
    public int baselineRegionRadius = 1;

    private static ParameterSet runtimeInstance;

    public ParameterSet() {
        this(DEFAULT_D, DEFAULT_LAMBDA,
                DEFAULT_STORM_DRAIN, DEFAULT_STORM_THRESHOLD, DEFAULT_STORM_END_THRESHOLD,
                DEFAULT_REGION_ACTIVE_TENSION_THRESHOLD, DEFAULT_T1, DEFAULT_T2, DEFAULT_T3,
                true, true, 12345L);
    }

    public ParameterSet(double D, double lambda,
                        double stormDrain, double stormThreshold, double stormEndThreshold,
                        double regionActiveThreshold, double t1, double t2, double t3,
                        boolean stormEnabled, boolean clampEnabled, long seed) {
        this.D = D;
        this.lambda = lambda;
        this.stormDrain = stormDrain;
        this.stormThreshold = stormThreshold;
        this.stormEndThreshold = stormEndThreshold;
        this.regionActiveThreshold = regionActiveThreshold;
        this.t1 = t1;
        this.t2 = t2;
        this.t3 = t3;
        this.stormEnabled = stormEnabled;
        this.clampEnabled = clampEnabled;
        this.seed = seed;
        this.v2TransportGain = 0.08;
        this.v2ActivationDecay = 0.45;
        this.v2MemoryGain = 0.02;
        this.v2MemoryDecay = 0.001;
        this.v2MemoryInfluence = 2.0;
        this.v2MemoryEffectK = 0.1;
        this.memoryFormationGain = 0.02;
        this.memoryMaximum = 2.0;
        this.depthMaximum  = 2.0;
        this.depthCapacityFromMemory = 1.0;
        this.memoryFormationThreshold = 0.012;  // 2026-12-03 substrate correction (D-1): campaign peak A 0.0194
        // left no margin at 0.02 under sparse stationary mining; 0.012 gives 62% headroom and
        // lets deliberate sparse stationary mining qualify. Negative controls (isolated
        // blocks, zero input) never form at 0.012. Evidence:
        // analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/PHASE2_MEMORY_FORMATION_AND_DECAY.md
        this.memoryDiffusionGain = 0.002;
        this.memoryDepthRetentionGain = 0.8;
        this.memoryDecayRate = 0.0002;  // tuned: 5x slower than original 0.001; memory half-life ~12 min at rest
        this.v2ClampMax = 4.0;  // Safety valve only; must exceed memoryMaximum (2.0) and depthMaximum (2.0)
        this.v3FieldDepthGain = 0.005;
        this.depthGrowthGain = 0.04;
        this.depthErosionGain = 0.03;
        this.v3FieldDepthDecay = 0.00002;  // tuned: 5x slower than 0.0001; depth half-life ~5 min at rest
        this.v3FieldDepthRadius = 0.0;
        this.v3DistanceDecay = 1.0;
        this.v3FieldDepthEffectK = 0.1;
        this.v3FieldDepthDiffusionGain = 0.0002;
        this.v3DepthSensitivity = 0.35;
        this.v3DepthRecoveryGain = 0.25;
        this.v3DepthMemoryRetentionGain = 0.20;
        this.v3DepthTransportGain = 0.20;
        this.v3DepthGradientGain = 0.12;
        this.v3ActivationBistabilityGain = 0.65;
        this.v3MemorySynchronizationGain = 0.012;
        this.v3TransportStateGain = 0.20;
        this.v2AdaptiveRelaxationEnabled = true;
        this.v2RelaxationLambdaMin = 0.0006;
        this.v2RelaxationLambdaGain = 0.0024;
        this.v2RelaxationK = 15.0;
        this.v2RelaxationTc = 1.0;
        this.v2RelaxationMemoryBeta = 0.25;
        this.v2RelaxationDepthGamma = 0.30;
        this.v2ActivationFastGain = 0.18;
        this.v2BaselineGain = 0.002;
        this.v2BaselineRelaxation = 0.0005;
        this.v2BaselineResting = 0.02;
        this.v2ActivationRelaxationGain = 0.18;
        this.v2BaselineAdaptationRate = 0.002;
        this.v2BaselineHealingRate = 0.0005;
        this.v2DepthGain = 0.00002;
        this.v2DepthRelaxation = 0.00001;
        this.transportBalanceMode = "baseline";
        this.readinessMemoryScale = 1.0;
        this.readinessFieldScale = 1.0;
        this.readinessTransitionWidth = 1.0;
        this.tensionActivationWeight = 0.40;
        this.tensionMemoryWeight     = 0.25;
        this.tensionDepthWeight      = 0.20;
        this.tensionReadinessWeight  = 0.10;
        this.tensionCapacityWeight   = 0.05;
        this.validationMaxHotspotRadius = 10.0;
        this.couplingMatrix = new CouplingMatrix();
        initializeDefaultCouplingMatrix();
    }

    private void initializeDefaultCouplingMatrix() {
        couplingMatrix.set(0, 0, -0.10);
        couplingMatrix.set(0, 1, 0.05);
        couplingMatrix.set(0, 2, 0.04);
        couplingMatrix.set(0, 3, 0.04);
        couplingMatrix.set(1, 0, 0.06);
        couplingMatrix.set(1, 1, -0.05);
        couplingMatrix.set(1, 2, 0.03);
        couplingMatrix.set(1, 3, 0.02);
        couplingMatrix.set(2, 0, 0.04);
        couplingMatrix.set(2, 1, 0.02);
        couplingMatrix.set(2, 2, -0.008);
        couplingMatrix.set(2, 3, 0.01);
        couplingMatrix.set(3, 0, 0.05);
        couplingMatrix.set(3, 1, 0.02);
        couplingMatrix.set(3, 2, 0.01);
        couplingMatrix.set(3, 3, -0.03);
    }

    public void copyUnifiedDynamicsFrom(ParameterSet other) {
        this.couplingMatrix = new CouplingMatrix();
        for (int i = 0; i < 4; i++) {
            for (int j = 0; j < 4; j++) {
                this.couplingMatrix.set(i, j, other.couplingMatrix.get(i, j));
            }
        }
    }

    public ParameterSet copy() {
        ParameterSet copy = new ParameterSet(D, lambda, stormDrain, stormThreshold,
                stormEndThreshold, regionActiveThreshold, t1, t2, t3,
                stormEnabled, clampEnabled, seed);
        copy.v2TransportGain = this.v2TransportGain;
        copy.v2ActivationDecay = this.v2ActivationDecay;
        copy.v2MemoryGain = this.v2MemoryGain;
        copy.v2MemoryDecay = this.v2MemoryDecay;
        copy.v2MemoryInfluence = this.v2MemoryInfluence;
        copy.v2MemoryEffectK = this.v2MemoryEffectK;
        copy.memoryFormationGain = this.memoryFormationGain;
        copy.memoryMaximum = this.memoryMaximum;
        copy.depthMaximum  = this.depthMaximum;
        copy.depthCapacityFromMemory = this.depthCapacityFromMemory;
        copy.memoryFormationThreshold = this.memoryFormationThreshold;
        copy.memoryDiffusionGain = this.memoryDiffusionGain;
        copy.memoryDepthRetentionGain = this.memoryDepthRetentionGain;
        copy.memoryDecayRate = this.memoryDecayRate;
        copy.v2ClampMax = this.v2ClampMax;
        copy.v3FieldDepthGain = this.v3FieldDepthGain;
        copy.depthGrowthGain = this.depthGrowthGain;
        copy.depthErosionGain = this.depthErosionGain;
        copy.v3FieldDepthDecay = this.v3FieldDepthDecay;
        copy.v3FieldDepthRadius = this.v3FieldDepthRadius;
        copy.v3DistanceDecay = this.v3DistanceDecay;
        copy.v3FieldDepthEffectK = this.v3FieldDepthEffectK;
        copy.v3FieldDepthDiffusionGain = this.v3FieldDepthDiffusionGain;
        copy.v3DepthSensitivity = this.v3DepthSensitivity;
        copy.v3DepthRecoveryGain = this.v3DepthRecoveryGain;
        copy.v3DepthMemoryRetentionGain = this.v3DepthMemoryRetentionGain;
        copy.v3DepthTransportGain = this.v3DepthTransportGain;
        copy.v3DepthGradientGain = this.v3DepthGradientGain;
        copy.v3ActivationBistabilityGain = this.v3ActivationBistabilityGain;
        copy.v3MemorySynchronizationGain = this.v3MemorySynchronizationGain;
        copy.v3TransportStateGain = this.v3TransportStateGain;
        copy.v2AdaptiveRelaxationEnabled = this.v2AdaptiveRelaxationEnabled;
        copy.v2RelaxationLambdaMin = this.v2RelaxationLambdaMin;
        copy.v2RelaxationLambdaGain = this.v2RelaxationLambdaGain;
        copy.v2RelaxationK = this.v2RelaxationK;
        copy.v2RelaxationTc = this.v2RelaxationTc;
        copy.v2RelaxationMemoryBeta = this.v2RelaxationMemoryBeta;
        copy.v2RelaxationDepthGamma = this.v2RelaxationDepthGamma;
        copy.v2ActivationFastGain = this.v2ActivationFastGain;
        copy.v2BaselineGain = this.v2BaselineGain;
        copy.v2BaselineRelaxation = this.v2BaselineRelaxation;
        copy.v2BaselineResting = this.v2BaselineResting;
        copy.v2ActivationRelaxationGain = this.v2ActivationRelaxationGain;
        copy.v2BaselineAdaptationRate = this.v2BaselineAdaptationRate;
        copy.v2BaselineHealingRate = this.v2BaselineHealingRate;
        copy.v2DepthGain = this.v2DepthGain;
        copy.v2DepthRelaxation = this.v2DepthRelaxation;
        copy.transportBalanceMode = this.transportBalanceMode;
        copy.readinessMemoryScale = this.readinessMemoryScale;
        copy.readinessFieldScale = this.readinessFieldScale;
        copy.readinessTransitionWidth = this.readinessTransitionWidth;
        copy.tensionActivationWeight = this.tensionActivationWeight;
        copy.tensionMemoryWeight     = this.tensionMemoryWeight;
        copy.tensionDepthWeight      = this.tensionDepthWeight;
        copy.tensionReadinessWeight  = this.tensionReadinessWeight;
        copy.tensionCapacityWeight   = this.tensionCapacityWeight;
        copy.validationMaxHotspotRadius = this.validationMaxHotspotRadius;
        copy.sResistanceRho = this.sResistanceRho;
        copy.sGrowthTimescale = this.sGrowthTimescale;
        copy.sDamageTimescale = this.sDamageTimescale;
        copy.sDamageThreshold = this.sDamageThreshold;
        copy.sDecayRate = this.sDecayRate;
        copy.depthSelfDamping = this.depthSelfDamping;
        copy.memoryQualificationSeconds = this.memoryQualificationSeconds;
        copy.memoryFormationRampSeconds = this.memoryFormationRampSeconds;
        copy.sNeutral = this.sNeutral;
        copy.sBuildGain = this.sBuildGain;
        copy.sImpulseGain = this.sImpulseGain;
        copy.sImpulseThreshold = this.sImpulseThreshold;
        copy.sBurstGain = this.sBurstGain;
        copy.sBurstRateThreshold = this.sBurstRateThreshold;
        copy.sBurstEwmaTauSeconds = this.sBurstEwmaTauSeconds;
        copy.sRecenterRate = this.sRecenterRate;
        copy.sStabilityQualificationSeconds = this.sStabilityQualificationSeconds;
        copy.sStabilityRampSeconds = this.sStabilityRampSeconds;
        copy.sStableActivationMin = this.sStableActivationMin;
        copy.sStableActivationMax = this.sStableActivationMax;
        copy.sStableMemoryMin = this.sStableMemoryMin;
        copy.sStableDepthMin = this.sStableDepthMin;
        copy.substrateEcologicalStructuralResistanceEnabled =
            this.substrateEcologicalStructuralResistanceEnabled;
        copy.substrateEcologicalStructuralResistanceGain =
            this.substrateEcologicalStructuralResistanceGain;
        copy.activationExposureTauSeconds = this.activationExposureTauSeconds;
        copy.flowExposureTauSeconds = this.flowExposureTauSeconds;
        copy.depthLedgerActivationGain = this.depthLedgerActivationGain;
        copy.depthLedgerMemoryGain = this.depthLedgerMemoryGain;
        copy.depthLedgerFlowGain = this.depthLedgerFlowGain;
        copy.depthLedgerOrganizationGain = this.depthLedgerOrganizationGain;
        copy.depthLedgerBaselineGain = this.depthLedgerBaselineGain;
        copy.depthLedgerAspectGain = this.depthLedgerAspectGain;
        copy.depthLedgerExtentGain = this.depthLedgerExtentGain;
        copy.extentK = this.extentK;
        copy.aspectSusceptibilityGain = this.aspectSusceptibilityGain;
        copy.baselineAspectHistoryWeight = this.baselineAspectHistoryWeight;
        copy.baselineLocalDriveGain = this.baselineLocalDriveGain;
        copy.baselineLocalActivationWeight = this.baselineLocalActivationWeight;
        copy.baselineLocalMemoryWeight = this.baselineLocalMemoryWeight;
        copy.baselineLocalDepthWeight = this.baselineLocalDepthWeight;
        copy.baselineRegionalPullRate = this.baselineRegionalPullRate;
        copy.baselineSelfDamping = this.baselineSelfDamping;
        copy.baselineRegionRadius = this.baselineRegionRadius;
        copy.copyUnifiedDynamicsFrom(this);
        return copy;
    }

    /**
     * Runtime parameters for the Minecraft substrate tick.
     * Uses validated laboratory defaults unless gameplay tuning is explicitly enabled.
     */
    public static ParameterSet runtime() {
        if (runtimeInstance == null) {
            runtimeInstance = new ParameterSet();
            if (com.utdmod.config.UTDConfig.substrateGameplayTuningEnabled) {
                runtimeInstance.applyConfigOverrides();
            }
            // AWE-3 S extension is an independent feature flag: it is not gated behind
            // substrateGameplayTuningEnabled, so enabling it cannot silently activate the other
            // gameplay overrides. It defaults to disabled.
            runtimeInstance.substrateEcologicalStructuralResistanceEnabled =
                com.utdmod.config.UTDConfig.substrateEcologicalStructuralResistanceEnabled;
            double ecologicalResistanceGain =
                com.utdmod.config.UTDConfig.substrateEcologicalStructuralResistanceGain;
            runtimeInstance.substrateEcologicalStructuralResistanceGain =
                Double.isFinite(ecologicalResistanceGain) && ecologicalResistanceGain >= 0.0
                    ? ecologicalResistanceGain
                    : 0.0;
        }
        return runtimeInstance;
    }

    /**
     * Clears cached runtime parameters (e.g. after toggling tuning mode).
     */
    public static void resetRuntimeCache() {
        runtimeInstance = null;
    }

    /**
     * Optional gameplay tuning overrides. Never applied unless
     * {@link com.utdmod.config.UTDConfig#substrateGameplayTuningEnabled} is true.
     */
    public void applyConfigOverrides() {
        v2TransportGain = UTDConfig.substrateTransportGain;
        // Legacy/inert fields: retained for binary and config-key compatibility only.
        // No production computation reads them (see Phase 6 ISSUE_REGISTER P1-2/P2-1).
        // substrateActivationDecay targets v2ActivationDecay: Activation dissipation is a fixed
        // term inside FieldDerivative (0.015 + 0.025·M̂ + 0.020·D̂)·A + 0.04·A²; there is no
        // parameterised equivalent, so wiring this key to an arbitrary new site would change
        // the verified field core. It is therefore explicitly unsupported.
        v2ActivationDecay = UTDConfig.substrateActivationDecay;
        v2MemoryGain = UTDConfig.substrateMemoryGain;
        v2MemoryDecay = UTDConfig.substrateMemoryDecay;
        v2MemoryInfluence = UTDConfig.substrateMemoryInfluence;
        v2MemoryEffectK = UTDConfig.substrateMemoryEffectK;
        // Connectivity fix: the Memory equations read memoryFormationGain / memoryDecayRate.
        // Defaults are identical (0.02 / 0.0002), so this is behaviour-neutral at defaults.
        memoryFormationGain = UTDConfig.substrateMemoryGain;
        memoryDecayRate = UTDConfig.substrateMemoryDecay;
        // substrateFieldDepthGain targets v3FieldDepthGain, which is inert: Depth growth is an
        // explicit ledger (depthLedger*Gain). Mapping it to a ledger term would be a semantic
        // change to the verified Depth equation, so it remains explicitly unsupported.
        v3FieldDepthGain = UTDConfig.substrateFieldDepthGain;
        v3FieldDepthDecay = UTDConfig.substrateFieldDepthDecay;
        v3FieldDepthRadius = UTDConfig.substrateFieldDepthRadius;
        v3FieldDepthEffectK = UTDConfig.substrateFieldDepthEffectK;
        v3DistanceDecay = UTDConfig.substrateTransportDistanceDecay;
        v2ClampMax = UTDConfig.substrateClampMax;
        readinessMemoryScale = UTDConfig.substrateReadinessScale;
        // readinessFieldScale is inert: computeReadiness() currently depends on Memory only.
        readinessFieldScale = UTDConfig.substrateFieldDepthReadinessScale;
    }

    public List<String> describe() {
        List<String> lines = new ArrayList<>();
        lines.add("D=" + D);
        lines.add("lambda=" + lambda);
        lines.add("stormDrain=" + stormDrain);
        lines.add("stormThreshold=" + stormThreshold);
        lines.add("stormEndThreshold=" + stormEndThreshold);
        lines.add("regionActiveThreshold=" + regionActiveThreshold);
        lines.add("validationMaxHotspotRadius=" + validationMaxHotspotRadius);
        lines.add("t1=" + t1 + ", t2=" + t2 + ", t3=" + t3);
        return lines;
    }
}
