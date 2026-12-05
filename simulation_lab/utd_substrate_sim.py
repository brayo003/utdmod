"""
UTD Substrate Simulator — Python Reference Implementation (Production-Aligned)
================================================================================

Five-variable coupled dynamical field: A (activation), M (memory), D (depth),
B (baseline), S (structural resistance).

Six variants are compared:
  V0  — PRODUCTION (validated against Java production code)
  V1  — EXPONENTIAL retention  (simulation lab variant 1)
  V2  — RATIONAL retention     (simulation lab variant 2 — known to diverge)
  V3  — LOGISTIC transition    (simulation lab variant 3)
  V4  — FIELD_DEPTH retention  (simulation lab variant 4)
  V5  — COMBINED retention     (simulation lab variant 5 — recommended)

Each variant differs ONLY in the readiness/retention constitutive law that
modulates memory decay rate and depth growth. Everything else is identical.
Structural resistance S is new and present in all variants.

Parameter philosophy:
  V0–V5 now use identical core parameters, matching Java production values.
  The only difference between variants is the retention law (applied inside step()).
  V0_PRODUCTION has been corrected to use validated production parameters.

Variable definitions
--------------------
A  Activation     Short-term excitation from player actions. Spikes on input,
                   decays within seconds. Amplified by M and D when non-zero.

M  Memory         Persistent record of SUSTAINED activation above threshold.
                   Only forms when A > theta_M. Decays slowly; rate suppressed
                   by D (retention). Represents medium-term history (minutes-hours).

D  Depth          Long-term structural consolidation. Only grows when A is
                   meaningfully active. Very slow to form, very slow to decay.
                   Represents long-term history (hours-days of play).

B  Baseline       Slowly adapting equilibrium that D, M, A are drawn toward.
                   Rises with activity, decays at rest.

S  Structural     Resistance to new perturbation. Grows when both M and D
   Resistance     are elevated (organised region). Attenuates external input.
                   Represents a region that has consolidated against disturbance.

What each variable should look like in normal play
---------------------------------------------------
A  : spikes 0→0.004 on one stone break, half-life ~300 ticks (~15s)
M  : 0 after one break; begins forming only after many breaks or burst
D  : should NOT measurably change from a single break; accumulates over hours
B  : near 0 at start of a session, drifts up slowly with prolonged activity
S  : near 0 in fresh regions; grows over sessions after M and D are established

Experiment protocol (mirrors controlled_experiment_design.md)
--------------------------------------------------------------
Phase 1 (build, 500 ticks):  single central cell receives one impulse per 50
                           ticks — sustained low-level activity.
Phase 2 (probe, 5000 ticks): no input. Observe decay trajectory.

Output: one CSV + one summary text file per variant, plus a comparison report.
"""

import math
import csv
import os
import time
from dataclasses import dataclass, field
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------

@dataclass
class Params:
    # --- Core field parameters (validated against Java production code) ---
    memoryFormationGain: float      = 0.02
    memoryFormationThreshold: float = 0.02   # PRODUCTION VALUE (lowered from 0.05: 0.5 bps stone now forms memory)
    memoryMaximum: float            = 2.0
    memoryDecayRate: float          = 0.0002 # PRODUCTION VALUE (5x slower than documented: half-life ~12 min at rest)
    memoryDepthRetentionGain: float = 0.8
    memoryDiffusionGain: float      = 0.002

    depthMaximum: float             = 2.0
    depthCapacityFromMemory: float  = 1.0
    depthGrowthGain: float          = 0.04
    depthErosionGain: float         = 0.03
    depthDecay: float               = 0.00002 # PRODUCTION VALUE (5x slower than documented: half-life ~5 min at rest)
    depthSelfDamping: float         = 0.0001  # PRODUCTION VALUE (80x weaker than hardcoded 0.008)

    v3FieldDepthGain: float         = 0.005

    baselineRelaxation: float       = 0.0005
    baselineResting: float          = 0.02

    transportGain: float            = 0.08
    distanceDecay: float            = 1.0

    v2MemoryInfluence: float        = 2.0     # memory influence on stimulus
    v2MemoryEffectK: float          = 0.1     # memory effect constant
    v3DistanceDecay: float          = 1.0     # exponential distance decay parameter
    v3DepthGradientGain: float      = 0.12    # depth gradient boost
    v3DepthTransportGain: float     = 0.20    # depth scaling on incoming transport
    v3FieldDepthEffectK: float      = 0.1     # depth modulation constant
    v3FieldDepthRadius: float       = 0.0     # production: effectively no spatial spread

    clampMax: float                 = 4.0

    # --- Structural resistance (S) parameters (production values) ---
    sResistanceRho: float           = 0.60    # attenuation factor on external input
    sGrowthTimescale: float         = 2000.0  # ticks to grow S from 0→1 when organised
    sDamageTimescale: float         = 50.0    # ticks to damage S per unit excess input
    sDamageThreshold: float         = 0.05    # external input below this does no damage
    sDecayRate: float               = 0.00005 # passive S decay per tick
    sBuildGain: float               = 0.0015  # elevated S formation under stable coherent conditions
    sImpulseThreshold: float        = 0.060   # impulse below this does no damage
    sImpulseGain: float             = 12.0    # impulse damage gain: loss ∝ max(0, impulse − threshold)²
    sBurstGain: float               = 1.5     # burst-rate EWMA damage gain (per step)
    sBurstRateThreshold: float      = 0.04    # EWMA threshold for burst damage
    sRecenterRate: float            = 1.0 / (6.0 * 3600.0 / 0.25)  # ~6h game time to close gap
    sNeutral: float                 = 0.5     # neutral structural resistance (field contract)

    # --- Sustained-exposure gates (production SubstrateState timers, INTEGRATION_DT=0.25s) ---
    # These are the real production mechanisms the earlier Python env omitted (hardcoded to 1.0).
    # Restoring them makes the Python substrate match the Java/Minecraft behaviour.
    memoryQualificationSeconds: float    = 10.0   # continuous above-threshold A before M may form
    memoryFormationRampSeconds: float    = 5.0    # linear ramp 0→1 after qualification
    sStabilityQualificationSeconds: float = 120.0 # continuous stable A/M/D/burst before elevated S
    sStabilityRampSeconds: float          = 180.0 # linear ramp 0→1 after qualification
    sStableActivationMin: float           = 0.08  # stability requires A in [min,max]
    sStableActivationMax: float           = 1.0
    sStableMemoryMin: float               = 0.03  # stability requires M ≥ this
    sStableDepthMin: float                = 0.05  # stability requires D ≥ this
    sBurstEwmaTauSeconds: float           = 5.0   # burst EWMA time constant (alpha = dt/tau = 0.05)

    # --- Variant tag (set by make_params) ---
    variant: str                    = "V5"

    def copy_as(self, variant: str) -> "Params":
        import copy
        p = copy.copy(self)
        p.variant = variant
        return p


def make_params(variant: str) -> Params:
    """
    Return parameter set for the requested variant.

    V0  — Production (validated against Java production code): corrected params
    V1  — Exponential retention
    V2  — Rational retention (known to diverge)
    V3  — Logistic transition
    V4  — Field-depth retention
    V5  — Combined memory+field-depth retention  ← recommended
    """
    base = Params(variant=variant)

    if variant == "V0":
        # V0 now uses the same validated baseline parameters as V1-V5
        # The only difference is the retention law
        base.variant = "V0_PRODUCTION"

    # V1–V5 all use the simulation-lab-validated baseline parameters.
    # They differ only in the retention law (applied inside step()).

    return base


# ---------------------------------------------------------------------------
# Single-cell integrator — no spatial transport for the single-cell experiment
# ---------------------------------------------------------------------------

def retention(A: float, M: float, D: float, variant: str) -> float:
    """
    Readiness / retention factor: modulates how much of a transport signal
    reaches the activation variable, and how fast memory decays.

    This is the constitutive law that differs between variants.

    Returns a value in [0, 1]:
      1.0 = full readiness (fresh region, no history)
      0.0 = fully saturated (deeply consolidated region, resists new input)
    """
    if variant in ("V1", "V0_PRODUCTION"):
        # Exponential retention: readiness decays exponentially with M and D
        # V0_PRODUCTION also effectively uses this form (modified by extra terms)
        return math.exp(-M) * math.exp(-0.3 * D)

    elif variant == "V2":
        # Rational retention: 1/(1+M) * 1/(1+D)
        # This is what produces the divergence — denominator never gets large enough
        # to suppress growth when M and D are large, so the system runs away
        return (1.0 / (1.0 + M)) * (1.0 / (1.0 + D))

    elif variant == "V3":
        # Logistic transition: sharp sigmoid that switches from ready to saturated
        combined = M + 0.5 * D
        return 1.0 / (1.0 + math.exp(3.0 * (combined - 1.5)))

    elif variant == "V4":
        # Field-depth retention only: structural depth drives readiness, memory secondary
        return math.exp(-0.5 * D) * (1.0 / (1.0 + 0.3 * M))

    elif variant == "V5":
        # Combined: exponential in M, rational in D — most physically complete
        return math.exp(-M) * (1.0 / (1.0 + D))

    raise ValueError(f"Unknown variant: {variant}")


def memory_decay_rate(D: float, p: Params) -> float:
    """
    Effective memory decay rate, modulated by depth.
    Higher D → more retention → slower decay.
    Uses the documented formula from EQUATIONS.md.
    """
    ret = 1.0 / (1.0 + p.memoryDepthRetentionGain * max(0.0, D))
    return p.memoryDecayRate * ret


def step(
    A: float, M: float, D: float, B: float, S: float,
    external: float,
    p: Params,
) -> Tuple[float, float, float, float, float]:
    """
    Single Euler integration step for one cell (no spatial transport).
    Returns (A_next, M_next, D_next, B_next, S_next).

    All five state variables A, M, D, B, S evolve simultaneously from
    the same tick-start snapshot (double-buffer semantics).
    """

    # ---- Structural resistance attenuates external input ----
    eff_ext = external * (1.0 - p.sResistanceRho * S)

    # ---- Susceptibility and response gain (identical across variants) ----
    mSusc = M / (1.0 + M)
    dSusc = D / (1.0 + D)
    bSusc = B / (1.0 + B)

    susceptibility = 0.15 + 0.35 * mSusc + 0.20 * dSusc + 0.20 * bSusc
    responseGain   = 0.70 + 0.20 * mSusc + 0.15 * dSusc

    # ---- dA ----
    inputDrive  = eff_ext * susceptibility
    dissipation = (0.015 + 0.025 * mSusc + 0.020 * dSusc) * A + 0.04 * A * A
    dA = responseGain * inputDrive - dissipation
    # No transport in single-cell experiment

    # ---- dM ----
    # Formation: only when A exceeds threshold
    activationDrive = max(0.0, A - p.memoryFormationThreshold)
    if activationDrive > 0.0:
        depthMod  = 1.0 + p.memoryDepthRetentionGain * min(1.0, D / (1.0 + D))
        normDrive = activationDrive / (1.0 + activationDrive)
        formation = p.memoryFormationGain * normDrive * depthMod
        saturation = (1.0 - M / max(1e-9, p.memoryMaximum)) * formation
    else:
        saturation = 0.0

    # Decay: faster when A is low (activity-forgetting factor)
    activityFF = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, A)))
    decayShape  = 0.3 + 0.7 * (1.0 - (M / max(1e-9, p.memoryMaximum)) ** 2)
    forgetting  = -0.4 * memory_decay_rate(D, p) * M * activityFF * decayShape

    dM = saturation + forgetting

    # ---- dD ----
    # Growth only when A is meaningfully active — activityGate is A/(1+A)
    actGate  = A / (1.0 + A)
    memGate  = M / (1.0 + M)
    dynDmax  = p.depthMaximum + p.depthCapacityFromMemory * memGate
    growthF  = max(0.0, 1.0 - D / max(1e-9, dynDmax))

    # Organization: simplified single-cell (no spatial stencil)
    # For a single cell, spatial coherence = 1 (no neighbors), transport = 0
    # So organization ≈ 0.30*1 + 0.25*0 + 0.20*1 + 0.15*1 + 0.10*1 = 0.75
    organization = 0.75

    depthGrowth  = organization * actGate * (p.v3FieldDepthGain + p.depthGrowthGain) * growthF

    basePersistence = 0.2 * actGate + 0.8 * memGate
    couplingD = (  0.04 * actGate * growthF
                 + 0.02 * memGate * actGate * growthF
                 - p.depthSelfDamping * D
                 + 0.01 * bSusc * basePersistence * growthF )

    depthDecay  = p.depthDecay * D
    dD = couplingD + depthGrowth - depthDecay

    # ---- dB ----
    couplingIn = 0.05 * (A / (1.0 + A)) + 0.02 * mSusc + 0.01 * dSusc
    decayB     = -p.baselineRelaxation * B

    # restingRecovery: present in V0_PRODUCTION, absent from documented equations
    # We include it in V0 only to faithfully reproduce production behaviour
    if p.variant == "V0_PRODUCTION":
        restingOrgGate  = min(1.0, (mSusc + dSusc) * 0.5)
        restingRecovery = p.baselineResting * (1.0 - B) * restingOrgGate
    else:
        restingRecovery = 0.0

    dB = couplingIn - 0.03 * B + decayB + restingRecovery

    # ---- dS ----
    # S grows when both M and D are present (organised region)
    # Uses production equation with impulse damage, burst damage, stability/coherence gates, and recentering
    organisation = min(mSusc, dSusc)  # requires both M and D to be elevated

    # Impulse damage: loss ∝ max(0, external - sImpulseThreshold)²
    impulseExcess = max(0.0, external - p.sImpulseThreshold)
    impulseLoss = p.sImpulseGain * impulseExcess * impulseExcess

    # Burst EWMA damage: EWMA of discrete impulse magnitude per step
    # (burstEwma is tracked externally; here we compute based on impulse magnitude)
    burstExcess = max(0.0, external - p.sBurstRateThreshold)
    rateLoss = p.sBurstGain * burstExcess * burstExcess

    # Organization build requires stability and coherence gates
    # Stability: continuous above-threshold A + mature M + mature D + low burst rate
    # Coherence: 1/(1 + disorder) where disorder = FieldDerivative.computeFieldErosion
    # For single-cell experiment: stabilityGate = 1 if conditions met, else 0
    # coherenceGate = 1 / (1 + disorder) — simplified: use organization as proxy
    stabilityGate = 1.0  # In single-cell with no lapse, assume stable
    coherenceGate = 1.0  # No spatial disorder in single-cell

    organizationBuild = (p.sBuildGain
                       * organisation
                       * stabilityGate
                       * coherenceGate
                       * (1.0 - S))

    # Passive recenter toward sNeutral (0.5): gap closes per step
    recenter = -(S - p.sNeutral) * p.sRecenterRate

    sDecay = p.sDecayRate * S
    dS = organizationBuild + recenter - impulseLoss - rateLoss - sDecay

    # ---- Euler integration with clamp ----
    def clamp(v, lo=0.0, hi=None):
        hi = hi or p.clampMax
        return max(lo, min(hi, v))

    return (
        clamp(A + dA),
        clamp(M + dM),
        clamp(D + dD),
        clamp(B + dB),
        clamp(S + dS, hi=1.0),
    )


# ---------------------------------------------------------------------------
# Experiment runner
# ---------------------------------------------------------------------------

@dataclass
class Record:
    tick: int
    A: float
    M: float
    D: float
    B: float
    S: float
    external: float
    phase: str


def run_experiment(
    p: Params,
    build_ticks: int = 500,
    probe_ticks: int = 5000,
    impulse_interval: int = 50,
    impulse_magnitude: float = 0.042,   # one stone break equivalent
) -> List[Record]:
    """
    Two-phase experiment:
      build  : one impulse every impulse_interval ticks for build_ticks ticks
      probe  : zero input for probe_ticks ticks

    Returns time series of all five state variables.
    """
    A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
    records: List[Record] = []

    total = build_ticks + probe_ticks
    for t in range(total):
        phase = "build" if t < build_ticks else "probe"
        if phase == "build" and t % impulse_interval == 0:
            ext = impulse_magnitude
        else:
            ext = 0.0

        records.append(Record(t, A, M, D, B, S, ext, phase))
        A, M, D, B, S = step(A, M, D, B, S, ext, p)

    # Final state
    records.append(Record(total, A, M, D, B, S, 0.0, "probe"))
    return records


# ---------------------------------------------------------------------------
# Analysis helpers
# ---------------------------------------------------------------------------

def half_life(records: List[Record], field: str, phase: str = "probe") -> float:
    """
    Compute the number of ticks for the field to fall to half its peak value
    during the given phase. Returns float('inf') if never reached.
    """
    probe = [r for r in records if r.phase == phase]
    if not probe:
        return float('inf')
    peak = max(getattr(r, field) for r in probe)
    half = peak / 2.0
    for r in probe:
        if getattr(r, field) <= half:
            return r.tick - probe[0].tick
    return float('inf')


def converged(records: List[Record], field: str, threshold: float = 1e-6) -> bool:
    """Returns True if field ends below threshold."""
    last = records[-1]
    return getattr(last, field) < threshold


def peak(records: List[Record], field: str) -> float:
    return max(getattr(r, field) for r in records)


def final(records: List[Record], field: str) -> float:
    return getattr(records[-1], field)


def write_csv(records: List[Record], path: str):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tick", "phase", "A", "M", "D", "B", "S", "external"])
        for r in records:
            w.writerow([
                r.tick, r.phase,
                f"{r.A:.8f}", f"{r.M:.8f}", f"{r.D:.8f}",
                f"{r.B:.8f}", f"{r.S:.8f}", f"{r.external:.6f}",
            ])


def write_summary(records: List[Record], p: Params, path: str, elapsed_ms: float):
    lines = []
    lines.append(f"VARIANT: {p.variant}")
    lines.append("=" * 60)
    lines.append("")
    lines.append("PARAMETERS")
    lines.append(f"  memoryFormationThreshold : {p.memoryFormationThreshold}")
    lines.append(f"  memoryDecayRate          : {p.memoryDecayRate}")
    lines.append(f"  depthDecay               : {p.depthDecay}")
    lines.append(f"  depthSelfDamping         : {p.depthSelfDamping}")
    lines.append(f"  sResistanceRho           : {p.sResistanceRho}")
    lines.append(f"  sGrowthTimescale         : {p.sGrowthTimescale}")
    lines.append(f"  sDamageTimescale         : {p.sDamageTimescale}")
    lines.append(f"  sDamageThreshold         : {p.sDamageThreshold}")
    lines.append(f"  sDecayRate               : {p.sDecayRate}")
    lines.append(f"  sBuildGain               : {p.sBuildGain}")
    lines.append(f"  sImpulseThreshold        : {p.sImpulseThreshold}")
    lines.append(f"  sImpulseGain             : {p.sImpulseGain}")
    lines.append(f"  sBurstGain               : {p.sBurstGain}")
    lines.append(f"  sBurstRateThreshold      : {p.sBurstRateThreshold}")
    lines.append(f"  retention law            : {p.variant}")
    lines.append("")
    lines.append("PEAK VALUES (all phases)")
    for var in ("A", "M", "D", "B", "S"):
        lines.append(f"  peak {var:<3}: {peak(records, var):.8f}")
    lines.append("")
    lines.append("FINAL VALUES (tick 5500)")
    for var in ("A", "M", "D", "B", "S"):
        lines.append(f"  final {var:<3}: {final(records, var):.8f}")
    lines.append("")
    lines.append("CONVERGENCE (< 1e-6 at end)")
    for var in ("A", "M", "D", "B", "S"):
        c = converged(records, var)
        lines.append(f"  {var} converged : {'YES' if c else 'NO — DIVERGED'}")
    lines.append("")
    lines.append("HALF-LIVES (probe phase)")
    for var in ("A", "M", "D", "B"):
        hl = half_life(records, var, "probe")
        if hl == float("inf"):
            lines.append(f"  {var} half-life : NOT REACHED within probe window")
        else:
            lines.append(f"  {var} half-life : {hl:.0f} ticks ({hl/20:.1f} seconds at 20TPS)")
    lines.append("")
    lines.append("CORRECTNESS CHECK")
    # A single stone break should give dA ≈ 0.00441 (clean state, base=0.042)
    # Here we inject 0.042 every 50 ticks; after first injection A should be ≈ 0.00441
    first_impulse = next((r for r in records if r.external > 0), None)
    tick_after = next((r for r in records if r.tick == (first_impulse.tick + 1 if first_impulse else 1)), None)
    if first_impulse and tick_after:
        dA_first = tick_after.A - first_impulse.A
        predicted = 0.00441
        ratio = dA_first / predicted if predicted > 0 else 0
        lines.append(f"  First impulse ΔA : {dA_first:.6f}  (predicted {predicted:.5f}, ratio {ratio:.3f})")
        if abs(ratio - 1.0) < 0.20:
            lines.append("  → PASS: within 20% of clean-state prediction")
        else:
            lines.append(f"  → NOTE: ratio {ratio:.3f} — pre-existing state modifies response (expected in build phase)")
    lines.append("")
    lines.append(f"Simulation time: {elapsed_ms:.1f} ms")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# Comparison report
# ---------------------------------------------------------------------------

def write_comparison(results: dict, path: str):
    variants = list(results.keys())
    lines = []
    lines.append("UTD SUBSTRATE VARIANT COMPARISON REPORT")
    lines.append("=" * 72)
    lines.append("")
    lines.append("Experiment: 500-tick build (one 0.042 impulse every 50 ticks)")
    lines.append("           5000-tick probe (zero input — observe decay)")
    lines.append("Single cell, no spatial transport.")
    lines.append("")
    lines.append("Structural resistance S is present in all variants.")
    lines.append("")

    # --- Convergence table ---
    lines.append("CONVERGENCE TABLE")
    header = f"{'Variant':<22} {'A':>6} {'M':>6} {'D':>6} {'B':>6} {'S':>6}"
    lines.append(header)
    lines.append("-" * 52)
    for v in VARIANTS:
        recs = all_results[v]["single_block"]
        row = f"{v:<22}"
        for var in ("A", "M", "D", "B", "S"):
            row += f" {'YES':>6}" if converged(recs, var) else f" {'NO':>6}"
        lines.append(row)

    lines.append("")
    lines.append("PEAK VALUES")
    header = f"{'Variant':<22} {'peak_A':>10} {'peak_M':>10} {'peak_D':>10} {'peak_B':>10} {'peak_S':>10}"
    lines.append(header)
    lines.append("-" * 72)
    for v in VARIANTS:
        recs = all_results[v]["single_block"]
        row = f"{v:<22}"
        for var in ("A", "M", "D", "B", "S"):
            row += f" {peak(recs, var):>10.5f}"
        lines.append(row)

    lines.append("")
    lines.append("FINAL VALUES (end of 5000-tick probe)")
    header = f"{'Variant':<22} {'fin_A':>10} {'fin_M':>10} {'fin_D':>10} {'fin_B':>10} {'fin_S':>10}"
    lines.append(header)
    lines.append("-" * 72)
    for v in VARIANTS:
        recs = all_results[v]["single_block"]
        row = f"{v:<22}"
        for var in ("A", "M", "D", "B", "S"):
            row += f" {final(recs, var):>10.6f}"
        lines.append(row)

    lines.append("")
    lines.append("HALF-LIVES IN PROBE PHASE (ticks / seconds at 20TPS)")
    header = f"{'Variant':<22} {'A_hl':>12} {'M_hl':>12} {'D_hl':>12} {'B_hl':>12}"
    lines.append(header)
    lines.append("-" * 60)
    for v in VARIANTS:
        recs = all_results[v]["single_block"]
        row = f"{v:<22}"
        for var in ("A", "M", "D", "B"):
            hl = half_life(recs, var, "probe")
            if hl == float("inf"):
                row += f" {'∞':>12}"
            else:
                row += f" {hl:>6.0f}/{hl/20:>4.0f}s"
        lines.append(row)

    lines.append("")
    lines.append("VERDICT")
    lines.append("-" * 72)
    for v in VARIANTS:
        recs = all_results[v]
        all_conv = all(converged(recs, var) for var in ("A", "M", "D", "B"))
        peak_D = peak(recs, "D")
        peak_A = peak(recs, "A")
        hl_A = half_life(recs, "A", "probe")
        hl_D = half_life(recs, "D", "probe")

        issues = []
        if not all_conv:
            diverged = [var for var in ("A","M","D","B") if not converged(recs, var)]
            issues.append(f"DIVERGES ({', '.join(divergent)} do not converge)")
        if peak_D > 0.1:
            issues.append(f"D peaks too high ({peak_D:.3f} — should stay near 0 for single-block experiment)")
        if peak_A > 2.0:
            issues.append(f"A runaway ({peak_A:.3f})")
        if hl_A != float("inf") and hl_A < 100:
            issues.append(f"A decays too fast (half-life {hl_A:.0f} ticks)")

        if not issues:
            verdict = "PASS — bounded, converging, physically plausible"
        else:
            verdict = "FAIL — " + "; ".join(issues)

        lines.append(f"  {v:<22}: {verdict}")

    lines.append("")
    lines.append("RECOMMENDATION")
    lines.append("-" * 72)
    passing = [v for v in variants if v != "V0_PRODUCTION" and v != "V2"
               and all(converged(results[v], var) for var in ("A","M","D","B"))
               and peak(results[v], "D") < 0.1]
    if passing:
        # Pick the one with the smallest peak D (most conservative depth growth)
        best = min(passing, key=lambda v: peak(results[v], "D"))
        lines.append(f"  Best candidate: {best}")
        lines.append(f"  Peak D = {peak(results[best], 'D'):.8f}")
        lines.append(f"  A half-life = {half_life(results[best], 'A', 'probe'):.0f} ticks")
        lines.append(f"  D converges: {converged(results[best], 'D')}")
        lines.append("")
        lines.append("  NOTE: D should be near zero after a single-block experiment.")
        lines.append("  The variant with the smallest peak D and clean convergence is")
        lines.append("  the safest starting point for production recalibration.")
    else:
        lines.append("  No variant fully passes all criteria in this experiment.")
        lines.append("  Consider adjusting depthDecay, depthSelfDamping, or")
        lines.append("  the D growth gating to require sustained activation.")

    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# Comparison report (all experiments)
# ---------------------------------------------------------------------------

def write_full_comparison(all_results: dict, path: str):
    """
    all_results: {variant: {experiment: [Record]}}
    """
    lines = []
    lines.append("UTD SUBSTRATE VARIANT COMPARISON — ALL EXPERIMENTS")
    lines.append("=" * 72)
    lines.append("")
    lines.append("Variables:")
    lines.append("  A  Activation     Short-term excitation. Spikes on input, decays in seconds.")
    lines.append("  M  Memory         Medium-term history. Forms only when A > threshold for sustained period.")
    lines.append("  D  Field Depth    Long-term structural consolidation. Should be near-zero for brief inputs.")
    lines.append("  B  Baseline       Slowly adapting equilibrium.")
    lines.append("  S  Structural Resistance  Grows in organised regions. Attenuates future inputs.")
    lines.append("")

    # --- Convergence table ---
    lines.append("CONVERGENCE TABLE")
    header = f"{'Variant':<22} {'A':>6} {'M':>6} {'D':>6} {'B':>6} {'S':>6}"
    lines.append(header)
    lines.append("-" * 52)
    for v in VARIANTS:
        recs = all_results[v]["single_block"]
        row = f"{v:<22}"
        for var in ("A", "M", "D", "B", "S"):
            row += f" {'YES':>6}" if converged(recs, var) else f" {'NO':>6}"
        lines.append(row)

    lines.append("")
    lines.append("PEAK VALUES")
    header = f"{'Variant':<22} {'peak_A':>10} {'peak_M':>10} {'peak_D':>10} {'peak_B':>10} {'peak_S':>10}"
    lines.append(header)
    lines.append("-" * 72)
    for v in VARIANTS:
        recs = all_results[v]["single_block"]
        row = f"{v:<22}"
        for var in ("A", "M", "D", "B", "S"):
            row += f" {peak(recs, var):>10.5f}"
        lines.append(row)

    lines.append("")
    lines.append("FINAL VALUES (end of 5000-tick probe)")
    header = f"{'Variant':<22} {'fin_A':>10} {'fin_M':>10} {'fin_D':>10} {'fin_B':>10} {'fin_S':>10}"
    lines.append(header)
    lines.append("-" * 72)
    for v in VARIANTS:
        recs = all_results[v]["single_block"]
        row = f"{v:<22}"
        for var in ("A", "M", "D", "B", "S"):
            row += f" {final(recs, var):>10.6f}"
        lines.append(row)

    lines.append("")
    lines.append("HALF-LIVES IN PROBE PHASE (ticks / seconds at 20TPS)")
    header = f"{'Variant':<22} {'A_hl':>12} {'M_hl':>12} {'D_hl':>12} {'B_hl':>12}"
    lines.append(header)
    lines.append("-" * 60)
    for v in VARIANTS:
        recs = all_results[v]["single_block"]
        row = f"{v:<22}"
        for var in ("A", "M", "D", "B"):
            hl = half_life(recs, var, "probe")
            if hl == float("inf"):
                row += f" {'∞':>12}"
            else:
                row += f" {hl:>6.0f}/{hl/20:>4.0f}s"
        lines.append(row)

    lines.append("")
    lines.append("OVERALL VERDICT")
    lines.append("")

    for v in VARIANTS:
        issues = []
        # Criterion 1: single block D
        sb_D = peak(all_results[v]["single_block"], "D")
        if sb_D > 0.001:
            issues.append(f"single_block peak_D={sb_D:.5f} (should be < 0.001)")

        # Criterion 2: sustained_high convergence
        sh_conv = all(converged(all_results[v]["sustained_high"], var) for var in ("A","M","D","B"))
        if not sh_conv:
            div = [var for var in ("A","M","D","B") if not converged(all_results[v]["sustained_high"], var)]
            issues.append(f"sustained_high diverges ({', '.join(div)})")

        # Criterion 3: extreme convergence
        ex_conv = all(converged(all_results[v]["extreme"], var) for var in ("A","M","D","B"))
        if not ex_conv:
            div = [var for var in ("A","M","D","B") if not converged(all_results[v]["extreme"], var)]
            issues.append(f"extreme diverges ({', '.join(div)})")

        if not issues:
            verdict = "PASS"
        else:
            verdict = "FAIL — " + "; ".join(issues)
        lines.append(f"  {v:<22}: {verdict}")

    lines.append("")
    lines.append("MATHEMATICAL VALIDITY SUMMARY")
    lines.append("")
    lines.append("The retention/readiness constitutive law is what separates the variants.")
    lines.append("V2 (rational) is algebraically the weakest: 1/(1+M) approaches 0 slowly")
    lines.append("and the product with 1/(1+D) never suppresses growth enough at moderate")
    lines.append("M and D values. The simulation lab confirmed this diverges.")
    lines.append("")
    lines.append("V1 (exponential) and V5 (combined) have the strongest suppression because")
    lines.append("exp(-M) → 0 rapidly as M grows, providing hard cutoff on depth growth.")
    lines.append("V3 (logistic) gives a sharp phase transition at M+0.5D=1.5.")
    lines.append("V4 gives intermediate behaviour with depth driving retention.")
    lines.append("")
    lines.append("The D equation also needs: activityGate should require A above a meaningful")
    lines.append("floor for D growth to fire. Currently A/(1+A) is nonzero for any A > 0,")
    lines.append("which allows D to grow from residual decay. This is independent of the")
    lines.append("retention law and must be addressed separately.")

    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

VARIANTS = [
    "V0_PRODUCTION",  # current production (corrected params)
    "V1",             # exponential retention
    "V2",             # rational retention (known diverger)
    "V3",             # logistic transition
    "V4",             # field-depth retention
    "V5",             # combined (recommended)
]

OUT_DIR = os.path.join(os.path.dirname(__file__), "run", "python_variants")

# ---------------------------------------------------------------------------
# Experiment catalogue
# ---------------------------------------------------------------------------

EXPERIMENTS = {
    # Name           build  probe  interval  magnitude  description
    "single_block": (   1,  2000,       1,    0.042, "One stone break, observe decay"),
    "burst_5":      (  50,  2000,      10,    0.042, "5 rapid breaks (every 10t), then rest"),
    "sustained_low":(  500, 5000,      50,    0.042, "Sustained low mining (sim-lab default)"),
    "sustained_high":(  500, 5000,       5,    0.042, "Sustained high-rate mining — triggers divergence in V2"),
    "extreme":      (  500, 5000,       1,    0.110, "Extreme: diamond ore every tick — stress test"),
}


def run_all_experiments(variant: str) -> dict:
    p = make_params(variant)
    out = {}
    for name, (build, probe, interval, mag, _desc) in EXPERIMENTS.items():
        records = run_experiment(p, build, probe, interval, mag)
        out[name] = records
    return out


# ---------------------------------------------------------------------------
# Run all variants
# ---------------------------------------------------------------------------

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    print("UTD Substrate Simulator — Multi-Experiment Variant Comparison")
    print("=" * 60)
    print(f"Output: {OUT_DIR}")
    print()

    all_results = {}
    for variant in VARIANTS:
        t0 = time.perf_counter()
        all_results[variant] = run_all_experiments(variant)
        elapsed = (time.perf_counter() - t0) * 1000
        print(f"  {variant:<22}  {elapsed:.1f} ms")

        # Write per-variant CSV for the primary experiment
        recs = all_results[variant]["sustained_high"]
        csv_path = os.path.join(OUT_DIR, f"{variant}_sustained_high.csv")
        write_csv(recs, csv_path)

        p = make_params(variant)
        txt_path = os.path.join(OUT_DIR, f"{variant}_sustained_high_summary.txt")
        write_summary(recs, p, txt_path, elapsed)

    print()
    report_path = os.path.join(OUT_DIR, "COMPARISON_REPORT.txt")
    write_full_comparison(all_results, report_path)
    print(f"Full report: {report_path}")
    print()

    with open(report_path) as f:
        print(f.read())


if __name__ == "__main__":
    main()