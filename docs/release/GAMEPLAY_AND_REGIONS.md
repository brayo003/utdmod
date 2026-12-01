# Gameplay and Regional Lifecycle

## 1. What the player experiences

UTD maintains a substrate field per active chunk. Player actions deposit impulses into that
field; the field integrates every five server ticks and produces derived tension. The world does
not respond to a single action with a scripted result; it accumulates and reorganises.

Player-visible consequences:

- A compact HUD line shows global and local tension. When a region has formed at the player's
  position, the HUD adds `Region <id> <STATE> <n> chunks age <n>`.
- Foot traffic accumulates traversal exposure. Above the wear threshold, eligible surfaces can
  become paths. Eligibility depends on interpreted corridor/road tendency and exposure, not on
  the act of mining.
- Resource succession can regenerate crops, ores and coarse-dirt surface recovery in chunks whose
  interpreted state meets the actuator gates.
- Regional weather, entities and presentation respond to regional state; these systems are
  documented in `docs/architecture_audit/`.

## 2. Region formation

A chunk participates in a region when its local tension is above
`TensionThresholds.CHUNK_REGION_FORMATION_THRESHOLD` (0.02) and the chunk is loaded. Regions are
connected components of participating chunks.

The refresh runs every 20 ticks (`RegionManager.refresh`). Region `id` is a telemetry identifier
reassigned `1..N` each refresh; `identityId` is stable across refreshes and is inherited from the
best-overlap predecessor. Ecology history, age and player-entry tracking are keyed by
`identityId`.

## 3. Split and merge

There is no command that forces topology changes. They emerge from the active-chunk set:

- **Split** — one connected component becomes two or more components after some chunks fall below
  the formation threshold or unload. Each child inherits the identity of its best-overlap
  predecessor; the child with the largest overlap keeps the original identity, and genuinely new
  components receive fresh identities.
- **Merge** — two components become connected when an intervening chunk becomes active. The
  merged region inherits the identity of its best-overlap predecessor. A `MERGED` region-change
  notification is emitted for listeners.

Determinism: world iteration and candidate ordering are sorted, so equal-overlap cases resolve
reproducibly.

## 4. Persistence

The durable file is `<world>/data/utd_region_state.dat`, attached to the overworld's
persistent-state manager so one file covers every dimension.

What is stored:

- Schema version and identity allocator (`nextIdentityId`, `totalRegionsCreated`).
- Per identity: world key, chunk membership, age, maturity, state, previous state, stress,
  low-tension ticks, last-seen tick/epoch, live flag, and the ecology history counters
  (trees cut, blocks mined, fires, structures, animals killed, crops harvested, history age).

What is **not** stored: per-chunk substrate state (activation, memory, depth, transport,
resistance). Those remain in `ChunkTensionData`. Regions are views over substrate, not owners.

Persistence cadence:

- Periodic capture every 30 seconds of game time from the region refresh.
- One final capture on `SERVER_STOPPING`.
- Writes are atomic: the complete NBT is written to `utd_region_state.dat.tmp`, forced, then
  moved over the target. A crash leaves either the old complete file or the new complete file.

Retention: a record whose identity is not currently live is kept for a 7-day grace window and
then pruned; the file is hard-capped at 4096 records. Live identities are never pruned to satisfy
the cap.

Schema handling:

- Missing version → treated as v1.
- Version above the current schema → records are quarantined verbatim and re-emitted on save; the
  newer schema marker is preserved so a downgrade does not reinterpret them.
- Malformed identity, world id or chunk membership → the whole record is quarantined, never
  partially restored.

## 5. Dimensions

Region records carry a world key and the persistence file covers all dimensions. The formation
and refresh loop iterates every server world. Overworld, Nether and End are therefore handled by
the same code path. Live Phase 9.1 validation of Nether/End save/reload is recorded separately in
the evidence directory; if not demonstrated, it is reported NOT TESTED rather than assumed.

## 6. Exploration lifecycle

First-entry-per-chunk exploration is **session-scoped by design**. The discovery ledger lives in
memory (`TensionServerTick.discoveredChunks`), is capped at 4096 chunks per player, and is
cleared when the player disconnects or the server stops. It is deliberately not persisted:

- It is a presentation/research input, not regional state.
- Teleport/respawn discontinuities are not treated as exploration.
- A restart re-arms exploration for already-seen chunks. This is intended, not a defect.

Regional identity, age, ecology history and chunk membership do persist; the two lifetimes are
distinct and should not be conflated.

## 7. HUD terminology

The player-facing default uses plain labels: `Tension`, `local`, `Region`, `chunks`, `age`,
`Storm active`, `No region here`. Research terms (`scars`, `waves`, `osc`, `substrate depth`,
`transport`, `Modal EXT/CMB`) are available in the detailed HUD (`H`) and are unchanged in
meaning. No simulation value or threshold is affected by the HUD change.
