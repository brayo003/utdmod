# UTD Run 1 — Final Report (Evidence Package)

**Status: `RUN1_INCOMPLETE — S3-B GATE FAILED (SURFACE TREATMENT); DEPENDENT STAGES NOT EXERCISED`**

This is an additive report. The earlier `FINAL_REPORT.md` (2026-11-27) is preserved unchanged; this
file is the Run 1 (2026-12-05) result.

---

## 1. Executive summary

Run 1 resumed at **S3-B** in a brand-new disposable world (`world_run1_s3b`, seed `20261205`) with a
jar rebuilt from the current working tree and deployed identically to server and client.

The long-standing harness blocker was resolved: a client-linked Baritone mining intervention
completed with **104 independently observed in-chunk `dark_oak_log` removals** (`verified=true`) and
the client logged `[Baritone] Have 100 valid items`. The disturbance was recorded as **FORESTRY**
(104 semantic events), and endogenous recovery began **1,201 ticks** after the cut stopped.

However, the **surface-treatment acceptance did not pass**: the fresh region stayed `HEALTHY`
(`degradation=0`, mean tension ≈0.04 vs `STRAINED=0.35`), so no `COARSE_DIRT`, `DEAD_BUSH`, or
irregular degradation pattern appeared. The control region was independent and exactly unchanged.

Because S3-B is a mandatory stage gate and its surface criterion failed, the dependent Stage 3–6
experiments were **not** started (stage-gate suspension). The correct overall status is incomplete.

## 2. Git HEAD and repository integrity

| field | value |
|---|---|
| branch | `defect-correction-baseline` |
| HEAD (pre and post) | `a63713efcdd286e643ed9a331043da7b9556f75f` |
| working tree | dirty before and after; owner-owned modifications preserved |
| commits / resets / cleans / stashes | none performed |

The campaign header names `main`; the repository remains on the pre-existing
`defect-correction-baseline` branch, unchanged. No historical evidence was deleted or rewritten.

## 3. Runtime and mod versions

| component | value |
|---|---|
| Minecraft | 1.20.4 |
| Fabric Loader | 0.18.1 |
| Fabric API | 0.97.3+1.20.4 |
| Java | OpenJDK 17.0.17 |
| UTD | `utdmod-1.4.0-road-ecology.jar`, sha256 `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605`, 3,043,075 B |
| Baritone | 1.10.4 |
| Companions | architectury 11.1.17, Jade 13.3.1, JustQuests 0.5.3, scriptor 1.2.1 |

The same jar hash is installed in `runtime/server/mods/` and `runtime/client_utd/mods/`. The
previous stale jar is retained as `*.jar.bak-pre-run1`.

## 4. Worlds and experiment identifiers

| item | value |
|---|---|
| world | `world_run1_s3b` (fresh) |
| seed | `20261205` |
| spawn / relocation | forest at `4.5,74,0.5` → dark forest, `setworldspawn -472,72,392` |
| treatment chunk | `(-30,24)` |
| control chunk | `(-28,25)` |
| experiments | `utd-1-mining` (COMPLETED), `utd-2-mining` (FAILED, chunk exhausted) |

## 5. Approved owner-decision configuration

| decision | applied value |
|---|---|
| OD-01 | median ≤25 ms, P99 ≤45 ms, TPS ≥19.0, 64 regions, 500-tick window (S6-B not reached) |
| OD-06 | `MobConditioningConfig.enabled=false` |
| modal decay | Option X / Formulation A; recurrence untouched |
| S-channel | `substrateEcologicalStructuralResistanceEnabled=false` |
| modal | `UTDConfig.modalEnabled=false` |

No configuration value was altered for any experiment.

## 6. Existing evidence reused (not rerun)

- S1-A…S1-D — `STAGE1/`
- S2-A…S2-E — `STAGE2/`
- Milestones M1–M5 — engineering/offline reports reviewed (M4 AWE-7 reference, M5 live-ready)
- Offline completion WP1–WP7 — `OFFLINE_COMPLETION/MASTER_REPORT.md`, `RESUME_HERE.md`

## 7. Results for each applicable experiment

| experiment | verdict | basis |
|---|---|---|
| S3-B — forestry disturbance surface treatment | **FAIL** | delivery/FORESTRY/recovery/control PASS; COARSE_DIRT/DEAD_BUSH/pattern FAIL or NOT EXERCISED — see `CAMPAIGN_EVIDENCE/S3-B/S3-B_REPORT.md` |
| S3-B — ANCIENT sub-requirement | **NOT EXERCISED** | fresh region `maturity 0.0511`, `age 500`; source rule requires `>2.25` and `>3200` |
| S3-C … S3-L | **BLOCKED** | S3-B mandatory gate failed (stage-gate suspension) |
| S4-A … S4-G | **BLOCKED** | dependent on Stage 3 gate |
| S5-A … S5-H | **BLOCKED** | dependent on Stage 3/4 gate |
| S6-A … S6-D | **BLOCKED** | dependent on prior stages; no OD-01 load run performed |

No experiment was marked PASS from server-only evidence where a client was required, and no
registration was treated as functional proof.

## 8. Deviations from the campaign

1. **Biome relocation.** Spawn was an acceptable forest, but the prescribed 100-log in-chunk request
   cannot be satisfied in a typical forest chunk (~28–37 oak logs). The player was relocated to a
   dark forest whose chunk contains 228 `dark_oak_log`, and `dark_oak_log` was used as the dominant
   log type (explicitly allowed: "replace oak_log with the dominant log type"). All chunks visited
   during relocation are recorded in the S3-B report.
2. **Two cuts instead of one.** A second cut was attempted to reach `SEVERELY_DEGRADED` (campaign
   step 6). It failed because the chunk was exhausted; it is recorded as FAILED, not success.
3. **Control offset.** The harness control offset `(2,1)` was chosen so the harness control chunk
   equals the independently censused control `(-28,25)`, rather than the default `(4,0)`.

## 9. Failures and diagnosed causes

| failure | cause |
|---|---|
| Prior `utd-1-mining` `observed_removals=0` / timeout | deployed jar predated harness fixes and the target chunk did not contain the requested block; resolved by rebuild + dense dark-oak chunk. Run 1 credits 104. |
| `[UTD] Rejected agent registration for agent0: no pending reservation` | legacy research-agent path on join, unrelated to the client-linked harness; benign, recorded. |
| S3-B surface treatment absent | region never reached `STRAINED`; ecology policy selected RECOVERY (`mined ≥ 80`, low tension). See `S3B_LIVE_OBSERVATION_ADDENDUM.md`. |
| `utd-2-mining` FAILED | target chunk exhausted; Baritone mined outside the chunk; ledger correctly credited 0. |
| Census helper misclassified dark oak | analysis tooling only; `s3_surface_census.py` extended for dark-oak/jungle/acacia. No simulation impact. |

## 10. Performance results under OD-01

Not measured. S6-B (64 regions, 500-tick window) was not reached because the S3-B gate failed. No
headless number is substituted for live performance.

## 11. Complete acceptance matrix

| stage | status |
|---|---|
| S1-A…D | reused PASS evidence (prior) |
| S2-A…E | reused PASS evidence (prior) |
| S3-A | reused (prior) |
| **S3-B** | **FAIL (surface); delivery/recovery/control PASS** |
| S3-C…S3-L | NOT EXERCISED (gate) |
| S4-A…S4-G | NOT EXERCISED (gate) |
| S5-A…S5-H | NOT EXERCISED (gate) |
| S6-A…S6-D | NOT EXERCISED (gate) |

## 12. Structural fixes

None to simulation code. Changes made in this run:

- Rebuilt `build/libs/utdmod-1.4.0-road-ecology.jar` from the current tree and deployed to server+client (old jar backed up as `.bak-pre-run1`).
- `runtime/server/server.properties`: `level-name=world_run1_s3b`, `level-seed=20261205` (backup `.pre-run1.bak`).
- Renamed old world `world_s3b_fresh` → `world_s3b_fresh.pre-run1` (preserved, not deleted).
- Analysis tooling (non-simulation): added dark-oak/jungle/acacia support to `runtime/s3_surface_census.py`; added `runtime/chat.sh`.
- Created additive reports: `RUN1_EXECUTION_PREFLIGHT.md`, `CAMPAIGN_EVIDENCE/S3-B/`, `S3B_LIVE_OBSERVATION_ADDENDUM.md`, this report.

No simulation equation, coefficient, threshold, rate, coupling, actuator trigger, default, or
AWE-7 numerical reference was changed.

## 13. Remaining work

1. Owner decision on the S3-B surface-treatment observation (accept-as-intended, investigate as
   semantic defect, or supply a pre-degraded baseline world for a re-run).
2. Depending on that decision: complete S3-B surface/ANCIENT evidence, then S3-C…S3-L, S4-A…S4-G,
   S5-A…S5-H, S6-A…S6-D in the campaign's prescribed order.
3. OD-01 live performance run (S6-B) after Stage 3–5 gates pass.

## 14. Evidence manifest and checksum verification

Primary package: `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/S3-B/`

- `S3-B_REPORT.md`
- `census/{treatment,control}_{t0,final,final2}.json`
- `logs/{pre_setup,pre_intervention_state,post_run_state}.txt`, `logs/run1_server.log`
- `utd-1-mining-report.md`, `utd-2-mining-report.md`
- `screenshots/{pre,post}_forestry_overview.png`
- Live telemetry (server-side): `runtime/server/utd_logs/semantic_telemetry/…/semantic.jsonl`
  (104 FORESTRY events), `runtime/server/logs/utd_experiments/…/experiment.jsonl`,
  `runtime/server/utd_logs/causal_mutations/…/mutations.jsonl`

Jar checksum: `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` (server = client).

## 15. Final verdicts (kept separate)

- **Engineering validation:** harness fix verified — client-linked Baritone delivery and the
  independent block ledger now agree (104/100, `verified=true`). IMPROVED; not a full campaign PASS.
- **Live runtime validation:** forestry disturbance and recovery are demonstrated; the required
  degradation surface treatment is **not** demonstrated. **FAIL for S3-B surface acceptance.**
- **Demonstration readiness:** **NOT READY** — the headline forestry surface effect is not observed
  in a fresh region, and Stages 3–6 remain unexercised.

**Accurate final status:** `RUN1_INCOMPLETE — S3-B GATE FAILED (SURFACE TREATMENT); DEPENDENT STAGES NOT EXERCISED`.
