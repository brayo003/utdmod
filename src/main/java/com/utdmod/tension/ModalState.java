package com.utdmod.tension;

import net.minecraft.nbt.NbtCompound;

/**
 * Per-chunk multi-aspect state: intensity, input accumulator, and filtered exposure.
 *
 * <p>NBT version 2 persists all six channels + exposures. Version 1 (extractive/combative only)
 * migrates cleanly; unknown keys are ignored.
 */
public final class ModalState {
    private final double[] intensity = new double[AspectType.COUNT];
    private final double[] inputAccum = new double[AspectType.COUNT];
    /** Low-pass filtered intensity history per channel (Depth/B aspect terms). */
    private final double[] exposure = new double[AspectType.COUNT];

    public ModalState() {}

    public void addInput(AspectType aspect, double contribution) {
        if (aspect == null || !Double.isFinite(contribution) || contribution == 0.0) {
            return;
        }
        inputAccum[aspect.index] += Math.max(0.0, contribution);
    }

    /**
     * Euler step for all aspects, then refresh exposure filters.
     *
     * <p>Equation: {@code dI = σ(x)·(1-I) - λ·I}, {@code σ(x)=x/(1+x)}.
     *
     * <p><b>Decay-coefficient units (Formulation A — per integration step):</b>
     * {@code λ} is a <em>dimensionless per-step coefficient</em>, not a per-second rate.
     * One call to this method advances the simulation clock by exactly
     * {@link ParameterSet#INTEGRATION_DT_SECONDS} = 0.25 s (5 server ticks at 20 TPS).
     * With zero external input the intensity follows the per-step recurrence
     * {@code I_{n+1} = I_n · (1 − λ)}, giving an effective half-life of
     * {@code t₁/₂ = 0.25 · ln(2) / λ} seconds.
     * Example: EXTRACTIVE λ = 0.001 → t₁/₂ ≈ 173.3 s (≈ 2.9 min).
     * This is intentionally different from the continuous-time half-life {@code ln(2)/λ};
     * see {@link com.utdmod.tension.AspectType#defaultDecayRate} and
     * {@code analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_RESOLUTION/MODAL_DECAY_UNITS_DECISION.md}
     * for the owner-approved dimensional contract (OD — Modal Decay Units, 2026-12-05).
     *
     * <p>Note: {@code dt} is used for the exposure low-pass filter ({@code alpha = dt/tau})
     * but is <em>not</em> applied to the decay term — this is correct under Formulation A.
     */
    public void integrateStep(ModalParams params) {
        double dt = ParameterSet.INTEGRATION_DT_SECONDS;
        double tau = Math.max(1e-6, params.exposureTauSeconds());
        double alpha = Math.min(1.0, dt / tau);
        for (AspectType aspect : AspectType.values()) {
            double x = inputAccum[aspect.index];
            inputAccum[aspect.index] = 0.0;
            double I = intensity[aspect.index];
            double sigma = x / (1.0 + x);
            double dI = sigma * (1.0 - I) - params.decayRate(aspect) * I;
            intensity[aspect.index] = clamp01(I + dI);
            exposure[aspect.index] = exposure[aspect.index]
                + (intensity[aspect.index] - exposure[aspect.index]) * alpha;
        }
    }

    public double getIntensity(AspectType aspect) {
        return intensity[aspect.index];
    }

    public double getInputAccum(AspectType aspect) {
        return inputAccum[aspect.index];
    }

    public double getExposure(AspectType aspect) {
        return exposure[aspect.index];
    }

    /** Mean filtered exposure across channels (scalar for Depth ledger / B). */
    public double meanExposure() {
        double sum = 0.0;
        for (int i = 0; i < AspectType.COUNT; i++) {
            sum += exposure[i];
        }
        return sum / AspectType.COUNT;
    }

    /** Mean raw intensity (for regional aspect-history blend). */
    public double meanIntensity() {
        double sum = 0.0;
        for (int i = 0; i < AspectType.COUNT; i++) {
            sum += intensity[i];
        }
        return sum / AspectType.COUNT;
    }

    public void setIntensity(AspectType aspect, double v) {
        intensity[aspect.index] = clamp01(finiteOrZero(v));
    }

    public void setInputAccum(AspectType aspect, double v) {
        inputAccum[aspect.index] = Math.max(0.0, finiteOrZero(v));
    }

    public void setExposure(AspectType aspect, double v) {
        exposure[aspect.index] = Math.max(0.0, finiteOrZero(v));
    }

    public ModalState snapshotCopy() {
        ModalState copy = new ModalState();
        System.arraycopy(intensity, 0, copy.intensity, 0, AspectType.COUNT);
        System.arraycopy(exposure, 0, copy.exposure, 0, AspectType.COUNT);
        return copy;
    }

    public NbtCompound toNbt() {
        NbtCompound nbt = new NbtCompound();
        nbt.putByte("version", AspectType.NBT_VERSION);
        for (AspectType aspect : AspectType.values()) {
            nbt.putDouble(aspect.nbtKey, intensity[aspect.index]);
        }
        NbtCompound accumNbt = new NbtCompound();
        for (AspectType aspect : AspectType.values()) {
            accumNbt.putDouble(aspect.nbtKey, inputAccum[aspect.index]);
        }
        nbt.put("modalInputAccum", accumNbt);
        NbtCompound exposureNbt = new NbtCompound();
        for (AspectType aspect : AspectType.values()) {
            exposureNbt.putDouble(aspect.nbtKey, exposure[aspect.index]);
        }
        nbt.put("modalExposure", exposureNbt);
        return nbt;
    }

    /**
     * Deserialize with migration: v1 extractive/combative keys load into the same channels;
     * missing new channels default to 0; unknown keys ignored.
     */
    public static ModalState fromNbt(NbtCompound nbt) {
        ModalState state = new ModalState();
        if (nbt == null) {
            return state;
        }
        for (AspectType aspect : AspectType.values()) {
            double value = readAspectDouble(nbt, aspect);
            state.intensity[aspect.index] = clamp01(value);
        }
        if (nbt.contains("modalInputAccum")) {
            NbtCompound accumNbt = nbt.getCompound("modalInputAccum");
            for (AspectType aspect : AspectType.values()) {
                state.inputAccum[aspect.index] = Math.max(0.0, readAspectDouble(accumNbt, aspect));
            }
        }
        if (nbt.contains("modalExposure")) {
            NbtCompound exposureNbt = nbt.getCompound("modalExposure");
            for (AspectType aspect : AspectType.values()) {
                state.exposure[aspect.index] = Math.max(0.0, readAspectDouble(exposureNbt, aspect));
            }
        } else {
            // Cold-start exposures from intensity so Depth/B see history after reload.
            System.arraycopy(state.intensity, 0, state.exposure, 0, AspectType.COUNT);
        }
        return state;
    }

    private static double readAspectDouble(NbtCompound nbt, AspectType aspect) {
        if (nbt.contains(aspect.nbtKey)) {
            return finiteOrZero(nbt.getDouble(aspect.nbtKey));
        }
        // Contract id alias (e.g. industrial written by newer writers).
        if (nbt.contains(aspect.contractId)) {
            return finiteOrZero(nbt.getDouble(aspect.contractId));
        }
        return 0.0;
    }

    private static double clamp01(double v) {
        return Math.max(0.0, Math.min(1.0, v));
    }

    private static double finiteOrZero(double v) {
        return Double.isFinite(v) ? v : 0.0;
    }
}
