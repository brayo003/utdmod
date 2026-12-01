# Environment controls applied for the live run

These are test-environment controls, not simulation changes. They are recorded so
every observation can be reproduced and so no control is mistaken for a UTD
behaviour.

## Server

| Control | Value | When / how | Rationale |
|---|---|---|---|
| Dedicated server | local, `runtime/server`, `server.jar` 1.20.4 | S1-A | Disposable local test world, no shared/production server |
| Fabric Loader | 0.18.1 | S1-A | JustQuests requires `>=0.16` |
| Java | 17.0.17 | S1-A | Campaign requirement |
| World | `world_a`, seed `awe_live_stage1_20261121` | S1-A | Stage 1–4 world |
| `online-mode` | `false` | S1-A | Offline local client; no auth server |
| `pvp` | `false` | S1-A | No player combat |
| RCON | `127.0.0.1:25575`, password `awelive` | S1-A | Deterministic console command injection; responses captured |
| `doDaylightCycle` | **`false`** | 2026-11-21, after S1-D | **Permanent day** for stable observation/screenshots; set with `time set day` (daytime 1000) then `gamerule doDaylightCycle false`. Weather is *not* locked. |
| `time` | daytime 1000 | as above | Permanent noon-ish light |

### Test-player durability

The player was repeatedly killed by hostile mobs during early S1-C setup
(zombies; server log `AWEAgent was slain by Zombie`), which caused respawns and
invalidated precise positioning. The following effects were applied to the test
player only:

```
effect give AWEAgent minecraft:resistance 999999 4 true
effect give AWEAgent minecraft:regeneration 999999 2 true
effect give AWEAgent minecraft:saturation 999999 4 true
```

These make the observer durable during positioning/screenshots. They are cleared
before any experiment whose result could depend on player damage or hunger
(e.g. mob-behaviour observations in S5-E/F), and this is recorded in those
experiments.

## Client

| Control | Value |
|---|---|
| Instance | `/home/lenovo/.minecraft/instances/utd` (SKLauncher profile `utd`) |
| Version | `fabric-loader-0.18.1-1.20.4`, Minecraft 1.20.4 |
| Java | 17.0.17 (`/usr/lib/jvm/java-17-openjdk-amd64`) — deviation from the profile's Java 25, recorded in `PRE_CAMPAIGN_FINDINGS.md` §9.1 |
| Heap | `-Xmx2G -Xms512M` (host also runs the 3 GB server) |
| Launch | `runtime/launch_client.py`, `--quickPlayMultiplayer localhost:25565` |
| Display | `:0`, window 854×480 |
| Render distance | 8 |
| Simulation distance | profile says 4; 1.20.4 clamps it to 5 (`Error parsing option value 4 … range [5:33]`) — client-only, no server effect |
| `maxFps` | 10 |
| `pauseOnLostFocus` | `false` |
| Baritone | 1.10.7 (`baritone-api-fabric-1.10.7.jar`; the instance also contains 1.10.4 standalone but Fabric loads 1.10.7) |

## Reproducibility note

`launch_client.py` reproduces the classpath/arguments for the SKLauncher
`fabric-loader-0.18.1-1.20.4` profile and launches `KnotClient` directly. It
does not modify the instance; it only starts the game process. The server is
started by `runtime/server/start_server.sh`, which assembles the loader
classpath (ASM 9.9, Sponge Mixin 0.8.7, intermediary 1.20.4, loader 0.18.1).
