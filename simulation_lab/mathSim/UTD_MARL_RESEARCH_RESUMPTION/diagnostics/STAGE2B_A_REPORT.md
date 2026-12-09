# Stage 2b-A — Opportunity Calibration: result (read-only)

**Status:** read-only. Frozen substrate/env/reward untouched (`52bacdac…`, `e06d3878…`); no
training; no hyperparameter tuning; no Git operations.
**Pre-registration:** `STAGE2B_A_PREREGISTRATION.md` (criteria fixed before execution; applied
verbatim, not relaxed).
**Execution:** single process, accelerated backend, threads limited to 1.
**Wall time:** **13.9 s** (ceiling 600 s).
Artifacts: `stage2b_a_opportunity.py`, `stage2b_a_opportunity.json`.

---

## 1. Run accounting (explicit)

Simulation runs are the experimental units. Every run is a full 800-step trajectory; discovery is
read off at each horizon `H` from the same trajectory.

| policy | runs per (D,H) | planned | completed | failed | skipped |
|---|---|---|---|---|---|
| random | 8 starts × 10 reps = 80 | 400 | 400 | 0 | 0 |
| blind (serpentine) | 8 starts × 1 = 8 | 40 | 40 | 0 | 0 |
| scripted (Stage 1b) | 8 starts × 10 reps = 80 | 400 | 400 | 0 | 0 |
| **total** | | **840** | **840** | **0** | **0** |

## 2. Model validation

Because the seeker never harvests and the farmer only rests (blocking the patch centre), the
substrate field is independent of the seeker's actions. The field was therefore precomputed once
(zero impulse) and all policies evaluated from exact lookups. To rule out a modelling error, one
scripted run was replayed in the **real environment** and compared step-by-step:

- start `[16, 8]`, 301 positions compared, **0 position mismatches**, `equivalent = true`.

Patch sanity is unchanged from Stage 1b/2a: `peakM≈0.381`, `peakA≈0.0016`, **5 recovery-eligible
cells**, 2 economically eligible; peak M at H=300 ≈0.381, at H=800 ≈0.381 (memory persists across
the tested horizon).

## 3. Full result table — discovery rate per (D, H, policy)

Cell format `rate (discovered/runs)`. **Bold** row = selected.

| D | H | random | blind | scripted | C1 | C2 | C3 | valid |
|---|---|---|---|---|---|---|---|---|
| 4 | 300 | 0.38 (30/80) | 0.62 (5/8) | 1.00 (80/80) | ✓ | ✓ | ✓ | no |
| 4 | 500 | 0.44 (35/80) | 0.62 (5/8) | 1.00 (80/80) | ✓ | ✓ | ✓ | no |
| 4 | 800 | 0.51 (41/80) | 0.75 (6/8) | 1.00 (80/80) | ✓ | ✓ | ✓ | **yes** |
| 6 | 300 | 0.31 (25/80) | 0.62 (5/8) | 0.93 (74/80) | ✓ | ✓ | ✓ | no |
| 6 | 500 | 0.47 (38/80) | 0.62 (5/8) | 0.96 (77/80) | ✓ | ✓ | ✓ | no |
| **6** | **800** | **0.54 (43/80)** | **0.88 (7/8)** | **0.97 (78/80)** | **✓** | **✓** | **✓** | **yes** |
| 8 | 300 | 0.26 (21/80) | 0.62 (5/8) | 0.75 (60/80) | ✓ | ✓ | ✓ | no |
| 8 | 500 | 0.33 (26/80) | 0.62 (5/8) | 0.85 (68/80) | ✓ | ✓ | ✓ | no |
| 8 | 800 | 0.41 (33/80) | 1.00 (8/8) | 0.95 (76/80) | ✓ | ✓ | ✓ | no |
| 10 | 300 | 0.17 (14/80) | 0.62 (5/8) | 0.56 (45/80) | ✓ | ✓ | ✓ | no |
| 10 | 500 | 0.24 (19/80) | 0.62 (5/8) | 0.65 (52/80) | ✓ | ✓ | ✓ | no |
| 10 | 800 | 0.34 (27/80) | 1.00 (8/8) | 0.79 (63/80) | ✓ | ✓ | ✓ | no |
| 14 | 300 | 0.11 (9/80) | 0.50 (4/8) | 0.49 (39/80) | ✗ | ✓ | ✓ | no |
| 14 | 500 | 0.16 (13/80) | 0.75 (6/8) | 0.74 (59/80) | ✓ | ✓ | ✓ | no |
| 14 | 800 | 0.23 (18/80) | 1.00 (8/8) | 0.85 (68/80) | ✓ | ✓ | ✓ | no |

Failure of a row is driven by exactly one criterion in every case: D∈{4,6} at H<800 fail **C2**
(random < 0.50); D∈{8,10} at H=800 fail **C2** (random 0.41 and 0.34); D=14 fails **C1**
(scripted < 0.90) at every horizon and additionally **C2** at H=800.

## 4. Pre-registered criteria and selection (applied verbatim)

Criteria (fixed before execution):
- **C1:** scripted discovery ≥ 0.90
- **C2:** random discovery ≥ 0.50
- **C3:** blind discovery ≥ 0.50

Configs passing all three: **(D=4, H=800)** and **(D=6, H=800)**.

Selection rule (fixed before execution): *largest D, then smallest H.*
→ largest valid D = **6**; at D=6 the only valid H = **800**.

**Selected opportunity-valid training condition: D = 6, H = 800.**
At this config: random 0.54, blind 0.88, scripted 0.97 — all criteria met.

## 5. Bounded conclusion

**Stage 2b-A PASSES.** Under the pre-registered criteria, a seeker starting 6 cells from the patch
centre with an 800-step horizon reaches one of the four reachable patch arm cells reliably under an
uninformed stochastic policy (0.54), an uninformed systematic policy (0.88), and the Stage 1b
scripted policy (0.97). The task therefore provides a genuine opportunity for a later PPO screen to
receive recovery reward — the specific failure that made Stage 2a inconclusive is resolved at this
configuration.

Scope limits (explicit):
- This establishes **reachability/discoverability only**. It says nothing about whether PPO can
  *learn* to exploit memory; that is Stage 2b-B.
- The result is conditional on this snapshot, patch, collision rule, and the three tested policies.
  It is not evidence of general UTD memory utility.
- The selected horizon (800) is longer than Stage 2a's 500, consistent with Stage 1b's observed
  267–858-step reach times; it is chosen by the pre-registered rule, not post hoc.

## 6. Next step (requires separate authorization)

Stage 2b-B (four-arm PPO screen) is **justified** by this pass, but is **not** started here: it must
be separately authorized and pre-registered with the selected start distance and horizon
(D=6, H=800) fixed in advance. No PPO training was run in Stage 2b-A.
