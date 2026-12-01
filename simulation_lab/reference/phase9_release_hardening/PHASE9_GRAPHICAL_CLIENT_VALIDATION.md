# Phase 9 — Graphical Client Validation

**Status:** PASS for the client-visible movement and forestry consequences, with two
non-blocking client resource defects recorded in §6.
**Artifact:** `utdmod-1.3.jar`, SHA-256 `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`
**Client:** SKLauncher 3.2.18, Fabric Loader 0.18.1, Minecraft 1.20.4, 58 mods including
`baritone 1.10.7`, Fabric API and `utdmod`.
**Server:** the disposable Phase 9 Fabric 1.20.4 server, `localhost:25565`.
**Session:** 2026-11-16 03:19:52–03:51:02 UTC (06:19:52–06:51:02 local).

All values below are **[measured]** unless marked **[interpretation]**. The client was a real,
graphical Fabric client rendering the real world; it was not a headless protocol client. Input
was driven by Baritone, not by a human at the keyboard, as agreed with the user. The user
observed the screen.

---

## 1. Why Baritone input satisfies this gate

The gate is "does the player-visible world show the modelled consequences?", not "did a human
press W?". Baritone issues ordinary client movement and block-break actions through the same
client code path as a player. The client renders the resulting block changes, particles and
HUD exactly as it would for manual input. The distinction is recorded here because it bounds
the claim: this validates rendering and player-visible state, not human usability or hand-eye
feel.

The launch was also automated. The launcher's first attempt opened **Create New World** because
`synthetic` clicks landed on the wrong control. That world (`hello`) was left untouched. The
working method was to reconstruct the launcher's own Fabric command line and pass
`--username`, `--gameDir`, `--assetsDir`, `--accessToken -`, `--server localhost --port 25565`.
The launcher's half-command had to be corrected from
`-DFabricMcEmu= net.minecraft.client.main.Main  …KnotClient` to
`-DFabricMcEmu=net.minecraft.client.main.Main …KnotClient`; otherwise the loader arguments were
ignored and a vanilla client started.

## 2. Movement consequence

The client joined and was teleported to `(700.5, 96, 200.5)`, facing east. Baritone was given
`#goto 730 96 200` through chat and walked the route at sprint speed. On arrival:

| Measurement | Value |
|---|---:|
| Player position | `730.519, 96, 200.506` |
| Chunk `44,12` traversal exposure | **32.469** |
| Chunk `44,12` threshold | 31.0 |
| Chunk `44,12` `eligible` | **true** |
| Adjacent chunk `45,12` exposure | 22.633 (`eligible=false`) |
| `dirt_path` blocks found at `y=95, z=200` | **x = 704, 706, 708, 710, 712, 714, 716, 718** |

An independent block query (`execute if block … minecraft:dirt_path`) confirmed each of the
eight positions. Tested positions `705, 707, …, 729` were not path blocks. Adjacent-chunk
exposure below threshold is the expected behaviour: only the chunk that crossed the gate was
converted.

![Dirt path, HUD hidden](evidence/screenshots/fabric_path_east_clean.png)

The clean screenshot shows the path as a continuous run of brown path blocks on grass, with no
HUD. The HUD-on screenshot shows the same view with the mod overlay.

**Measured:** exposure, eligibility and independently queried block identities.
**[interpretation]** The player-visible trail is the direct consequence of the persisted
traversal ledger, not a client-side effect or a texture swap.

## 3. Client HUD

The HUD rendered on the real client and updated during play. A representative frame showed:

```
Tension: 0.00 (local 0.01 | feel 0.39)
Research: default
Regions: 0  Largest: 0  Scars: 0  Waves: 0  Osc: 0
Substrate depth: 0.001 transport: (0.00, 0.00)
Model: EXT 0.56  CM: 0.00 [EXTRACTIVE]
Repeated oscillations observed across the field; system showing cyclical dynamics.
```

![Client HUD](evidence/screenshots/current_state.png)

**Measured:** the HUD text is produced by the client mod and composited over the world.
**[interpretation]** The overlay is technically informative but dense and jargon-heavy for a
release build; `Regions: 0` was accurate for the loaded area (no formed region) but reads as a
failure to a player. HUD readability is a release-quality concern, not a correctness failure.

## 4. Forestry consequence

A four-log oak pillar was placed at `(724, 95..98, 200)` (chunk `45,12`). Before the action the
client showed the pillar standing on the grass strip:

![Four-log pillar before](evidence/screenshots/respawn_tree.png)

Baritone was then told `#mine oak_log`. It removed the pillar before wandering to natural trees.
After the action:

- Block queries at `(724, 95..98, 200)` returned **air at all four heights**.
- The world screenshot shows the hole where the pillar stood, next to the dirt path.
- Semantic telemetry for chunk `45,12` recorded exactly **one `mature_tree`** (tick 108685) and
  **three `felled_log`** events (ticks 108699, 108713, 108725), i.e. one tree, not four.
- The forestry counters therefore moved by one tree, matching the four-log dedup fix validated
  headlessly.

![Pillar removed](evidence/screenshots/tree_retry_before.png)

**Measured:** block removal, event labels, event ticks, chunk id.
**[interpretation]** The player sees a tree disappear and the region attributes it as one
felled tree. This is the first graphical confirmation of the forestry label fix.

## 5. What this gate does and does not prove

It proves:

- the release JAR loads in a real Fabric 1.20.4 client alongside 57 other mods;
- a real client can join the dedicated server and render the world;
- the traversal model, threshold, path actuator and forestry attribution are visible to a
  player, not only to telemetry;
- the HUD renders live model state.

It does not prove:

- natural-terrain path formation (the corridor was flat grass);
- a formed region's visual/HUD representation (`Regions: 0` throughout this session);
- human hand-input usability, framerate, or subjective feel;
- that all client assets are clean — two defects were found (§6).

## 6. Client defects found by graphical validation

Both were logged by the real client at startup; neither crashed the game and neither affected
the movement or forestry consequences.

| Defect | Client log line | Root cause | Severity |
|---|---|---|---|
| Invalid `sounds.json` | `Invalid sounds.json in resourcepack: 'utdmod'` / `Expected entry to be a JsonObject, was "UTD...t."` | `assets/utdmod/sounds.json` contains a top-level `_comment` **string**; the vanilla parser treats every top-level key as a sound-event object | Non-blocking; all custom UTD sound events are rejected |
| Missing item model | `Unable to load model: 'utdmod:tension_stabilizer#inventory'` / `FileNotFoundException: utdmod:models/item/tension_stabilizer.json` | `ModItems.TENSION_STABILIZER` is registered and shown in the creative tab, but has no model JSON and no texture under `textures/item/` | Non-blocking; item renders as the missing-model placeholder in creative |

A third error, `java.lang.NullPointerException` in
`baritone.api.utils.BlockOptionalMeta.getManager`, was Baritone's tab-completer failing on
`#mine oak_log 4` (an invalid Baritone argument). It is third-party and unrelated to UTD. The
offline client also logged expected profile/Realms authentication failures because the session
used `--accessToken -`.

These defects are carried into `PHASE9_REMAINING_GAPS.md` with exact remediation. They were not
fixed in this build because doing so would change the validated JAR and require a full re-run of
the headless, gate and live evidence chain; the defects are cosmetic/audio and do not affect the
release-critical mechanics.

## 7. Gate

| Gate | Verdict |
|---|---|
| Release JAR loads in a real graphical Fabric client | PASS |
| Client joins the dedicated server | PASS |
| Baritone-driven movement produces a player-visible dirt path | PASS |
| Adjacent sub-threshold chunk stays grass | PASS |
| Forestry removal is visible and attributed as one tree | PASS |
| UTD HUD renders live state | PASS |
| Formed-region visual/HUD representation | NOT TESTED (`Regions: 0`) |
| Natural-terrain path formation | NOT TESTED |
| Client resource integrity (no invalid/missing assets) | **FAIL** (2 non-blocking cosmetic/audio defects, §6) |
| Human hand-input usability | NOT TESTED (Baritone input accepted by user) |

## 8. Evidence

- `evidence/screenshots/direct_join.png`
- `evidence/screenshots/fabric_pass1_typed.png`
- `evidence/screenshots/fabric_arrive730.png`
- `evidence/screenshots/fabric_path_east_clean.png`
- `evidence/screenshots/fabric_path_east_hud_on.png`
- `evidence/screenshots/current_state.png`
- `evidence/screenshots/respawn_tree.png`
- `evidence/screenshots/tree_retry_before.png`
- `evidence/screenshots/MANIFEST.md` (SHA-256 of each file)
- `evidence/logs/client_ui_session_recovered.log` (decompressed from the rotated client log;
  covers 03:19:52–03:51:02 UTC)
- `server/utd_logs/semantic_telemetry/2026-11-16T05-02-26/semantic.jsonl` (not copied in full;
  the relevant four forestry rows are quoted in §4)
