# Evidence index — road–ecology closure

Every path is relative to `validation/UTD_ROAD_ECOLOGY_CLOSURE/`. Hashes for every file are in
`EVIDENCE_MANIFEST.sha256` at the directory root.

## Verdicts

| File | Content |
|---|---|
| `70_VERDICTS/D1_VERDICT.md` … `D5_VERDICT.md` | per-defect engineering and gameplay verdicts |
| `70_VERDICTS/FINAL_VERDICT.md` | consolidated verdict and residual findings |
| `70_VERDICTS/R1_ANALYSIS.md`, `R2_ANALYSIS.md` | road evidence narrative generated from the analysis JSON |
| `70_VERDICTS/E1_WORLD_CHANGE.md` | ecology world-diff narrative |
| `70_VERDICTS/EXPERIMENT_PROTOCOL.md`, `PROTOCOL_AMENDMENT_01.md`, `PROTOCOL_AMENDMENT_02.md` | pre-registration and amendments |
| `70_VERDICTS/EXPERIMENT_LEDGER.md`, `PERFORMANCE.md` | run ledger, incidents, timing |

## Pre-repair preservation

| File | Content |
|---|---|
| `raw/PRE_REPAIR_CANDIDATE.jar` | pre-repair jar, SHA-256 `1b5c695e…` |
| `raw/PRE_REPAIR_GIT_STATUS.txt`, `raw/PRE_REPAIR_HASHES.txt`, `raw/PRE_REPAIR_SOURCE_HASHES.txt` | frozen repository state |
| `raw/SUPERSEDED_candidate_7e32b828_pre_D5_created_event.jar` | intermediate candidate with the spurious-CREATED defect, preserved rather than deleted |
| `raw/PRE_FIX_SPURIOUS_REGION_CREATED.txt` | log proof of the D5 defect |
| `raw/README_OPERATIONAL_INCIDENTS.md` | INC-01…INC-06 |

## Source repair

| File | Content |
|---|---|
| `source/BASELINE_SOURCE_DIAGNOSIS.md` | D1–D5 source diagnosis |
| `theory/MULTIVECTOR_SOURCE_AUDIT.md`, `theory/S_AND_BASELINE_SOURCE_AUDIT.md` | definitions traced from source |
| `source/REPAIR_DIFF.patch` | unified diff of the repaired production files |
| `source/REPAIR_SOURCE_HASHES_POST.txt` | post-repair hashes of those files |
| `bytecode/REGISTRATION_PROOF_REPAIRED.txt` | registration-order bytecode proof |
| `logs/REFERENCE_CONTRACT_REFRESH.txt` | contract refresh audit |

## Raw measurements

| File | Content |
|---|---|
| `00_PREFLIGHT/` | environment, seed, gamerules, mods, jar hashes, idle perf |
| `10_ROAD/R1_analysis.json`, `R2_analysis.json` | authoritative road/D2/D3/D4 analysis |
| `10_ROAD/*_world.json` | per-pass world snapshots |
| `20_ECOLOGY/E1_baseline_world.json`, `E1_final_world.json`, `E1_world_change.json` | ecology world diff |
| `logs/E1_ledger.json` | E1 counters and snapshots |
| `logs/E1b_stage_probe.json` | failed regional-stage attempt (retained as evidence of NOT EXERCISED) |
| `logs/E1c_local_stage.json`, `E1c2_local_stage.json` | live local-unit stage sampling |
| `logs/D5_*.json` | persistence before/after stop, restart, player rejoin |
| `logs/R1_road_ledger.json`, `R2_road_ledger.json`, `R0_pilot_ledger.json` | raw road ledgers |
| `screenshots/` | in-game screenshots at each checkpoint |

## Tools

`tools/` contains the harness: staging, RCON, measurement, Anvil/NBT readers, road/ecology
drivers, campaign analyzers, and the local-unit stage probe. All telemetry is read-only.
