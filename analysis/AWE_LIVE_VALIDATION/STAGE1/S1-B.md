# S1-B — Optional-dependency isolation

**Stage:** 1 (Runtime smoke tests)
**World:** `WORLD_A` (`world_a`, seed `awe_live_stage1_20261121`)
**Date:** 2026-11-21 (UTC)
**JAR under test:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278`, build id
`20261121_072857`, source fingerprint `38f65de2750c…` (the post-fix build).

**Requirement:** UTD must start and shut down cleanly with **each** optional
companion absent. An absent companion must not throw, must not abort UTD
initialization, and must not break the remaining companions. A companion-specific
"missing" log line is acceptable when it is the companion's own diagnostic.

---

## Method

A single reusable harness `runtime/s1b_run.sh <logfile>` starts the server from
`runtime/server`, waits for `Done (`, stops it over RCON, and waits for exit.
For each case the relevant JAR(s) were moved to `runtime/held/` (never deleted),
the harness run, then the JARs restored.

Each run was inspected for:
- top-level loaded mods (confirm the intended companion is absent),
- `[UTD]` integration lines (confirm the *remaining* companions still register),
- `Done (` ready state,
- `Failed to save chunk` / `Missing global metric contribution`,
- every non-offline `WARN`/`ERROR`.

---

## Case S1-B-1 — JustQuests absent

**Mods present:** UTD, Fabric API, Architectury, Scriptor, Jade.
**Log:** `runtime/server/logs/S1B_no_justquests_v2.log` (post-fix build).

```
[UTD] Scriptor integration registered: words infuse_region, tension_response, regional, region_target
[UTD] Jade integration registered: server data provider for entity targets
Done (11.797s)!
Stopping server / Saving worlds
```

- No `JustQuests integration registered` line — correct, the mod is absent.
- `Missing data pack justquests` is emitted by the *data-pack* loader (JustQuests'
  own data pack is not present); it is not a UTD error and does not abort init.
- Scriptor and Jade still register; UTD reaches ready state.
- **No `Failed to save chunk`, no `Missing global metric contribution`** — the
  post-fix build closes the shutdown defect (the pre-fix run of this same case is
  the reproduction recorded in `DEFECT_REPORT.md`).

**Verdict: PASS.**

---

## Case S1-B-2 — Scriptor absent

**Mods present:** UTD, Fabric API, Architectury, JustQuests, Jade.
**Log:** `runtime/server/logs/S1B_no_scriptor.log`

```
[UTD] JustQuests integration registered: 4 objectives, reward source=utdmod:justquests_reward
[UTD] Jade integration registered: server data provider for entity targets
Done (11.279s)!
```

- No `Scriptor integration registered` line — correct.
- `Missing data pack scriptor` (data-pack loader) and
  `Skipping BlockEntity with id scriptor:engraving…` are **Scriptor's own**
  persistence artifacts from the previously saved world; UTD skips them cleanly
  with no exception. This is the documented, expected behaviour when a mod's
  block entities are left in a world it no longer loads.
- JustQuests and Jade still register; clean shutdown, all chunks saved.

**Verdict: PASS.**

---

## Case S1-B-3 — Jade absent

**Mods present:** UTD, Fabric API, Architectury, JustQuests, Scriptor.
**Log:** `runtime/server/logs/S1B_no_jade.log`

```
[UTD] JustQuests integration registered: 4 objectives, reward source=utdmod:justquests_reward
[UTD] Scriptor integration registered: words infuse_region, tension_response, regional, region_target
Done (11.541s)!
```

- No `Jade integration registered` line — correct; Jade is discovered through its
  own `jade` entrypoint, so its absence simply means `UTDJadePlugin` is never
  invoked. No UTD code path throws.
- The Scriptor `class_776` / `BlockRenderDispatcherAccessor` mixin warning is
  Scriptor's client-only mixin on a dedicated server (same platform noise as
  S1-A), not related to Jade.
- JustQuests and Scriptor still register; clean shutdown, all chunks saved.

**Verdict: PASS.**

---

## Case S1-B-4 — all companions present (post-fix baseline)

**Log:** `runtime/server/logs/S1A_startup_v2.log`

Re-ran the full all-companion startup/shutdown on the fixed build. JustQuests (4
objectives), Scriptor (4 words) and Jade (entity provider) all register;
`Done (11.779s)`; shutdown saves all dimensions with **no chunk-save error**.
Confirms the fixed build did not regress the combined configuration.

**Verdict: PASS.**

---

## Summary

| Case | Companion absent | Remaining integrations | Ready | Clean shutdown | Verdict |
|---|---|---|---|---|---|
| S1-B-1 | JustQuests | Scriptor, Jade | ✔ | ✔ | PASS |
| S1-B-2 | Scriptor | JustQuests, Jade | ✔ | ✔ | PASS |
| S1-B-3 | Jade | JustQuests, Scriptor | ✔ | ✔ | PASS |
| S1-B-4 | none (baseline) | all three | ✔ | ✔ | PASS |

UTD initializes and tears down cleanly in every subset. No absent companion
causes a UTD exception, an aborted initialization, or a chunk-save failure. The
only companion-related log lines are the companions' own missing-data-pack /
missing-block-entity diagnostics, which UTD handles without error.
