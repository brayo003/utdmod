#!/usr/bin/env python3
"""Offline reconstruction of the UTD production substrate integrator.

S3-B temporal persistence audit. Port of:
  - FieldDerivative.computeUnified(...)  (uncoupled path, campaign build 6a997755)
  - SubstrateState.applyUnifiedFieldStep(...) (timers, filters, clamps)
  - ChunkTensionManager.addMiningTension/addForestryTension (impulse generation)
  - ChunkTensionData recentMiningRate escalation (x0.98/step, multiplier 1+0.12*rate)

IMPORTANT UNITS (verified from source):
  - One Euler step = 5 server ticks = 0.25 game seconds.
  - The field derivative is NOT multiplied by dt: all gains/decays are PER STEP.
  - INTEGRATION_DT_SECONDS only scales the auxiliary timers/EWMA filters.
  - Isolated-chunk mode: stencil Laplacians/gradients = 0, transport = 0,
    regional baseline target = own persistent contribution.

This is a mathematical reconstruction, not a historical observation.
"""
import math

# ---------------- parameters (campaign build 6a997755 = HEAD defaults) ----------------
P = dict(
    v2ClampMax=4.0,
    sResistanceRho=0.60, sNeutral=0.5, sBuildGain=0.0015,
    sImpulseGain=12.0, sImpulseThreshold=0.060,
    sBurstGain=1.5, sBurstRateThreshold=0.04, sBurstEwmaTau=5.0,
    sRecenterRate=1.0/(6.0*3600.0/0.25),          # 1/86400 per step
    sStabilityQualificationSeconds=120.0, sStabilityRampSeconds=180.0,
    sStableActivationMin=0.08, sStableActivationMax=1.0,
    sStableMemoryMin=0.03, sStableDepthMin=0.05,
    activationExposureTau=30.0, flowExposureTau=20.0,
    depthLedgerActivationGain=0.00020, depthLedgerMemoryGain=0.00005,
    depthLedgerFlowGain=0.00010, depthLedgerOrganizationGain=0.0020,
    depthLedgerBaselineGain=0.00005, depthLedgerAspectGain=0.00008,
    memoryFormationGain=0.02, memoryMaximum=2.0, memoryFormationThreshold=0.02,
    memoryDecayRate=0.0002, memoryDepthRetentionGain=0.8,
    depthMaximum=2.0, depthCapacityFromMemory=1.0,
    v3FieldDepthDecay=0.00002, depthSelfDamping=0.0001, depthErosionGain=0.03,
    baselineLocalDriveGain=0.02,
    baselineLocalActivationWeight=0.25, baselineLocalMemoryWeight=0.45,
    baselineLocalDepthWeight=0.30, baselineRegionalPullRate=0.002, baselineSelfDamping=0.01,
    dt=0.25,
)
# Mining base impulses (ChunkTensionManager.addMiningTension, campaign + HEAD identical)
MINING_BASE = dict(
    ancient_debris=0.14, diamond=0.11, emerald=0.09, deepslate_ore=0.078,
    coal=0.056, ore=0.052, deepslate=0.048, stone=0.042, other=0.008)
FORESTRY_CAMPAIGN = dict(mature=0.0085, young=0.0055)      # campaign build 6a997755
FORESTRY_CURRENT  = dict(mature=0.025,  young=0.015)       # HEAD
MINING_RATE_DECAY = 0.980                                  # per step
MOVEMENT_MAGNITUDE = 0.0015

def clamp(v, lo, hi): return max(lo, min(hi, v))
def clamp01(v): return max(0.0, min(1.0, v))

def ramp_gate(timer, qualify, ramp):
    if timer < qualify: return 0.0
    ramp = max(1e-6, ramp)
    return min(1.0, (timer - qualify) / ramp)

class Chunk:
    """Isolated-chunk production integrator. One step() = 5 game ticks = 0.25 s."""
    __slots__ = ("A","M","D","B","S","T","peakA","memoryTimer","stabilityTimer",
                 "burstEwma","activationExposure","flowExposure","miningRate")

    def __init__(self):
        self.A=self.M=self.D=self.B=0.0; self.S=0.5; self.T=0.0; self.peakA=0.0
        self.memoryTimer=self.stabilityTimer=0.0
        self.burstEwma=self.activationExposure=self.flowExposure=0.0
        self.miningRate=0.0

    # -------- impulse generators (between steps) --------
    def mine(self, n=1, block="stone"):
        """Return the total applied impulse for n blocks (with rate escalation)."""
        base = MINING_BASE[block]
        total = 0.0
        for _ in range(n):
            mult = 1.0 + self.miningRate * 0.12
            total += base * mult
            self.miningRate += 1.0
        return total

    def decay_mining_rate(self):
        self.miningRate *= MINING_RATE_DECAY
        if self.miningRate < 0.01: self.miningRate = 0.0

    # -------- one production Euler step with external impulse --------
    def step(self, external, abs_flow=0.0):
        dt = P["dt"]
        A, M, D, B, S = self.A, self.M, self.D, self.B, self.S
        impulse = max(0.0, external)

        # auxiliary filters (scaled by dt)
        alpha = min(1.0, dt / P["sBurstEwmaTau"])
        self.burstEwma += (impulse - self.burstEwma) * alpha
        alphaA = min(1.0, dt / P["activationExposureTau"])
        self.activationExposure += (A - self.activationExposure) * alphaA
        alphaF = min(1.0, dt / P["flowExposureTau"])
        self.flowExposure += (abs_flow - self.flowExposure) * alphaF

        # memory qualification timer (uses pre-step A)
        if A >= P["memoryFormationThreshold"]:
            self.memoryTimer += dt
        else:
            self.memoryTimer = 0.0
        memGate = ramp_gate(self.memoryTimer, 10.0, 5.0)

        # stability gate
        stable = (P["sStableActivationMin"] <= A <= P["sStableActivationMax"]
                  and M >= P["sStableMemoryMin"] and D >= P["sStableDepthMin"]
                  and self.burstEwma < P["sBurstRateThreshold"])
        if stable: self.stabilityTimer += dt
        else: self.stabilityTimer = 0.0
        stabGate = ramp_gate(self.stabilityTimer, P["sStabilityQualificationSeconds"],
                            P["sStabilityRampSeconds"])
        coherence = 1.0   # isolated: disorder = 0

        # ---- derivative (uncoupled path, isolated stencil) ----
        eff = external * (1.0 - P["sResistanceRho"] * S)
        mS = M / (1.0 + M); dS_ = D / (1.0 + D); bS = B / (1.0 + B)

        # Activation
        susceptibility = 0.15 + 0.35 * mS + 0.20 * dS_ + 0.20 * bS
        inputDrive = eff * susceptibility
        responseGain = 0.70 + 0.20 * mS + 0.15 * dS_
        dissipation = (0.015 + 0.025 * mS + 0.020 * dS_) * A + 0.04 * A * A
        dA = responseGain * inputDrive - dissipation

        # Memory (activationPeakStrength = 0 for isolated zero-Laplacian -> x0.30)
        drive = max(0.0, A - P["memoryFormationThreshold"])
        if drive <= 0.0:
            formation = 0.0
        else:
            depthMod = 1.0 + P["memoryDepthRetentionGain"] * min(1.0, D / (1.0 + D))
            formation = P["memoryFormationGain"] * (drive / (1.0 + drive)) * depthMod
        formation *= 0.30 * memGate
        saturation = (1.0 - M / max(1e-6, P["memoryMaximum"])) * formation
        activityForgetting = 2.0 + 3.0 * (1.0 - clamp01(A))
        decayShape = 0.3 + 0.7 * (1.0 - (M / max(1e-6, P["memoryMaximum"])) ** 2)
        retention = 1.0 / (1.0 + P["memoryDepthRetentionGain"] * max(0.0, D))
        forgetting = -0.4 * P["memoryDecayRate"] * retention * M * activityForgetting * decayShape
        dM = saturation + forgetting

        # Depth (organization = 0.75 isolated: 0.30+0.20+0.15+0.10 coherence terms, no transport)
        organization = 0.75
        activityGate = A / (1.0 + A)
        dynamicDmax = P["depthMaximum"] + P["depthCapacityFromMemory"] * mS
        growthFactor = max(0.0, 1.0 - D / max(1e-6, dynamicDmax))
        baselinePersistence = 0.2 * activityGate + 0.8 * mS
        regTarget = 0.40 * mS + 0.40 * dS_ + 0.20 * max(0.0, 0.5 - S) * 2.0
        aExpSat = self.activationExposure / (1.0 + self.activationExposure)
        flowNorm = self.flowExposure / (self.flowExposure + 0.002)
        flowSat = flowNorm / (1.0 + flowNorm)
        ledger = (P["depthLedgerActivationGain"] * aExpSat
                  + P["depthLedgerMemoryGain"] * mS
                  + P["depthLedgerFlowGain"] * flowSat
                  + P["depthLedgerOrganizationGain"] * organization * activityGate
                  + P["depthLedgerBaselineGain"] * (regTarget / (1.0 + regTarget)) * baselinePersistence)
        depthDecay = P["v3FieldDepthDecay"] * D + P["depthSelfDamping"] * D
        dD = ledger * growthFactor - depthDecay

        # Baseline
        localDrive = P["baselineLocalDriveGain"] * (
            P["baselineLocalActivationWeight"] * activityGate
            + P["baselineLocalMemoryWeight"] * mS
            + P["baselineLocalDepthWeight"] * dS_)
        regionalPull = (regTarget - B) * P["baselineRegionalPullRate"]
        decayB = -0.0005 * B - P["baselineSelfDamping"] * B
        dB = localDrive + regionalPull + decayB

        # Structural resistance
        organisation = min(mS, dS_)
        impulseExcess = max(0.0, impulse - P["sImpulseThreshold"])
        impulseLoss = P["sImpulseGain"] * impulseExcess * impulseExcess
        burstExcess = max(0.0, self.burstEwma - P["sBurstRateThreshold"])
        rateLoss = P["sBurstGain"] * burstExcess * burstExcess
        organizationBuild = (P["sBuildGain"] * organisation * stabGate * coherence * (1.0 - S))
        recenter = -(S - P["sNeutral"]) * P["sRecenterRate"]
        dS = organizationBuild + recenter - impulseLoss - rateLoss

        # ---- apply (per-step, no dt multiplication) + clamps ----
        self.A = clamp(A + dA, 0.0, P["v2ClampMax"])
        self.M = clamp(M + dM, 0.0, P["v2ClampMax"])
        self.D = clamp(D + dD, 0.0, P["v2ClampMax"])
        self.B = clamp(B + dB, 0.0, P["v2ClampMax"])
        self.S = clamp(S + dS, 0.0, 1.0)
        self.peakA = max(self.peakA, self.A)
        self.decay_mining_rate()
        self.T = self.tension()

    def tension(self):
        wA, wM, wD = 0.40, 0.25, 0.20
        return (wA * (self.A / (1.0 + self.A)) + wM * (self.M / (1.0 + self.M))
                + wD * (self.D / (1.0 + self.D))) / (wA + wM + wD)

# time helpers: 1 step = 0.25 s = 5 ticks
STEPS_PER_TICK = 0.2
def steps(game_seconds): return int(round(game_seconds / 0.25))
def steps_from_ticks(ticks): return ticks // 5
DAY_S = 1200.0   # 24000 ticks * 0.05 s/tick
