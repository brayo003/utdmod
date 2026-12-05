# PHASES 3–5 — CORRECTIVE DESIGN DECISIONS

Companion to `SUBSTRATE_SEMANTIC_CONTRACT.md` and the Phase 2 findings. All measured
claims trace to `data/phase2/`, `data/phase3/` CSVs (reproducible via
`./gradlew test --tests "com.utdmod.tension.experiments.*"`).

---

## PHASE 3 — STRUCTURAL DEPTH AND DISTURBANCE EXTENT

### 3.1 Measured facts

1. **D cannot be rescued by decay tuning alone.** Sweeping `v3FieldDepthDecay`
   2.0E-5 → 1.0E-6 (20×) leaves the D trajectory nearly unchanged (exp3_1: 400-block
   burst, D at 3 in-game days 0.026 → 0.033). The dominant decay is
   `depthSelfDamping = 1.0E-4` per step. D reaches 0 within 14–30 in-game days under
   every candidate. Because the depth ledger is exposure-driven, when activity stops,
   only decay remains.
2. **Extent distinguishability is achievable with a bounded monotone accumulator**
   (exp3_2, simulated E alongside production dynamics): 20/200/400 removed blocks →
   E = 0.04/0.40/0.80; 100 blocks at 5 bps vs 0.5 bps → E identical (0.20) while M
   differs (0.016 both, transient D differs 0.011 vs 0.029); 4×50-block events →
   E = 0.40 = one 200-block event (same total physical extent — correct: E is a volume
   ledger, the rate information lives in A/M/D).

### 3.2 Design — the extent state E

**E is a sixth chunk-level state, but NOT a substrate field in the dynamical sense: it
has no derivative, no spatial transport, and does not feed A, M, B or S.** It is a
bounded, monotone, event-driven physical-disturbance ledger. The five-field architecture
is preserved; E extends the state representation exactly where the contract identified
mathematical insufficiency (D-4).

- **Update rule:** at each integration step, `E ← min(Emax, E + b_step / E_SAT)` where
  `b_step` = physical blocks removed in the chunk during the last 5 ticks.
- **Normalization/upper bound:** `Emax = 1.0`, `E_SAT = 500` blocks (a chunk fully
  strip-mined to saturation; 20 % of the design excavation volume = 100 blocks = E 0.2).
- **Saturation behavior:** linear in volume with hard clamp at 1.0 (no per-event
  (1−E) shrinkage: same total volume must give same E regardless of event count).
- **Spatial attribution:** the chunk containing the removed block (same attribution as
  the mining impulse; no neighbour spread — extent is local physical fact).
- **Repeated-event accumulation:** additive (bounded).
- **Recovery/permanence:** **permanent** (decay rate 0). Physical removal in Minecraft
  does not heal; ecological recovery (vegetation) is the response to the scar, not a
  reduction of it. This is a deliberate, documented policy: E is the permanent physical
  record; D is the slow dynamical consolidation; M is the fading trace.
- **Sources:** player-observed block removals (mining: 1 block per event; forestry: a
  felled mature tree counts 25 block-equivalents, a young tree 10; combat: 0). Block
  *placement* does not accrue E (placement is not disturbance; and rewarding refill
  would require matching removed/placed pairs which the event stream does not carry).
- **Double-counting audit:** the same block event feeds the A impulse (rate information)
  and E (volume information). These are different channels; no quantity is counted twice.
  E does not inject impulses, does not touch A/M/B/S, and its only coupling is INTO D's
  formation ledger (below).
- **Interaction with D:** new depth-ledger term `depthLedgerExtentGain · E` (gain
  1.5E-4/step). At rest (exposure ledger ≈ 0), D equilibrates toward
  `D_eq ≈ depthLedgerExtentGain·E / (v3FieldDepthDecay + depthSelfDamping)`
  = `1.5E-4·E / 1.2E-4` ≈ **1.25·E**, with an approach timescale of
  1/1.2E-4 ≈ 8,333 steps ≈ 1.7 in-game days. Consequences:
  E = 0.1 (50 blocks) → D_eq 0.125 > MIN_DEEP_HISTORY 0.10 (recovery-authorized);
  E = 0.04 (20 blocks) → D_eq 0.05 (not authorized); E = 0.8 → D_eq 1.0 (deepHistory
  saturated; woody/mature composition reachable). Decay coefficients are NOT changed
  (the E-term, not decay reduction, supplies persistence — this is the measured
  conclusion of exp3_1).
- **Interaction with ecological systems:** via D (authorization) and as a new
  `extent` semantic channel (Phase 5) used for recovery scarring context; the
  establishment gate does not read E directly.
- **Save/load:** NBT key `sExtent` (double, [0,1]), missing key → 0 (v1–v4 records
  migrate losslessly: no extent was recorded). FIELD_CONTRACT_VERSION bumped 4 → 5.
- **Version migration:** covered by the existing contract-version machinery
  (quarantine for future versions; v1–v4 load with E = 0).

### 3.3 What the Phase 7 extent experiments must show

Distinguishability matrix (same-volume/different-rate must differ in M/D dynamics but
match in E; small/medium/large must differ in E, and post-quiet D must rank with E);
E boundedness under 10× saturation input; E survival across save/load.

---

## PHASE 4 — PERSISTENCE AND TEMPORAL RETENTION

### 4.1 The four separated concepts (design)

1. **Simulation-time evolution:** only loaded chunks integrate (unchanged).
2. **Unloaded-chunk retention:** state freezes; no decay; no TTL budget consumption
   (unchanged, now documented as policy).
3. **Shutdown/restart:** world time (monotonic, persisted) does not advance while the
   server is down; retention is therefore downtime-immune.
4. **Archival/deletion:** the pruning scheduler remains the only lifecycle manager,
   now measured in **world time**.

### 4.2 Design — world-time retention clock

- `ChunkTensionData` gains a world-time clock: `TensionServerTick` pushes
  `world.getTime()` (monotonic per world, persisted by vanilla) into the data each
  server tick; `touch(pos)` stamps `lastAccessWorldTicks`.
- **TTL values** (world ticks; 1 in-game day = 24,000 ticks): base **3 in-game days**
  (72,000 ticks ≈ 1 h of play — replaces the 45-min wall-clock), high-tension guard
  (T ≥ 0.35) **12 days** (288,000), contamination level 1: **15 days**, level 2:
  **18 days**. Rationale: the old wall-clock guards were 4–6 h ≈ 12–18 in-game days;
  the new base (2.25 days wall-equivalent) is raised slightly to 3 days and all
  guards keep their ratios.
- **Migration:** a persisted `lastAccessMs` (wall) cannot be mapped into world time;
  one-time migration sets `lastAccessWorldTicks = <load world time>` (the chunk keeps
  its full new-TTL budget — the D3-fix behaviour, now principled: retention counts
  world-time absence, not wall-clock).
- `pruneInactive(long timeoutTicks)` compares `currentWorldTick − lastAccessWorldTicks`.
  On load, records without a world-time stamp get load-time.
- Storage growth: bounded by the existing per-chunk maps; the TTL now guarantees
  unvisited chunks are still reclaimed after 3–18 in-game days of world-time absence.
  Unloading does not delete; absence in world time does.

### 4.3 What Phase 7 must show

Save/load (all fields + E), unload/reload, restart with simulated downtime (no budget
consumption), long simulated absence (TTL fires in world time), pruning scheduler,
state migration from v4 NBT (incl. E=0 and legacy lastAccessMs).

---

## PHASE 5 — ECOLOGICAL AUTHORIZATION

### 5.1 The corrected authorization semantics

| Concern | Field | Role |
|---|---|---|
| Structural historical authorization | D (deepHistory ≥ 0.10) | **necessary hard gate** |
| Intermediate-trace quality | M | score weight (0.20) + woody/mature composition gates — **not** an authorization |
| Recent calmness | A (normalized, ≤ 0.03) + impulse burst | **new hard gate** (D-9 fix) |
| Environmental suitability | vegetationCondition ≥ 0.35, soil, propagules | unchanged local ecology |
| Disturbance extent | E | new `extent` semantic channel; recovery-scar context |

Concrete change to `VegetationEstablishment.isSubstrateAuthorised`:

- OLD: `deepHistory ≥ 0.10 && memory ≥ 0.04 && stress ≤ 0.65` (M unconditional — D-2).
- NEW: `deepHistory ≥ 0.10 && activationNorm ≤ CALM_ACTIVATION_MAX (0.03)
  && stress ≤ 0.65`. M leaves the gate entirely; `MIN_MEMORY` is retired from
  authorization (kept as documentation of the old value; `WOODY_MEMORY = 0.12`
  remains a *composition* gate for oak saplings, which legitimately require
  recent-enough trace).
- Calmness input: the interpretation channel `activation` (A/(1+A)) plus the
  substrate's recent-impulse burst (burst EWMA ≤ sBurstRateThreshold 0.04), exposed
  via a new `recentDisturbance` semantic channel = max(activationNorm,
  saturating01(burstEwma·2)). Threshold 0.03 on the channel.
- Rationale for 0.03: measured (exp2_5) — walking player A ≈ 0.07–0.09
  (norm 0.07–0.083) → not calm; sparse stationary mining peak A 0.045 → not calm;
  a chunk minutes after the last event A < 0.01 → calm. The gate therefore rejects
  *currently disturbed* sites (D-9) while admitting *historically disturbed, now
  calm* ones (D-2).

### 5.2 Why this restores the recovery path

With Phase 3, D equilibrates at 1.25·E and persists indefinitely (E permanent). A
historically disturbed chunk that is now quiet: D ≥ 0.10 ✓, activation ≤ 0.03 ✓,
stress (readiness-driven, decays with M/A) ≤ 0.65 ✓ → authorized; local vegetation
condition then gates actual establishment and succession proceeds. A chunk still
being mined: D high but activation 0.1+ → rejected. Undisturbed chunk: D < 0.10 →
rejected (no history to authorize recovery — undisturbed land needs no recovery
actuator).

### 5.3 AWE-5 pathway vs. succession recovery pathway (documented distinction)

- **AWE-5 (`EcologicalVegetationActuator` + `VegetationEstablishment`):** per-chunk,
  substrate-gated *column* establishment — writes one air block above plantable soil
  when the interpreted substrate authorizes and local ecology qualifies. Substrate
  semantics drive it; it never modifies terrain or cover.
- **Succession ladder (`SuccessionModel`/`RegionEcologyManager`):** region- and
  chunk-local *ground/cover* recovery stepped from disturbance history counters
  (treesCut, blocksMined), with its own recovery-latency state (the in-flight owner
  change). It is not substrate-gated; disturbance enters it through recorded history,
  not through A/M/D.
- The two compose (documented in the actuator): whichever fills an air column first
  wins; the succession layer owns ground/cover regeneration. **The Phase 5 correction
  touches only the AWE-5 gate**; the succession ladder is left to its owner's
  in-flight work and is exercised by the Phase 7 ecological scenarios only through
  its public snapshot contract.

### 5.4 Ecological experiment matrix (Phase 7)

The ten protocol scenarios map to headless construction of `VegetationEstablishment.State`
with production-gate inputs, driven by substrate states produced by the production
dynamics (not hand-set M/D): undisturbed, recently disturbed, historically-disturbed-
now-calm, still-disturbed, high-D/low-M, high-M/low-D, suitable/unsuitable local
conditions, different extents, recovery progression, repeated disturbance during
recovery.
