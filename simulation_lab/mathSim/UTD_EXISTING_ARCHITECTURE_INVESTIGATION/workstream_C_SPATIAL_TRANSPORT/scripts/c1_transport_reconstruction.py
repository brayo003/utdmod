#!/usr/bin/env python3
"""
C1 — Source-level spatial transport reconstruction (read-only).

Writes a structured JSON summary of which variables are transported,
topology/radius/flux/boundaries/ordering, and Python vs Java deltas.
Does not modify production code.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "processed_data" / "c1_transport_reconstruction.json"

RECONSTRUCTION = {
    "workstream": "C",
    "task": "C1_spatial_dynamics_reconstruction",
    "recorded_utc": datetime.now(timezone.utc).isoformat(),
    "authority": "frozen Python V0_PRODUCTION + Java source inspection",
    "sources": {
        "python_env": "simulation_lab/mathSim/utd_marl_env.py::_compute_incoming_transport,_step_substrate",
        "python_sim": "simulation_lab/utd_substrate_sim.py::Params,step",
        "java_transport": "src/main/java/com/utdmod/tension/SubstrateTransport.java",
        "java_stencil": "src/main/java/com/utdmod/tension/SpatialStencil.java",
        "java_field": "src/main/java/com/utdmod/tension/FieldDerivative.java",
        "docs": [
            "PRODUCTION_EQUATIONS_EXTRACTED.md §4–§6",
            "MARL_SIMULATOR_FREEZE.md",
            "MARL_LEARNING/milestone_6_substrate_mechanism/STAGE_E_SPATIAL_INFLUENCE_REPORT.md",
        ],
    },
    "variables": {
        "directly_transported": {
            "A": {
                "role": "pairwise net flux carrier",
                "mechanism": "flux = conductance * (nA - A); incoming applied as activation drive",
                "stored": True,
            }
        },
        "not_directly_transported": {
            "M": "modulates conductance via stimulus (v2MemoryInfluence) but no M-flux",
            "D": "modulates radius/gradientBoost/depthFeedback/A-sink depth scaling; no D-flux",
            "B": "enters transport modifier energy; no B-flux",
            "S": "not in SubstrateTransport; attenuates external input only in FieldDerivative",
            "resource": "MARL overlay field; regen inhibited by local A+D; not in transport kernel",
            "T_transport": "computed each step, not stored as state",
        },
        "indirect_local_consequences": [
            "Neighbor A rises → local dissipation/formation/depth pathways can shift D/B/S/M over time",
            "Neighbor A/D rise → resource regen inhibition (1/(1+A+D))",
        ],
    },
    "topology": {
        "python_neighbor_loop": "explicit von Neumann 4-neighbors: N,S,W,E",
        "java_search": "square loop dx,dz in [-R..R] with hypot distance; mutual radius filter",
        "production_radius": {
            "formula": "1 + floor(v3FieldDepthRadius * D / (D + v3FieldDepthEffectK))",
            "v3FieldDepthRadius": 0.0,
            "effective_mutual_radius": 1,
            "java_maxSearchRadius_with_R0": "1 + floor(0)=1 → hypot≤1 excludes diagonals → von Neumann",
            "parity_at_production": "Python explicit VN ≡ Java R=0 disk of radius 1",
        },
        "directionality": {
            "edge_flux": "antisymmetric in (nA-A); closed-graph sum_i F_i ≈ 0 before local modifiers",
            "incoming_modifiers": "A-sink and depth scaling are destination-local → non-conservative by design",
        },
        "boundaries": {
            "python": "skip OOB neighbors (no zero-padding in transport)",
            "java": "lookup null → skip (unloaded/missing chunks)",
            "stencil_missing_neighbors": "SpatialStencil skips missing; does not treat as zero",
        },
    },
    "flux_formula": {
        "neighborStim": "nA/(1+nA)*(1 + v2MemoryInfluence*nM/(nM+v2MemoryEffectK))",
        "localStim": "A/(1+A)*(1 + v2MemoryInfluence*M/(M+v2MemoryEffectK))",
        "weight": "exp(-distance/v3DistanceDecay) with v3DistanceDecay=1.0",
        "gradientBoost": "1 + v3DepthGradientGain*(max(0,nD-D)+max(0,D-nD))*0.5",
        "symStateModifier": "(mod(local←neighbor)+mod(neighbor←local))/2",
        "conductance": "(k_ij + k_ji)/2",
        "flux": "conductance * (nA - A)",
        "incoming_after_modifiers": (
            "pairwise * v2TransportGain * (1 - A/(1+A)) "
            "* (1 + v3DepthTransportGain * depthModulation)"
        ),
        "params": {
            "v2TransportGain": 0.08,
            "v2MemoryInfluence": 2.0,
            "v2MemoryEffectK": 0.1,
            "v3DistanceDecay": 1.0,
            "v3DepthGradientGain": 0.12,
            "v3DepthTransportGain": 0.20,
            "v3FieldDepthEffectK": 0.1,
            "v3FieldDepthRadius": 0.0,
        },
    },
    "sync_ordering": {
        "python__step_substrate": [
            "1. For all cells: compute incoming_transport from PRE-step snapshot (double-buffer read)",
            "2. For each cell: step(A,M,D,B,S, external) local ODEs without transport",
            "3. Apply transport_drive to A AFTER local step: A = max(0, A + transport_drive)",
            "4. Swap to new_chunks buffer",
        ],
        "java_intended": [
            "SpatialStencil from frozen neighbor states",
            "SubstrateTransport.computeIncoming from frozen neighbors",
            "FieldDerivative.computeUnified includes transportDrive inside dA",
            "Euler integrate all vars from identical pre-step snapshot (double-buffer)",
        ],
        "preserves_vs_destroys_state": {
            "A": "local dissipation + transport redistribution; transport alone does not wipe accumulated A",
            "M_D_B_S": "no direct transport wipe; evolve only via local ODEs",
            "note": "transport redistributes A drive; accumulated neighbor state is diluted/amplified by local dynamics, not copied",
        },
    },
    "python_vs_java_source_deltas": [
        {
            "id": "P1_transport_in_dA",
            "issue": "Java applies 0.75*transportDrive inside dA (Euler); Python adds full transport_drive to A after step()",
            "impact": "Python A-spillover magnitude/timing not exact Java Euler equivalent",
        },
        {
            "id": "P2_diffusionA",
            "issue": "Java transportDrive = transport + 0.35*diffusionA (laplacian term); Python omits diffusionA in _step_substrate",
            "impact": "Missing laplacian contribution to A drive in MARL env",
        },
        {
            "id": "P3_energy_fn",
            "issue": "Java uses sigmoid(state); Python uses exp(state/(1+max(0,state))) in state_term",
            "impact": "Conductance magnitude differs at high energy",
        },
        {
            "id": "P4_sym_state_mod",
            "issue": "Python sets sym_state_mod=(state_term+state_term)*0.5 without reverse computeTransportModifier",
            "impact": "Asymmetric reverse modifier not applied (approx equal only if terms coincidentally match)",
        },
        {
            "id": "P5_topology_ok_at_R0",
            "issue": "None for production R=0",
            "impact": "Both reduce to von Neumann radius-1",
        },
    ],
    "prior_empirical_anchor": {
        "milestone_6_stage_E": {
            "center_delta_A": 0.003779,
            "neighbor_delta_A": 1.626e-6,
            "center_delta_D": 0.003021,
            "neighbor_delta_D": 5.87e-7,
            "distance_ge_2": 0.0,
            "ratio_center_to_neighbor_A": 2318,
        }
    },
}


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(RECONSTRUCTION, indent=2, sort_keys=False)
    OUT.write_text(payload + "\n", encoding="utf-8")
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    meta = {
        "path": str(OUT),
        "sha256": digest,
        "bytes": len(payload.encode("utf-8")),
    }
    (ROOT / "processed_data" / "c1_transport_reconstruction.sha256.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
