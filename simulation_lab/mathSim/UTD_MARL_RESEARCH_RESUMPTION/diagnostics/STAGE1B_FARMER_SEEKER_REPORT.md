# Stage 1b — Farmer/Seeker: does spatially organised memory provide exploitable
# navigation information under matched physical state? (read-only)

**Status:** read-only. Substrate equations, memory thresholds, reward coefficients and the
frozen files are untouched. Task-level constructor args only. Scripted seeker only — **no PPO,
no training, no coefficient fitting, no threshold tuning, no Git operations**.
**Runtime:** 154.2 s wall clock (8 pairs, 24 seeker rollouts + 8 farmer phases), no runs skipped.
Artifacts: `stage1b_farmer_seeker.py`, `stage1b_farmer_seeker.json`, `stage1b_probe.json`.
Regime: impulse 0.12, harvest_yield 0.1, resource_regen_rate 0.02 (Stage 0 functional regime).

---

## 1. Design (the controls you required)

**Farmer phase (built once per pair, then replayed identically into every condition).**
- Agent 0 follows a fixed predetermined plus-shaped harvest path (5 cells), dwelling
  `140` steps per cell, then a fixed `160`-step cooldown. This builds a memory patch and lets
  activation fall below the recovery gate.
- Agent 1 does **not** harvest (Rest) for the whole phase.
- The resulting substrate grid + resource array is snapshotted. The snapshot is restored
  (deep-copied) into each condition env, so the **physical field is byte-identical** across
  true / sham / obs-blind at the start of the seeker phase.
- *Bug found and fixed during construction:* with the accelerated backend `grid.states` is only
  a mirror of `AccelGrid._src`; restoring the mirror made memory vanish on the next integrate.
  Restore now goes through `AccelGrid.from_states`, and a debug trace confirms memory persists
  (`M≈0.30` decays only ~0.001/step under Rest).

**Seeker phase (agent 1 only; agent 0 now Rests, so it cannot perturb the field).**
- The seeker never harvests, so the physical field evolves independently of its choices and
  stays identical across conditions.
- Same start position, same decision rule, same fallback RNG seed, same task params/reward.
- Conditions differ **only** in the observation the seeker reads:
  - **true**: genuine local A,M field.
  - **sham**: a per-episode marginal-preserving joint cell permutation of the five substrate
    fields (`ShamMARLEnv`). Physics unchanged.
  - **obs-blind**: ignores observations entirely; same RNG stream (negative control).
- Seeker rule (one implementation): REST when `A<0.01 ∧ M>0.333` (the unchanged
  `0.3·M > 0.1` economic gate); else move up the local observed `M` gradient (self + 4
  neighbours); else take a fixed RNG fallback move (identical stream in all conditions).

**Controls that passed on every pair:**
- `matched_initial_state`: snapshot restored to true and sham is byte-identical → **True ×8**.
- `physics_identical_true_vs_sham` and `true_vs_blind` (final grid + resource after the seeker
  phase): **True ×8**. The observation manipulation never touches the substrate or reward.

**Navigability check (probe, before the run):** the patch peaks at `M≈0.38`, all 5 cells are
recovery-eligible (`A<0.01, M>0.1`), 2 cells clear the `M>0.333` economic gate. Memory is
**spatially localised** by weak diffusion: ring(max M) = 0.30/0.38/0.046/0.004 at Chebyshev
distance 0/1/2/3. So this experiment tests **local-gradient detectability exploitation**, not
long-range navigation.

## 2. Result — all 8 pairs (run-level units)

Per-pair recovery captured (true / sham / blind), reach, and distance at end:

| pair | center | start | true rec / elig / reach / step / dist | sham rec / reach / dist | blind rec / elig / reach / step |
|---|---|---|---|---|---|
| 0 | (16,16) | (2,2) | 33.63 / 445 / ✓ / 233 / 0.0 | 0 / ✗ / 14.9 | 0.45 / 7 / ✓ / 267 |
| 1 | (16,16) | (2,2) | 27.29 / 373 / ✓ / 331 / 0.0 | 0 / ✗ / 18.4 | 0.77 / 11 / ✓ / 373 |
| 2 | (16,22) | (2,2) | 23.45 / 329 / ✓ / 412 / 0.0 | 0 / ✗ / 21.3 | 1.28 / 18 / ✓ / 476 |
| 3 | (16,10) | (2,29) | 0 / 0 / ✗ / — / 10.3 | 0 / ✗ / 16.6 | 0 / 0 / ✗ / — |
| 4 | (10,16) | (29,2) | 7.41 / 117 / ✓ / 746 / 0.0 | 0 / ✗ / 20.6 | 0.38 / 7 / ✓ / 858 |
| 5 | (16,10) | (2,29) | 0 / 0 / ✗ / — / 7.1 | 0 / ✗ / 21.2 | 0 / 0 / ✗ / — |
| 6 | (10,16) | (29,2) | 16.48 / 242 / ✓ / 545 / 0.0 | 0 / ✗ / 23.3 | 0.78 / 12 / ✓ / 605 |
| 7 | (10,10) | (29,29) | 27.44 / 375 / ✓ / 333 / 0.0 | 0 / ✗ / 24.8 | 0.39 / 7 / ✓ / 857 |

Pairs 3 and 5 are **honest search failures**: the seeker never found the far patch, and the
blind control failed identically, so both deltas correctly collapse to 0. They are retained.

**Condition means and paired tests (one-sided sign-flip over runs):**

| metric | true | sham | blind | Δ true−sham (n_pos, p) | Δ true−blind (n_pos, p) |
|---|---|---|---|---|---|
| **recovery captured** | **16.96** | **0.00** | **0.51** | +16.96 (6/8, **0.016**) | +16.46 (6/8, **0.016**) |
| **recovery-eligible steps** | **235.1** | **0.0** | **7.8** | +235.1 (6/8, **0.016**) | +227.4 (6/8, **0.016**) |
| reached patch (rate) | 0.75 | 0.00 | 0.75 | +0.75 (6/8, **0.016**) | +0.00 (0/8, n.s.) |
| min distance (mean) | 2.17 | 20.14 | 2.17 | −17.97 (true closer) | 0.00 |
| steps to reach (mean) | 433 | — | 573 | — | true earlier (−139) |
| total return | 34.96 | 18.00 | 18.51 | +16.96 (7/8, 0.012) | +16.46 (6/8, 0.016) |
| frac move / rest | 1.00 / 0.00 | 0.97 / 0.03 | 1.00 / 0.00 | ~0 | 0 |
| econ-eligible steps (`M>0.333`) | 0.0 | 0.0 | 0.0 | 0 | 0 |

## 3. Interpretation (bounded)

Within these tested conditions:

1. **True-field seeker outperforms the marginal-preserving sham on both primary outcomes.**
   It captures recovery (16.96 vs 0) and encounters recovery-eligible cells (235 vs 0), on 6/8
   pairs (the other 2 are shared search failures), sign-flip p=0.016. The sham is not merely
   uninformative — the permuted field actively leads it away from the real patch (mean final
   distance ~20 cells, reach rate 0). This is consistent with genuine **local gradient**
   information being destroyed by permuting the cell↔value correspondence.

2. **True-field seeker outperforms the observation-blind control on the primary outcomes.**
   Both eventually stumble onto the patch at the same rate (0.75), and both reach in 6/8 pairs
   — so **reaching** is not what distinguishes them. The difference is **exploitation**: the
   true seeker locks onto the local memory gradient and lingers on the patch (collecting
   recovery 16.96, 235 eligible steps), while the blind random walk merely passes through
   (0.51 recovery, 7.8 eligible steps), p=0.016. True also reaches the patch earlier
   (mean 433 vs 573 steps). So the advantage is beyond uninformed movement.

3. **Mechanism is a form→disengage→recovery sequence at the patch**, consistent with Stage 0.
   The seeker does not need to harvest; the farmer establishes an `A<0.01, M>0.1` patch and the
   seeker's local gradient ascent keeps it on eligible cells, where the frozen env awards
   `0.3·M` per step.

**Important caveats / what this is NOT:**
- Memory is **localised** (detectable only ~2 cells from the patch edge). This demonstrates
  exploitation of **local detectability / local gradient**, exactly the gradient-information
  test the design allowed. It does **not** establish exploitation of long-range spatial
  structure beyond local detectability.
- The strict economic rest gate (`M>0.333`) was almost never met during the seeker phase
  (`econ_eligible_steps = 0`): peak patch `M≈0.38` decays below `0.333` quickly, and the
  seeker forgoes no harvest income, so this gate is conservative here. Recovery accrued under
  the env's own `M>0.1` recovery gate while the seeker lingered via gradient ascent. This is
  reported explicitly rather than hidden.
- The seeker policy is scripted. This establishes **exploitability by a scripted observer**,
  not that PPO learns to exploit memory.
- Two of eight pairs are search failures where no condition reached the patch; power is
  therefore limited and the result is reported with all failures retained.
- One grid (32×32), 2 agents, one impulse/yield regime, one patch shape/size. The earlier
  regeneration result remains only a **bounded** negative for the tested values/policies.

## 4. Bounded conclusion

Under the tested conditions (32×32, 2 agents, impulse 0.12, harvest_yield 0.1, a fixed
plus-shaped farmer patch, and this scripted local-gradient seeker), the **spatial arrangement
of a functioning memory field provides exploitable local navigation information**: a seeker
reading the genuine field finds the patch and captures recovery, whereas an otherwise
identical seeker reading a marginal-preserving permutation does not, and an observation-blind
seeker only stumbles through without exploiting it. The physical substrate and reward were
verified byte-identical across conditions in every pair.

This is **not** proof of general UTD memory utility, of long-range spatial exploitation, or of
what PPO will discover. It is a narrow, matched-state demonstration that the location↔value
correspondence of the memory field is behaviourally exploitable via local detection. Any
follow-up (e.g., short PPO screening) starts from exploratory status and requires separate
authorization.
