package com.utdmod.tension;

import com.utdmod.coupling.EndogenousSource;

/**
 * Substrate state: activation, memory, transport, field depth, baseline, structural resistance.
 * This is the only evolving dynamical field.
 *
 * Local tension is NOT stored here. It is computed on demand via computeLocalTension().
 *
 * History auxiliaries (Memory qualification timer, S stability timer, burst EWMA) are part of
 * the field-contract integration path and are persisted with the chunk.
 */
public class SubstrateState {
    private transient Runnable mutationListener;
    private double activation;
    private double memory;
    private double transport;
    private double fieldDepth;
    private double baseline;
    private double externalInput;
    private double readiness;
    private double radius;
    private double capacity;
    private double peakActivation;
    private double convergence;
    private double structuralResistance;

    /** Continuous above-threshold Activation exposure (game seconds). Resets when A drops below threshold. */
    private double memoryTimerSeconds;
    /** Continuous stable-condition exposure for elevated S formation (game seconds). */
    private double stabilityTimerSeconds;
    /** Smoothed discrete-impulse burstiness signal. */
    private double burstEwma;
    /** Low-pass filtered Activation history for the Depth ledger (E_A). */
    private double activationExposure;
    /** Low-pass filtered absolute transport throughput for the Depth ledger (E_abs_flow). */
    private double flowExposure;
    /**
     * Extent ledger E in [0,1] (D-4 fix, 2026-12-03; nonlinear recalibration 2026-12-04):
     * bounded monotone record of cumulative physical disturbance. Accumulates via the
     * saturating exponential E_new = 1 - (1 - E_old) * exp(-deltaX / K), K=10000.
     * Not a dynamical field: no derivative, no transport, no coupling into A/M/B/S.
     * Its only field coupling is into the Depth formation ledger via FieldStepContext.extent.
     * Permanent by design (physical removal does not heal).
     */
    private double extentE;

    /**
     * Threshold above which a chunk is considered "active" for region formation
     * and active-fraction metrics.
     */
    public static final double ACTIVE_TENSION_THRESHOLD = 0.15;

    public SubstrateState() {
        this(0.0, 0.0, 0.0, 0.0);
    }

    public SubstrateState(double activation, double memory, double transport, double fieldDepth) {
        this(activation, memory, transport, fieldDepth, 0.0);
    }

    public SubstrateState(double activation, double memory, double transport,
                          double fieldDepth, double baseline) {
        this.activation = activation;
        this.memory = memory;
        this.transport = transport;
        this.fieldDepth = fieldDepth;
        this.baseline = baseline;
        this.externalInput = 0.0;
        this.structuralResistance = 0.5; // field-contract neutral
        this.memoryTimerSeconds = 0.0;
        this.stabilityTimerSeconds = 0.0;
        this.burstEwma = 0.0;
        this.activationExposure = 0.0;
        this.flowExposure = 0.0;
        refreshDerivedObservables(ParameterSet.runtime());
    }

    // ---- Deprecated integration paths ----

    @Deprecated
    public void updateFromLocalTension(double localTension, double neighborAvg,
                                       double globalTension, boolean stormActive,
                                       double externalInput) {
        throw new UnsupportedOperationException(
            "Deprecated integration path. Use ChunkTensionData.integrateAllSubstrateStates.");
    }

    @Deprecated
    public void updateWithTransport(double externalInput, double incomingTransport) {
        throw new UnsupportedOperationException(
            "Deprecated integration path. Use ChunkTensionData.integrateAllSubstrateStates.");
    }

    @Deprecated
    public void advance(double externalInput, double incomingTransport) {
        throw new UnsupportedOperationException(
            "Deprecated integration path. Use ChunkTensionData.integrateAllSubstrateStates.");
    }

    // ---- Integration ----

    /** Immutable copy for synchronous gather-phase reads. */
    public SubstrateState snapshotCopy() {
        SubstrateState copy = new SubstrateState();
        copy.restoreFromPersistence(
            activation, memory, transport, fieldDepth, baseline, externalInput,
            readiness, radius, capacity, peakActivation, convergence, structuralResistance,
            memoryTimerSeconds, stabilityTimerSeconds, burstEwma,
            activationExposure, flowExposure, extentE);
        return copy;
    }

    /** Integrate on a copy without mutating this instance (apply-phase). */
    public SubstrateState integrateCopy(double externalInput, double incomingTransport,
                                        SpatialStencil stencil, ParameterSet parameters) {
        return integrateCopy(externalInput, incomingTransport, 0.0,
            RegionalBaseline.persistentContribution(this), stencil, parameters);
    }

    /**
     * Integrate on a copy with absolute edge throughput for the Depth ledger.
     * {@code absoluteThroughput} must be non-cancelling |flux| (see
     * {@link SubstrateTransport#computeAbsoluteThroughput}).
     */
    public SubstrateState integrateCopy(double externalInput, double incomingTransport,
                                        double absoluteThroughput,
                                        SpatialStencil stencil, ParameterSet parameters) {
        return integrateCopy(externalInput, incomingTransport, absoluteThroughput,
            RegionalBaseline.persistentContribution(this), stencil, parameters);
    }

    /**
     * Full integrate-copy with Depth abs-throughput and regional Baseline target.
     */
    public SubstrateState integrateCopy(double externalInput, double incomingTransport,
                                        double absoluteThroughput, double regionalBaselineTarget,
                                        SpatialStencil stencil, ParameterSet parameters) {
        return integrateCopy(externalInput, incomingTransport, absoluteThroughput,
            regionalBaselineTarget, 0.0, stencil, parameters);
    }

    /** Integrate-copy with multi-aspect exposure for the Depth ledger. */
    public SubstrateState integrateCopy(double externalInput, double incomingTransport,
                                        double absoluteThroughput, double regionalBaselineTarget,
                                        double aspectExposure,
                                        SpatialStencil stencil, ParameterSet parameters) {
        return integrateCopy(externalInput, incomingTransport, absoluteThroughput,
            regionalBaselineTarget, aspectExposure, stencil, parameters,
            EndogenousSource.NONE);
    }

    /**
     * Integrate-copy with the additive AWE-3 endogenous source.
     *
     * <p>Passing {@link EndogenousSource#NONE} is bit-identical to the uncoupled overload above.
     */
    public SubstrateState integrateCopy(double externalInput, double incomingTransport,
                                        double absoluteThroughput, double regionalBaselineTarget,
                                        double aspectExposure,
                                        SpatialStencil stencil, ParameterSet parameters,
                                        EndogenousSource endogenous) {
        return integrateCopy(externalInput, incomingTransport, absoluteThroughput,
            regionalBaselineTarget, aspectExposure, stencil, parameters, endogenous, null);
    }

    /** Integrate-copy with endogenous source and optional source-attribution collector. */
    public SubstrateState integrateCopy(double externalInput, double incomingTransport,
                                        double absoluteThroughput, double regionalBaselineTarget,
                                        double aspectExposure,
                                        SpatialStencil stencil, ParameterSet parameters,
                                        EndogenousSource endogenous,
                                        FieldAttribution attribution) {
        return integrateCopy(externalInput, incomingTransport, absoluteThroughput,
            regionalBaselineTarget, aspectExposure, stencil, parameters, endogenous, attribution,
            0.0);
    }

    /**
     * Integrate-copy with the extent accrual for this step (D-4 fix).
     * {@code extentAccruedBlocks} are physical block-removal equivalents consumed for
     * this chunk during the last 5-tick cadence; they are added to the extent ledger E
     * (bounded, saturation {@code extentK}) before the derivative runs,
     * so the Depth ledger sees the post-accrual E.
     */
    public SubstrateState integrateCopy(double externalInput, double incomingTransport,
                                        double absoluteThroughput, double regionalBaselineTarget,
                                        double aspectExposure,
                                        SpatialStencil stencil, ParameterSet parameters,
                                        EndogenousSource endogenous,
                                        FieldAttribution attribution,
                                        double extentAccruedBlocks) {
        SubstrateState next = snapshotCopy();
        next.applyUnifiedFieldStep(externalInput, incomingTransport, absoluteThroughput,
            regionalBaselineTarget, aspectExposure, stencil, parameters, endogenous, attribution,
            extentAccruedBlocks);
        return next;
    }

    /** Euler integration step using the canonical unified field derivative. */
    public void applyUnifiedFieldStep(double externalInput, double incomingTransport,
                                      SpatialStencil stencil, ParameterSet parameters) {
        applyUnifiedFieldStep(externalInput, incomingTransport, 0.0,
            RegionalBaseline.persistentContribution(this), 0.0, stencil, parameters);
    }

    /**
     * Euler integration with absolute transport throughput for Depth ledger exposures.
     */
    public void applyUnifiedFieldStep(double externalInput, double incomingTransport,
                                      double absoluteThroughput,
                                      SpatialStencil stencil, ParameterSet parameters) {
        applyUnifiedFieldStep(externalInput, incomingTransport, absoluteThroughput,
            RegionalBaseline.persistentContribution(this), 0.0, stencil, parameters);
    }

    /**
     * Euler integration with Depth exposures and regional Baseline attractor.
     */
    public void applyUnifiedFieldStep(double externalInput, double incomingTransport,
                                      double absoluteThroughput, double regionalBaselineTarget,
                                      SpatialStencil stencil, ParameterSet parameters) {
        applyUnifiedFieldStep(externalInput, incomingTransport, absoluteThroughput,
            regionalBaselineTarget, 0.0, stencil, parameters);
    }

    /**
     * Euler integration with Depth exposures, regional Baseline, and aspect exposure.
     */
    public void applyUnifiedFieldStep(double externalInput, double incomingTransport,
                                      double absoluteThroughput, double regionalBaselineTarget,
                                      double aspectExposure,
                                      SpatialStencil stencil, ParameterSet parameters) {
        applyUnifiedFieldStep(externalInput, incomingTransport, absoluteThroughput,
            regionalBaselineTarget, aspectExposure, stencil, parameters,
            EndogenousSource.NONE, null);
    }

    /**
     * Euler integration with the additive AWE-3 endogenous source.
     *
     * <p>The source is a per-integration-step increment supplied by the caller. It is sampled
     * once per chunk per integration step and added inside the canonical derivative; it is not
     * integrated again here or by any other subsystem.
     */
    public void applyUnifiedFieldStep(double externalInput, double incomingTransport,
                                      double absoluteThroughput, double regionalBaselineTarget,
                                      double aspectExposure,
                                      SpatialStencil stencil, ParameterSet parameters,
                                      EndogenousSource endogenous,
                                      FieldAttribution attribution) {
        applyUnifiedFieldStep(externalInput, incomingTransport, absoluteThroughput,
            regionalBaselineTarget, aspectExposure, stencil, parameters, endogenous, attribution, 0.0);
    }

    /**
     * Euler step with extent accrual (D-4 fix). E is updated first (bounded monotone
     * accumulator), then the canonical derivative runs with the post-accrual E in the
     * step context. extentAccruedBlocks = 0 reproduces the uncoupled path exactly.
     */
    public void applyUnifiedFieldStep(double externalInput, double incomingTransport,
                                      double absoluteThroughput, double regionalBaselineTarget,
                                      double aspectExposure,
                                      SpatialStencil stencil, ParameterSet parameters,
                                      EndogenousSource endogenous,
                                      FieldAttribution attribution,
                                      double extentAccruedBlocks) {
        // Extent ledger: bounded, monotone, event-driven. No decay, no derivative.
        // Nonlinear (saturating exponential): E_new = 1 - (1 - E_old) * exp(-deltaX / K).
        // Equivalent cumulative form: E = 1 - exp(-X/K), where K=extentK=10000.
        // With K=0 input or K infinite the term is exactly 0 (no spurious accrual).
        double extentDelta = Math.max(0.0, extentAccruedBlocks);
        if (extentDelta > 0.0) {
            double K = Math.max(1.0, parameters.extentK);
            extentE = 1.0 - (1.0 - extentE) * Math.exp(-extentDelta / K);
            // Guard against floating-point overshoot near 1.0.
            if (extentE > 1.0) extentE = 1.0;
        }

        double prevA = activation;
        double prevM = memory;
        double prevD = fieldDepth;
        double prevB = baseline;
        double prevS = structuralResistance;

        double dt = ParameterSet.INTEGRATION_DT_SECONDS;
        double impulse = Math.max(0.0, externalInput);
        double absFlow = Math.max(0.0, absoluteThroughput);

        // Burst EWMA tracks discrete impulse magnitude per step (V9 uses impulse/DT with DT=1).
        double alpha = Math.min(1.0, dt / Math.max(1e-6, parameters.sBurstEwmaTauSeconds));
        burstEwma = burstEwma + (impulse - burstEwma) * alpha;

        // Depth ledger exposures: low-pass A and absolute flow (cannot cancel inbound/outbound).
        double alphaA = Math.min(1.0, dt / Math.max(1e-6, parameters.activationExposureTauSeconds));
        activationExposure = activationExposure + (prevA - activationExposure) * alphaA;
        double alphaF = Math.min(1.0, dt / Math.max(1e-6, parameters.flowExposureTauSeconds));
        flowExposure = flowExposure + (absFlow - flowExposure) * alphaF;

        // Memory qualification: continuous above-threshold A (use pre-step A; gate applies this step).
        if (prevA >= parameters.memoryFormationThreshold) {
            memoryTimerSeconds += dt;
        } else {
            memoryTimerSeconds = 0.0;
        }
        double memoryGate = rampGate(memoryTimerSeconds,
            parameters.memoryQualificationSeconds, parameters.memoryFormationRampSeconds);

        // Elevated S requires ongoing non-bursty activity plus mature M/D.
        boolean stable = prevA >= parameters.sStableActivationMin
                && prevA <= parameters.sStableActivationMax
                && prevM >= parameters.sStableMemoryMin
                && prevD >= parameters.sStableDepthMin
                && burstEwma < parameters.sBurstRateThreshold;
        if (stable) {
            stabilityTimerSeconds += dt;
        } else {
            stabilityTimerSeconds = 0.0;
        }
        double stabilityGate = rampGate(stabilityTimerSeconds,
            parameters.sStabilityQualificationSeconds, parameters.sStabilityRampSeconds);

        double disorder = FieldDerivative.computeFieldErosion(
            prevA, prevB, prevD, stencil, externalInput, incomingTransport);
        double coherenceGate = 1.0 / (1.0 + disorder);

        FieldStepContext ctx = new FieldStepContext(
            memoryGate, stabilityGate, burstEwma, coherenceGate, impulse,
            activationExposure, flowExposure, Math.max(0.0, regionalBaselineTarget),
            Math.max(0.0, aspectExposure), extentE);

        FieldDerivative deriv = FieldDerivative.computeUnified(
            prevA, prevM, prevD, prevB, prevS,
            stencil, externalInput, incomingTransport, parameters, ctx,
            endogenous, attribution);

        activation  = clamp(prevA + deriv.dActivation, 0.0, parameters.v2ClampMax);
        memory      = clamp(prevM + deriv.dMemory,     0.0, parameters.v2ClampMax);
        fieldDepth  = clamp(prevD + deriv.dDepth,      0.0, parameters.v2ClampMax);
        baseline    = clamp(prevB + deriv.dBaseline,   0.0, parameters.v2ClampMax);
        structuralResistance = clamp(prevS + deriv.dStructuralResistance, 0.0, 1.0);
        transport   = Math.max(0.0, incomingTransport);
        this.externalInput = externalInput;

        peakActivation = Math.max(peakActivation, activation);
        convergence = 1.0 / (1.0 + Math.abs(activation - prevA) + memory + fieldDepth);
        refreshDerivedObservables(parameters);
        notifyMutationListener();
    }

    static double rampGate(double timerSeconds, double qualifySeconds, double rampSeconds) {
        if (timerSeconds < qualifySeconds) {
            return 0.0;
        }
        double ramp = Math.max(1e-6, rampSeconds);
        return Math.min(1.0, (timerSeconds - qualifySeconds) / ramp);
    }

    private void refreshDerivedObservables(ParameterSet parameters) {
        readiness = computeReadiness(memory, fieldDepth, parameters);
        radius    = SubstrateTransport.computeTransportRadius(fieldDepth, parameters);
        capacity  = computeDestinationCapacity(activation);
    }

    public void restoreFromPersistence(double activation, double memory, double transport,
                                       double fieldDepth, double baseline, double externalInput,
                                       double readiness, double radius, double capacity,
                                       double peakActivation, double convergence,
                                       double structuralResistance) {
        restoreFromPersistence(activation, memory, transport, fieldDepth, baseline, externalInput,
            readiness, radius, capacity, peakActivation, convergence, structuralResistance,
            0.0, 0.0, 0.0, 0.0, 0.0);
    }

    public void restoreFromPersistence(double activation, double memory, double transport,
                                       double fieldDepth, double baseline, double externalInput,
                                       double readiness, double radius, double capacity,
                                       double peakActivation, double convergence,
                                       double structuralResistance,
                                       double memoryTimerSeconds,
                                       double stabilityTimerSeconds,
                                       double burstEwma) {
        restoreFromPersistence(activation, memory, transport, fieldDepth, baseline, externalInput,
            readiness, radius, capacity, peakActivation, convergence, structuralResistance,
            memoryTimerSeconds, stabilityTimerSeconds, burstEwma, 0.0, 0.0);
    }

    public void restoreFromPersistence(double activation, double memory, double transport,
                                       double fieldDepth, double baseline, double externalInput,
                                       double readiness, double radius, double capacity,
                                       double peakActivation, double convergence,
                                       double structuralResistance,
                                       double memoryTimerSeconds,
                                       double stabilityTimerSeconds,
                                       double burstEwma,
                                       double activationExposure,
                                       double flowExposure) {
        restoreFromPersistence(activation, memory, transport, fieldDepth, baseline, externalInput,
            readiness, radius, capacity, peakActivation, convergence, structuralResistance,
            memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure,
            this.extentE);
    }

    /**
     * Full restore including the extent ledger E (D-4 fix). The 17-arg overload
     * preserves the current E, so state-reset style callers never clear physical
     * history by accident; only NBT load and the scheduler install pass E explicitly.
     */
    public void restoreFromPersistence(double activation, double memory, double transport,
                                       double fieldDepth, double baseline, double externalInput,
                                       double readiness, double radius, double capacity,
                                       double peakActivation, double convergence,
                                       double structuralResistance,
                                       double memoryTimerSeconds,
                                       double stabilityTimerSeconds,
                                       double burstEwma,
                                       double activationExposure,
                                       double flowExposure,
                                       double extent) {
        this.activation     = activation;
        this.memory         = memory;
        this.transport      = transport;
        this.fieldDepth     = fieldDepth;
        this.baseline       = baseline;
        this.externalInput  = externalInput;
        this.readiness      = readiness;
        this.radius         = radius;
        this.capacity       = capacity;
        this.peakActivation = peakActivation;
        this.convergence    = convergence;
        this.structuralResistance = structuralResistance;
        this.memoryTimerSeconds = Math.max(0.0, memoryTimerSeconds);
        this.stabilityTimerSeconds = Math.max(0.0, stabilityTimerSeconds);
        this.burstEwma = Math.max(0.0, burstEwma);
        this.activationExposure = Math.max(0.0, activationExposure);
        this.flowExposure = Math.max(0.0, flowExposure);
        this.extentE = Math.max(0.0, Math.min(1.0, extent));
        notifyMutationListener();
    }

    /** Attach transient owner notification; it is deliberately excluded from persistence. */
    public void setMutationListener(Runnable listener) {
        this.mutationListener = listener;
    }

    private void notifyMutationListener() {
        if (mutationListener != null) mutationListener.run();
    }

    /**
     * Backward-compatible overload for callers not yet providing structuralResistance.
     * Defaults structuralResistance to neutral (field contract) for old saves.
     */
    public void restoreFromPersistence(double activation, double memory, double transport,
                                       double fieldDepth, double baseline, double externalInput,
                                       double readiness, double radius, double capacity,
                                       double peakActivation, double convergence) {
        restoreFromPersistence(activation, memory, transport, fieldDepth, baseline, externalInput,
                              readiness, radius, capacity, peakActivation, convergence,
                              ParameterSet.runtime().sNeutral);
    }

    // ---- Derived tension metric ----

    /**
     * T(x) = wA*A' + wM*M' + wD*D', normalized by sum of active weights.
     * Delegates to SubstrateObservationModel — kept for call-site convenience.
     */
    public double computeLocalTension() {
        return SubstrateObservationModel.computeLocalTension(this);
    }

    // ---- Static helpers ----

    public static double computeTransportContribution(double sourceActivation, double sourceMemory,
                                                      double destinationActivation, double distance,
                                                      ParameterSet parameters) {
        double neighborStim = sourceActivation / (1.0 + sourceActivation);
        neighborStim *= (1.0 + parameters.v2MemoryInfluence
            * (sourceMemory / (sourceMemory + parameters.v2MemoryEffectK)));
        double weight = parameters.v3DistanceDecay > 0.0
            ? Math.exp(-distance / parameters.v3DistanceDecay)
            : 1.0 / (1.0 + distance);
        double t = neighborStim * weight * parameters.v2TransportGain;
        t *= (1.0 - destinationActivation / (1.0 + destinationActivation));
        return t;
    }

    public static double computeReadiness(double memoryValue, double fieldDepthValue,
                                          ParameterSet parameters) {
        double memoryScale = Math.max(0.5, parameters.readinessMemoryScale);
        return Math.exp(-Math.max(0.0, memoryValue) / memoryScale);
    }

    public static double computeDestinationCapacity(double activationValue) {
        return 1.0 / (1.0 + 0.5 * Math.max(0.0, activationValue));
    }

    /**
     * Reference recorded magnitude at which substrate history counts as established
     * for the evidence signal. Deliberately small so that any meaningful activity
     * drives evidence to ~1, while a pristine or fully decayed chunk stays near 0.
     */
    public static final double EVIDENCE_REFERENCE = 0.05;

    /**
     * Evidence (validity/confidence) signal in [0,1]: how much recorded substrate
     * history exists at this chunk, aggregated from the field components that only
     * become non-zero through perturbation (activation, memory, depth, transport,
     * baseline).
     *
     * <p>Zero for an untouched chunk; smooth and monotonic in recorded magnitude so
     * that numerically negligible residuals also decay toward 0 rather than latching
     * a "has history" state. Used to distinguish "no recorded history" from genuine
     * ecological conditions without introducing new persisted state.
     */
    public static double computeEvidence(double activation, double memory, double fieldDepth,
                                         double transport, double baseline) {
        double magnitude = Math.max(0.0, activation) + Math.max(0.0, memory)
            + Math.max(0.0, fieldDepth) + Math.max(0.0, transport) + Math.abs(baseline);
        if (!Double.isFinite(magnitude) || magnitude <= 0.0) {
            return 0.0;
        }
        return 1.0 - Math.exp(-magnitude / EVIDENCE_REFERENCE);
    }

    private double clamp(double value, double min, double max) {
        return Math.max(min, Math.min(max, value));
    }

    // ---- Accessors ----

    public void setBaseline(double baseline) {
        this.baseline = baseline;
        notifyMutationListener();
    }

    public double getActivation()     { return activation; }
    public double getMemory()         { return memory; }
    public double getTransport()      { return transport; }
    public double getFieldDepth()     { return fieldDepth; }
    public double getBaseline()       { return baseline; }
    public double getExternalInput()  { return externalInput; }
    public double getReadiness()      { return readiness; }
    public double getRadius()         { return radius; }
    public double getCapacity()       { return capacity; }
    public double getPeakActivation() { return peakActivation; }
    public double getConvergence()    { return convergence; }
    public double getStructuralResistance() { return structuralResistance; }
    public double getMemoryTimerSeconds() { return memoryTimerSeconds; }
    public double getStabilityTimerSeconds() { return stabilityTimerSeconds; }
    public double getBurstEwma() { return burstEwma; }
    public double getActivationExposure() { return activationExposure; }
    public double getFlowExposure() { return flowExposure; }
    /** Extent ledger E in [0,1] (D-4 fix): cumulative physical disturbance. */
    public double getExtent() { return extentE; }
}
