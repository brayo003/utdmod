package com.utdmod.tension;

import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.coupling.EndogenousSource;

/**
 * Unified field derivative representation.
 * Computed synchronously from identical local state.
 * All five state variables have their time derivatives computed in parallel.
 *
 * <p>AWE-3 adds an additive endogenous contribution owned by
 * {@link com.utdmod.coupling.EndogenousCoupling}. The endogenous components are recorded
 * separately on this object and are zero unless a provider supplies a non-zero ecological
 * signal; a zero signal reproduces the original operator bit-exactly.
 */
public class FieldDerivative {
    public double dActivation;
    public double dMemory;
    public double dDepth;
    public double dBaseline;
    public double dStructuralResistance;

    /** Additive endogenous contribution per variable (AWE-3); zero on the uncoupled path. */
    public final double endogenousActivation;
    public final double endogenousMemory;
    public final double endogenousDepth;
    public final double endogenousBaseline;
    public final double endogenousStructuralResistance;

    public FieldDerivative() {
        this(0.0, 0.0, 0.0, 0.0, 0.0);
    }

    public FieldDerivative(double dA, double dM, double dD, double dB) {
        this(dA, dM, dD, dB, 0.0);
    }

    public FieldDerivative(double dA, double dM, double dD, double dB, double dS) {
        this(dA, dM, dD, dB, dS, 0.0, 0.0, 0.0, 0.0, 0.0);
    }

    public FieldDerivative(double dA, double dM, double dD, double dB, double dS,
                           double gA, double gM, double gD, double gB, double gS) {
        this.dActivation = dA;
        this.dMemory = dM;
        this.dDepth = dD;
        this.dBaseline = dB;
        this.dStructuralResistance = dS;
        this.endogenousActivation = gA;
        this.endogenousMemory = gM;
        this.endogenousDepth = gD;
        this.endogenousBaseline = gB;
        this.endogenousStructuralResistance = gS;
    }

    /**
     * Canonical unified field derivative.
     *
     * Saturation design:
     *   A  — existing nonlinear dissipation (0.04·A²) provides natural boundedness; unchanged.
     *   M  — logistic ceiling (1 - M/Mmax) determines equilibrium; v2ClampMax > Mmax ensures
     *        the hard clamp never fires in normal operation.
     *   D  — carrying-capacity factor max(0, 1 - D/Dmax) attenuates all positive growth terms
     *        so D approaches Dmax asymptotically; decay and diffusion are unaffected.
     *   B  — B_local: saturating local A/M/D drive (A weighted weakly) plus slow pull
     *        toward B_region; self-damping; no resting-org recovery term.
     *   S  — structural resistance: grows with organisation, damaged by large external inputs,
     *        attenuates external input but not transport.
     */
    public static FieldDerivative computeUnified(double A, double M, double D, double B, double S,
                                                  SpatialStencil stencil,
                                                  double external, double transport,
                                                  ParameterSet parameters) {
        return computeUnified(A, M, D, B, S, stencil, external, transport, parameters,
            FieldStepContext.fullyQualified().withImpulse(external));
    }

    /**
     * Canonical unified field derivative with sustained-Memory / S-stability context.
     *
     * {@code ctx.memoryFormationGate} must come from a sustained above-threshold timer;
     * a single threshold crossing with gate=0 must not form Memory.
     */
    public static FieldDerivative computeUnified(double A, double M, double D, double B, double S,
                                                  SpatialStencil stencil,
                                                  double external, double transport,
                                                  ParameterSet parameters,
                                                  FieldStepContext ctx) {
        return computeUnified(A, M, D, B, S, stencil, external, transport, parameters, ctx,
            EndogenousSource.NONE, null);
    }

    /**
     * Canonical unified field derivative with an additive AWE-3 endogenous source.
     *
     * <p>The endogenous contribution is computed once per integration step and added to the
     * Memory, Depth and (when explicitly enabled) Structural Resistance increments. Activation
     * and Baseline receive no endogenous term; see {@link EndogenousCoupling} for the derivation.
     */
    public static FieldDerivative computeUnified(double A, double M, double D, double B, double S,
                                                  SpatialStencil stencil,
                                                  double external, double transport,
                                                  ParameterSet parameters,
                                                  FieldStepContext ctx,
                                                  EndogenousSource endogenous) {
        return computeUnified(A, M, D, B, S, stencil, external, transport, parameters, ctx,
            endogenous, null);
    }

    /**
     * Full derivative with optional source-attribution collector.
     *
     * <p>When {@code attribution} is non-null, the exact term-level partition
     * {@code dX = F_intrinsic + F_transport + G_endo + U_ext} is recorded. When it is null (the
     * production path), no attribution state is allocated or written.
     */
    public static FieldDerivative computeUnified(double A, double M, double D, double B, double S,
                                                  SpatialStencil stencil,
                                                  double external, double transport,
                                                  ParameterSet parameters,
                                                  FieldStepContext ctx,
                                                  EndogenousSource endogenous,
                                                  FieldAttribution attribution) {
        if (ctx == null) {
            ctx = FieldStepContext.fullyQualified().withImpulse(external);
        }
        if (endogenous == null) {
            endogenous = EndogenousSource.NONE;
        }

        // ---- Apply structural resistance attenuation to external input only ----
        double effectiveExternal = external * (1.0 - parameters.sResistanceRho * S);

        // ---- Shared susceptibility terms (unchanged) ----
        double memorySusceptibility  = M / (1.0 + M);
        double depthSusceptibility   = D / (1.0 + D);
        double baselineSusceptibility = B / (1.0 + B);

        // ---- Activation (A) — unchanged except uses effectiveExternal ----
        double diffusionA   = parameters.v3DepthTransportGain * stencil.activationLaplacian;
        double aspectGate = ctx.aspectExposure / (1.0 + ctx.aspectExposure);
        double susceptibility = 0.15
                + 0.35 * memorySusceptibility
                + 0.20 * depthSusceptibility
                + 0.20 * baselineSusceptibility
                + parameters.aspectSusceptibilityGain * aspectGate;
        double inputDrive    = effectiveExternal * susceptibility;
        double transportDrive = transport + 0.35 * diffusionA;
        double responseGain  = 0.70 + 0.20 * memorySusceptibility + 0.15 * depthSusceptibility;
        double dissipation   = (0.015 + 0.025 * memorySusceptibility + 0.020 * depthSusceptibility)
                * A
                + 0.04 * A * A;
        double dA = responseGain * inputDrive
                + 0.75 * transportDrive
                - dissipation;

        // ---- Memory (M) — sustained-exposure gate × logistic saturation ----
        double activationPeakStrength = Math.max(0.0, -stencil.activationLaplacian)
                / (0.1 + Math.abs(stencil.activationLaplacian));
        double formation  = computeMemoryFormation(A, B, D, parameters)
                * (0.30 + 0.70 * activationPeakStrength)
                * ctx.memoryFormationGate;
        double saturation = (1.0 - (M / Math.max(1e-6, parameters.memoryMaximum))) * formation;
        double activityForgettingFactor = 2.0 + 3.0 * (1.0 - Math.min(1.0, Math.max(0.0, A)));
        double decayShapeFactor = 0.3 + 0.7 * (1.0 - Math.pow(M / Math.max(1e-6, parameters.memoryMaximum), 2));
        double forgetting = -0.4 * computeMemoryDecayRate(D, parameters) * M * activityForgettingFactor * decayShapeFactor;

        // Spatial sharpening should only occur while activation is present.
        double activityGateForSpatialM = A / (1.0 + A);

        double antiDiffusion =
                -0.15 * parameters.memoryFormationGain
                * activityGateForSpatialM
                * stencil.memoryLaplacian;

        double diffusionM =
                0.25 * parameters.memoryDiffusionGain
                * stencil.memoryLaplacian;

        double dM = saturation + forgetting + antiDiffusion + diffusionM;
        double gM = EndogenousCoupling.memorySource(M, parameters.memoryMaximum, endogenous);
        if (gM != 0.0) {
            // Appending only when non-zero keeps the uncoupled path bit-exact.
            dM += gM;
        }

        // ---- Field Depth (D) — explicit slow ledger + spatial modifiers ----
        // L_D from filtered Activation, Memory, absolute flow, organization, baseline.
        // Capacity attenuates positive ledger growth only; it must not clamp existing D downward.
        double organization  = computeFieldOrganization(A, B, D, stencil, external, transport);
        double erosion       = computeFieldErosion(A, B, D, stencil, external, transport);
        double activityGate  = A / (1.0 + A);
        double memoryGate    = M / (1.0 + M);
        double dynamicDmax   = parameters.depthMaximum
                             + parameters.depthCapacityFromMemory * memoryGate;
        double growthFactor  = Math.max(0.0, 1.0 - D / Math.max(1e-6, dynamicDmax));
        double baselinePersistence = 0.2 * activityGate + 0.8 * memoryGate;

        double aExp = ctx.activationExposure;
        double fExp = ctx.flowExposure;
        double aExpSat = aExp / (1.0 + aExp);
        double flowNorm = fExp / (fExp + 0.002);
        double flowSat = flowNorm / (1.0 + flowNorm);

        double aspectSat = ctx.aspectExposure / (1.0 + ctx.aspectExposure);
        double ledger = parameters.depthLedgerActivationGain * aExpSat
                + parameters.depthLedgerMemoryGain * memoryGate
                + parameters.depthLedgerFlowGain * flowSat
                + parameters.depthLedgerAspectGain * aspectSat
                + parameters.depthLedgerExtentGain * ctx.extent
                + parameters.depthLedgerOrganizationGain * organization * activityGate
                + parameters.depthLedgerBaselineGain
                    * (ctx.regionalBaselineTarget / (1.0 + ctx.regionalBaselineTarget))
                    * baselinePersistence;

        // Erosion scales with existing Depth so empty cells are not scarred by disorder alone.
        double depthDecay = parameters.v3FieldDepthDecay * D
                + parameters.depthSelfDamping * D
                + parameters.depthErosionGain * erosion * (D / (0.25 + D));
        double depthDiffusion = parameters.v3FieldDepthDiffusionGain * stencil.depthLaplacian;
        double dD = ledger * growthFactor
                - depthDecay
                + depthDiffusion;
        double gD = EndogenousCoupling.depthSource(D, dynamicDmax, endogenous);
        if (gD != 0.0) {
            dD += gD;
        }

        // ---- Baseline (B_local) — local drive + slow pull toward B_region ----
        // Regional target excludes transient A (see RegionalBaseline). Feedback into A/M
        // remains weak via existing susceptibility terms.
        double localDrive = parameters.baselineLocalDriveGain * (
                parameters.baselineLocalActivationWeight * (A / (1.0 + A))
                + parameters.baselineLocalMemoryWeight * (M / (1.0 + M))
                + parameters.baselineLocalDepthWeight * (D / (1.0 + D)));
        double regionalPull = (ctx.regionalBaselineTarget - B) * parameters.baselineRegionalPullRate;
        double decayB = -parameters.v2BaselineRelaxation * B
                - parameters.baselineSelfDamping * B;
        double dB = localDrive + regionalPull + decayB;

        // ---- Structural Resistance (S) — contract: neutral at sNeutral ----
        // Impulse + burst-rate damage; elevated build only with stability gate + current A;
        // passive recenter toward neutral (not toward 1.0). M/D alone cannot raise S above neutral.
        double organisation = Math.min(M / (1.0 + M), D / (1.0 + D));
        double impulse = ctx.discreteImpulse;
        double impulseExcess = Math.max(0.0, impulse - parameters.sImpulseThreshold);
        double impulseLoss = parameters.sImpulseGain * impulseExcess * impulseExcess;
        double burstExcess = Math.max(0.0, ctx.burstEwma - parameters.sBurstRateThreshold);
        double rateLoss = parameters.sBurstGain * burstExcess * burstExcess;
        double organizationBuild = parameters.sBuildGain
                * organisation
                * ctx.stabilityFormationGate
                * ctx.coherenceGate
                * (1.0 - S);
        double recenter = -(S - parameters.sNeutral) * parameters.sRecenterRate;
        double dS = organizationBuild + recenter - impulseLoss - rateLoss;

        // ---- Optional AWE-3 direct ecological reinforcement of S ----
        // Additive and independently switchable. Zero gain (feature disabled) or zero ecological
        // forcing reproduces the original S equation exactly. The increment is bounded by
        // (1 - S) and cannot override impulse/burst damage or recentering.
        double gS = 0.0;
        if (parameters.substrateEcologicalStructuralResistanceEnabled) {
            gS = EndogenousCoupling.structuralResistanceSource(
                S, endogenous, parameters.substrateEcologicalStructuralResistanceGain);
        }
        if (gS != 0.0) {
            dS += gS;
        }

        if (attribution != null) {
            attribution.reset();
            // A: external drive, transport (advective + diffusive), intrinsic dissipation.
            attribution.set(FieldAttribution.ACTIVATION,
                -dissipation,
                0.75 * transportDrive,
                0.0,
                responseGain * inputDrive);
            // M: formation/forgetting are local, spatial terms are transport, litter is endogenous.
            attribution.set(FieldAttribution.MEMORY,
                saturation + forgetting,
                antiDiffusion + diffusionM,
                gM,
                0.0);
            // D: ledger growth/decay is local except the organisation term (transport) and the
            // explicit depth Laplacian; persistent ecological structure is endogenous.
            double organizationLedger = parameters.depthLedgerOrganizationGain * organization * activityGate;
            attribution.set(FieldAttribution.DEPTH,
                (ledger - organizationLedger) * growthFactor - depthDecay,
                organizationLedger * growthFactor + depthDiffusion,
                gD,
                0.0);
            // B: local drive/decay are local; regional pull is inter-chunk transport.
            attribution.set(FieldAttribution.BASELINE,
                localDrive + decayB,
                regionalPull,
                0.0,
                0.0);
            // S: organisation build and neutral recentring are local; external impulses damage S.
            // The optional ecological reinforcement is recorded as a distinct endogenous term.
            attribution.set(FieldAttribution.STRUCTURAL_RESISTANCE,
                organizationBuild + recenter,
                0.0,
                gS,
                -(impulseLoss + rateLoss));
        }

        return new FieldDerivative(dA, dM, dD, dB, dS, 0.0, gM, gD, 0.0, gS);
    }

    /**
     * Backward-compatible overload for callers not yet providing structuralResistance.
     * Defaults S to neutral (no elevated resistance, no full compromise).
     */
    public static FieldDerivative computeUnified(double A, double M, double D, double B,
                                                  SpatialStencil stencil,
                                                  double external, double transport,
                                                  ParameterSet parameters) {
        return computeUnified(A, M, D, B, parameters.sNeutral, stencil, external, transport, parameters);
    }

    static double computeFieldOrganization(double activation, double baseline, double depth,
                                           SpatialStencil stencil, double external, double transport) {
        double spatialCoherence = 1.0 / (1.0 + Math.abs(stencil.activationLaplacian));
        double transportEfficiency = transport / (1.0 + transport);
        double flowAlignment = 1.0 / (1.0 + Math.abs(stencil.activationGradient - Math.max(0.0, transport)));
        double neighborhoodAgreement = 1.0 / (1.0 + Math.abs(stencil.activationGradient));
        double structuralSmoothness = 1.0 / (1.0 + Math.abs(stencil.depthGradient));

        double organization = 0.30 * spatialCoherence
                + 0.25 * transportEfficiency
                + 0.20 * flowAlignment
                + 0.15 * neighborhoodAgreement
                + 0.10 * structuralSmoothness;
        return clamp(organization, 0.0, 1.0);
    }

    static double computeFieldErosion(double activation, double baseline, double depth,
                                      SpatialStencil stencil, double external, double transport) {
        double localDisorder = Math.min(1.0, Math.abs(stencil.activationLaplacian) + Math.abs(stencil.memoryLaplacian));
        double fragmentation = Math.min(1.0, Math.abs(stencil.activationGradient) + Math.abs(stencil.memoryGradient));
        double rapidFluctuation = Math.min(1.0, Math.abs(stencil.activationCurvature) + Math.abs(stencil.memoryCurvature));

        double erosion = 0.45 * localDisorder
                + 0.35 * fragmentation
                + 0.20 * rapidFluctuation;
        return clamp(erosion, 0.0, 1.0);
    }

    static double computeMemoryFormation(double activation, double baseline, double depth, ParameterSet parameters) {
        double activationDrive = Math.max(0.0, activation - parameters.memoryFormationThreshold);
        if (activationDrive <= 0.0) {
            return 0.0;
        }
        double depthModulation = 1.0 + parameters.memoryDepthRetentionGain * Math.min(1.0, depth / (1.0 + depth));
        double normalizedDrive = activationDrive / (1.0 + activationDrive);
        return parameters.memoryFormationGain * normalizedDrive * depthModulation;
    }

    static double computeMemoryDecayRate(double depth, ParameterSet parameters) {
        double retention = 1.0 / (1.0 + parameters.memoryDepthRetentionGain * Math.max(0.0, depth));
        return parameters.memoryDecayRate * retention;
    }

    private static double clamp(double value, double min, double max) {
        return Math.max(min, Math.min(max, value));
    }

    @Override
    public String toString() {
        return String.format("dA=%.6f, dM=%.6f, dD=%.6f, dB=%.6f",
                dActivation, dMemory, dDepth, dBaseline);
    }
}
