# REMAINING FAILURES AND LIMITATIONS

Campaign: UTD Nonlinear Historical Extent Ledger (E)  
Date: 2026-12-04

---

## Open failures (pre-existing, not caused by this campaign)

1. `HarnessInterventionClientTest.successfulStartupAcknowledgesAndStaysActive`
   — Baritone harness client change; not substrate-related.
2. `SuccessionStateTest.serialisedFormIsBoundedScalarsOnly`
   — In-flight succession recovery scalar; not E-related.

---

## Verification coverage: headless vs live

### Established headlessly

- E accumulation equation correctness (mathematical properties, numerical stability)
- Ordinary gameplay mining does not saturate E (640 blocks → E=0.062)
- Full disturbance scale correctly represented (100→80000 blocks)
- Accumulation history-independence (session structure irrelevant to final E)
- Mining and forestry block-equivalent weights applied correctly
- E permanence through 60 quiet in-game days
- E permanence through NBT round-trip (bit-exact)
- v4→v5 migration (E=0 for records without sExtent key)
- E contributes to D without corrupting A, M, B, S
- D ordering with E level
- All 6 fields remain bounded and finite
- Existing regression test suite: 1544 tests, 2 pre-existing failures only

### Still requiring live (in-game) validation

The following items cannot be exercised headlessly and remain outstanding:

1. **Full wiring through the epoch scheduler on a live server.** The path
   `addPhysicalExtent → consumePendingExtent → integrateCopy` runs inside
   `ProductionEpochScheduler.PreparedStep`, which requires a live `ServerWorld`
   for chunk-load checks. Compile-verified and unit-level verified; live confirmation
   (mine blocks, save world, inspect `sExtent` in saved NBT) is the natural next step.

2. **World-clock push and restart persistence.** `TensionServerTick` pushes
   `world.getTime()` to `setWorldTick()` each game tick. This is compile-verified;
   confirming it on a dev server (restart cycle, verify world-time stamps survive)
   is pending.

3. **Actuator behavior at recovered sites.** The D gate that enables recovery is
   elevated by E. Live confirmation that `EcologicalVegetationActuator` correctly
   establishes vegetation at historically disturbed, now-calm sites is pending.

4. **Multi-session E accumulation in a real world.** The headless tests exercise
   the mathematical accumulation path directly. Live confirmation that the event
   pipeline (block break event → `ChunkTensionManager.onBlockMined` →
   `addPhysicalExtent` → epoch scheduler → `integrateCopy`) delivers the expected E
   values is a one-session, one-inspect task.

---

## Design limitations accepted (not defects)

### K=10000 is an experimental starting point

K=10000 was selected based on the calibration criteria in `E_DESIGN_SPECIFICATION.md`.
The D authorization gate (`MIN_DEEP_HISTORY = 0.10`) is crossed at approximately 1000
block-equivalents. Whether this threshold is appropriately tuned for actual gameplay
pace requires live observation — specifically, whether a realistic excavation campaign
accumulates enough blocks to reach the gate within a reasonable number of sessions.

If live data shows K=10000 is too slow (most players never reach meaningful E values)
or too fast (the gate is crossed trivially), K is the appropriate parameter to
recalibrate. The design criterion — "ordinary mining does not saturate E" — is met;
the companion criterion — "substantial excavation reaches meaningful E" — requires live
calibration to validate the definition of "substantial."

### E for previously-saturated linear worlds

Worlds that had E accumulated under the prior linear model (K=500) retain those E
values without change. The prior model was more aggressive — 500 blocks produced E=1.0.
Such chunks already have high E and will continue to show high D. New disturbance on
those chunks continues from their current E value via the nonlinear model.

The reverse (a chunk with E=1.0 from the old model becoming "wrong" under the new
model) is not a problem: a chunk with E=1.0 means it has the maximum historical
disturbance record, which is correct regardless of which accumulation model put it there.

### B indirect coupling note

EXP-7 established that E does not couple directly into B. However, B is influenced
by D via the regional baseline mechanism, and D is influenced by E. So E has an
indirect, slow path into B via D → B_region → B. This is intentional (a historically
disturbed location's deeper D should eventually influence its baseline character), but
it means the sentence "E does not change B" should be understood as "E has no *direct*
coupling to B," not "E has zero influence on B over long timescales."

### S noted as nearly unchanged by E

After 90 quiet days, S settled at ≈0.4966 for all E levels (down slightly from the
neutral 0.5 due to the absence of the organization build that requires active A).
E does not drive S in any direct or indirect way observed in these experiments.

### Bistability in the spatially coupled system

The prior campaign established bistability is absent in the isolated chunk. Spatial
coupling (transport, anti-diffusion) was not tested. This remains unresolved.
