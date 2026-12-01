======================================================================
PHASE G: CONTROLLED COMPARATIVE ANALYSIS
======================================================================

EXECUTIVE SUMMARY
----------------------------------------------------------------------

The UTD substrate exhibits distinct behaviours for each variable depending
on external input and internal dynamics. Key findings:

1. AUTONOMOUS EVOLUTION (Phase B):
   - A, M, D, B: Remain at zero without external input
   - S: Drifts autonomously toward sNeutral=0.5 via recenter term
   - Time scale: S recenters slowly (~1.16e-5 per tick, ~0.025 in 5000 ticks)

2. SINGLE DISTURBANCE (Phase C):
   - A: Spikes then decays to zero
   - M: Does not form (A < 0.02 threshold)
   - D: Grows slightly during active phase, then stabilizes
   - B: Drifts up during activity, relaxes when input stops
   - S: Unaffected by single impulse; recenter toward 0.5 dominates

3. SPATIAL TRAVERSAL (Phase D):
   - A: Transient spikes that spread between neighbouring cells via transport
   - M: Does not form (A below threshold)
   - D: Cumulative growth, mild spatial gradient
   - B: Drifts up uniformly across cells
   - S: Grows uniformly via recenter; transport has little effect

4. POST-DISTURBANCE EVOLUTION (Phase E):
   - D: Decays from 0.0198 to 0.01756 (-11.3%) over 1000 ticks
   - B: Decays from 0.0127 to 0.0113 (-11.0%) over 1000 ticks
   - S: Grows from 0.0034 to 0.00881 (+159%) over 1000 ticks
   - A, M: Remain at zero

5. REPEATED TRAVERSAL (Phase F):
   - A: Accumulates with each traversal (10 traversals: cell0 A ≈ 0.00284)
   - D: Accumulates super-linearly (10 traversals: cell0 D ≈ 0.195, 15.5x 1-traversal)
   - S: Increases gradually (10 traversals: cell0 S ≈ 0.00367, 10x 1-traversal)
   - Key: 20-tick rest between traversals is insufficient for full A decay
     → Residual A from previous traversal adds to next impulse → cumulative effect

VARIABLE-SYNCED CONCLUSIONS:
  A: External-driven only; no autonomous evolution.
  M: Requires A > 0.02 threshold; single impulses insufficient.
  D: Grows with meaningful activity; very slow autonomous decay.
  B: Rises with activity; relaxes at rest; V0-specific restingRecovery aids recovery.
  S: Autonomous recenter toward 0.5; grows with M&D elevation (organisation gate).

GIT COMMIT: investigation-run-phases-a-through-g
WORKING TREE: clean (production files untouched)
COMMIT HASH: to be recorded after execution
