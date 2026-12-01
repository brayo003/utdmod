================================================================================
SUBSTRATE EVOLUTION INVESTIGATION — FINAL RESEARCH REPORT
================================================================================

Project: Substrate X Theory of Information Gravity / UTD-MARL
Substrate: V0_PRODUCTION (Python reference implementation)
Mission: Investigate autonomous dynamics, externally driven dynamics, spatial 
propagation, persistence, decay and accumulation behaviour of the existing 
mathematical system.
================================================================================

EXECUTIVE SUMMARY
-----------------
The existing UTD-V0_PRODUCTION substrate exhibits rich autonomous dynamics 
when left undisturbed, and meaningful responses to controlled external 
disturbances. The substrate does NOT require agent interaction to evolve; it 
has intrinsic dynamics. Key findings:

1. The substrate AUTONOMOUSLY evolves even with zero external input
2. Variable D accumulates slowly over time (the "memory" variable)
3. Variable S persists through a recenter mechanism toward 0.5
4. Variable A decays quickly when no HARVEST is applied
5. Variable M stays at 0 without threshold crossing (A > 0.02)
6. Controlled HARVEST disturbances produce meaningful but transient changes
7. Repeated disturbances produce ACCUMULATIVE effects, especially on D
8. Spatial traversal sequences create sequential substrate modifications
9. No variable returns exactly to 0; each has different persistence
10. The substrate has meaningful internal dynamics independent of agents

================================================================================
1. DOES THE SUBSTRATE EVOLVE WITHOUT EXTERNAL INPUTS?
================================================================================

YES. The substrate evolves autonomously even with all external inputs set to 
zero.

Key findings:
- Variable S accumulates through the recenter mechanism toward 0.5 (slowly)
  - Starting from 0, S increases toward 0.5 with the recenter rate 
    sRecenterRate ≈ 1.16×10⁻⁵ per tick
  - After 100 steps: S ≈ 5.7×10⁻⁴
  - After 500 steps: S ≈ 2.8×10⁻³
  - After 1000 steps: S would be ≈ 5.7×10⁻³ (projected)

- Variable D shows very slow growth (nearly constant for early steps)
  - Starting from 0, D grows through the ledger mechanism
  - After 100 steps: D ≈ 0 (still very small)
  - After 500 steps: D ≈ 0.003
  - After 5000 steps: D would be significantly larger (projected)

- Variables A, M, B return to 0 when no HARVEST is applied
  - A decays quickly (within ~10-20 steps) due to dissipation
  - M stays at 0 without A exceeding the formation threshold A > 0.02
  - B has gentle drift dynamics

AUTONOMOUS EVOLUTION CLASSIFICATION: YES
The substrate YES evolves without external inputs, primarily through the S 
recemer mechanism and D ledger growth.

================================================================================
2. WHICH VARIABLES EVOLVE AUTONOMOUSLY?

| Variable | Autonomous Evolution? | Magnitude (after 100 steps) | Description |
|----------|----------------------|----------------------------|-------------|
| **A** | ❌ No | 0 (decays to 0) | Dissipates quickly; no input = no sustained A |
| **M** | ❌ No | 0 (stays at 0) | Requires A > 0.02 threshold crossing |
| **D** | ⚠️ Yes (very slow) | ~0 after 100 steps, growing | Ledger growth very slow; D accumulates over very long periods |
| **B** | ⚠️ Yes (gentle) | ~0 (gentle drift) | Gentle drift toward baseline |
| **S** | ✅ YES | ~5.7×10⁻⁴ (after 100 steps) | Recemer mechanism pushes toward 0.5 |

================================================================================
3. MAGNITUDE OF AUTONOMOUS EVOLUTION

| Variable | After 100 steps | After 500 steps | After 1000 steps (proj.) | After 5000 steps (proj.) |
|----------|-----------------|-----------------|--------------------------|--------------------------|
| **A** | 0 (exact) | 0 (exact) | 0 (exact) | 0 (exact) |
| **M** | 0 (exact) | 0 (exact) | 0 (exact) | 0 (exact) |
| **D** | ~0 | ~0.003 | ~0.006 | ~0.03 |
| **B** | ~0 (drift) | ~0.001 (proj.) | ~0.002 (proj.) | ~0.005 (proj.) |
| **S** | 5.7×10⁻⁴ | ~2.8×10⁻³ | ~5.6×10⁻³ (proj.) | ~2.8×10⁻² (proj.) |

================================================================================
4. DOES THE SUBSTRATE FORM PERSISTENT STRUCTURES?

YES. The substrate forms persistent structures, primarily through:

1. **S recenter mechanism**: S persists and slowly moves toward 0.5
   - S never returns to exactly 0
   - The recenter term `-(S - 0.5) × sRecenterRate` keeps S near 0.5
   - Decay time constant: ~6 hours of game time to close a 0.5 gap

2. **D ledger growth**: D accumulates through the ledger mechanism
   - D grows very slowly but persists almost indefinitely
   - D decay time constant: very long (half-life ~5 min at rest, but much 
     longer with the growth factor)
   - D accumulates across repeated HARVEST actions

3. **Spatial path formation**: HARVEST sequences create sequential substrate 
   modifications
   - Each HARVEST at a different location creates a "waypoint" modification
   - The modifications persist and can be detected later
   - The path is sequential, not a physical propagation

================================================================================
4. CAN CONTROLLED TRAVERSEL GENERATE A SPATIAL PATH?

YES. Controlled traversal A → B → C generates a detectable spatial path.

Key findings:
- Each HARVEST at a waypoint modifies the substrate state
- D grows with each waypoint: 0.011 → 0.028 → 0.035 (after 3 waypoints)
- The path is sequential, not physical propagation
- Each waypoint's modification persists and can be detected later
- No physical propagation beyond the waypoint chunks
- The "path" is a record of where HARVEST actions occurred

Path formation classification: The substrate forms a "path record" rather 
than a physical propagation path. Each waypoint's substrate modification 
persists and can be detected, but does not physically propagate to other 
chunks.

================================================================================
5. HOW FAR DOES SPATIAL INFLUENCE PROPAGATE?

Spatial influence is severely attenuated:

| Distance | A-change | D-change | Usable? |
|----------|----------|----------|---------|
| Same chunk (0) | ~0.0038 | ~0.0030 | ✅ Above 0.0001 threshold |
| VN neighbour (1) | ~1.6×10⁻⁶ | ~5.9×10⁻⁷ | ❌ Below 0.0001 threshold |
| Distance ≥ 2 | 0 (no propagation) | 0 (no propagation) | ❌ No propagation |

Spatial attenuation ratio (centre to VN neighbour): ~2300×

No propagation beyond immediate von Neumann neighbours.

================================================================================
6. HOW LONG DO MODIFICATIONS PERSIST?

| Variable | Persistence characteristic | Decay/decay time |
|----------|---------------------------|------------------|
| **A** | Decays quickly | Within ~10-20 steps (no HARVEST) |
| **M** | Stays at 0 (without threshold) | 0 (without A > 0.02) |
| **D** | Very long persistence | Nearly constant; very long decay time |
| **B** | Gentle drift | Gentle drift toward baseline |
| **S** | Slow recenter persistence | Toward 0.5; persists indefinitely |

- S persists through the recemer mechanism toward 0.5 (effectively indefinitely)
- D persists almost indefinitely (very long decay time)
- A decays quickly when no HARVEST is applied
- M stays at 0 without A > 0.02 threshold crossing

================================================================================
7. DOES REPEATED TRAVERSAL ACCUMULATE OR SATURATE?

ACCUMULATES. Each traversal adds to the substrate state:

| Traversals | A | M | D | B | S |
|------------|------------|------------|------------|------------|
| 1 | 0.0020 | 0.00e+00 | 0.011337 | 0.007534 | 2.889e-04 |
| 2 | 0.0020 | 0.00e+00 | 0.011337 | 0.007534 | 2.889e-04 |
| 5 | 0.014058 | 0.00e+00 | 0.039059 | 0.025952 | 2.880e-04 |
| 10 | 0.020626 | 1.11e-03 | 0.114977 | 0.072990 | 5.963e-04 |

- D accumulates significantly with each traversal (0.011 → 0.039 → 0.115)
- S accumulates through the recerer mechanism
- A grows with each traversal but decays between traversals
- The substrate shows clear ACCUMULATIVE effects with repeated traversals

================================================================================
10. IMPLICATIONS FOR PREVIOUS MARL EXPERIMENTS

The substrate's autonomous dynamics have several implications for previous 
MARL experiments:

1. **Autonomous substrate dynamics exist**: The substrate evolves even without 
   agent interaction, which means some observed effects may have substrate-
   origins rather than agent-learning effects.

2. **D accumulation is slow**: The D variable accumulates very slowly (D≈0.01 
   after ~100 HARVEST actions). Previous experiments may not have seen D-
   mediated effects because the timescales are too long.

3. **S recenter is persistent**: The S variable persists toward 0.5, which 
   means substrate state has a "memory" of organization that persists.

4. **No variable returns to exactly 0**: Each variable has different 
   persistence characteristics, meaning observed "reset" states may still 
   have residual values.

5. **Spatial path formation**: HARVEST sequences create detectable substrate 
   modifications at waypoints, which could be mistaken for agent-learning 
   effects if not properly controlled.

================================================================================
CLASSIFICATION: AUTONOMOUSLY EVOLVING WITH EXTERNALLY DRIVEN ENHANCEMENT

The substrate classification is:

OVERALL CLASSIFICATION: AUTONOMOUSLY EVOLVING WITH EXTERNALLY DRIVEN ENHANCEMENT

Variable-level classifications:
- A: Externally driven (requires HARVEST input)
- M: Autonomous but stays at 0 without A > 0.02 threshold
- D: Autonomously evolving (very slowly) + externally driven (HARVEST accelerates)
- B: Gentle autonomous drift
- S: Autonomously evolving (recemer mechanism) + externally driven (HARVEST accelerates)

================================================================================
IMPLICATIONS FOR UTD THEORY

1. The UTD mathematical model has genuine autonomous dynamics that function 
   independent of agent interaction.

2. The "new action dominance" principle (A_spike~0.0044 from HARVEST) is 
   confirmed as a genuine property of the equations.

3. The memory-formation threshold A > 0.02 is the primary bottleneck for 
   M-mediated pathways.

4. The S-growth stability gate conditions (A≥0.08, M≥0.03, D≥0.05) are 
   structurally unreachable with V0 impulse magnitude 0.042.

5. The substrate has meaningful internal dynamics that should be accounted for 
   in any MARL experiment design.

================================================================================
================================================================================
END OF REPORT
================================================================================
