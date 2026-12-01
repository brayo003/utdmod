#!/usr/bin/env python3
"""B1: Exact S-equation reconstruction from Python V0 + Java cross-check.

Read-only w.r.t. production code. Writes JSON under processed_data/.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "processed_data"
RAW = ROOT / "raw_data"
OUT.mkdir(parents=True, exist_ok=True)
RAW.mkdir(parents=True, exist_ok=True)

SIM_DIR = Path("/home/lenovo/Git/new_world/simulation_lab")
sys.path.insert(0, str(SIM_DIR))
sys.path.insert(0, str(SIM_DIR / "mathSim"))

from utd_substrate_sim import Params, make_params, step  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    p = make_params("V0")
    assert p.variant == "V0_PRODUCTION"

    s_recenter_rate = 1.0 / (6.0 * 3600.0 / 0.25)
    # Confirm Params matches analytic
    assert abs(p.sRecenterRate - s_recenter_rate) < 1e-18

    # Source hashes for provenance
    sim_path = SIM_DIR / "utd_substrate_sim.py"
    marl_path = SIM_DIR / "mathSim" / "utd_marl_env.py"
    java_fd = Path("/home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/FieldDerivative.java")
    java_ss = Path("/home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/SubstrateState.java")
    java_ps = Path("/home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ParameterSet.java")

    # Probe one step of attenuation coupling at fixed S
    A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.25
    ext = 0.042
    A2, M2, D2, B2, S2 = step(A, M, D, B, S, ext, p)
    # Manual eff_ext for documentation
    eff_ext = ext * (1.0 - p.sResistanceRho * S)
    mSusc = M / (1.0 + M)
    dSusc = D / (1.0 + D)
    bSusc = B / (1.0 + B)
    susceptibility = 0.15 + 0.35 * mSusc + 0.20 * dSusc + 0.20 * bSusc
    responseGain = 0.70 + 0.20 * mSusc + 0.15 * dSusc
    inputDrive = eff_ext * susceptibility
    dissipation = (0.015 + 0.025 * mSusc + 0.020 * dSusc) * A + 0.04 * A * A
    dA_expected = responseGain * inputDrive - dissipation

    reconstruction = {
        "authority": "Python V0_PRODUCTION (frozen MARL stack); Java for equation cross-check",
        "source_hashes": {
            "utd_substrate_sim.py": sha256_file(sim_path),
            "utd_marl_env.py": sha256_file(marl_path),
            "FieldDerivative.java": sha256_file(java_fd) if java_fd.exists() else None,
            "SubstrateState.java": sha256_file(java_ss) if java_ss.exists() else None,
            "ParameterSet.java": sha256_file(java_ps) if java_ps.exists() else None,
        },
        "coefficients": {
            "sResistanceRho": p.sResistanceRho,
            "sBuildGain": p.sBuildGain,
            "sImpulseThreshold": p.sImpulseThreshold,
            "sImpulseGain": p.sImpulseGain,
            "sBurstRateThreshold": p.sBurstRateThreshold,
            "sBurstGain": p.sBurstGain,
            "sDecayRate": p.sDecayRate,
            "sNeutral": p.sNeutral,
            "sRecenterRate": p.sRecenterRate,
            "sRecenterRate_analytic": s_recenter_rate,
            "sGrowthTimescale_deprecated": p.sGrowthTimescale,
            "sDamageTimescale_deprecated": p.sDamageTimescale,
            "sDamageThreshold_deprecated": p.sDamageThreshold,
            "memoryFormationThreshold": p.memoryFormationThreshold,
            "memoryFormationGain": p.memoryFormationGain,
            "clampMax_AMDB": p.clampMax,
            "clampMax_S": 1.0,
            "marl_impulse_magnitude": 0.042,
            "java_sStableActivationMin": 0.08,
            "java_sStableActivationMax": 1.0,
            "java_sStableMemoryMin": 0.03,
            "java_sStableDepthMin": 0.05,
            "java_sStabilityQualificationSeconds": 120.0,
            "java_sStabilityRampSeconds": 180.0,
            "java_sBurstEwmaTauSeconds": 5.0,
            "java_INTEGRATION_DT_SECONDS": 0.25,
            "java_memoryQualificationSeconds": 10.0,
            "java_memoryFormationRampSeconds": 5.0,
        },
        "equations_python_V0": {
            "eff_ext": "external * (1 - sResistanceRho * S)",
            "organisation": "min(M/(1+M), D/(1+D))",
            "impulseExcess": "max(0, external - sImpulseThreshold)",
            "impulseLoss": "sImpulseGain * impulseExcess^2",
            "burstExcess_python_proxy": "max(0, external - sBurstRateThreshold)",
            "rateLoss_python_proxy": "sBurstGain * burstExcess^2",
            "stabilityGate_python": "1.0  # HARDCODED in single-cell step()",
            "coherenceGate_python": "1.0  # HARDCODED in single-cell step()",
            "organizationBuild": "sBuildGain * organisation * stabilityGate * coherenceGate * (1 - S)",
            "recenter": "-(S - sNeutral) * sRecenterRate",
            "sDecay_python_only": "sDecayRate * S",
            "dS_python": "organizationBuild + recenter - impulseLoss - rateLoss - sDecay",
            "S_next": "clamp(S + dS, 0, 1)",
            "ordering_note": (
                "Double-buffer: all derivatives from tick-start snapshot; "
                "eff_ext uses pre-step S; S update simultaneous with A/M/D/B"
            ),
        },
        "equations_java_production": {
            "eff_ext": "external * (1 - sResistanceRho * S)",
            "organisation": "min(M/(1+M), D/(1+D))",
            "impulse": "ctx.discreteImpulse (= externalInput)",
            "impulseLoss": "sImpulseGain * max(0, impulse - sImpulseThreshold)^2",
            "burstEwma": "EWMA(impulse, tau=sBurstEwmaTauSeconds, dt=0.25)",
            "rateLoss": "sBurstGain * max(0, burstEwma - sBurstRateThreshold)^2",
            "stable_predicate": (
                "prevA ∈ [sStableActivationMin, sStableActivationMax] "
                "AND prevM ≥ sStableMemoryMin AND prevD ≥ sStableDepthMin "
                "AND burstEwma < sBurstRateThreshold"
            ),
            "stabilityFormationGate": "rampGate(stabilityTimerSeconds, 120s, 180s)",
            "coherenceGate": "1 / (1 + FieldDerivative.computeFieldErosion(...))",
            "organizationBuild": "sBuildGain * organisation * stabilityFormationGate * coherenceGate * (1 - S)",
            "recenter": "-(S - sNeutral) * sRecenterRate",
            "dS_java": "organizationBuild + recenter - impulseLoss - rateLoss + gS(opt-in, default 0)",
            "sDecay_in_dS": False,
            "note_elevated_S": "M/D alone cannot raise S above neutral; elevated build needs stability+coherence gates",
        },
        "parity_deltas_python_vs_java": [
            {
                "item": "stabilityFormationGate",
                "python": "hardcoded 1.0",
                "java": "rampGate over 120s+180s under stable predicate",
            },
            {
                "item": "coherenceGate",
                "python": "hardcoded 1.0",
                "java": "1/(1+disorder) from spatial erosion",
            },
            {
                "item": "burst damage input",
                "python": "uses raw external each step (no EWMA state)",
                "java": "uses burstEwma state",
            },
            {
                "item": "sDecayRate term in dS",
                "python": "subtracted (sDecayRate * S)",
                "java": "absent from FieldDerivative.dS (deprecated field)",
            },
            {
                "item": "gS endogenous",
                "python": "absent",
                "java": "optional, disabled by default",
            },
        ],
        "dependency_graph": {
            "nodes": [
                "external",
                "S",
                "eff_ext",
                "A",
                "M",
                "D",
                "B",
                "organisation",
                "stabilityGate",
                "coherenceGate",
                "organizationBuild",
                "impulseLoss",
                "rateLoss",
                "recenter",
                "dS",
                "dA",
            ],
            "edges": [
                {"from": "S", "to": "eff_ext", "coeff": "*(1 - 0.60*S)", "role": "attenuation"},
                {"from": "external", "to": "eff_ext", "coeff": "1.0", "role": "drive"},
                {"from": "eff_ext", "to": "dA", "coeff": "responseGain * susceptibility", "role": "A drive"},
                {"from": "A", "to": "M", "gate": "A > memoryFormationThreshold(0.02)", "role": "M formation"},
                {"from": "A", "to": "D", "gate": "actGate=A/(1+A)", "role": "D growth"},
                {"from": "M", "to": "organisation", "formula": "M/(1+M)", "role": "min-arg"},
                {"from": "D", "to": "organisation", "formula": "D/(1+D)", "role": "min-arg"},
                {"from": "organisation", "to": "organizationBuild", "coeff": "0.0015*(1-S)*gates"},
                {"from": "stabilityGate", "to": "organizationBuild", "python": 1.0, "java": "gated"},
                {"from": "coherenceGate", "to": "organizationBuild", "python": 1.0, "java": "gated"},
                {"from": "external", "to": "impulseLoss", "threshold": 0.060, "gain": 12.0},
                {"from": "external_or_burstEwma", "to": "rateLoss", "threshold": 0.04, "gain": 1.5},
                {"from": "S", "to": "recenter", "target": 0.5, "rate": s_recenter_rate},
                {"from": "organizationBuild", "to": "dS"},
                {"from": "recenter", "to": "dS"},
                {"from": "impulseLoss", "to": "dS", "sign": "-"},
                {"from": "rateLoss", "to": "dS", "sign": "-"},
            ],
        },
        "attenuation_probe": {
            "S": S,
            "external": ext,
            "eff_ext": eff_ext,
            "attenuation_fraction": p.sResistanceRho * S,
            "A_next": A2,
            "dA_expected": dA_expected,
            "dA_observed": A2 - A,
        },
        "analytic_passive_recenter": {
            "description": "From S0=0 with organisation=0, no external: dS ≈ sNeutral*sRecenterRate - sDecay*S",
            "dS0_python": p.sNeutral * p.sRecenterRate,  # at S=0, decay=0, build=0
            "dS0_java": p.sNeutral * p.sRecenterRate,
            "approx_S_after_N_ticks": "S(N) ≈ 0.5*(1-(1-r)^N) with r=sRecenterRate (java; python also has -sDecay*S)",
            "S_after_10_ticks_approx": 0.5 * (1 - (1 - s_recenter_rate) ** 10),
            "S_after_50_ticks_approx": 0.5 * (1 - (1 - s_recenter_rate) ** 50),
            "S_after_500_ticks_approx": 0.5 * (1 - (1 - s_recenter_rate) ** 500),
            "interpretation": (
                "Passive recenter produces tiny S>0 even without M/D. "
                "This is NOT elevated organizational S formation."
            ),
        },
    }

    out_path = OUT / "b1_equation_reconstruction.json"
    with open(out_path, "w") as f:
        json.dump(reconstruction, f, indent=2)

    raw_path = RAW / "b1_source_manifest.json"
    with open(raw_path, "w") as f:
        json.dump(
            {
                "sim_path": str(sim_path),
                "sim_sha256": reconstruction["source_hashes"]["utd_substrate_sim.py"],
                "marl_sha256": reconstruction["source_hashes"]["utd_marl_env.py"],
            },
            f,
            indent=2,
        )

    print(json.dumps({"wrote": str(out_path), "S_after_50_approx": reconstruction["analytic_passive_recenter"]["S_after_50_ticks_approx"]}, indent=2))


if __name__ == "__main__":
    main()
