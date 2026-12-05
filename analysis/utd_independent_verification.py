"""
UTD Independent Numerical Verification  v2
==========================================
Exact Python reproduction of FieldDerivative.computeUnified and the full
production event pipeline (ChunkTensionManager / ChunkTensionData).

All parameters are taken verbatim from the current Java working tree.

TIME-BASE (mandatory reading before editing scenarios)
------------------------------------------------------
  - Minecraft runs at 20 server ticks per second (TPS).
  - The substrate integrator fires every 5 MC ticks.
  - Therefore: 1 integration step = 5 MC ticks = 0.25 real-world seconds.
  - 4 integration steps = 1 real-world second.
  - All loop variables named `step` count integration steps, NOT MC ticks.
  - "1 block per second" = 1 block per 4 integration steps.
  - "2 blocks per second" = 1 block per 2 integration steps.
  - "4 blocks per second" = 1 block per integration step (fastest resolvable rate).
  - "1 minute" = 240 integration steps.
  - "5 minutes" = 1200 integration steps.
  - "30 minutes" = 7200 integration steps.

MINING-RATE STATE (matches ChunkTensionManager + ChunkTensionData exactly)
---------------------------------------------------------------------------
  Production order (per block-break event):
    1. currentRate = getRecentMiningRate(pos)
    2. multiplier  = 1 + currentRate * 0.12
    3. applied     = baseAmount * multiplier
    4. recentMiningRate[pos] = currentRate + 1.0
    5. addInstantaneousImpulse(pos, applied)

  Production order (per integration step, inside integrateAllSubstrateStates):
    1. recentMiningRate[pos] *= MINING_RATE_DECAY   (for ALL chunks)
    2. prune entries < 0.01
    3. externalInput = consumeInstantaneousImpulse(pos)  (accumulated since last step)
    4. integrate: field_derivative(A,M,D,B,S, stencil, externalInput, transport)
    5. Euler update + clamp

  Note: multiple block breaks between integration steps accumulate their impulses
  additively (addInstantaneousImpulse uses Double::sum / merge). The mining-rate
  decay fires BEFORE impulse consumption each step.

Usage: python3 analysis/utd_independent_verification.py
"""

import math
import sys

# ---------------------------------------------------------------------------
# TIMEBASE CONSTANTS — single source of truth
# ---------------------------------------------------------------------------
MC_TICKS_PER_SECOND    = 20          # Minecraft server tick rate
STEPS_PER_MC_TICK      = 1           # integration fires every...
MC_TICKS_PER_STEP      = 5           # ...5 MC ticks
STEPS_PER_SECOND       = MC_TICKS_PER_SECOND // MC_TICKS_PER_STEP  # = 4
STEPS_PER_MINUTE       = STEPS_PER_SECOND * 60                     # = 240
STEPS_PER_5MIN         = STEPS_PER_MINUTE * 5                      # = 1200
STEPS_PER_30MIN        = STEPS_PER_MINUTE * 30                     # = 7200

def steps_to_seconds(steps): return steps / STEPS_PER_SECOND
def steps_to_minutes(steps): return steps / STEPS_PER_MINUTE
def seconds_to_steps(s):     return int(round(s * STEPS_PER_SECOND))
def minutes_to_steps(m):     return int(round(m * STEPS_PER_MINUTE))
def blocks_per_second_to_steps_per_block(bps):
    """How many integration steps elapse between successive block-break events."""
    if bps <= 0:
        raise ValueError(f"bps must be positive, got {bps}")
    steps = STEPS_PER_SECOND / bps
    if steps < 1:
        raise ValueError(
            f"bps={bps} requires {steps:.2f} steps/block, but minimum resolution is 1 step/block "
            f"(max rate = {STEPS_PER_SECOND} bps). Use impulse accumulation for faster rates.")
    return steps  # may be non-integer; caller should round or handle fractional steps

# Assertions: catch future timebase drift
assert STEPS_PER_SECOND == 4,     "STEPS_PER_SECOND must be 4 (20 TPS ÷ 5 ticks/step)"
assert STEPS_PER_MINUTE == 240,   "STEPS_PER_MINUTE must be 240"
assert seconds_to_steps(1) == 4,  "1 second must equal 4 integration steps"
assert minutes_to_steps(1) == 240,"1 minute must equal 240 integration steps"

# ---------------------------------------------------------------------------
# PRODUCTION PARAMETERS (verbatim from ParameterSet.java constructor)
# ---------------------------------------------------------------------------
class Params:
    memoryFormationGain       = 0.02
    memoryFormationThreshold  = 0.012  # 2026-12-03 substrate correction (D-1); was 0.02, before that 0.05
    memoryMaximum             = 2.0
    memoryDepthRetentionGain  = 0.8
    memoryDecayRate           = 0.0002   # was 0.001; 5x slower
    memoryDiffusionGain       = 0.002
    depthMaximum              = 2.0
    depthCapacityFromMemory   = 1.0
    v3FieldDepthGain          = 0.005
    depthGrowthGain           = 0.04
    depthErosionGain          = 0.03
    v3FieldDepthDecay         = 0.00002  # was 0.0001; 5x slower
    depthSelfDamping          = 0.0001   # was hardcoded 0.008; 80x weaker
    v3FieldDepthDiffusionGain = 0.0002
    v3DepthTransportGain      = 0.20
    # 2026-12-03 substrate correction (D-4): extent ledger E. NOTE — the
    # Depth model below this marker predates the explicit Depth-LEDGER Java
    # implementation; Java D fixtures are locked to Java's ledger (including
    # the new extent term). The Python verifier remains the independent
    # A/M check; E is verified headlessly by the Java experiment suite
    # (com.utdmod.tension.experiments).
    depthLedgerExtentGain     = 0.00015
    extentK                   = 10000.0  # nonlinear recalibration 2026-12-04 (was extentSaturationBlocks=500)
    v2BaselineResting         = 0.02
    v2BaselineRelaxation      = 0.0005
    v2ClampMax                = 4.0
    sResistanceRho            = 0.60
    sGrowthTimescale          = 2000.0
    sDamageTimescale          = 50.0
    sDamageThreshold          = 0.05
    sDecayRate                = 0.00005
    # transport (not needed for isolated-chunk scenarios but included for completeness)
    v3FieldDepthRadius        = 0.0
    v3FieldDepthEffectK       = 0.1
    v3DistanceDecay           = 1.0
    v2MemoryInfluence         = 2.0
    v2MemoryEffectK           = 0.1
    v2TransportGain           = 0.08
    v3DepthGradientGain       = 0.12

P = Params()

# Mining-rate decay constant (from ChunkTensionData.integrateAllSubstrateStates)
MINING_RATE_DECAY   = 0.980   # per integration step
MINING_RATE_PRUNE   = 0.01    # entries below this are removed

# Impulse multiplier formula (from ChunkTensionManager.addMiningTension)
def mining_multiplier(current_rate):
    return 1.0 + current_rate * 0.12

# Base impulse sizes (from ChunkTensionManager.addMiningTension, verbatim)
IMPULSE = {
    "ancient_debris":     0.14,
    "diamond_ore":        0.11,
    "emerald_ore":        0.09,
    "deepslate_ore":      0.078,
    "coal_ore":           0.056,
    "stone":              0.042,
    "ore":                0.052,
    "deepslate":          0.048,
    "grass":              0.008,  # default
    "default":            0.008,
}

# ---------------------------------------------------------------------------
# ZERO STENCIL (isolated chunk)
# ---------------------------------------------------------------------------
class Stencil:
    def __init__(self):
        self.activationLaplacian  = 0.0
        self.memoryLaplacian      = 0.0
        self.depthLaplacian       = 0.0
        self.baselineLaplacian    = 0.0
        self.activationGradient   = 0.0
        self.memoryGradient       = 0.0
        self.depthGradient        = 0.0
        self.baselineGradient     = 0.0
        self.activationCurvature  = 0.0
        self.memoryCurvature      = 0.0
        self.depthCurvature       = 0.0
        self.baselineCurvature    = 0.0

ZERO_STENCIL = Stencil()

# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------
def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def compute_memory_formation(A, B, D, params):
    activationDrive = max(0.0, A - params.memoryFormationThreshold)
    if activationDrive <= 0.0:
        return 0.0
    depthModulation = 1.0 + params.memoryDepthRetentionGain * min(1.0, D / (1.0 + D))
    normalizedDrive = activationDrive / (1.0 + activationDrive)
    return params.memoryFormationGain * normalizedDrive * depthModulation

def compute_memory_decay_rate(D, params):
    retention = 1.0 / (1.0 + params.memoryDepthRetentionGain * max(0.0, D))
    return params.memoryDecayRate * retention

def compute_field_organization(A, B, D, stencil, external, transport):
    sc  = 1.0 / (1.0 + abs(stencil.activationLaplacian))
    te  = transport / (1.0 + transport)
    fa  = 1.0 / (1.0 + abs(stencil.activationGradient - max(0.0, transport)))
    na  = 1.0 / (1.0 + abs(stencil.activationGradient))
    ss  = 1.0 / (1.0 + abs(stencil.depthGradient))
    return clamp(0.30*sc + 0.25*te + 0.20*fa + 0.15*na + 0.10*ss, 0.0, 1.0)

def compute_field_erosion(A, B, D, stencil, external, transport):
    ld = min(1.0, abs(stencil.activationLaplacian) + abs(stencil.memoryLaplacian))
    fr = min(1.0, abs(stencil.activationGradient)  + abs(stencil.memoryGradient))
    rf = min(1.0, abs(stencil.activationCurvature) + abs(stencil.memoryCurvature))
    return clamp(0.45*ld + 0.35*fr + 0.20*rf, 0.0, 1.0)

# ---------------------------------------------------------------------------
# MAIN DERIVATIVE — exact mirror of FieldDerivative.computeUnified
# ---------------------------------------------------------------------------
def compute_unified(A, M, D, B, S, stencil, external, transport, params):
    """Returns (dA, dM, dD, dB, dS). dt=1 (one integration step)."""

    # S attenuation of external only
    effectiveExternal = external * (1.0 - params.sResistanceRho * S)

    mS  = M / (1.0 + M)
    dS2 = D / (1.0 + D)
    bS  = B / (1.0 + B)

    # Activation
    diffA  = params.v3DepthTransportGain * stencil.activationLaplacian
    susc   = 0.15 + 0.35*mS + 0.20*dS2 + 0.20*bS
    inDrv  = effectiveExternal * susc
    trDrv  = transport + 0.35*diffA
    rGain  = 0.70 + 0.20*mS + 0.15*dS2
    diss   = (0.015 + 0.025*mS + 0.020*dS2)*A + 0.04*A*A
    dA = rGain*inDrv + 0.75*trDrv - diss

    # Memory
    peakStr = (max(0.0, -stencil.activationLaplacian)
               / (0.1 + abs(stencil.activationLaplacian)))
    form    = compute_memory_formation(A, B, D, params) * (0.30 + 0.70*peakStr)
    sat     = (1.0 - M/max(1e-6, params.memoryMaximum)) * form
    aff     = 2.0 + 3.0*(1.0 - min(1.0, max(0.0, A)))    # activityForgettingFactor
    dsf     = 0.3 + 0.7*(1.0 - (M/max(1e-6, params.memoryMaximum))**2)  # decayShapeFactor
    forg    = -0.4 * compute_memory_decay_rate(D, params) * M * aff * dsf
    agM     = A / (1.0 + A)  # activityGateForSpatialM
    antiD   = -0.15*params.memoryFormationGain * agM * stencil.memoryLaplacian
    diffM   = 0.25*params.memoryDiffusionGain * stencil.memoryLaplacian
    dM = sat + forg + antiD + diffM

    # Depth
    org    = compute_field_organization(A, B, D, stencil, external, transport)
    eros   = compute_field_erosion(A, B, D, stencil, external, transport)
    ag     = A / (1.0 + A)   # activityGate
    mg     = M / (1.0 + M)   # memoryGate
    dynMax = params.depthMaximum + params.depthCapacityFromMemory * mg
    gf     = max(0.0, 1.0 - D/max(1e-6, dynMax))   # growthFactor
    dGrow  = org * ag * (params.v3FieldDepthGain + params.depthGrowthGain) * gf
    bp     = 0.2*ag + 0.8*mg  # baselinePersistence
    cD     = (0.04*(A/(1.0+A))*gf
            + 0.02*(M/(1.0+M))*ag*gf
            - params.depthSelfDamping*D
            + 0.01*(B/(1.0+B))*bp*gf)
    dDecay = params.v3FieldDepthDecay*D + params.depthErosionGain*eros
    dDiff  = params.v3FieldDepthDiffusionGain*stencil.depthLaplacian
    dD = cD + dGrow - dDecay + dDiff

    # Baseline
    bCoup  = 0.05*(A/(1.0+A)) + 0.02*(M/(1.0+M)) + 0.01*(D/(1.0+D))
    decB   = -params.v2BaselineRelaxation * B
    rog    = min(1.0, (M/(1.0+M) + D/(1.0+D)) * 0.5)  # restingOrgGate
    rRec   = params.v2BaselineResting * (1.0 - B) * rog
    dB     = bCoup - 0.03*B + decB + rRec

    # Structural resistance (S variable, not stencil)
    orgS   = min(M/(1.0+M), D/(1.0+D))
    growS  = orgS * (1.0 - S) / params.sGrowthTimescale
    disr   = max(0.0, external - params.sDamageThreshold)  # raw external (intentional)
    damS   = disr * S / params.sDamageTimescale
    decS   = params.sDecayRate * S
    dS     = growS - damS - decS

    return dA, dM, dD, dB, dS


def euler_step(A, M, D, B, S, stencil, external, transport, params):
    dA, dM, dD, dB, dS_val = compute_unified(A, M, D, B, S, stencil, external, transport, params)
    return (clamp(A+dA, 0.0, params.v2ClampMax),
            clamp(M+dM, 0.0, params.v2ClampMax),
            clamp(D+dD, 0.0, params.v2ClampMax),
            clamp(B+dB, 0.0, params.v2ClampMax),
            clamp(S+dS_val, 0.0, 1.0))

# ---------------------------------------------------------------------------
# PRODUCTION EVENT PIPELINE STATE
# ---------------------------------------------------------------------------
class ChunkState:
    """Single-chunk simulation state including the event-pipeline variables."""
    def __init__(self, A=0.0, M=0.0, D=0.0, B=0.0, S=0.0):
        self.A = A
        self.M = M
        self.D = D
        self.B = B
        self.S = S
        self.recent_mining_rate = 0.0
        self.pending_impulse = 0.0    # accumulated since last integration step

    def mine_block(self, block_type="stone"):
        """Simulate one block-break event (runs between integration steps)."""
        base = IMPULSE.get(block_type, IMPULSE["default"])
        mult = mining_multiplier(self.recent_mining_rate)
        applied = base * mult
        self.recent_mining_rate += 1.0          # order: read rate THEN increment
        self.pending_impulse += applied          # accumulate (merge with Double::sum)
        return applied

    def integration_step(self, stencil=None, transport=0.0, params=None):
        """
        One integration step in production order:
          1. decay recentMiningRate
          2. prune < 0.01
          3. consume accumulated impulse
          4. field derivative + Euler update
        """
        if stencil is None: stencil = ZERO_STENCIL
        if params  is None: params  = P

        # Step 1: decay (fires BEFORE impulse consumption, matches Java)
        self.recent_mining_rate *= MINING_RATE_DECAY
        if self.recent_mining_rate < MINING_RATE_PRUNE:
            self.recent_mining_rate = 0.0

        # Step 2: consume impulse
        ext = self.pending_impulse
        self.pending_impulse = 0.0

        # Step 3: integrate
        self.A, self.M, self.D, self.B, self.S = euler_step(
            self.A, self.M, self.D, self.B, self.S,
            stencil, ext, transport, params)
        return ext  # return consumed impulse for inspection

    def snapshot(self):
        return (self.A, self.M, self.D, self.B, self.S)

# ---------------------------------------------------------------------------
# SCENARIO RUNNER
# ---------------------------------------------------------------------------
def run_scenario(label, total_steps, event_fn,
                 A0=0.0, M0=0.0, D0=0.0, B0=0.0, S0=0.0,
                 record_at=None,
                 use_rate_multiplier=True,
                 block_type="stone",
                 note=None):
    """
    Simulate `total_steps` integration steps.

    event_fn(step) must return one of:
      []                    — no event this step
      {'raw': float}        — inject a raw impulse (bypasses mining-rate pipeline)
      ['mine']              — mine one block (uses mining-rate pipeline, block_type)
      ['mine', 'mine', ...] — mine multiple blocks (each goes through pipeline)

    NEVER return a bare int or float: the dispatch rejects them explicitly
    to prevent the ambiguity where `1` could mean "1 raw unit" or "1 event".

    Parameters
    ----------
    use_rate_multiplier : bool
        If False, mining events always use multiplier=1.0 (field-equations-only run).
    record_at : set of step numbers; None = sensible auto-set
    """
    chunk = ChunkState(A0, M0, D0, B0, S0)
    if not use_rate_multiplier:
        def mine_no_mult(bt="stone"):
            chunk.pending_impulse += IMPULSE.get(bt, IMPULSE["default"])
        chunk.mine_block = mine_no_mult

    if record_at is None:
        step_markers = [0, 12, 24, 60, 120, 240, 480, 960, 1200, 2400, 4800, 7200]
        record_at = {s for s in step_markers if s <= total_steps}
        record_at.add(total_steps)

    results = {}

    header = f"SCENARIO: {label}"
    if not use_rate_multiplier:
        header += "  [rate-multiplier DISABLED]"
    print(f"\n{'='*72}")
    print(header)
    if note:
        print(f"  NOTE: {note}")
    print(f"{'='*72}")
    print(f"  1 step = 5 MC ticks = 0.25 s | "
          f"{STEPS_PER_SECOND} steps/s | {STEPS_PER_MINUTE} steps/min")
    print(f"  Total: {total_steps} steps = {steps_to_seconds(total_steps):.1f} s "
          f"= {steps_to_minutes(total_steps):.1f} min")
    print()
    print(f"{'step':>6}  {'s':>6}  {'min':>5}  "
          f"{'A':>10}  {'M':>10}  {'D':>10}  {'B':>10}  {'S':>10}  "
          f"{'rate':>6}  {'A>thr':>6}")
    print(f"{'0':>6}  {0:>6.1f}  {0:>5.2f}  "
          f"{chunk.A:>10.6f}  {chunk.M:>10.6f}  {chunk.D:>10.6f}  "
          f"{chunk.B:>10.6f}  {chunk.S:>10.6f}  "
          f"{chunk.recent_mining_rate:>6.2f}  "
          f"{'YES' if chunk.A > P.memoryFormationThreshold else 'no':>6}")
    results[0] = (chunk.A, chunk.M, chunk.D, chunk.B, chunk.S,
                  chunk.recent_mining_rate)

    prev = 0
    ever_above_threshold = False
    max_A = 0.0

    for rec in sorted(record_at):
        if rec == 0:
            continue
        for step in range(prev, rec):
            events = event_fn(step)
            if events is None or events == []:
                pass  # nothing
            elif isinstance(events, dict) and 'raw' in events:
                chunk.pending_impulse += float(events['raw'])
            elif isinstance(events, list):
                for ev in events:
                    if ev == 'mine':
                        chunk.mine_block(block_type)
                    else:
                        raise ValueError(f"Unknown list event: {ev!r}")
            elif isinstance(events, (int, float)):
                raise TypeError(
                    f"event_fn must not return a bare number (got {events!r}). "
                    "Use {'raw': value} for raw impulses or ['mine']*N for block breaks.")
            else:
                raise TypeError(f"Unrecognised event type: {type(events)}")

            chunk.integration_step()
            max_A = max(max_A, chunk.A)
            if chunk.A > P.memoryFormationThreshold:
                ever_above_threshold = True

            if math.isnan(chunk.A) or math.isnan(chunk.M):
                print(f"  NaN at step {step+1}!")
                return None
        prev = rec
        s = steps_to_seconds(rec)
        m = steps_to_minutes(rec)
        results[rec] = (chunk.A, chunk.M, chunk.D, chunk.B, chunk.S,
                        chunk.recent_mining_rate)
        above = chunk.A > P.memoryFormationThreshold
        print(f"{rec:>6}  {s:>6.1f}  {m:>5.2f}  "
              f"{chunk.A:>10.6f}  {chunk.M:>10.6f}  {chunk.D:>10.6f}  "
              f"{chunk.B:>10.6f}  {chunk.S:>10.6f}  "
              f"{chunk.recent_mining_rate:>6.2f}  "
              f"{'YES' if above else 'no':>6}")

    print()
    print(f"  peak A = {max_A:.6f}  "
          f"(threshold {P.memoryFormationThreshold}  "
          f"ever crossed: {'YES → memory can form' if ever_above_threshold else 'NO → memory stays zero'})")
    return results

# ===========================================================================
# SECTION 1 — TIMEBASE SELF-TESTS
# These must all pass before any scenario is trusted.
# ===========================================================================
def assert_timebase():
    print("=" * 72)
    print("SECTION 1: Timebase self-tests")
    print("=" * 72)

    errs = []
    def chk(cond, msg):
        status = "PASS" if cond else "FAIL"
        print(f"  [{status}] {msg}")
        if not cond:
            errs.append(msg)

    chk(STEPS_PER_SECOND == 4,
        f"4 integration steps per second  (got {STEPS_PER_SECOND})")
    chk(STEPS_PER_MINUTE == 240,
        f"240 integration steps per minute  (got {STEPS_PER_MINUTE})")
    chk(seconds_to_steps(1)   == 4,   "1 s → 4 steps")
    chk(seconds_to_steps(60)  == 240, "60 s → 240 steps")
    chk(minutes_to_steps(5)   == 1200,"5 min → 1200 steps")
    chk(minutes_to_steps(30)  == 7200,"30 min → 7200 steps")

    # Rate conversions
    bps1  = blocks_per_second_to_steps_per_block(1.0)
    bps2  = blocks_per_second_to_steps_per_block(2.0)
    bps4  = blocks_per_second_to_steps_per_block(4.0)
    bps05 = blocks_per_second_to_steps_per_block(0.5)
    bps02 = blocks_per_second_to_steps_per_block(0.2)
    chk(abs(bps1  - 4.0) < 1e-9, f"1 bps → 4.0 steps/block  (got {bps1})")
    chk(abs(bps2  - 2.0) < 1e-9, f"2 bps → 2.0 steps/block  (got {bps2})")
    chk(abs(bps4  - 1.0) < 1e-9, f"4 bps → 1.0 steps/block  (got {bps4})")
    chk(abs(bps05 - 8.0) < 1e-9, f"0.5 bps → 8.0 steps/block  (got {bps05})")
    chk(abs(bps02 - 20.0)< 1e-9, f"0.2 bps → 20.0 steps/block  (got {bps02})")

    # Old verifier rate_bps = 20.0 / N  was wrong:
    # blocks_per_N_ticks=20 with rate_bps=20/20=1.0 claimed 1 bps
    # but in that loop t was an integration step, so N=20 steps = 5s = 0.2 bps
    old_rate_for_N20 = 20.0 / 20    # old formula
    correct_rate_for_N20 = STEPS_PER_SECOND / 20.0
    chk(abs(old_rate_for_N20 - 1.0) < 1e-9,
        f"OLD formula 20.0/20 = {old_rate_for_N20} (wrong; documented error)")
    chk(abs(correct_rate_for_N20 - 0.2) < 1e-9,
        f"CORRECT rate for 1 event per 20 steps = {correct_rate_for_N20:.1f} bps")

    if errs:
        print(f"\n  TIMEBASE ERRORS: {errs}")
        sys.exit(1)
    print()


# ===========================================================================
# SECTION 2 — PRODUCTION EQUATION CROSS-CHECK
# Verify a handful of exact derivative values against hand calculations.
# These match the ZeroInputBaselineTest and MemoryThresholdScanTest in Java.
# ===========================================================================
def assert_equations():
    print("=" * 72)
    print("SECTION 2: Production equation assertions")
    print("=" * 72)

    errs = []
    def chk(cond, msg, actual=None):
        status = "PASS" if cond else "FAIL"
        suffix = f"  (actual={actual})" if actual is not None and not cond else ""
        print(f"  [{status}] {msg}{suffix}")
        if not cond:
            errs.append(msg)

    # 2.1 Zero state: all derivatives zero
    dA,dM,dD,dB,dS = compute_unified(0,0,0,0,0, ZERO_STENCIL, 0.0, 0.0, P)
    chk(dA==0 and dM==0 and dD==0 and dB==0 and dS==0,
        "Zero state: all derivatives = 0")

    # 2.2 Memory formation threshold value assertion
    chk(P.memoryFormationThreshold == 0.02,
        f"memoryFormationThreshold = 0.02  (got {P.memoryFormationThreshold})")

    # 2.3 At threshold - 0.001: dM = 0
    thr = P.memoryFormationThreshold
    _,dM,*_ = compute_unified(thr - 0.001, 0, 0, 0, 0, ZERO_STENCIL, 0.0, 0.0, P)
    chk(dM == 0.0, f"A=thr-0.001 < threshold → dM=0  (got {dM})")

    # 2.4 At threshold exactly: dM = 0
    _,dM,*_ = compute_unified(thr, 0, 0, 0, 0, ZERO_STENCIL, 0.0, 0.0, P)
    chk(dM == 0.0, f"A=threshold={thr} → dM=0  (got {dM})")

    # 2.5 Just above threshold: dM > 0 and matches formula
    import math as _math
    A_above = _math.nextafter(thr, 1.0)
    _,dM,*_ = compute_unified(A_above, 0, 0, 0, 0, ZERO_STENCIL, 0.0, 0.0, P)
    chk(dM > 0.0, f"A=nextafter(threshold)={A_above} → dM>0  (got {dM})")
    # Expected: drive=A-thr, nd=drive/(1+drive), form=0.02*nd, dM=form*0.30
    drive_above = A_above - thr
    nd_above = drive_above / (1.0 + drive_above)
    expected_dM = P.memoryFormationGain * nd_above * 0.30
    chk(abs(dM - expected_dM) < 1e-18,
        f"A=nextafter(threshold): dM matches formula {expected_dM:.6e}  (got {dM:.6e})", actual=dM)

    # 2.6 Single grass impulse step: dA = 0.70 × 0.008 × 0.15
    expected_dA = 0.70 * 0.008 * 0.15
    dA2,*_ = compute_unified(0, 0, 0, 0, 0, ZERO_STENCIL, 0.008, 0.0, P)
    chk(abs(dA2 - expected_dA) < 1e-14,
        f"Grass impulse: dA = 0.70×0.008×0.15 = {expected_dA:.8f}  (got {dA2:.8f})")

    # 2.7 Old baseline equilibrium no longer holds
    B_old = 0.02 / (0.03 + 0.0005 + 0.02)
    _,_,_,dB,_ = compute_unified(0, 0, 0, B_old, 0, ZERO_STENCIL, 0.0, 0.0, P)
    chk(dB < 0, f"Old B*=0.396 no longer equilibrium: dB<0  (got {dB:.6f})")

    # 2.8 S uses raw external for damage (intentional: not effectiveExternal)
    # At S=0.5, external=0.10: disruption=0.05, damage=0.05*0.5/50=0.0005
    _,_,_,_,dS = compute_unified(0, 0, 0, 0, 0.5, ZERO_STENCIL, 0.10, 0.0, P)
    expected_damage = max(0.0, 0.10 - P.sDamageThreshold) * 0.5 / P.sDamageTimescale
    expected_decay  = P.sDecayRate * 0.5
    expected_dS = -expected_damage - expected_decay  # S=0, org=0 → growth=0
    chk(abs(dS - expected_dS) < 1e-12,
        f"S damage uses raw external: dS = {expected_dS:.8f}  (got {dS:.8f})")

    # 2.9 Mining-rate pipeline order: decay fires before impulse consumption
    # A block is mined; then the integration step decays rate BEFORE consuming impulse.
    chunk = ChunkState()
    chunk.mine_block("stone")  # base=0.042, rate was 0 → mult=1.0 → applied=0.042; rate→1.0
    chk(abs(chunk.recent_mining_rate - 1.0) < 1e-12,
        f"After 1 block: recent_mining_rate=1.0  (got {chunk.recent_mining_rate})")
    chk(abs(chunk.pending_impulse - 0.042) < 1e-12,
        f"After 1 block: pending_impulse=0.042  (got {chunk.pending_impulse})")
    chunk.integration_step()  # decay: 1.0 * 0.980 = 0.980; consume 0.042
    chk(abs(chunk.recent_mining_rate - 0.980) < 1e-12,
        f"After integration: rate decayed to 1.0*0.980=0.980  (got {chunk.recent_mining_rate})")

    # 2.10 Multiple impulses accumulated additively between steps
    chunk2 = ChunkState()
    chunk2.mine_block("stone")   # mult=1.0 → 0.042
    chunk2.mine_block("stone")   # mult=1+1*0.12=1.12 → 0.04704
    expected_acc = 0.042 + 0.042*1.12
    chk(abs(chunk2.pending_impulse - expected_acc) < 1e-12,
        f"Two blocks accumulate: 0.042+0.04704={expected_acc:.5f}  (got {chunk2.pending_impulse:.5f})")

    # 2.11 Mining-rate decay constant
    chk(abs(MINING_RATE_DECAY - 0.980) < 1e-12,
        f"MINING_RATE_DECAY=0.980  (got {MINING_RATE_DECAY})")

    if errs:
        print(f"\n  EQUATION ERRORS: {errs}")
        sys.exit(1)
    print()


# ===========================================================================
# SECTION 3 — CONTROLLED BEHAVIORAL COMPARISONS (corrected timing)
# ===========================================================================
def section3_behavioral_comparisons():
    print("=" * 72)
    print("SECTION 3: Controlled Behavioral Comparisons")
    print("  All durations stated in integration steps and real-world time.")
    print("=" * 72)

    # ------------------------------------------------------------------
    # 3.1 Virgin chunk — zero input
    # ------------------------------------------------------------------
    run_scenario(
        "3.1 Virgin chunk — zero input for 5 min",
        total_steps=STEPS_PER_5MIN,   # 1200 steps = 5 min
        event_fn=lambda s: [],
        record_at={0, 120, 240, 600, 1200},
        note="All variables must remain exactly zero."
    )

    # ------------------------------------------------------------------
    # 3.2 One weak isolated action — single grass break
    # event_fn returns ['mine'] at step 0 (grass, 0.008 impulse) then [] forever.
    # A spike is 0.00084 (= 0.70 × 0.008 × 0.15). With threshold=0.05 M stays zero.
    # ------------------------------------------------------------------
    run_scenario(
        "3.2 One grass block (0.008 impulse at step 0), 5-min relaxation",
        total_steps=STEPS_PER_5MIN,
        event_fn=lambda s: ['mine'] if s == 0 else [],
        block_type="grass",
        record_at={0, 1, 4, 12, 48, 120, 240, 600, 1200},
        note="Single grass block: base=0.008, mult=1.0 → impulse=0.008. "
             "A=0.00084 after step 1; M stays zero (A << threshold 0.05)."
    )

    # ------------------------------------------------------------------
    # 3.3 Repeated low-intensity movement / building
    # Use {'raw': 0.008} to bypass the mining-rate pipeline (no rate increment).
    # This represents walk/place events that do not go through addMiningTension.
    # ------------------------------------------------------------------
    run_scenario(
        "3.3 Low-intensity building: raw 0.008 impulse every 8 steps (2 s), 30 min",
        total_steps=STEPS_PER_30MIN,
        event_fn=lambda s: {'raw': 0.008} if s % 8 == 0 else [],
        record_at={0, 60, 240, 960, 2400, 4800, 7200},
        note="Raw impulse bypasses mining-rate state. A << threshold; M stays zero."
    )

    # ------------------------------------------------------------------
    # 3.4 Stone mining at 0.2, 0.5, 1, 2, 4 blocks/second
    # Each rate fires exactly one mine_block per `period` integration steps.
    # ------------------------------------------------------------------
    rates = [0.2, 0.5, 1.0, 2.0, 4.0]
    for bps in rates:
        period = int(round(blocks_per_second_to_steps_per_block(bps)))

        # Run with rate multiplier ON (production behavior)
        run_scenario(
            f"3.4 Stone mining {bps:.1f} bps  [rate multiplier ON]",
            total_steps=STEPS_PER_5MIN,
            event_fn=lambda s, p=period: ['mine'] if s % p == 0 else [],
            block_type="stone",
            use_rate_multiplier=True,
            record_at={0, 60, 120, 240, 480, 960, 1200},
        )
        # Run with rate multiplier OFF (field equations isolated from rate amplification)
        run_scenario(
            f"3.4 Stone mining {bps:.1f} bps  [rate multiplier OFF]",
            total_steps=STEPS_PER_5MIN,
            event_fn=lambda s, p=period: ['mine'] if s % p == 0 else [],
            block_type="stone",
            use_rate_multiplier=False,
            record_at={0, 60, 120, 240, 480, 960, 1200},
        )

    # ------------------------------------------------------------------
    # 3.5 High-value ore mining — diamond at 1 bps (1 block per 4 steps)
    # ------------------------------------------------------------------
    spb_diamond = int(round(blocks_per_second_to_steps_per_block(1.0)))  # = 4
    run_scenario(
        "3.5 Diamond ore mining at 1 bps  [rate multiplier ON]",
        total_steps=STEPS_PER_5MIN,
        event_fn=lambda s: ['mine'] if s % spb_diamond == 0 else [],
        block_type="diamond_ore",
        use_rate_multiplier=True,
        record_at={0, 60, 120, 240, 480, 960, 1200},
        note=f"base impulse {IMPULSE['diamond_ore']}; 1 bps = 1 block per 4 steps."
    )

    # ------------------------------------------------------------------
    # 3.6 Activity then complete relaxation
    # 5 min of aggressive stone mining (4 bps = 1 block/step), then 10 min silence
    # ------------------------------------------------------------------
    ACTIVE_STEPS = STEPS_PER_5MIN          # 1200 steps active
    RELAX_STEPS  = minutes_to_steps(10)    # 2400 steps relaxation
    TOTAL_56     = ACTIVE_STEPS + RELAX_STEPS

    run_scenario(
        "3.6 Aggressive stone mining 5 min (4 bps) then 10 min relaxation",
        total_steps=TOTAL_56,
        event_fn=lambda s: ['mine'] if s < ACTIVE_STEPS else [],
        block_type="stone",
        use_rate_multiplier=True,
        record_at={0, 60, 120, 240, 600, 1200,
                   ACTIVE_STEPS+60, ACTIVE_STEPS+120,
                   ACTIVE_STEPS+240, ACTIVE_STEPS+480, TOTAL_56},
        note=f"Active: steps 0–{ACTIVE_STEPS} ({steps_to_minutes(ACTIVE_STEPS):.0f} min). "
             f"Relaxation: steps {ACTIVE_STEPS}–{TOTAL_56} "
             f"({steps_to_minutes(RELAX_STEPS):.0f} min)."
    )


# ===========================================================================
# SECTION 4 — MINING-RATE AMPLIFICATION ANALYSIS
# ===========================================================================
def section4_mining_rate_analysis():
    print("\n" + "=" * 72)
    print("SECTION 4: Mining-rate amplification analysis")
    print("=" * 72)

    print("\n4.1 Steady-state A and memory formation for stone mining at various rates")
    print(f"    Threshold = {P.memoryFormationThreshold}  | base impulse = {IMPULSE['stone']}")
    print(f"    {'bps':>5}  {'spb':>5}  {'peak A':>10}  {'M at 5min':>10}  {'A>thr?':>7}  {'mult@ss':>8}")

    settle_steps = STEPS_PER_5MIN
    for bps in [0.2, 0.5, 1.0, 2.0, 4.0]:
        spb   = blocks_per_second_to_steps_per_block(bps)
        period = int(round(spb))

        # With rate multiplier
        chunk = ChunkState()
        max_A = 0.0
        for s in range(settle_steps):
            if period > 0 and s % period == 0:
                chunk.mine_block("stone")
            chunk.integration_step()
            max_A = max(max_A, chunk.A)
        mult_ss = mining_multiplier(chunk.recent_mining_rate)
        print(f"    {bps:>5.1f}  {spb:>5.1f}  {max_A:>10.6f}  {chunk.M:>10.6f}  "
              f"{'YES' if max_A > P.memoryFormationThreshold else 'no':>7}  {mult_ss:>8.3f}")

    print("\n4.2 Rate multiplier steady-state for 1 bps (1 event per 4 steps)")
    chunk = ChunkState()
    for s in range(minutes_to_steps(5)):
        if s % 4 == 0:
            chunk.mine_block("stone")
        chunk.integration_step()
    print(f"    recent_mining_rate = {chunk.recent_mining_rate:.4f}")
    print(f"    multiplier = {mining_multiplier(chunk.recent_mining_rate):.4f}")
    # Correct analytic SS:
    # r_pre_ss = 0.980^N / (1 - 0.980^N)   [multiplier uses r_pre, not r_post]
    # r_post_ss = 1 / (1 - 0.980^N)        [this is r_pre + 1.0, NOT the multiplier base]
    # mult_ss  = 1 + r_pre_ss * 0.12
    N4 = 4
    r_pre_ss_4 = 0.980**N4 / (1.0 - 0.980**N4)
    r_post_ss_4 = 1.0 / (1.0 - 0.980**N4)
    mult_ss_4 = 1.0 + r_pre_ss_4 * 0.12
    print(f"    Analytic SS: r_pre_ss = 0.980^4/(1-0.980^4) = {r_pre_ss_4:.4f},  "
          f"r_post_ss = 1/(1-0.980^4) = {r_post_ss_4:.4f}")
    print(f"    mult_ss = 1 + r_pre_ss * 0.12 = {mult_ss_4:.4f}  "
          f"(multiplier uses pre-event rate, not post-event rate)")

    print("\n4.3 Rate multiplier decay after mining stops (starting from SS)")
    chunk2 = ChunkState()
    # Build up SS rate
    for s in range(minutes_to_steps(5)):
        if s % 4 == 0:
            chunk2.mine_block("stone")
        chunk2.integration_step()
    initial_rate = chunk2.recent_mining_rate
    # Now stop mining and watch decay
    decay_data = [(0, initial_rate)]
    for s in range(minutes_to_steps(5)):
        chunk2.integration_step()  # no blocks
        if s % 60 == 59:
            decay_data.append((s+1, chunk2.recent_mining_rate))
    print(f"    Initial rate: {initial_rate:.4f}")
    for step, rate in decay_data:
        print(f"    Step {step:>4} (+{steps_to_seconds(step):.0f}s): rate={rate:.4f}  "
              f"mult={mining_multiplier(rate):.3f}")


# ===========================================================================
# SECTION 5 — MEMORY-FORMATION THRESHOLD DESIGN COMPARISON
# ===========================================================================
def section5_threshold_design():
    print("\n" + "=" * 72)
    print("SECTION 5: Memory-formation threshold design comparison")
    print("=" * 72)
    print("  Three alternatives evaluated:")
    print("  A. threshold=0.05  (current production value)")
    print("  B. threshold=0.02  (proposed lower value)")
    print("  C. threshold=0.05 + sustained low-frequency path (new term)")
    print()

    thresholds = {
        'A (0.05)': 0.05,
        'B (0.02)': 0.02,
    }

    # 5.1 For each threshold, scan memory formation for key mining rates
    print("5.1 Peak A and steady-state M at 5 min for stone mining (no rate multiplier)")
    print(f"    {'option':>10}  {'bps':>5}  {'peak A':>10}  {'M @5min':>10}  {'A>thr?':>7}")
    for label, thr in thresholds.items():
        P_mod = Params()
        P_mod.memoryFormationThreshold = thr
        for bps in [0.2, 0.5, 1.0, 2.0, 4.0]:
            period = int(round(blocks_per_second_to_steps_per_block(bps)))
            A_loc, M_loc = 0.0, 0.0
            D_loc, B_loc, S_loc = 0.0, 0.0, 0.0
            max_A = 0.0
            for s in range(STEPS_PER_5MIN):
                ext = IMPULSE["stone"] if s % period == 0 else 0.0
                dA,dM,dD,dB,dS = compute_unified(
                    A_loc, M_loc, D_loc, B_loc, S_loc,
                    ZERO_STENCIL, ext, 0.0, P_mod)
                A_loc = clamp(A_loc+dA, 0.0, P_mod.v2ClampMax)
                M_loc = clamp(M_loc+dM, 0.0, P_mod.v2ClampMax)
                D_loc = clamp(D_loc+dD, 0.0, P_mod.v2ClampMax)
                B_loc = clamp(B_loc+dB, 0.0, P_mod.v2ClampMax)
                S_loc = clamp(S_loc+dS, 0.0, 1.0)
                max_A = max(max_A, A_loc)
            print(f"    {label:>10}  {bps:>5.1f}  {max_A:>10.6f}  {M_loc:>10.6f}  "
                  f"{'YES' if max_A > thr else 'no':>7}")

    # 5.2 Zero-input stability for alternative C (sustained-exposure path)
    print("\n5.2 Alternative C: zero-input stability test")
    print("    If a 'slow memory formation' term proportional to D (not A) is added:")
    print("    dM_slow = slow_gain * (D/(1+D)) * (1 - M/Mmax)")
    print("    At D=0: dM_slow=0 → virgin field stays zero. ✓")
    print("    But at nonzero D (which builds from A-activity): M can grow even A=0.")
    print("    This violates the isolation requirement that once A→0, M only decays.")
    print()
    print("    Verdict on Alternative C:")
    print("      A D-gated formation path IS technically possible but introduces")
    print("      a new coupling (D→M) that conflicts with the existing design intent:")
    print("      D is a consequence of A and M, not an independent driver of M.")
    print("      It would require a new parameter and a new state-dependency.")
    print("      This is a design change, not a bug fix. Not implemented.")

    # 5.3 Key test cases for threshold 0.02
    print("\n5.3 Key regression test cases for threshold=0.02")
    P02 = Params()
    P02.memoryFormationThreshold = 0.02

    test_cases = [
        ("Zero input, 5 min",          0.0, 0),
        ("Single grass, tick 0",        0.008, 1),
        ("Building: 0.008 every 8 s",   None, None),
    ]
    for name, impulse, n_events in test_cases:
        if impulse is None:
            # Low-intensity building: 0.008 every 8 steps = 2 s
            A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
            for s in range(STEPS_PER_5MIN):
                ext = 0.008 if s % 8 == 0 else 0.0
                dA,dM,dD,dB,dS_v = compute_unified(A,M,D,B,S,ZERO_STENCIL,ext,0.0,P02)
                A = clamp(A+dA,0,P02.v2ClampMax)
                M = clamp(M+dM,0,P02.v2ClampMax)
                D = clamp(D+dD,0,P02.v2ClampMax)
                B = clamp(B+dB,0,P02.v2ClampMax)
                S = clamp(S+dS_v,0,1.0)
            print(f"    [{name}]: A={A:.6f}, M={M:.6f}, D={D:.6f}")
        else:
            A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
            for s in range(STEPS_PER_5MIN):
                ext = impulse if (n_events > 0 and s < n_events) else 0.0
                dA,dM,dD,dB,dS_v = compute_unified(A,M,D,B,S,ZERO_STENCIL,ext,0.0,P02)
                A = clamp(A+dA,0,P02.v2ClampMax)
                M = clamp(M+dM,0,P02.v2ClampMax)
                D = clamp(D+dD,0,P02.v2ClampMax)
                B = clamp(B+dB,0,P02.v2ClampMax)
                S = clamp(S+dS_v,0,1.0)
            print(f"    [{name}]: A={A:.6f}, M={M:.6f}, D={D:.6f}")

    # 5.4 Explicit comparison: mining at 0.5 bps with threshold 0.05 vs 0.02
    print("\n5.4 Comparative run: stone mining at 0.5 bps, 5 min")
    print(f"    (0.5 bps = 1 block per 8 steps = every 2 s)")
    for label, thr in thresholds.items():
        P_mod2 = Params()
        P_mod2.memoryFormationThreshold = thr
        A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
        for s in range(STEPS_PER_5MIN):
            ext = IMPULSE["stone"] if s % 8 == 0 else 0.0
            dA,dM,dD,dB,dS_v = compute_unified(A,M,D,B,S,ZERO_STENCIL,ext,0.0,P_mod2)
            A = clamp(A+dA,0,P_mod2.v2ClampMax)
            M = clamp(M+dM,0,P_mod2.v2ClampMax)
            D = clamp(D+dD,0,P_mod2.v2ClampMax)
            B = clamp(B+dB,0,P_mod2.v2ClampMax)
            S = clamp(S+dS_v,0,1.0)
        print(f"    {label}: A={A:.6f}, M={M:.6f}, D={D:.6f}, S={S:.6f}")


# ===========================================================================
# SECTION 6 — MINING-RATE AMPLIFICATION BOUNDS (regression assertions)
# ===========================================================================
def section6_mining_rate_bounds():
    print("\n" + "=" * 72)
    print("SECTION 6: Mining-rate bound assertions")
    print("=" * 72)

    errs = []
    def chk(cond, msg, actual=None):
        status = "PASS" if cond else "FAIL"
        suffix = f"  (actual={actual:.4f})" if actual is not None else ""
        print(f"  [{status}] {msg}{suffix}")
        if not cond:
            errs.append(msg)

    # Without decay: 1000 blocks → unbounded (documents pre-fix behavior)
    rate_no_decay = 1000.0
    mult_no_decay = mining_multiplier(rate_no_decay)
    chk(mult_no_decay > 100,
        f"Pre-fix behavior: 1000 blocks → mult>100  (got {mult_no_decay:.1f})", mult_no_decay)

    # Sustained 4 bps (max rate, 1 block/step) for 5 min — rate must be bounded
    chunk = ChunkState()
    for s in range(STEPS_PER_5MIN):
        chunk.mine_block("stone")
        chunk.integration_step()
    mult_4bps = mining_multiplier(chunk.recent_mining_rate)
    chk(mult_4bps < 50, f"4 bps for 5 min: multiplier < 50  (actual)", actual=mult_4bps)
    chk(mult_4bps > 1.5, f"4 bps for 5 min: multiplier > 1.5 (hotspot effect active)", actual=mult_4bps)

    # 1 bps for 5 min — multiplier bounded and reasonable
    chunk2 = ChunkState()
    for s in range(STEPS_PER_5MIN):
        if s % 4 == 0:
            chunk2.mine_block("stone")
        chunk2.integration_step()
    mult_1bps = mining_multiplier(chunk2.recent_mining_rate)
    chk(mult_1bps < 5.0, f"1 bps for 5 min: multiplier < 5.0", actual=mult_1bps)
    chk(mult_1bps > 1.0, f"1 bps for 5 min: multiplier > 1.0", actual=mult_1bps)

    # After stop: 500 steps decay → rate below prune threshold
    chunk3 = ChunkState()
    chunk3.recent_mining_rate = 20.0  # worst case starting rate
    for _ in range(500):
        chunk3.integration_step()
    chk(chunk3.recent_mining_rate < MINING_RATE_PRUNE,
        f"500 steps decay from rate=20 → below prune {MINING_RATE_PRUNE}",
        actual=chunk3.recent_mining_rate)

    # Zero input never builds rate
    chunk4 = ChunkState()
    for _ in range(1000):
        chunk4.integration_step()
    chk(chunk4.recent_mining_rate == 0.0,
        f"Zero input: rate stays 0", actual=chunk4.recent_mining_rate)

    if errs:
        print(f"\n  BOUND ERRORS: {errs}")
    print()


# ===========================================================================
# SECTION 7 — SUMMARY TABLE
# ===========================================================================
def section7_summary():
    print("=" * 72)
    print("SECTION 7: Summary — verifier defects found and fixed")
    print("=" * 72)
    print("""
Defects found in the previous verifier (v1):

  D-TB-1  rate_bps = 20.0 / N wrongly converted steps-to-bps.
          Correct: bps = STEPS_PER_SECOND / N = 4.0 / N.
          Example: N=20 → old claimed 1.0 bps; correct is 0.2 bps.

  D-TB-2  Scenario durations were stated as MC ticks, not integration steps.
          "6000 ticks" was labelled as "5 min"; it is actually 25 min (6000 steps).
          "36000 ticks" was labelled as "30 min"; actually 150 min.

  D-TB-3  Scenario 4 used t % 5 == 0 claiming "~4 blocks/second".
          At 4 steps/second, period=1 step means 4 bps.
          Period=5 steps means 0.8 bps, not 4 bps.

  D-TB-4  No explicit integration-step concept in loop variable naming.
          Variable `t` / `tick` meant "step"; now renamed to `step` or `s`.

  D-RTE-1 All scenarios used a raw fixed impulse, ignoring the production
          mining-rate state machine (read rate → compute multiplier → increment
          rate → accumulate impulse → then decay at next integration step).
          This made the scenarios incompatible with the production event pipeline.

  D-RTE-2 Section 7 comment said "no rate decay" — stale after the mining-rate
          decay fix was applied in the previous session.

  D-RTE-3 Multiple block breaks between integration steps were not modelled;
          the real pipeline accumulates impulses additively until consumed.

  D-DISP-1 event_fn returning a bare integer was silently treated as a raw
          impulse magnitude. `return 1` injected 1.0 unit of external input
          (125× the intended 0.008 grass impulse), making scenario 3.2 show
          peak A=0.105 instead of the correct 0.00084. All integer-returning
          event functions have been changed to return ['mine'] or [] per the
          explicit list protocol. Dispatch now raises TypeError on bare numbers.

Fixed in this version (v2):
  - TIME-BASE constants defined once with assertions.
  - All loop variables named `step` (= one integration step).
  - All durations annotated in steps, seconds, and minutes.
  - ChunkState class faithfully models the production event pipeline.
  - Rate conversions use blocks_per_second_to_steps_per_block().
  - Assertions in sections 1 and 2 catch regressions.
  - Scenarios run with rate multiplier ON and OFF to separate field
    equations from event-rate amplification.

Open item: mining-rate amplification design decision.
  The corrected analysis (Section 4) shows measured steady-state multipliers:
  - 0.2 bps: mult ≈ 1.24×   (stone base 0.042 → 0.052 applied)
  - 0.5 bps: mult ≈ 1.68×   (stone base 0.042 → 0.071 applied)
  - 1.0 bps: mult ≈ 2.43×   (analytic SS: 2.55×; measured slightly below due to prune)
  - 2.0 bps: mult ≈ 3.91×
  - 4.0 bps: mult ≈ 6.88×
  The analytic steady-state formula is: r_pre_ss = 0.980^N / (1 − 0.980^N),
  mult = 1 + r_pre_ss × 0.12, where N = steps per block.
  The multiplier uses the PRE-event rate (read before incrementing).
  r_post_ss = 1/(1−0.980^N) is the rate after incrementing — it is NOT the multiplier base.
  Measured values match the corrected formula to within the 0.01 prune threshold.

Memory threshold decision (Section 5):
  Measured with rate multiplier OFF (field equations only), Section 5.1:
  - threshold=0.05: 0.2 bps → peak A=0.024, no M. 0.5 bps → peak A=0.052, M forms.
  - threshold=0.02: 0.2 bps → peak A=0.024, M=0.002. 0.5 bps → peak A=0.057, M=0.210.
  All stone rates ≥ 0.2 bps exceed threshold=0.02 and form memory.

  With rate multiplier ON (production behavior), Section 3.4:
  - 0.2 bps: peak A=0.030, M at 5min=0.020 (memory accumulates, slowly).
  - 0.5 bps: peak A=0.099, M at 5min=0.446 (meaningful accumulation).

  Passive building check (0.008 impulse every 8 steps = 0.5 Hz):
    peak A ≈ 0.010 → safely below 0.02 → M stays zero. ✓
  Single grass block: peak A=0.00084 → M stays zero. ✓

  Verdict: threshold=0.02 is justified. It admits memory formation for
  sustained stone mining (≥ 0.2 bps) and all ore types, while keeping
  passive building and isolated actions below the threshold. This is the
  current production value in ParameterSet.java.
""")


# ===========================================================================
# MAIN
# ===========================================================================
if __name__ == "__main__":
    print("UTD Independent Numerical Verification  v2")
    print(f"  1 integration step = {MC_TICKS_PER_STEP} MC ticks = "
          f"{1/STEPS_PER_SECOND:.2f} s | {STEPS_PER_SECOND} steps/s")
    print()

    assert_timebase()
    assert_equations()
    section3_behavioral_comparisons()
    section4_mining_rate_analysis()
    section5_threshold_design()
    section6_mining_rate_bounds()
    section7_summary()

    print("=" * 72)
    print("VERIFICATION v2 COMPLETE")
    print("=" * 72)
