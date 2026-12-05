# EVIDENCE INVENTORY — S3-B Temporal Persistence Audit

Date of audit: 2026-12-03. All hashes computed 2026-12-03 with `sha256sum`.

## Telemetry evidence

| File | Size | SHA256 | Coverage |
|---|---:|---|---|
| `/home/lenovo/utd_forensic_evidence/server_logs_utd_experiments/2026-11-27T11-52-08/experiment.jsonl` | 6,666,432,581 B (6.7 GB) | `1efd116bec11c30a0a5704f3335c4b7c973ca3fa569e313c2e0410914a276612` | run 2026-11-27T08:52:08Z → 2026-11-28T14:19:51Z; 106,063 s wall; ticks 4,505 → 2,110,491; 27,073 perturbations; 16.6 M actuator invocations |
| `/home/lenovo/utd_forensic_evidence/server_utd_logs/semantic_telemetry/2026-11-27T11-57-02/semantic.jsonl` | 6,100,115,456 B (6.1 GB) | `feee8e3d821f757554af40332a39242170c2a331e50ffd74d08861796fa68c34` | 5,735,558 records; 3,805,654 `semantic_actuator_evaluation` (carries full 5-variable substrate state); 1,902,828 `semantic_vegetation_actuator`; 27,073 `semantic_perturbation`; ticks 4,505 → 1,992,020; 266 chunks |
| `/home/lenovo/utd_forensic_evidence/server_utd_logs/causal_mutations/cmt-1795769528260/mutations.jsonl` | 1,702,585 B (1.7 MB) | `3a6328a05d0125e42fa5de2aeb42f79e59cf9c14368922da7fc2e41a51d5715b` | world mutations (GROUND_RESTORATION, ROAD_WEAR, …), ticks 4,505 → 2,110,491 |

## Source provenance

- Historical campaign build (from `run_start` + `semantic_provenance` records):
  - git commit `6a997755b235f5bd84590bc8d583b8cd8560973e`, branch `main`, **dirty tree**, source fingerprint
    `d16c5fe5846883eb0068971f41c59c293612c135d4149971ac13f77138908cf9`, 406 source files,
    build 2026-11-26T01:42:34Z, `utdmod-1.4.0-road-ecology.jar`
    (jar sha256 `d952a9c564593214142bae57dde4a001c46aa624ff51d2558acac714ae2aa50f`).
  - Because the tree was dirty, class-level hashes were checked by the runtime itself; the
    critical classes (`ChunkTensionData`, `FieldDerivative`, `ParameterSet`, `SubstrateState`,
    `SubstrateTransport`, `RegionalBaseline`, `SpatialStencil`) were among those recorded.
- Audited source snapshot: `/home/lenovo/Git/new_world` at HEAD `a63713ef` (2026-12-01).
  `git diff 6a997755 HEAD` on the equation-bearing files shows: identical core
  five-variable equations on the uncoupled path (AWE-3 endogenous terms are additive and
  zero-valued without an ecological provider); identical default coefficients
  (memoryDecayRate 2.0E-4, v3FieldDepthDecay 2.0E-5, s* parameters); **forestry impulse changed**
  0.0085/0.0055 (campaign) → 0.025/0.015 (HEAD). Mining base amounts unchanged.
- Historical runtime parameters: `substrate_gameplay_tuning_enabled: false` in the run
  configuration, therefore **constructor defaults were effective**. The config block in
  `run_start` (e.g. `substrate_field_depth_decay: 1.0E-4`) lists config-file values that were
  **not applied**; `effective_v2_clamp_max: 4.0` (vs configured 1.5) confirms defaults ruled.

## Known evidence losses / limitations

1. The dirty-tree build means the executed jar could not be byte-reproduced from git alone;
   the runtime-recorded class hashes partially close that gap.
2. `semantic.jsonl` actuator evaluations end at tick 1,992,020, ~118k ticks before run end;
   the last ~5 in-game days have experiment.jsonl summaries but no per-chunk substrate records
   for most chunks (125/266 chunks' trajectories end before tick 1.95M).
3. No telemetry record exists that directly logs `CHUNK_PRUNE` events to this file set;
   TTL pruning is established from source plus indirect trajectory evidence (see
   SAVE_RELOAD_TEMPORAL_BEHAVIOUR.md), classified LIKELY where not directly observed.
4. The campaign contains **no memory-formation event anywhere** (see below); therefore all
   memory *persistence* numbers for formed memory are mathematical reconstructions, never
   observations.
