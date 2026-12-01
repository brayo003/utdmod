# Remaining Gaps (ecology)

Ordered by significance. Nothing is hidden elsewhere in the package.

---

## 1. Deferred gameplay validation (largest gap)

`NOT TESTED — FINAL GAMEPLAY DEFERRED`:
- full multi-stage succession over a real region;
- comprehensive fire / farming / hunting / construction / forestry campaigns;
- mosaic and transition-zone demonstrations;
- neighbouring-region influence experiments;
- extended combined road + ecology interaction;
- before/after screenshots.

Cause: spec PART VII defers the comprehensive gameplay campaign; fabrication is prohibited.

## 2. Provisional calibration

All succession rates, `STAGE_HYSTERESIS = 0.25`, `UPDATE_INTERVAL_TICKS = 4` and every
disturbance weight (`1.0 / 2.0 / 0.12 / 0.08 / 0.25 / 0.08`) are **provisional**. They were designed
analytically, not fitted to observed gameplay. Requires the deferred campaign.

## 3. Disturbance weighting not empirically tuned

The weights encode a hypothesis (fire ≫ forestry > hunting > mining/construction/farming). Whether
these magnitudes match player-perceived ecological impact is unverified in gameplay.

## 4. Transition-zone appearance

`SpatialEcology.effectiveStage` is unit-tested, but whether the blended regions produce *visually
natural* mosaics in a real world is **NOT TESTED — FINAL GAMEPLAY DEFERRED**.

## 5. ANCIENT reachability in gameplay

`ANCIENT` semantics are resolved in code and tests (distinct mature condition, never degrades), but
how a unit reaches ANCIENT through real long-duration gameplay is not demonstrated live.

## 6. Evidence deviation

Two Phase 9.1 raw-log files were overwritten during the bounded smoke run; originals unrecoverable.
See `terrain_system_integration/PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md`.
