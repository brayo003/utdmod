# S3-E — Resource regeneration (live)

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 2, server-observable)
**Date:** 2026-12-05
**World:** `world_run1_s3b` (seed 20261205), region identity=1 (5 chunks), 0 players
**Evidence:** LIVE OBSERVED (`[UTD ORE DEPOSIT]` server log) · TELEMETRY CORROBORATED (`[UTD-PERF] resource_regeneration.*`)
**Raw:** `RAW/S3E_ore_census_20261205.txt`

## Observation
While the server ran unattended (0 players, no force-load), the resource-regeneration
actuator placed ore deposits into the region's chunks:

- **133 deposits logged**, spanning 08:19:51 → 09:47:43 (the first ~1.5 h of the run);
  **none logged in the following ~5.7 h**. Cause not determined (possible host exhaustion —
  crystallization only replaces natural `STONE`/`DEEPSLATE` — or a telemetry/log throttle).
- **127 emerald_ore**, **6 gold_ore**.
- By chunk: `-31,24`×34, `-30,23`×30, `-30,25`×28, `-29,24`×26, `-30,24`×26, plus 2 bootstrap at `0,0`.
- Vein sizes 1–4; deposit Y migrated deeper over time (y≈-18/-19 early → y≈-23 later).
- `potential` values at deposit time ranged **0.2469 … 0.3192**.
- 85 `[UTD-PERSIST] atomic_save_ok` events (periodic autosave, ~1341–1354 bytes).

Perf counters confirm the code path executed at scale:
`resource_regeneration.actuate count=100000`, `resource_regeneration.ore count=100000`,
`resource_regeneration.crop count=100000`, `resource_regeneration.surface count=100000`.

## Verdict: **PASS (live actuation observed)**
The resource-regeneration actuator demonstrably produced real world output (ore block
placement) during live Minecraft operation, in a genuine server run.

## Observation / open question (NOT a conclusion)
Deposits occur at logged `potential` values **below** the previously recorded gate
`miningPotential > 0.45` (recorded in project memory). Either the logged field is not the
gate input, or the gate/coefficient changed in the current build (`c62004a8…`). README-style
source confirmation is required before drawing conclusions; no source change was made.

## Not covered
- Distributional/biome correctness of ore types vs. source rules.
- Whether deposits respect "do not overwrite player-placed blocks" under live placement
  (no player placed blocks in this run).

---

## ADDENDUM — 2026-12-05 client-driven session (~15:36 → 16:00)

**Open question RESOLVED (source-confirmed).** The authoritative gate in the current tree is
`ORE_DEPOSIT_THRESHOLD = 0.05`, not the `0.45` recorded in project memory.

Source: [ResourceRegenerationActuator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ResourceRegenerationActuator.java#L48-L86)
- `ORE_DEPOSIT_THRESHOLD = 0.05`; eligible iff `miningPotential > 0.05` (the `CONTINUE_MINING`
  intent bypass was removed).
- `miningPotential = depth*0.35 + memory*0.40 + activation*0.25`;
  target-Y/vein-size interpolate from 0.05 up to saturation 0.42.
- Therefore deposits at `potential 0.2469 … 0.3192` (batch 2) are **well above** the gate — fully
  expected. The `0.45` figure is stale.

**Caveat:** deployed JAR provenance is `jar=c62004a8…;complete=false;verified=false`; source↔JAR
equivalence is NOT verified. If the deployed gate were still 0.45, the observed deposits would be
a defect — worth an owner provenance check.

**New live data (this session):**
- `[UTD ORE DEPOSIT]` continues, now across **two regions**. Region 2 (freshly disturbed by the
  player) crystallized **lower tiers** — `iron_ore` and `lapis_ore` at `potential 0.098–0.122` —
  while region 1 produced `emerald_ore` at `potential≈0.31`; consistent with the ore ladder
  (≥0.25 emerald · ≥0.11 lapis · else iron). `potential` range logged: **0.0500 → 0.3285**.
- `causal_mutations` category `ORE_PLACEMENT` = 150 (jsonl), hosts `deepslate → emerald_ore`.
- Crystallization is driven by accumulated substrate **memory+depth** (region 1 `meanMem≈0.57`,
  `meanDepth≈0.257`); tree-cutting feeds the `MINING` source → raises memory/depth over time —
  an indirect, intended, accumulative effect. See `WHOLE_RUN_OCCURRENCE_CENSUS.md` §5.
