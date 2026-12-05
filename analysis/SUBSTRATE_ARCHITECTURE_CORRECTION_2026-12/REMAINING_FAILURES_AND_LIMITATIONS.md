# REMAINING FAILURES AND LIMITATIONS

## Open failures (carried, not caused by this campaign)

1. `HarnessInterventionClientTest.successfulStartupAcknowledgesAndStaysActive`
   — in-flight owner Baritone harness change; test not yet updated by the
   owner. Not substrate-related.
2. `SuccessionStateTest.serialisedFormIsBoundedScalarsOnly` — in-flight owner
   succession recovery change added a 10th persisted scalar; the test's
   expected count is 9. The owner's follow-up must update it (or the
   campaign's Phase 6 rule — update serialisation tests with the change —
   applies to them, not to this campaign's edits).

## Verified headlessly vs. still requiring live validation

Established by headless experiments (see HEADLESS_EXPERIMENT_RESULTS.md):
field semantics (A/M/D/E evolution, formation, decay, coupling), extent
distinguishability, functional dynamical memory, world-time persistence
policy (NBT, migration, TTL, guards, downtime immunity), the ecological
authorization matrix (pure decision layer + production interpretation).

Still requiring live (in-game) validation:

1. **Full wiring of E in the epoch scheduler path**: `addPhysicalExtent →
   consumePendingExtent → integrateCopy` runs inside
   `integrateAllSubstrateStates(ServerWorld, ...)`, which cannot execute
   headless (needs a live world for chunk-load checks and endogenous
   sampling). Unit-level (SubstrateState accrual, NBT round-trip, map
   lifecycle) and compile/inspection verified; the live path must be
   confirmed on a dev server (one mining session, observe `sExtent` growth
   in the saved data).
2. **World-time clock push**: `TensionServerTick → setWorldTick(world.getTime())`
   is compile-verified; the observed behaviour (restarts preserving history)
   needs one live restart cycle to confirm end-to-end.
3. **Actuator block writes** (AWE-5 vegetation placement, weather, spawn
   modifiers): unchanged mechanics, but the new authorization gate changes
   which sites are eligible; live confirmation that establishment occurs at
   recovered sites (and only there) is the natural next milestone.
4. **Vegetation composition over time** (woody/mature progression): the
   gate thresholds are headlessly verified at the decision level; live
   multi-day progression is untested.
5. **Bistability in the coupled spatial system**: V-7.3 tested the isolated
   chunk; spatial coupling (transport, anti-diffusion) could in principle
   support pattern states — a separate experiment, honestly not run here.

## Design limitations accepted (documented, not defects)

- **E is permanent** (no decay, no refill accounting). Physical scarring in
  Minecraft persists until blocks are placed back, and the event stream
  cannot pair removal/placement. Consequence: D's E-coupled equilibrium
  (≈ 0.77 at saturation) never decays for a scarred chunk; ecological
  authorization for recovery persists indefinitely once earned. If a decay
  policy for E is ever wanted, it must come with refill accounting — a new
  design decision, not part of this correction.
- **D equilibrium at saturation is 0.77, not 1.25** (growthFactor
  self-limitation). deepHistory saturates at 0.77; the woody gate (0.55) is
  reachable, the mature gate (0.70) is reachable with a small margin only
  via E ≥ ~0.9. Composition balance may need revisiting after live data.
- **B's slow-adaptation role remains unimplemented** (D-5, deliberately out
  of scope: B was not redefined to compensate). B still behaves as a fast
  tracker.
- **S remains neutral under chronic disturbance** — elevated S requires
  sustained stability (coherence/stability gates) that continuous mining
  never provides. Semantically consistent; noted because the campaign
  originally wondered whether D-1's fix would automatically engage S
  elevation — it does not, and should not during ongoing disturbance.
- **Calmness gate is A-based** (interpreted activation ≤ 0.03). Between
  integration steps the gate sees the last integrated A; sub-threshold
  slow trawling (e.g., very slow Baritone sweeps) is not separately gated.
  The 10 s qualification window protects against isolated spikes.
- **Hysteresis: INCONCLUSIVE** (see V-7.3). Bistability absent in the tested
  regime.

## Known new-behaviour notes for reviewers

- The ecological gate no longer reads memory: a chunk with D ≥ 0.10 (raw)
  and calm A is authorized regardless of M. Composition quality still uses
  M (score 0.20 weight, woody gate 0.12).
- Chunk records without world-time stamps get a full retention budget at
  first load post-migration — intentional (D-7 policy), one-time.
