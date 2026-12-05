# S3-B Defect Correction Acceptance Test Matrix

**Date:** 2026-12-05  
**Branch:** `defect-correction-baseline` @ `a63713e`  
**Purpose:** Explicit test specifications for each defect correction. Tests are deterministic, use production Java classes where possible, and require no Minecraft launch for L1–L3 layers.

---

## Test Layer Definitions

| Layer | Scope | Constraint |
|-------|-------|------------|
| **L1 — Pure Dynamics** | SuccessionModel, VisualPattern, DisturbanceInterpreter, H-recurrence, latency math | Pure functions; no world, no NBT, no clock, no randomness. Fixed seeds only. |
| **L2 — Serialization** | SuccessionState, LocalEcologyState, RegionPersistentState round-trip, schema migration | In-memory NBT or temp file; no server. Deterministic field order (LinkedHashMap). |
| **L3 — Replay** | Disturbance bus apply/ack/retire/replay over simulated queue | Deterministic ordered maps; inject crashes as exceptions at save boundaries. |
| **L4 — Fault Injection** | Atomic save at each point; reload; assert old-or-new | Fault wrapper around `RegionPersistentState.save()`; in-memory FS or temp dir. |
| **L5 — Live Validation** | Full Minecraft run with harness | Requires owner authorization; separate campaign phase. |

**All tests must be deterministic:** fixed seeds, no wall-clock reads, no hash-map iteration order dependence, no `PersistentStateManager` map order dependence.

---

## D1 — Recovery Latency Tests

### L1: Pure Dynamics

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D1-L1-01** | Healthy state (D=0, R=0, H=0) | `update(state, energy=0.1667, support=1.0, tick=1000)` | `DEGRADE`; `lastDisturbanceTick=1000`; `D≈0.1167` (S=0.5) | `lastDisturbanceTick` not set; wrong D |
| **D1-L1-02** | State after 1 tree (D=0.1167, H>0) | `update(state, energy=0, support=1.0, tick=1100)` (Δt=100 < latency 330) | `HOLD`; recovery NOT started | `RECOVER` returned; R increased |
| **D1-L1-03** | State after 1 tree (D=0.1167) | `update(state, energy=0, support=1.0, tick=1330)` (Δt=330 ≥ latency) | `RECOVER`; R increased; D decreased | `HOLD` returned; latency not satisfied |
| **D1-L1-04** | State D=2.15, H=0.53, tick=24808 | Quiet steps: tick=24850, 24892, 24934... | `HOLD` until tick≥25646 (latency 838) | Recovery starts before latency |
| **D1-L1-05** | State D=2.15, tick=24808 | Sustained disturbance every 143 ticks (0.14 trees/s) | `DEGRADE` each event; `HOLD` between; NO recovery | Any `RECOVER` during active cutting |
| **D1-L1-06** | State D=3.5 (SEVERELY_DEGRADED) | Quiet for 1300 ticks | Recovery starts ≤ tick+1300; completes within 2000 ticks of last disturbance | Recovery >2000 ticks; or doesn't start |
| **D1-L1-07** | State D=4.0 (FRACTURED) | Quiet for 1300 ticks | Latency = 300+250×4=1300; recovery starts at tick+1300 | Latency ≠ 1300 |
| **D1-L1-08** | State D=0.05 (EARLY_DISTURBANCE) | Quiet for 330 ticks | Latency = 300+250×0.05≈313; recovery at tick+313 | Latency wrong |
| **D1-L1-09** | State with `support=0` | Quiet for 5000 ticks | `HOLD` (no recovery without support) | `RECOVER` with support=0 |
| **D1-L1-10** | `recoveryQualified(state, tick)` called directly | Various (D, tick-lastDisturbance) | Matches `disturbanceFreeTicks ≥ latency(D)` exactly | Predicate mismatch |

### L2: Serialization

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D1-L2-01** | `SuccessionState` with `lastDisturbanceTick=12345`, `history=0.5`, `historyUpdateTick=1000` | `toNbt()` → `fromNbt()` | All fields identical; `lastDisturbanceTick=12345` preserved | Field lost or changed |
| **D1-L2-02** | `LocalEcologyState` with `succession.lastDisturbanceTick=12345` | `copy()` → new instance | Copy has identical `lastDisturbanceTick` | Field lost in copy |
| **D1-L2-03** | `LocalEcologyState` with `lastDisturbanceTick=12345` | `toNbt()` → `fromNbt()` | Loaded state has `lastDisturbanceTick=12345` | Field lost in NBT round-trip |
| **D1-L2-04** | `SuccessionState` missing `lastDisturbance` key (legacy) | `fromNbt()` | Loads healthy default; `lastDisturbanceTick=0` | Crash or wrong value |

### L3: Replay (Disturbance Bus)

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D1-L3-01** | Bus with packet (seq=5, energy=0.1667, type=FORESTRY) | Local consumer replay | `LocalEcologyState.freshDisturbance += 0.1667`; `lastDisturbanceTick` updated | Local state not updated |
| **D1-L3-02** | Bus with packets seq=1..5 applied, ack=5 | Crash simulation: reload before save | Packets 1..5 replayed; each applied once; ack=5 | Double-apply or lost packet |
| **D1-L3-03** | Regional + local consumers, different acks | Replay | Each consumer applies only `seq > ack`; packet retires when both acks pass | Consumer skips or double-applies |

---

## D2 — H-Recurrence Tests

### L1: Pure Dynamics

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D2-L1-01** | H=0, dt=0.8s | `U_step=0.1489` (single event) | `b=0.200165`; `H1=0.594772` | Value mismatch >1e-9 |
| **D2-L1-02** | H=0.5, dt=0.8s | `U_step=0.1489` | `H1=0.594772` (from DESIGN_DECISIONS §4.6) | Value mismatch |
| **D2-L1-03** | H=1.0, dt=0.8s | `U_step=2.0` (MAX_PER_STEP) | `H1=a=0.9911505` (saturation: only decay) | H1 > a or H1 < a |
| **D2-L1-04** | H=0, dt=0.8s | `U_step=0` (quiet step) | `H1=0` | H1 ≠ 0 |
| **D2-L1-05** | H=0.5 | Two events in same step: `e1=0.05, e2=0.1489` | `b_combined = 1-exp(-1.5×0.1989)=0.257958`; `H1 = a*(0.5 + 0.5*b_combined)` | Sequential injection differs from sum-then-inject |
| **D2-L1-06** | H=0.5, T=9 steps between events, U=0.1489 | Iterate 9 quiet + 1 event to equilibrium | `H* = 0.758214` (DESIGN_DECISIONS §4.3 B row) | H* mismatch >1e-4 |
| **D2-L1-07** | H=0.758214 (equilibrium) | Quiet steps only | H decays: `H_t = H* × a^t` | Decay not exponential with base a |
| **D2-L1-08** | H=0.758214 | Wait until H < 0.30 | Steps = ceil(ln(0.30/0.7582)/ln(a)) = 75 steps | Gate threshold wrong |
| **D2-L1-09** | H=0.53 (post-disturbance Run 1) | Quiet steps | Gate `q = clamp(1-H/0.3,0,1)` = 0 until H<0.30 | q > 0 while H ≥ 0.30 |
| **D2-L1-10** | H=0.758214 | Gate check | `q = 0` (H > H_q) | q > 0 |
| **D2-L1-11** | H=0.25 | Gate check | `q = 1 - 0.25/0.3 = 0.1667` | q mismatch |
| **D2-L1-12** | H=0 | Gate check | `q = 1.0` | q ≠ 1.0 |
| **D2-L1-13** | Multiple events in one step | Sum energies before injection | Same result regardless of event order | Order-dependent H1 |

### L2: Integration with SuccessionModel.update()

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D2-L2-01** | Healthy state | `update(state, energy=0.1667, support=1.0, tick)` | H updated; `DEGRADE` returned; `lastDisturbanceTick` set | H not updated; wrong transition |
| **D2-L2-02** | State with H=0.758, D=2.0 | `update(state, energy=0, support=1.0, tick+42)` | `HOLD` (q=0); D unchanged | `RECOVER` returned |
| **D2-L2-03** | State with H=0.25, D=2.0 | `update(state, energy=0, support=1.0, tick+42)` | `RECOVER` (q>0); D decreases | `HOLD` returned |
| **D2-L2-04** | State with H=0.758, D=2.0, tick=24808 | Quiet steps until H<0.30 (~75 steps) | First `RECOVER` at step where H<0.30 | Recovery before/after H-gate |
| **D2-L2-05** | State with D=2.15, H=0.53 | Sustained disturbance every 9 steps | H stays >0.75; q=0; D accumulates | Recovery during disturbance |

---

## D3 — VisualPattern Exposure Tests

### L1: Pure Dynamics

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D3-L1-01** | Severity 1, G=1.0, V=0.0, R=0.0 | `degradationPlan(seed, x, z, 1, 1.0, 0.0, false)` | `exposeGround` where `intactness < 0.06` | Target mismatch |
| **D3-L1-02** | Severity 2, G=1.0, V=0.0, R=0.0 | `degradationPlan(seed, x, z, 2, 1.0, 0.0, false)` | `exposeGround` where `intactness < 0.22` | Target mismatch |
| **D3-L1-03** | Severity 2, G=0.97, V=0.0, R=0.811 | `degradationPlan(seed, x, z, 2, 0.97, 0.0, false)` | `exposureTarget = 0.22 × 0.266 = 0.0585` | Target mismatch |
| **D3-L1-04** | Dark forest biome, severity 2, corrected params | `degradationPlan(..., biome=DARK_FOREST)` | `exposureTarget ≥ 0.15` (with biome factor 1.3, refuge 0.7) | Target < 0.15 |
| **D3-L1-05** | Severity 3, corrected params, dark forest | `degradationPlan(..., biome=DARK_FOREST)` | `exposureTarget ≥ 0.30` | Target < 0.30 |
| **D3-L1-06** | Intactness field (dark forest chunk -30,24) | Sample 256 columns at severity 2 corrected | ≥ 10 columns with `exposeGround=true` | 0 columns expose |
| **D3-L1-07** | Same chunk, severity 3 corrected | Sample 256 columns | ≥ 40 columns with `exposeGround=true` | < 20 columns |
| **D3-L1-08** | Plains biome, severity 2, corrected params | `degradationPlan(..., biome=PLAINS)` | `exposureTarget ≈ 0.16` (factor 1.0) | Target ≠ baseline |
| **D3-L1-09** | `thinCover` at severity 2 | `degradationPlan(seed, x, z, 2, 0.97, 0.0, false)` | `thinningTarget = 0.60 × 0.55 = 0.33` | Target mismatch |
| **D3-L1-10** | `deadBush` at severity 2 | 1000 samples at severity 2 | ~10% have `deadBush=true` (chance=0.10) | Rate ≠ 0.10 ± 0.02 |

### L5: Live Validation (Requires Authorization)

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D3-L5-01** | Fresh dark forest world, pre-STRAINED region | 50 dark_oak_log via harness | COARSE_DIRT ≥ 10; DEAD_BUSH ≥ 2 | 0 coarse_dirt or 0 dead_bush |
| **D3-L5-02** | Fresh plains world, pre-STRAINED region | 50 oak_log via harness | COARSE_DIRT ≥ 15; DEAD_BUSH ≥ 3 | 0 coarse_dirt |
| **D3-L5-03** | Healthy region (DORMANT), forestry only | 100 logs | Recovery within 2000 ticks; NO coarse_dirt | COARSE_DIRT appears in healthy region |

---

## D4 — Disturbance Energy Accounting Tests

### L1: Pure Dynamics

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D4-L1-01** | `DisturbanceInterpreter.interpret(prev, curr)` | `treesCut: 0→5, blocksMined: 0→100` | `forestry=0.833, mining=2.0, total=2.833` | Values mismatch |
| **D4-L1-02** | `LocalEcologyState.addDisturbance()` | 5×FORESTRY(0.1667) + 99×MINING(0.02) | `freshDisturbance=2.833` (clamped to 2.0) | Sum mismatch |
| **D4-L1-03** | `ChunkTensionManager.addForestryTension` | 5×matureTree + 99×felledLog | Total impulse = 5×0.025 + 99×0.015 = 1.61 | Impulse mismatch |
| **D4-L1-04** | `TensionEvents` tree dedup | Log breaks at adjacent positions within 200 ticks | First = FORESTRY (matureTree=true), rest = MINING (matureTree=false) | Classification wrong |
| **D4-L1-05** | `ResearchPerturbationBridge` semantic telemetry | 5 mature + 99 felled | 5 `FORESTRY: mature_tree` + 99 `MINING: felled_log` | All labeled FORESTRY |

### L2: Integration

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D4-L2-01** | Full event chain: break log → telemetry → energy → local state | 1 mature tree (6 logs) | RegionHistory: treesCut=1, blocksMined=5; Local energy: 0.1667 + 5×0.02 = 0.2667 | Mismatch in any counter |

---

## D5 — Ecological Stability Tests

### L1: Pure Dynamics

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D5-L1-01** | Healthy state (S=0.5) | 1 `DEGRADE` step (energy=0.1667) | `S = 0.5 - 0.1667×0.10 = 0.483` | S mismatch |
| **D5-L1-02** | State D=1.0, S=0.5 | 1 `RECOVER` step (support=1.0, regen=1.0) | `increment=0.25`; `S = 0.5 + 0.25×0.08 = 0.52` | S mismatch |
| **D5-L1-03** | State S=0.5 | 100 quiet `RECOVER` steps (support=1.0) | **Option A:** S→0.3+0.7×substrateS; **Option B:** S→0.5 (baseline); **NOT** S→1.0 | S > 0.8 after 100 steps |
| **D5-L1-04** | State S=0.9989 (Run 1 final) | 1 `DEGRADE` step (energy=0.1667) | Damage = 0.1667 × (1-0.6×0.9989) = 0.0667 | Damage ≠ 0.0667 |
| **D5-L1-05** | State S=0.5 | 1 `DEGRADE` step (energy=0.1667) | Damage = 0.1667 × (1-0.6×0.5) = 0.0833 | Damage ≠ 0.0833 |
| **D5-L1-06** | State S=1.0 (max) | 1 `DEGRADE` step (energy=0.1667) | Damage = 0.1667 × (1-0.6×1.0) = 0.0667 | Damage > 0.0667 |
| **D5-L1-07** | Repeated cycle: 1 tree → 100 quiet → 1 tree → 100 quiet (10 cycles) | **Option A:** S oscillates around substrate target; **Option B:** S→0.5 during quiet | S at cycle 10 ≤ 0.7 | S ratchets toward 1.0 |

### L2: Serialization

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D5-L2-01** | `SuccessionState` with `ecologicalStability=0.75` | `toNbt()` → `fromNbt()` | `stability=0.75` preserved | Field lost |

---

## D6 — Regional Policy / Local Succession Tests

### L1: Pure Dynamics

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D6-L1-01** | Region DORMANT, meanT=0.03, treesCut=5, blocksMined=80, lowTensionTicks=95 | `selectPolicyInternal(...)` | `RECOVERY` (trees≥16, lowTension≥40, meanT<0.35) | Policy ≠ RECOVERY |
| **D6-L1-02** | Region STRAINED, meanT=0.4, treesCut=30 | `selectPolicyInternal(...)` | `STRAINED` (substrate stressed) | Policy = RECOVERY |
| **D6-L1-03** | Region RECOVERY, local succession DEGRADED (D=2.1), effectiveStage DEGRADED | `applySuccessionAction(policy=RECOVERY, local=DEGRADED, effective=DEGRADED)` | Severity = max(0, 2) = 2 → `applyStrained` | Severity = 0 (recovery routing) |
| **D6-L1-04** | Region RECOVERY, local succession DEGRADED (D=2.1), effectiveStage EARLY_RECOVERY (blended) | `applySuccessionAction(...)` | Severity = max(0, 1) = 1 → `applyEarlyDisturbance` (NOT recovery) | Recovery routing triggered by blended stage |
| **D6-L1-05** | Region RECOVERY, local succession EARLY_RECOVERY | `applySuccessionAction(...)` | Recovery routing (authoritative local is recovering) | Degradation routing |
| **D6-L1-06** | Region GROWING, local HEALTHY | `applySuccessionAction(...)` | Severity = 0 → `applyGrowing` | Degradation routing |

### L2: Integration

| Test ID | Preconditions | Inputs | Expected Output | Failure Condition |
|---------|---------------|--------|-----------------|-------------------|
| **D6-L2-01** | Region RECOVERY, local DEGRADED, neighbor HEALTHY (blended EARLY_RECOVERY) | Full surface step | Surface applies severity 2 (applyStrained), NOT recovery | visual_restored incremented instead of visual_exposed |

---

## Cross-Defect Integration Tests

| Test ID | Defects Covered | Scenario | Expected Outcome |
|---------|-----------------|----------|------------------|
| **INT-01** | D1, D2, D5 | Sustained forestry 0.14 trees/s for 500 ticks | D accumulates to ≥2.5; zero recovery steps; S≤0.6 |
| **INT-02** | D1, D2, D3 | Local reaches DEGRADED (D=2.1), dark forest biome | Surface step: COARSE_DIRT ≥ 5, DEAD_BUSH ≥ 1 |
| **INT-03** | D1, D2, D4 | 100 logs delivered | Semantic telemetry energy = RegionHistory energy = Local energy = 2.81 |
| **INT-04** | D1, D2, D5, D6 | Region RECOVERY, local DEGRADED, neighbor HEALTHY | Surface applies severity 2 (applyStrained), not recovery |
| **INT-05** | D1, D2, D3, D5 | Full S3-B: 100 logs in fresh dark forest + pre-STRAINED region | COARSE_DIRT ≥ 10, DEAD_BUSH ≥ 2, region STRAINED or local SEVERELY_DEGRADED |
| **INT-06** | D1, D2, D3, D5, D6 | Full S3-B: 100 logs in fresh dark forest (NO pre-STRAINED) | Local reaches DEGRADED (D≈2.0); COARSE_DIRT ≥ 5; region stays DORMANT |

---

## Test Execution Requirements

### L1–L3: Automated Unit/Integration Tests
- **Framework:** JUnit 5 + Fabric Test (headless)
- **Determinism:** All tests use fixed seeds (`worldSeed=20261205`, `identity=1`, `step=0`)
- **No Minecraft:** Pure Java classes only; mock `ServerWorld` where needed
- **CI Gate:** All L1–L3 tests must pass before L4/L5 authorization

### L4: Fault Injection Tests
- **Framework:** Custom fault wrapper around `RegionPersistentState.save(File)`
- **Injections:** Before write, during write, after write/force, after move, after setDirty
- **Verification:** Reload from file; assert per-consumer apply count and energy invariant

### L5: Live Validation
- **Prerequisites:** All L1–L4 tests pass; owner authorization recorded
- **World:** Fresh disposable world, seed `20261205`, dark forest target
- **Harness:** `/utdharness start mining "minecraft:dark_oak_log" 100`
- **Measurement:** Census pre/post; semantic telemetry; visual counters; substrate state
- **Pass Criteria:** Per D3-L5-01, D3-L5-02, D3-L5-03

---

## Evidence Requirements Per Test

| Layer | Evidence Artifact |
|-------|-------------------|
| L1 | Test output (stdout/JSON) with input parameters and return values |
| L2 | NBT dumps before/after round-trip; field-by-field comparison |
| L3 | Replay log showing packet sequence, ack values, apply counts |
| L4 | File system state at each injection point; reload verification |
| L5 | Census JSONs, semantic.jsonl, visual counters, substrate snapshots, screenshots |

---

## Regression Protection

| Historical Evidence | Must Remain Byte-Identical |
|---------------------|---------------------------|
| AWE-7 reference digest | No — expected to change with corrections |
| WP1–WP7 headless corpus | Yes — headless tests must produce identical outputs |
| Prior S3-B Run 1 evidence | Yes — read-only, never modified |
| Deployed JAR (session-01) | Yes — preserved as `.bak-pre-run1` |
| `FINAL_DESIGN_DECISIONS.md` | Yes — design record unchanged |
| `OWNER_APPROVAL_RECORD.md` | Yes — decisions unchanged |

**New evidence to generate:**
- Updated AWE-7 reference (after corrections deployed and validated)
- L1–L4 test corpus (deterministic, versioned)
- Live Run 2 evidence (if authorized)