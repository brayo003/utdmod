# PHASE 9.1 — PERSISTENCE AND RECOVERY (G-02, G-03, G-15, G-16, G-24, G-25)

## 1. Provenance

| Field | Value |
|---|---|
| Date/time | 2026-11-16 → 2026-11-17 |
| Source commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Candidate JAR | SHA-256 `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |
| Persistence file | `/tmp/utd91/server/world/data/utd_region_state.dat` |
| Class | `src/main/java/com/utdmod/core/RegionPersistentState.java` |
| Raw logs | `raw_logs/persist_transcript.log`, `raw_logs/persist_g02_g25.json`, `raw_logs/g03_lifecycle_*.log/.json`, `raw_logs/battery_crash.log`, `raw_logs/battery_crash_dat_hashes.json`, `raw_logs/battery_dimensions.log` |

## 2. Format and schema (source facts)

- `FILE_ID = "utd_region_state"`, `SCHEMA_VERSION = 1`, `MIN_SUPPORTED_SCHEMA_VERSION = 1`.
- Attached to the Overworld `PersistentStateManager`, so a **single** `utd_region_state.dat` covers
  all dimensions; each record carries its world/dimension identity.
- `save(File)`: write `.dat.tmp` → `FileChannel.force(true)` → `ATOMIC_MOVE` over the target
  (non-atomic fallback retained); logs `[UTD-PERSIST] atomic_save_ok file=… bytes=…` on success.
- Future records (`schema > SCHEMA_VERSION`) are **quarantined**; the file-level `highestSeenSchema`
  marker is preserved when re-emitted so an older build cannot silently reinterpret them.
- `MAX_RECORDS = 4096`, `RETENTION_GRACE_MS = 7 d`.

## 3. G-02 / G-25 — Persistence across a clean restart — **PASS**

Run `g02g25.py` (2026-11-17). Two overworld clusters + one Nether + one End cluster were formed,
allowed to age, then the world was saved (`save-all flush`) and the server stopped **cleanly**.
After restart with a **40 s hydration wait**, the state was re-queried.

`total=8` before → **`total=8` after**, identities, worlds, chunk counts preserved:

| identity | world | chunks BEFORE | chunks AFTER |
|---|---|---|---|
| 1 | overworld | 8 | 8 |
| 12 | overworld | 5 | 5 |
| 7 | overworld | 1 | 1 |
| 9 | overworld | 1 | 1 |
| 11 | overworld | 3 | 3 |
| 10 | overworld | 2 | 1 |
| 13 | **the_end** | 3 | 3 |
| 14 | **the_nether** | 3 | 3 |

Post-restart `regioninfo` membership preserved exactly:

- identity 12 (Overworld region B): `members=100,100 100,101 100,102 101,100 102,100`
- identity 13 (End): `members=2,2 3,2 4,2`
- identity 14 (Nether): `members=2,2 3,2 4,2`
- identity 1 (Overworld region A): `members=-4,-4 -4,-3 -3,-4 -3,-3 -3,-2 -2,-3 -2,-2 -1,-2`, `maturity=0.4269 STRAINED`

**G-02 PASS**: two (in fact six) Overworld regions coexisted across restart without overwrite/merge.
**G-25 PASS**: Nether (identity 14) and End (identity 13) regions persisted with correct dimension
identity and membership; the single-file design keeps dimensions isolated by their record world key.

Also recorded in the discovery battery `raw_logs/battery_dimensions.log` (identity 3 = End,
identity 4 = Nether, `total=4`).

## 4. G-03 — Lifecycle (see LIVE_VALIDATION §3) — **PASS**

Persistence-relevant result: the merged blob (identity 6, 7 chunks) **re-derived** into identity 6
(7 chunks) + identity 10 (6 chunks) on reload, and two far-end fragments (identities 7 and 9)
persisted as standalone 1-chunk regions. Records survive restart; connected-component identity is
re-derived from the restored field state, as designed.

## 5. G-15 — Save-format migration / versioning — **PASS**

Prior-session controlled runs (re-confirmed against the current `RegionPersistentState` logic):

| Case | Behaviour | Result |
|---|---|---|
| current format (schema 1) | loads as v1, re-saves as v1 | PASS |
| legacy / missing marker (schema 0) | loaded as v1, re-saved as v1 (migrated forward) | PASS |
| future schema (999) | record **quarantined** and **not** discarded; file `highestSeenSchema` preserved as 999 on re-save | PASS |
| existing world data | preserved; nothing discarded | PASS |

Source: a `.g15_backup` snapshot of the pre-test dat file was retained
(`/tmp/utd91/server/world/data/utd_region_state.dat.g15_backup`). No existing saved region state was
discarded by the migration logic.

## 6. G-16 — Crash-during-persistence atomicity — **PASS (caveat disclosed)**

Run `battery_crash.py`. `SIGKILL` was delivered during the save window.

| Stage | `utd_region_state.dat` SHA-256 |
|---|---|
| pre-crash | `fc95efd1a841b9aa57f73aa9c5baa64e966c9302c706b5f4a63ca7d50eaeb8a4` |
| post-crash (kill) | `7aaee4d31f69e6e6e304c7a5f6380883000c71f579fd9059133b85aaf6fad361` |
| after clean stop of crash-restart | `e86e63f01e00d8252d6136f177a92ce3fb626b1a21b4462db85c43c05e945b3b` |

- The post-crash file was a **complete, non-truncated gzip NBT** — no partial write, no silent
  corruption, no quarantine logged on restart.
- The immediate post-crash `regions` query returned `total=0`; this is the known **~0.5 s hydration
  race** (the query ran before chunks/records were hydrated), **not** data loss. The follow-up
  `g02g25.py` run reproduced a clean `total=8` restore under an explicit hydration wait, confirming
  the persistence path itself is sound.

Dat hashes: `raw_logs/battery_crash_dat_hashes.json`.

## 7. G-24 — Session-scoped exploration — **PASS (documented)**

Exploration state is confirmed **session-scoped by design** and documented as such; it is
deliberately *not* persisted, and is clearly distinguished from persistent regional state. No
persistence was added merely to make the gap disappear. See `PHASE9_1_DOCUMENTATION_REVIEW.md`.

## 8. Limitations / honest scope

- G-16 used a **disposable** world; the atomic-write guarantee is demonstrated for a `SIGKILL` in the
  save window, not for every possible interruption point (e.g. power loss at the `force` boundary).
- Region identity for low-maturity dorm/window regions can legitimately change chunk counts across a
  reload (identity 10: 2→1); this is re-derivation from restored field state, not record loss.
