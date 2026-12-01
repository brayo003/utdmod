# D5 — Region identity / age / maturity across restart

## Defect

Persisted region identities were not fully restored. A region whose substrate relaxed below the
formation threshold disappeared after restart, identities were reissued, age/maturity reset, and
the lifecycle could report a fresh `CREATED` for an identity that had existed all along.

## Repair (source)

* Hydrate persisted region records at startup; restore only identities that existed in the
  durable store **and** were `live=true` at the last capture.
* Extend a live identity with its loaded dormant members instead of creating a second region.
* Preserve identity, age and maturity; do not increment `totalRegionsCreated` for inherited
  identities.
* **Second D5 repair (this campaign):** a hydrated identity materialised by ordinary threshold
  discovery was still emitting `[REGION_CREATED]` on restart. `isRestoredContinuation(...)` now
  treats both materialisation paths (dormant restoration and hydrated discovery) as a
  continuation. Regression tests: `RegionRestorationTest` (3 new cases).

## Evidence — pre-fix defect

`raw/PRE_FIX_SPURIOUS_REGION_CREATED.txt`: run 6 (candidate `7e32b828…`) logged
`[REGION_CREATED]id=1 chunks=2 state=DORMANT` one second after restart, although identity 1 was
loaded from the save.

## Evidence — repaired restart (graceful save → stop → restart, candidate `110283ff…`)

| Field | Before stop | After stop (NBT) | After restart | With player |
|---|---|---|---|---|
| identity | 1 | 1 | 1 | 1 |
| age | 312 | 312 | 312 | 312 |
| maturity | 0.03226358515270661 | 0.03226358515270661 | 0.03226358515270661 | 0.03226358515270661 |
| chunks | 2 | 2 | 2 | 2 |
| totalRegionsCreated | 1 | 1 | 1 | 1 |
| `live` | — | 1 | — | — |

* `logs/server_console_run7.log`: `REGION_CREATED` count = **0** across startup and the whole
  subsequent session.
* `logs/D5_pre_stop.json`, `D5_post_stop.json`, `D5_post_restart_no_player.json`,
  `D5_post_restart_with_player.json`.
* History kept accruing against the same identity after restart: `mined 128 → 140`,
  `trees 0 → 2` during the E1c2 mining burst.

## Verdict

* **Engineering: PASS** — new regression tests, full suite 896/896, contract refreshed.
* **Gameplay: PASS** — clean save/stop/restart with identity, age, maturity, membership and
  creation counter preserved, and no spurious `CREATED`.
* **Crash restart: PASS (preliminary)** — the same continuity was observed after an ungraceful
  server kill at 22:03 (run 6), so continuity does not depend on the shutdown hook.
