# LIVE_EXPERIMENT_VALIDITY_AUDIT.md
## Post-Live Forensic Audit — Live Experiment Validity

---

## Deployment and Infrastructure: VALID

The mod launched, the server started cleanly, the client joined, and the causal telemetry session ran without interruption. The JAR identity is consistent throughout.

---

## Per-Scenario Validity Classification

### S3-B

| Criterion | Classification | Detail |
|-----------|---------------|--------|
| Technically successful Minecraft launch | ✅ | Server started, client joined, region formed |
| Experiment attempted | ✅ | 3 harness runs initiated |
| Experiment validly executed | ❌ | No harness reached COMPLETED; 5/100 blocks counted in utd-2 |
| Acceptance criteria met | ❌ | COARSE_DIRT=0, visual_exposed=0, dead_bush=0 |
| Positive partial evidence | ✅ | Staged recovery ladder confirmed live; 2 ground restorations confirmed |
| Control independence | ❌ | No matched control chunk with matching substrate state recorded |

**Validity verdict**: The launch was valid; the experiment was not. The harness failures make the disturbance delivery unquantifiable. The partial evidence (recovery ladder) is genuine but does not satisfy the acceptance criteria.

**Deviation impact on results**: The harness count (5 blocks) contradicts the causal telemetry (102 log breaks). The causal telemetry is the more reliable record — it records every AFTER_BLOCK_BREAK event at the server level. Even so, 102 log breaks spread over ~1,800 ticks at non-uniform intervals was insufficient to push the region past EARLY_DISTURBANCE reliably.

---

### S3-C

| Criterion | Classification | Detail |
|-----------|---------------|--------|
| Technically successful launch | ✅ | Player teleported to new sites |
| Forestry arm executed | ❌ | utd-4: 0/100 blocks; player never moved to site |
| Mining arm executed | ⚠️ DEVIATION | Used oak_leaves instead of stone; classified as MINING disturbance but wrong treatment target |
| Mining arm disturbance delivered | ✅ | 322 leaves, 11 logs, 6 grass — region reached FRACTURED |
| Comparison valid | ❌ | Forestry arm produced no treatment; comparison impossible |
| Acceptance criteria met | ❌ | No COARSE_DIRT in forestry area, no GRAVEL in mining area |

**Validity verdict**: The forestry arm was not executed. The mining arm was executed with a non-equivalent target. No valid comparison between the two treatment types was produced.

---

### S3-G

| Criterion | Classification | Detail |
|-----------|---------------|--------|
| Technically successful launch | ✅ | Setup, injection, and 5000-tick window completed |
| Wool structures correctly placed and verified | ✅ | 18/18 at both depths |
| Stone injection executed | ✅ | `utdserver mineat -1 -2 minecraft:stone 200` → `mined=200 COMPLETED` |
| 5000-tick observation window ran | ✅ | ticks 29,346–34,499 |
| Safety criterion met | ✅ | 0 structure mutations |
| No-toggling in this window | ✅ | 0 toggled positions |
| All 8 actuators fired | ❌ | 4/8 families |
| Decision D arbitration | ❌ | Unimplemented; toggling demonstrated elsewhere in same world |

**Validity verdict**: The setup and execution were valid. The safety criterion genuinely passed. The actuator coverage criterion and arbitration criterion genuinely failed. The window result is not an artifact.

---

## Protocol Deviations and Their Impact

| Deviation | Impact on validity |
|-----------|-------------------|
| Baritone standalone jar removed (utd-1 fix) | utd-2–utd-5 had working Baritone API; not a validity issue for those runs |
| utd-4 forestry arm: 0 removals (Baritone pathfinding failure) | Invalidates S3-C forestry comparison entirely |
| utd-5 mining arm: oak_leaves instead of stone | S3-C mining arm is not equivalent to spec; GRAVEL production not tested |
| Single world for all three scenarios | Region/substrate state accumulated across scenarios; this is a contamination risk but the S3-B, S3-C, and S3-G targets used different chunks and were temporally separated |
| No matched control chunk (S3-B) | Causality claim for S3-B is unverifiable; partial evidence stands but cannot be attributed |

---

## Distinguishing the Four Claims

| Claim | Evidence status |
|-------|----------------|
| Technically successful Minecraft launch | ✅ **Established** — server/client started, player joined, entities loaded |
| Experiments were executed | ⚠️ **Partial** — S3-G fully executed; S3-B harnesses failed; S3-C forestry arm not executed |
| Experiments were valid | ❌ **Not established for S3-B/S3-C** — harness failures and target deviations |
| Acceptance criteria satisfied | ❌ **None of the three scenarios** |
