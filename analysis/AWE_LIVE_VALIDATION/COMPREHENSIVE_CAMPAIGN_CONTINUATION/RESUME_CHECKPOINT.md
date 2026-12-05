# RESUME_CHECKPOINT — COMPREHENSIVE_CAMPAIGN_CONTINUATION

**Checkpoint time:** 2026-12-05 ~23:00 (Africa/Nairobi)
**Batch state:** batch 1 (S4-B PARTIAL / S4-C PASS), batch 2 (S4-A PASS at fresh site, S4-D INCONCLUSIVE,
S4-F PARTIAL/observability, S4-G PARTIAL, S3-E PASS), batch 3c (**S3-D PASS**), batch 3d
(**S3-C FAIL**), batch 3e (**S3-F INCONCLUSIVE**), batch 3f (**S3-G FAIL**), batch 3g
(**S3-H `mob_behavior` PARTIAL** — dispatch + safe-default PASS; enabled output BLOCKED), batch 3h
(**S3-I `village` PASS** — trigger + live breeding-age output), batch 3i
(**S3-J `particle_visual` PARTIAL PASS** — trigger proven + server-side spawn PASS; rendered visual &
negative control unobservable), batch 3j
(**S3-K `weather` BLOCKED / INCONCLUSIVE** — registered PASS; per-chunk path hard-skipped (0 invocations,
A14); world-level authority runs live and decides RAIN ~every tick but world already raining → 0
transitions, effect not isolable) complete and stored, batch 4 (Stage 5 companions —
**S5-A/S5-B/S5-C/S5-D/S5-H PASS**; S5-E/S5-F BLOCKED (A13); S5-G BLOCKED) complete and stored.
**Project constraint:** everything stays inside `/home/lenovo/Git/new_world`.

## Live environment at checkpoint
- Dedicated Fabric server: **STOPPED** at 2026-12-05T22:57:37 (graceful RCON `stop`;
  log shows `Stopping the server` → `Saving worlds` → `ThreadedAnvilChunkStorage: All dimensions
  are saved`). World `world_run1_s3b` is clean on disk. `-Xmx2G`, RCON port `25575`
  (password `awelive`). Former PID `1499974` is gone.
- Client: **not running** (process had already exited).
- **Nothing is running — the live environment must be relaunched before the next session.**
- Whole-run capture: **STOPPED** at 2026-12-05T22:36:35 (PID `938710` exited via
  `RAW/live_snapshots.txt.stop`; final marker written to `RAW/live_snapshots.txt`). The file is now
  stable and covered by the regenerated `CHECKSUMS/manifest.sha256`.
- Player currently at `(2968.5, 82, 2984.5)` — fresh forest site, region identity=1.
- Server log: `analysis/AWE_LIVE_VALIDATION/runtime/server/logs/…`.
- To query: `cd analysis/AWE_LIVE_VALIDATION/runtime && python3 -c "from rcon import Rcon; print(Rcon().cmd('utdserver regions'))"`.
- **RAM relaxed (~2.2 GiB available; server + client + capture all stopped).** Session paused at the
  owner's request; relaunch the server (and client) before the next live session.

## Do NOT
- Do not `git reset`/`git clean`; working tree is owner WIP (dirty).
- Do not edit or cite `S3B_FINAL_GATE_CLEARANCE/` (invalid evidence).
- Do not change simulation equations/coefficients/thresholds.
- Do not overwrite prior evidence; new files go under
  `COMPREHENSIVE_CAMPAIGN_CONTINUATION/`.
- Do **not** regenerate the top-level `AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` until the
  campaign is complete (§11 says generate *after all evidence*; the tree's `runtime/` is 12 GB).
  Use `COMPREHENSIVE_CAMPAIGN_CONTINUATION/CHECKSUMS/manifest.sha256` (regenerated, 71 entries,
  verifies clean) for this batch.

## Evidence already deposited
```
COMPREHENSIVE_CAMPAIGN_CONTINUATION/
  MASTER_REPORT.md                    (partial; batches 3b–3h appended)
  EXPERIMENT_INDEX.md
  SOURCE_AND_ENVIRONMENT.md
  ACCEPTANCE_MATRIX.md
  DEPENDENCY_AND_BLOCKER_REGISTER.md
  RESUME_CHECKPOINT.md                (this file)
  EXPERIMENTS/S4-B_S4-C_persistence.md
  EXPERIMENTS/S4-A_dormant_evolution.md
  EXPERIMENTS/S4-D-F-G_lifecycle_dimension.md
  EXPERIMENTS/S3-E_resource_regeneration.md
  EXPERIMENTS/S3-D_terrain_wear.md
  EXPERIMENTS/S3-C_mining_vs_forestry.md
  EXPERIMENTS/S3-F_weather_coupling.md
  EXPERIMENTS/S3-G_actuator_interference.md
  EXPERIMENTS/S3-H_mob_behavior.md
  EXPERIMENTS/S3-I_village.md
  EXPERIMENTS/S3-J_particle_visual.md
  EXPERIMENTS/S3-K_weather.md
  EXPERIMENTS/WHOLE_RUN_OCCURRENCE_CENSUS.md
  RAW/S4_pre_restart_*.txt, RAW/S4_post_restart_*.txt, RAW/S4G_live_census_20261205.txt
  RAW/S3E_ore_census_20261205.txt
  RAW/s3d_wear_loop.txt, RAW/s3d_wear_verify.txt
  RAW/s3c_mining_forestry.txt, RAW/s3c_census_188_186.json, RAW/s3c_census_189_186.json
  RAW/s3f_weather_coupling.txt
  RAW/s3g_actuator_interference.txt, RAW/s3g_mutation_analysis.txt
  RAW/s3h_mob_behavior.txt
  RAW/s3i_village.txt
  RAW/s3j_particle_visual.txt
  RAW/s3k_weather.txt
  EXPERIMENTS/S5-A_justquests.md          RAW/S5/s5a_justquests.txt
  EXPERIMENTS/S5-B_scriptor.md            RAW/S5/s5b_scriptor.txt
  EXPERIMENTS/S5-C_jade.md                RAW/S5/s5c_jade.txt
  EXPERIMENTS/S5-D_optional_dependency.md RAW/S5/s5d_dependency_matrix.txt
  EXPERIMENTS/S5-H_registry.md            RAW/S5/s5h_registry.txt
  RAW/live_snapshots.txt              (STOPPED 22:36:35 — stable capture)
  CHECKSUMS/S4_evidence.sha256
  CHECKSUMS/manifest.sha256           (regenerated; 71 entries; covers S3-H…S3-K and all S5-*)
```

## Next actions (in order)

1. **Individual actuator coverage — DONE (all 8).** `resource_regen`/`grass_wear`/`ecological_veg`/
   `settlement` (S3-G combined), `mob_behavior` (S3-H, PARTIAL), `village` (S3-I, PASS),
   `particle_visual` (S3-J, PARTIAL PASS), **`weather` (S3-K, BLOCKED/INCONCLUSIVE — per-chunk path
   hard-skipped, A14; world-level authority runs live but the effect is not isolable).** No actuator
   remains un-covered.
2. **Stage 3 remainder — S3-L ancient ecological treatment.** Reachable only via the A9 succession
   path (still unreachable at HEALTHY with a bounded disturbance).
3. **S3-B rerun (optional).** Only if an owner-authorized way to reach STRAINED exists — the A9
   finding shows a single bounded disturbance cannot; do not silently change thresholds.
4. **Stage 5 companions (S5-A…S5-H)** — companion mods confirmed installed both sides
   (fabric-api, Jade, JustQuests, scriptor, architectury); independent of S3-B.
   **S5-A PASS, S5-B PASS, S5-C PASS, S5-D PASS (reduced subset C1/C5/C6/C7/C8), S5-H PASS — all done.**
   **S5-E/S5-F BLOCKED on A13.** **S5-G BLOCKED** (all 4 event types wired, but a live subscriber
   needs a diagnostic-listener build = separate approval; owner ruled *leave blocked* — not
   net-positive for general UTD since the mechanism is already wired + unit-covered).
   S5-D done: server stopped, JARs toggled per config, baseline restored (server 1499974, client 1502959).
5. **Stage 6 endurance (S6-A…S6-D)** — S6-B blocked pending OD-01 threshold.
6. **`MASTER_REPORT.md` — updated (Batch 4 / Stage 5 included; three interim verdicts refreshed).**
   Still *partial*, NOT the final consolidated assessment: Stage 6 (S6-A…S6-D) and S5-E/S5-F/S5-G
   remain unexercised/blocked, so the campaign is **NOT complete** and a global PASS must not be
   issued. `COMPREHENSIVE_CAMPAIGN_CONTINUATION/CHECKSUMS/manifest.sha256` regenerated (71 entries,
   verifies clean). The top-level `AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` is intentionally
   **not** regenerated (campaign incomplete).

## Known open items carried forward
S3-B FAIL (preserved); **S3-C FAIL (A9 class F — core semantic defect; A10 class D)**;
**S3-G FAIL (A12 class F — recovery↔road surface-column oscillation)**;
**S3-H `mob_behavior` BLOCKED output (A13 class G — off-by-default config gate, no live toggle)**;
A1 terrain-embedding death; A2 trace `before==after`; A4 MOVEMENT breaks blocks; A7 S3-D threshold
granularity; A8 agent ends passes at Y=0; A11 weather coupling inert (chunk-level stress is ≈0.59 —
see A15 refinement); A14 `weather` actuator hard-skipped in live dispatch; **A15 persistent rain with
0 UTD weather transitions (effect not isolable — E/F, owner question)**; **A16 region persistence
reload across the S5-D restarts (only identities {1,2} restored; 11/12 did not reload — E, owner
question; see census §6.3)**; G-11; G-13; WP3-B units; WP5 S-channel; OD-01 MSPT.

---

## ADDENDUM — 2026-12-06 — PASS FREEZE / CAMPAIGN RECONCILIATION (additive)

A campaign-evidence freeze and reconciliation has been completed (no Minecraft launched, no
production source changed). Scope for the next live session is now defined **additively** in the
appended `demo/slim/live_campaign` amendment `CAMPAIGN STATUS RECONCILIATION AND PASS FREEZE`:

- **Do not rerun** the 19 frozen PASS experiments (S1-A/B/C/D, S2-A/B/C/D/E, S3-A/D/E/I, S4-C,
  S5-A/B/C/D/H) merely to regenerate evidence.
- **Eligible for the next phase (independent, no semantics change):** S4-A (complete unload/control),
  S4-E, S6-A, S6-C, and the S3-J rendered-visual capture.
- **Suspended (dependency unresolved):** S3-L + S4-B (A9/S3-B), S3-H/S5-E/S5-F (A13), S3-K (A14/A15),
  S4-D/S4-F/S6-D (OBS-1 instrumentation), S4-G (OBS-2), S6-B (OD-01), S5-G (needs a build).
- **Do not repeat the known FAILs** (S3-B, S3-C, S3-G).
- **Next live session start:** per the campaign's own guidance, do not restart from S1; the server
  and client must be relaunched first (all stopped).
- Freeze/reconciliation artifacts: `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/`.

