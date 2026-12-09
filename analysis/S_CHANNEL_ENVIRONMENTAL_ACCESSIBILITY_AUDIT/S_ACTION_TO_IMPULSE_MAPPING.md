# S_ACTION_TO_IMPULSE_MAPPING

**UTD-MARL — S-CHANNEL ENVIRONMENTAL ACCESSIBILITY AUDIT**
Deliverable §3 / §10.1 — trace of every environmental action to its substrate input.

Scope rules honoured: read-only; no Minecraft launch; no new gameplay; no production
changes; no parameter tuning; no modification to existing audit deliverables. Every
value below is either read from frozen source or reconstructed from archived telemetry.
Evidence tiers: **DIRECTLY OBSERVED** / **RECONSTRUCTED** / **BOUNDED INFERENCE** /
**UNOBSERVABLE**.

---

## 0. The single production entry path (shared by all actions)

Every environmental disturbance reaches the substrate through one bridge:

```
event source  →  ResearchPerturbationBridge.apply*Perturbation(...)
              →  PerturbationRecorder.record + ExperimentLogger.logPerturbationEvent
              →  if (!ResearchConfig.isEnabled(type)) return false
              →  ChunkTensionData.addInstantaneousImpulse(chunkPos, amount)   // merge-sum
              →  applyAspectContributions(...)
```

- `ChunkTensionData.addInstantaneousImpulse` **accumulates**: `instantaneousImpulses.merge(pos, amount, Double::sum)`
  ([ChunkTensionData.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ChunkTensionData.java#L514-L524)).
- The accumulator is drained once per integration step by `consumeInstantaneousImpulse(pos)`
  ([ChunkTensionData.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ChunkTensionData.java#L771-L773)),
  which is the `externalInput` fed to `FieldDerivative.computeUnified`.
- Integration cadence = **5 ticks** (`SessionProvenance.INTEGRATION_CADENCE_TICKS = 5`), i.e. **dt = 0.25 s**.

**Therefore:** impulses emitted between two integrations are **summed**, not replaced. A
per-tick locomotion event therefore deposits `5 × per-tick amount` into a single
integration step if the player stays in one chunk for all five ticks — a fact that
materially changes the §4/§5 analysis (see `S_BURST_EWMA_ACCESSIBILITY.md`).

---

## 1. Per-action schema (9 fields)

Legend for the schema: **S**=Source class.method · **T**=Trigger · **I**=input impulse
calculation · **F**=Frequency · **X**=Spatial scope · **B**=Temporal behaviour · **R**=S
interaction · **E**=Evidence.

### 1.1 MINING
- **S**: `TensionEvents` (PlayerBlockBreakEvents.AFTER) → `ResearchPerturbationBridge.applyMiningPerturbation` → `ChunkTensionManager.addMiningTension`
- **T**: a player breaks a block (`blockId` read from the broken state)
- **I**: `baseAmount` by block (stone **0.042**, deepslate **0.048**, coal **0.056**, deepslate ore **0.078**, ore/debris **0.052**, emerald **0.09**, diamond **0.11**, ancient_debris **0.14**, else **0.008**);
  `multiplier = 1.0 + recentMiningRate·0.12`;
  `applied = baseAmount · multiplier`;
  `recentMiningRate += 1.0` then decayed `×0.980` per integration step (floor 0.01).
- **F**: one event per block broken.
- **X**: the broken block's chunk only (`ChunkPos`).
- **B**: each break adds to the accumulator and increments the rate; the rate decays with an
  ~35-step (8.75 s) half-life; **the multiplier grows without bound under fast mining** (observed
  up to **24.88×** in the archived campaign → effective impulses up to **1.045**).
- **R**: drives S **down** through both loss terms — `impulseLoss` when the instantaneous
  impulse exceeds `sImpulseThreshold = 0.060`, and `rateLoss` once `burst_ewma ≥ 0.04`; the
  amplified impulse saturates burst far above threshold.
- **E**: DIRECTLY OBSERVED (source) + RECONSTRUCTED (campaign: n=460, p50=0.249, max=1.045).

### 1.2 DEEP_MINING
- **S**: `TensionEvents` server-tick loop → `ResearchPerturbationBridge.applyLocalPerturbation(..., DEEP_MINING, ...)`
- **T**: every **200 ticks** while a player's `Y < 20`.
- **I**: flat **0.0015**.
- **F**: ≤1 per 200 ticks (10 s) per player.
- **X**: the player's chunk.
- **B**: periodic, tiny; no rate coupling.
- **R**: S has **no effect** for inputs below `sImpulseThreshold = 0.060`; `rateLoss` requires burst ≥ 0.04, and 0.0015 cannot reach it. Effectively S-neutral.
- **E**: DIRECTLY OBSERVED (source) + RECONSTRUCTED (campaign: n=338, constant 0.0015).

### 1.3 MOVEMENT
- **S**: `TensionServerTick` per-tick locomotion block → `applyLocalPerturbation(..., MOVEMENT, moveAction, amount)`
- **T**: per player, per tick, when `dx²+dy²+dz² > MOVEMENT_MIN_DISPLACEMENT_SQ = 0.0004` (i.e. >0.02 blocks/tick).
- **I**: `amount = base × MOVEMENT_IMPULSE_SCALE(2.0)` where base = walk **0.0015**, sprint **0.0022**, elytra **0.0035**, swim **0.002**; Nether ×1.25.
  ⇒ per-event walk **0.0030**, sprint **0.0044**, elytra **0.0070**. Accumulated over a full 5-tick window in one chunk ⇒ walk ≈ **0.0150**, sprint ≈ **0.0220** per integration step.
- **F**: up to 20/s while moving.
- **X**: the chunk containing the player at each tick; a moving player spreads across chunks.
- **B**: continuous while moving; accumulator sums consecutive same-chunk ticks.
- **R**: per-event magnitudes sit **below** the formation band; **only** sustained same-chunk
  accumulation (≈0.015–0.022/step) lands inside it. Below-threshold events can never raise S.
- **E**: DIRECTLY OBSERVED (source); accumulated figure = BOUNDED INFERENCE; campaign demonstrated only intermittent per-event movement (see §6).

### 1.4 EXPLORATION
- **S**: `TensionServerTick` session discovery ledger → `applyLocalPerturbation(..., EXPLORATION, ...)`
- **T**: first entry by a player into a chunk this session.
- **I**: flat **0.0010**.
- **F**: once per chunk per session (≤4096 tracked).
- **X**: the newly entered chunk.
- **B**: one-shot per chunk.
- **R**: S-neutral (≪ thresholds).
- **E**: DIRECTLY OBSERVED (source) + RECONSTRUCTED (campaign: n=10).

### 1.5 FORESTRY
- **S**: `TensionEvents` log-break path → `applyForestryPerturbation` → `ChunkTensionManager.addForestryTension`
- **T**: a log block breaks (with `LOG_DEDUP_TICK_WINDOW = 200` merge for one tree).
- **I**: mature **0.025**, sapling **0.015**; physical extent 25 / 10 blocks; neighbours ×0.42.
- **F**: per tree (deduplicated).
- **X**: the log's chunk + neighbour chunks.
- **B**: sparse, decaying extent.
- **R**: the per-event magnitudes **0.015/0.025 sit inside the formation band** — but forestry is far too sparse to hold a 120 s conjunction.
- **E**: DIRECTLY OBSERVED (source) + RECONSTRUCTED (campaign: n=24, mean 0.0060).

### 1.6 COMBAT / SLAUGHTER
- **S**: `TensionEvents` (ServerLivingEntityEvents.AFTER_DEATH) → `applyCombatPerturbation` → `ChunkTensionManager.addSlaughterTension`
- **T**: a living entity dies.
- **I**: default **0.015**; villager **0.06**; iron_golem **0.08**; ender_dragon / wither **0.2**.
- **F**: per death.
- **X**: the dying entity's chunk.
- **B**: discrete events.
- **R**: 0.015 is S-neutral; ≥0.06 breaches `sImpulseThreshold` (impulseLoss); sustained deaths push burst up (rateLoss). Boss deaths (0.2) are strongly disruptive.
- **E**: DIRECTLY OBSERVED (source). No combat events in the three reconstructable runs.

### 1.7 SLEEP
- **S**: `TensionEvents` (ALLOW_SLEEPING) → `applyLocalPerturbation(..., SLEEP, -0.02, ...)`
- **T**: a player sleeps.
- **I**: **−0.02** (relief). Because `impulse = max(0, external)`, a negative input is **0** for the S and burst terms.
- **F**: per sleep.
- **X**: local chunk.
- **B**: discrete negative pulse.
- **R**: cannot build S; mild local relief to A only. S-neutral.
- **E**: DIRECTLY OBSERVED (source).

### 1.8 BULK_BUILD
- **S**: `TensionEvents` (UseBlockCallback, 30-block/5 s threshold) → `applyLocalPerturbation(..., BULK_BUILD, 0.01, ...)`
- **T**: ≥30 placements within 5 s.
- **I**: flat **0.01**.
- **R**: 0.01 is **just below** the formation floor (0.0114) ⇒ does not raise A to the 0.08 gate. S-neutral alone.
- **E**: DIRECTLY OBSERVED (source).

### 1.9 ENCHANT
- **S**: `TensionEvents` (UseBlockCallback on enchanting table) → `applyLocalPerturbation(..., ENCHANT, 0.01, ...)`
- **T**: enchanting-table use.
- **I**: flat **0.01**. Same S-neutrality as BULK_BUILD.
- **E**: DIRECTLY OBSERVED (source).

### 1.10 PORTAL
- **S**: `TensionEvents` (UseBlockCallback on nether portal) → `applyLocalPerturbation(..., PORTAL, 0.05, ...)`
- **T**: nether-portal use.
- **I**: flat **0.05** — **above** the 0.04 burst ceiling.
- **R**: breaching impulse (0.05 < 0.06 ⇒ no impulseLoss) but sustained use raises burst (rateLoss).
- **E**: DIRECTLY OBSERVED (source).

### 1.11 THERMAL / HYDROLOGICAL
- **S**: `ResearchPerturbationBridge` API channels only.
- **T**: **none** — no gameplay source exists in the frozen source tree.
- **I**: n/a.
- **R**: must **not** be fabricated. Marked UNOBSERVABLE / non-existent source.
- **E**: DIRECTLY OBSERVED (absence).

### 1.12 Field actuators (output-only — NOT S inputs)
`FieldActuatorRegistry`, weather/`StormManager`, entity spawners, overlay packets **read** the
substrate and never inject impulses. They cannot form S. **E**: DIRECTLY OBSERVED (source).

---

## 2. Consolidated magnitude table

| Action | per-event impulse | cadence | reaches A≥0.08? | burst risk | S effect |
|---|---|---|---|---|---|
| MINING stone | 0.042 × (1+0.12·rate), rate→∞ | per block | yes | **high** (≥0.04; amplified) | **disruptive** |
| MINING deepslate ore/diamond | 0.078 / 0.11 ×mult | per block | yes | **very high** | **disruptive** |
| DEEP_MINING | 0.0015 | 200 ticks | no | none | neutral |
| MOVEMENT walk (event) | 0.0030 | per tick | no | none | neutral |
| MOVEMENT walk (5-tick accum.) | ≈0.0150 | per step | yes | none (<0.04) | **compatible (conditional)** |
| MOVEMENT sprint (5-tick accum.) | ≈0.0220 | per step | yes | none | **compatible (conditional)** |
| EXPLORATION | 0.0010 | once/chunk | no | none | neutral |
| FORESTRY mature / sapling | 0.025 / 0.015 | per tree | yes | none | **compatible (sparse)** |
| COMBAT default / villager / golem | 0.015 / 0.06 / 0.08 | per death | 0.06+ → yes | 0.06+ high | neutral→disruptive |
| SLEEP | −0.02 (→0) | per sleep | no | none | neutral |
| BULK_BUILD / ENCHANT | 0.01 | occasional | no (below floor) | none | neutral |
| PORTAL | 0.05 | per use | yes | **breach ceiling** | disruptive if sustained |
| THERMAL / HYDROLOGICAL | — | — | — | — | no source |

**The formation band** (derived in `S_BURST_EWMA_ACCESSIBILITY.md` and
`S_QUALIFICATION_REACHABILITY.md`) is a **per-integration-step** impulse of
**0.0114 – 0.0397**. §3's central result: only **sustained continuous locomotion**
(accumulated) and **dense forestry** sit inside this band; **mining — the action the archived
campaign exercised — sits on or above the 0.04 ceiling and is structurally antagonistic.**
