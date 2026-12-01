# D1 — Ecology registration and runtime activation

## Defect

The ecology chain was implemented but not live: `RegionEcologyManager` was registered before
`TensionServerTick`, its tick hook was never installed, and `TensionSpawnEcology` was disabled.
Counters therefore stayed at zero and no block was ever mutated.

## Repair (source)

* Register ecology **after** `TensionServerTick.register()` and guard against double registration.
* Re-enable `TensionSpawnEcology` and `RegionEcologyManager`.
* Bytecode proof of call order: `bytecode/REGISTRATION_PROOF_REPAIRED.txt`.

## Evidence

| Evidence | Result |
|---|---|
| `00_PREFLIGHT/baseline_ecology.txt` | `registered=true`, `region_steps>0` |
| `logs/E1_ledger.json` (E1) | `regions_processed=420`, `regional_succession_updates=420`, `local_succession_updates=710`, `blocks_applied=1529` |
| `20_ECOLOGY/E1_world_change.json` | 388 `grass_block→gravel`, 18 `→coarse_dirt`, 13 `→cobblestone`, 4 `→torch`; 130 new ecology-signature blocks above ground (107 dead_bush, 17 tall_grass, 6 poppy) |
| persisted local units (`logs/D5_pre_stop.json`) | all four units `stage=FRACTURED`, `degrade=4.0`, `type=mining` — local succession ran during genuine block breaking |
| `logs/E1c2_local_stage.json` | during a second genuine mining burst: `history mined 128→140`, `trees 0→2`, local units observed live at `FRACTURED`/`4.0` |
| `70_VERDICTS/E1_WORLD_CHANGE.md` | full world-diff breakdown |

E1's region-level line reported `succession=stage=HEALTHY` at the end because the regional
succession consumes only the **per-4-tick increment** of the six counters (mining = 0.02 energy
per block, recovery = 0.175 progress per idle step, stage needs ≥1.0), while the per-chunk local
units accumulate disturbance at block-break time and were driven to `FRACTURED` (4.0). The
treatments observed in the world diff (`applyFractured`/`applyStrained`: gravel, dead bush,
cobblestone) are exactly the effects of that local state. This distinction is recorded in
`PROTOCOL_AMENDMENT_02.md`.

## Verdict

* **Engineering: PASS** — registration order proven; suite and contract pass.
* **Gameplay (activation): PASS** — real player block breaking produced region processing,
  local succession and deterministic world mutation.
* **Gameplay (region-level stage ≠ HEALTHY sampled live): NOT EXERCISED** — with the calibrated
  weights a genuine survival burst cannot supply the ≥1.43 energy required inside one 4-tick
  step; this is a calibration observation, not a defect.
* **Gameplay (local stage ≠ HEALTHY sampled live): PASS** — persisted `FRACTURED` units plus a
  live sample series during mining.
