# UTD Field Implementation Gates — v1

**Purpose:** bounded implementation plan for Codex after the field contract and interpretation design are reviewed.

## Gate 0 — Freeze the contract
- Agree that S=0.5 is neutral; below it is damaged, above it is elevated resistance.
- Agree that D is a long-term ledger, raw D may exceed 1, and normalized `deepHistory` is what new consumers should use.
- Agree that B is regional state, and decide whether the existing local B remains as `B_local`.
- Freeze the first six aspect IDs as provisional namespaced channels, not an immutable universal list.
- Freeze event mapping versioning and schema migration rules.

**Exit evidence:** reviewed field-contract and API documents; no Java changes yet.

## Gate 1 — Source-level equation tests
Add deterministic unit tests around the existing Java `FieldDerivative` and transport:
- a one-event impulse;
- sustained input above/below Memory qualification threshold;
- no-input decay;
- M decay while D remains persistent;
- a sharp burst vs equal-total distributed pulses;
- no-A, M/D-present S test;
- pairwise transport conservation before local modifiers;
- bounds and finite-number checks;
- same state/input sequence produces deterministic output.

Use the production Java equations as the source under test. The Python probe is the expected qualitative contract, not an oracle for exact numeric equality until time steps and coefficients are intentionally aligned.

## Gate 2 — Correct field dynamics without deleting spatial richness
- Keep local gradients/Laplacians, curvature, neighborhood organization, erosion, diffusion and state-dependent transport.
- Add filtered Activation exposure, absolute flow-throughput exposure and per-aspect exposure.
- Add a sustained Memory timer while preserving bounded spatial sharpening/diffusion.
- Replace Depth's collapse-prone behavior with explicit slow ledger accumulation plus saturation/erosion/diffusion; do not directly clamp old D down when `D_max(M)` changes.
- Separate S impulse loss, burst-rate loss, stable formation, and passive recentering.
- Add region-aware Baseline while preventing single-chunk A spikes from moving it materially.
- Make cross-aspect couplings sparse and explicit.

**Exit evidence:** Java tests pass; report includes trajectory comparisons to v9 and explains differences.

## Gate 3 — Compatibility layer
- Keep raw A/M/D/S/B accessible to internal diagnostics.
- Introduce normalized interpretation outputs with versioned reference scales.
- Keep existing actuator behavior stable during the migration, especially formulas that consume raw D.
- Add tests proving old raw-D thresholds are not silently broken.
- Add aspect-aware interpretation as an additive API rather than rewriting all actuators at once.

**Exit evidence:** old actuator tests pass or every intentional behavior change is documented.

## Gate 4 — API prototype
- Add event-adapter interface with source ID, mapping version, event type, dimension/chunk, time, aspect inputs and bounded magnitude.
- Add immutable snapshot and semantic output types.
- Add schema versioning, provider discovery, safe no-op behavior for missing providers, and bounded diagnostics.
- Prevent event adapters from mutating state or forcing chunk loads.
- Persist aspect states with explicit save/reload tests.

**Exit evidence:** one external/demo adapter can submit events and query semantics without editing core field classes.

## Gate 5 — Gameplay proof
Pick one scenario with visible consequences. Recommended first demonstration: mining/quarry activity affects a connected region, the field leaves a persistent spatial signature, and one consumer uses `deepHistory`, `industrial` signature and `environmentalStability` to produce a bounded, configurable effect.

Demonstrate:
- one event vs sustained activity;
- hotspot vs corridor;
- recovery after cessation;
- two equal-total but different aspect vectors;
- configuration and cooldown behavior;
- save/reload and multiplayer behavior.

**Exit evidence:** reproducible in-game video, logs/tests, documented config and a small integration example.

## Gate 6 — Performance and reviewer readiness
- Profile on representative world sizes and server tick load.
- Define region membership and unloaded-chunk policy.
- Check memory/persistence cost for six or more aspects.
- Verify third-party integration lifecycle and versioning.
- Publish reproducible tests, architecture notes and AI-assistance disclosure.

## Do not do yet
- Do not replace the production field with the Python probe.
- Do not expand to many integrations before one consumer proves the API.
- Do not claim physics validation from gameplay simulations.
- Do not tune coefficients solely to make plots dramatic.
- Do not change raw D ranges without compatibility tests.
