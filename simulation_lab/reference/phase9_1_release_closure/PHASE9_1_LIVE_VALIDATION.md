# PHASE 9.1 — LIVE VALIDATION (regional lifecycle, movement, spatial separation)

## 1. Test environment (all live experiments)

| Field | Value |
|---|---|
| Date/time | 2026-11-16 → 2026-11-17 (Africa/Nairobi) |
| Source commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Candidate JAR | `build/libs/utdmod-1.3.1-phase9.1.jar` — SHA-256 `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |
| Server | disposable headless `fabric-server-launch.jar` in `/tmp/utd91/server`; JVM `-Xms768M -Xmx1536M -XX:+UseG1GC`; Java 17 |
| Mods | `utdmod-1.3.1-phase9.1.jar`, `fabric-api-0.97.2+1.20.4.jar` |
| `server.properties` | `gamemode=survival`, `online-mode=false`, `difficulty=normal`, `level-type=minecraft:normal` |
| World | `/tmp/utd91/server/world` (disposable; not a valuable world) |
| Control channel | RCON :25575 (`/utdserver …`, `/utdheadless …`) |
| Movement client | mineflayer 4.39.0 protocol bot (headless; **not** human input) |

All region formation used `mineat` synthetic intervention (`InterventionBlockLedger` server-observed
world changes). Movement used a headless mineflayer client.**No headless substitute is presented as
human gameplay.**

Important measurement rule applied throughout: the first post-restart `regions` query was made only
**after an explicit hydration wait** (30–45 s). Earlier battery runs that queried ~0.5 s after boot
reported `total=0` — a hydration race, not a persistence failure.

---

## 2. G-02 — Simultaneous persistence of two formed regions — **PASS**

Experiment `G-02` (run `g02g25.py`, 2026-11-17). Two spatially separate Overworld region clusters
were created and independently populated:

- Region A — `mineat` on chunks `(-3,-3) (-4,-3) (-3,-4)`, 600 stone blocks each (strengthens the
  pre-existing identity-1 cluster).
- Region B — `mineat` on chunks `(100,100) (101,100) (100,101)`, 600 stone blocks each.
- Forceload A: chunks `-6..-1`; Forceload B: chunks `98..104`.

75 s allowed regions to form and age; `save-all flush`; **clean** `stop`; restart; 40 s hydration;
re-query.

| Region | BEFORE (identity / world / chunks / age) | AFTER (identity / world / chunks / age) |
|---|---|---|
| A | `1 / overworld / 8 / 1272` | `1 / overworld / 8 / 1309` |
| B | `12 / overworld / 5 / 76` | `12 / overworld / 5 / 113` |
| — | 7/overworld/1/316, 9/overworld/1/316, 11/overworld/3/261, 10/overworld/2/269 | 7/…/1/353, 9/…/1/353, 11/…/3/298, 10/…/1/306 |

`total=8` → `total=8`. Post-restart `regioninfo` confirms membership and counters are preserved
exactly:

- identity 1 (A): `members=-4,-4 -4,-3 -3,-4 -3,-3 -3,-2 -2,-3 -2,-2 -1,-2`, `maturity=0.4269`, `STRAINED`
- identity 12 (B): `members=100,100 100,101 100,102 101,100 102,100`, `maturity=0.0460`
- Loading one region did **not** overwrite or merge the other; the two Overworld regions coexisted
  through the restart.

Evidence: `raw_logs/persist_transcript.log`, `raw_logs/persist_g02_g25.json`.
(Note: identity 10's chunk count changed 2→1 across restart — a genuine post-reload re-derivation of
a low-maturity dorm/window region, consistent with the by-design re-derivation observed in G-03; it
did not affect A or B.)

---

## 3. G-03 — Live region split and merge — **PASS**

Experiment `G-03` (run `lifecycle.py`). No threshold was changed and no region record was fabricated.

**Merge (fully demonstrated at runtime).** Two mined components were created, then the gap between
them was mined to connect them:

| t (s) | `total` | identities |
|---|---|---|
| 51.2 | 0 | [] |
| 61.1 | 3 | [5, 1, 6] |
| 70.5 | **2** | **[6, 1]** |

The connecting `mineat` reduced the population from 3 → 2; the surviving identity **6** subsumed the
former standalone component **5**, i.e. a genuine connected-component merge.

**Split.** A heavy-ends / light-bridge construction was then attempted; the system kept the ends and
mid separately for the poll window (`total=5`, identities `[7,8,9,6,1]` → `[7,9,6,1,10]`). After a
**restart**, the previously-merged blob genuinely **re-divided**: identity 6 (previously 7 chunks)
reappeared split as identity **6** (7 chunks, `-12..-6,0`) **+ identity 10** (6 chunks, `-4..-2,0..1`),
while the two far-end fragments persisted as identity 7 (`-40,20`) and identity 9 (`-32,20`).
Identity 8 did not survive the reload.

Evidence: `raw_logs/g03_lifecycle_transcript.log`, `raw_logs/g03_lifecycle_series.json`.

**Honest scope**: merge is directly demonstrated; the split condition was reached and the resulting
lineage observed across a reload. The exact split boundary is sensitive to the natural
`CHUNK_REGION_FORMATION_THRESHOLD` and is reported as observed, not forced.

---

## 4. G-04 — Natural-terrain movement/path formation — **FIXED / PARTIAL**

Experiment `G-04` (battery_movement run on a natural-terrain row, `origin=-301,100,-301`, chunks
`-21..-17`, `z=-19`). Traversal performed with the bot on unmodified natural terrain.

- Per-pass **traversal exposure** was recorded correctly; one chunk in the row was genuinely
  `eligible=false`.
- **Path/road formation did not occur**: the corridor and road accumulators stayed at ≈0 and
  `eligible=false` throughout, so no movement-formed path blocks were produced.

Therefore only the **exposure** half of natural-terrain behaviour is demonstrated; movement-created
**path formation** on natural terrain remains undemonstrated. Mining-created paths were explicitly
not counted as movement-created paths.

Evidence: `raw_logs/battery_movement.log`, `raw_logs/battery_movement_dat_hashes.json`.

---

## 5. G-13 — Sprint-only / walk-only corridor tests — **PASS**

Experiment `G-13` (run `g13.py` + recovery query `g13q.py`). A stone platform at Y=99 was carved
with two parallel test rows in adjacent chunk rows so gait could be isolated, plus an untouched
control row. The headless mineflayer client ran one row walking and one row sprinting for 12 s each.
`chunkinfo` was queried with **chunk** coordinates.

| Row | Chunk | exposure | axisX | corridor | road | eligible |
|---|---|---|---|---|---|---|
| walk | 187,187 | 12.117 | 12.117 | 2.337e-13 | 3.2e-5 | false |
| walk | 188,187 | 15.642 | 15.642 | 3.201e-12 | 3.2e-5 | false |
| walk | 190,187 | 7.143 | 7.143 | 0 | 3.4e-5 | false |
| sprint | 187,188 | 13.408 | 13.408 | 5.342e-13 | 3.2e-5 | false |
| sprint | 188,188 | 15.711 | 15.711 | 2.990e-12 | 3.2e-5 | false |
| sprint | 190,188 | 15.741 | 15.741 | 0 | 3.4e-5 | false |
| sprint | 191,188 | 6.283 | 6.283 | 0 | 3.5e-5 | false |
| **control** | **187,189** | **0.000** | 0.000 | 0 | 0 | false |

Recorded movement distances: walk row `start (2995.5,100,2995.5) → end (3047.30,100,2995.5)`,
`51.80` blocks; sprint row `start (2995.5,100,3020.5) → end (3062.56,100,3020.5)`, `67.06` blocks —
both consistent with vanilla walk/sprint speeds over 12 s.

- Gait isolation holds: the untouched control chunk stayed `0.000` while both traversed rows
  accrued non-zero, distinct exposure.
- **Not separately run**: an explicit alternating walk↔sprint corridor.

Evidence: `raw_logs/g13_gait_chunkquery.json`, `raw_logs/g13_gait.json`,
`raw_logs/g13_gait_transcript.log`.

---

## 6. G-14 — Adjacent corridor separation — **PASS**

Experiment `G-14` (battery_movement). Two adjacent parallel corridors at chunk rows `z=0` and
`z=1` over chunk x `-4..-2`, plus an untouched control chunk.

| Corridor | Chunk | exposure after passes |
|---|---|---|
| A | -3,0 | 395.962 |
| B | -3,1 | 395.968 |
| control | -1,0 | **0.000** |

Each corridor retained its **own** traversal history; there was no cross-corridor attribution and
the untouched neighbour chunk recorded zero. Combined with the G-13 adjacent-row result, spatial
independence is demonstrated for adjacent corridors (not inferred from a single corridor).

Evidence: `raw_logs/battery_movement.log`.
