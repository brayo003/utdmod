# Gameplay Protocol — Direct Minecraft (Fabric) Client Launch & Control

Verified method for launching and driving the UTD Fabric client under X11. This is
the method used for `UTD_CONTROLLED_MINING_001`, `UTD_CAUSAL_ATTRIBUTION_002`, and
the S3-B runs. The world name is a parameter (`WORLD`).

> **Two launch modes.** Sections 1–8 describe the *singleplayer* mode
> (`--quickPlaySingleplayer <WORLD>`). The S3-B final gate uses a *dedicated
> server* with a repo-local client. That mode has its own launcher and a
> resume-after-close procedure; see **§10 Dedicated-server mode** and
> **§11 Resume / "client closed mid-run" recovery**. Read §10–§12 before any
> experiment: **§12 World-spawn baseline** covers permanent day, player effects
> and tools, and ensuring a grass/tree spawn with recorded coordinates.

## 1. Preconditions

- Display: `export DISPLAY=:0`. Confirm with `xdotool search --name Minecraft`.
- Tools: `xdotool`, `xclip`, ImageMagick `import` (screenshots).
- Game dir: `/home/lenovo/.minecraft/instances/utd`.
- Exactly **one** active `utdmod-*.jar` in `mods/`. Verified build:
  `utdmod-1.4.0-road-ecology.jar`
  (`sha256 9677fb9de0483cb000351949f9f9ec66ce91a20e1ed2b7fc671ea2e364d37b2f`,
  `2,973,818 B`). `.bak-*` files are inert.

### Baritone jar pairing (critical)

Baritone is split into an API jar and an implementation jar, and the versions
**must match**. The working pair is:

- `baritone-api-fabric-1.10.4.jar`
- `baritone-standalone-fabric-1.10.4.jar`

Do **not** pair `baritone-api-fabric-1.10.7.jar` with the 1.10.4 standalone. It
loads but `mineByName` throws a `NullPointerException` inside
`baritone.api.utils.BlockOptionalMetaLookup.<init>` (triggered through
`fabric-resource-conditions-api-v1`), so the mine task never starts and the
harness reports `0 of N requested block removals`. The mismatched jar was backed
up to
`analysis/AWE_LIVE_VALIDATION/EXP002_BASELINE/mod_backups/baritone-api-fabric-1.10.7.jar`.

Note: `run/mods/baritone.jar` is a **dev/named-mappings** build; do not copy it
into the production instance.

### Why SKLauncher is NOT used

The SKLauncher GUI process exits on outbound failures to
`sessionserver.mojang.com` / `api.mojang.com` (see
`~/.minecraft/sklauncher/sklauncher_logs.txt`). It never reaches the game here.
We launch Fabric's `KnotClient` directly with the same classpath/args the
launcher builds. Same instance and mods; only the launcher's online auth step is
bypassed. Offline `--username Dev --accessToken 0 --userType legacy` is
sufficient for singleplayer.

## 2. Classpath (`cp.txt`)

`/tmp/opencode` may be cleared, so rebuild on demand:

```bash
mkdir -p /tmp/opencode
python3 - <<'EOF'
import json
MC="/home/lenovo/.minecraft"
base=json.load(open(f"{MC}/versions/1.20.4/1.20.4.json"))
fab=json.load(open(f"{MC}/versions/fabric-loader-0.18.1-1.20.4/fabric-loader-0.18.1-1.20.4.json"))
libs=[]
def allow(l):
    rules=l.get('rules')
    if not rules: return True
    ok=False
    for r in rules:
        osn=r.get('os',{}).get('name')
        if r.get('action')=='allow' and (osn is None or osn=='linux'): ok=True
        if r.get('action')=='disallow' and osn=='linux': ok=False
    return ok
for d in (base.get('libraries',[]), fab.get('libraries',[])):
    for l in d:
        if not allow(l): continue
        dl=l.get('downloads',{})
        art=dl.get('artifact')
        if art and art.get('path'):
            libs.append(f"{MC}/libraries/{art['path']}")
        else:
            parts=l.get('name','').split(':')
            if len(parts)>=3:
                g,a,v=parts[:3]
                fn=f"{a}-{v}"+(f"-{parts[3]}" if len(parts)>3 else "")+".jar"
                libs.append(f"{MC}/libraries/{g.replace('.','/')}/{a}/{v}/{fn}")
        for key,c in (dl.get('classifiers') or {}).items():
            if 'linux' in key or 'x86_64' in key:
                libs.append(f"{MC}/libraries/{c['path']}")
libs.append(f"{MC}/versions/fabric-loader-0.18.1-1.20.4/fabric-loader-0.18.1-1.20.4.jar")
open('/tmp/opencode/cp.txt','w').write(':'.join(libs))
print("libs:",len(libs))
EOF
```

Expect ~61 entries.

## 3. Launch

Run from `/home/lenovo/Git/new_world` so mod output lands in this repo's `logs/`
and `utd_logs/`. **Detach with `setsid`** so the JVM is not reaped with the tool
shell; use a modest heap (the machine has ~7.6 GB and a 4.6 GB heap has been
killed silently under memory pressure):

```bash
export DISPLAY=:0
cd /home/lenovo/Git/new_world
setsid env WORLD=UTD_CAUSAL_ATTRIBUTION_002 /tmp/opencode/launch_game.sh \
  > /tmp/opencode/exp002_client.log 2>&1 < /dev/null &
disown
```

`/tmp/opencode/launch_game.sh`:

```bash
#!/bin/bash
set -e
MC=/home/lenovo/.minecraft
GD=$MC/instances/utd
NAT=$MC/versions/fabric-loader-0.18.1-1.20.4/fabric-loader-0.18.1-1.20.4-natives-5606861850344
CP=$(cat /tmp/opencode/cp.txt)
WORLD=${WORLD:?set WORLD to the save name}
exec /usr/lib/jvm/java-1.25.0-openjdk-amd64/bin/java \
  -XX:+UnlockExperimentalVMOptions -XX:+UseG1GC \
  -XX:G1NewSizePercent=20 -XX:G1ReservePercent=20 -XX:MaxGCPauseMillis=50 -XX:G1HeapRegionSize=16M \
  -Xmx3584m \
  -Dlog4j2.formatMsgNoLookups=true \
  -Djava.library.path="$NAT" -Djna.tmpdir="$NAT" \
  -Dorg.lwjgl.system.SharedLibraryExtractPath="$NAT" -Dio.netty.native.workdir="$NAT" \
  -cp "$CP" net.fabricmc.loader.impl.launch.knot.KnotClient \
  --username Dev --version fabric-loader-0.18.1-1.20.4 --gameDir "$GD" \
  --assetsDir "$MC/assets" --assetIndex 12 \
  --uuid 2c15296c-98cc-331c-9e40-41125b877f66 --accessToken 0 \
  --userType legacy --versionType release --width 854 --height 480 \
  --quickPlaySingleplayer "$WORLD"
```

Healthy startup signs:

```bash
ps aux | grep '[K]notClient'
grep -iE "Registered entity renderers|Causal mutation telemetry session opened|Dev joined the game" \
  /tmp/opencode/exp002_client.log
```

## 4. GUI control (verified method)

The game window is a normal X11 window, but focus and key delivery are finicky.
Follow this order exactly:

1. Find the window and **click into it** — `windowactivate` alone sometimes does
   not deliver keys:
   ```bash
   export DISPLAY=:0
   W=$(xdotool search --name Minecraft | head -1)
   eval $(xdotool getwindowgeometry --shell "$W")
   xdotool mousemove $((X+WIDTH/2)) $((Y+HEIGHT/2)) click 1
   ```
2. Verify focus/state with a screenshot rather than assuming:
   ```bash
   import -window root /tmp/opencode/shots/state.png
   ```
3. **Do not press `Escape` as a "reset".** In gameplay it opens the pause menu and
   silently swallows the next command. To close chat, send `Return` (send) or
   `Escape` *only when chat is known to be open*.
4. The `t` key can double-fire: it opens chat and inserts a stray `t`. Always
   `Ctrl+A` before pasting so the paste replaces whatever is in the box.
5. Read the state from the screenshot: pause menu, chat bar, or gameplay. Click
   buttons by screen coordinates derived from the window geometry.

## 5. Chat / command injection (verified)

Use clipboard paste, never `xdotool type` (it drops characters). The helper is
idempotent because of `Ctrl+A`:

```bash
#!/bin/bash
# usage: chat.sh '<command>'
export DISPLAY=:0
W=$(xdotool search --name Minecraft | head -1)
[ -z "$W" ] && { echo "no window"; exit 1; }
eval $(xdotool getwindowgeometry --shell "$W")
xdotool mousemove $((X+WIDTH/2)) $((Y+HEIGHT/2)) click 1
sleep 0.3
xdotool key --clearmodifiers t
sleep 0.5
xdotool key --clearmodifiers ctrl+a
sleep 0.15
printf '%s' "$1" | xclip -selection clipboard
xdotool key --clearmodifiers ctrl+v
sleep 0.35
xdotool key --clearmodifiers Return
sleep 0.3
```

Verify every command in the log:

```bash
grep "\[CHAT\]" /tmp/opencode/exp002_client.log | tail -5
```

### Command roots (they are not `/utd`)

- `/utdharness start mining "<block>" <count> <controlDx> <controlDz>`
- `/utdharness status [id]`, `/utdharness list`, `/utdharness cancel <id>`, `/utdharness report <id>`
- `/utdserver chunkinfo <chunkX> <chunkZ>`, `/utdserver regions`,
  `/utdserver ecology`, `/utdserver regioninfo`

**Quote block IDs that contain `:`.** Brigadier's unquoted string stops at the
colon, producing `Expected whitespace to end one argument, but found trailing
data at position <colon>`. Correct:
`/utdharness start mining "minecraft:stone" 20 0 -2`.

## 6. Harness / Baritone behaviour

- The server harness dispatches to a client-side Baritone executor over a
  packet bridge. It reserves an intervention id, waits for client ACK, then
  tracks Baritone's lifecycle; the block ledger is the independent measurement.
- A start that never runs reports `FAILED` / `NOT_EXECUTED`, never a fabricated
  success. `baritone task stopped but only 0 of N requested block removals were
  observed` means the operator did not actually mine — check the jar pairing
  (§1) and whether Baritone can path to the target.
- **Buried targets:** Baritone may report `Unable to find any path ... blacklisting
  presumably unreachable closest instance` for stone under the surface. Prefer an
  exposed or reachable target, or position the player underground first. Surface
  `dirt` is reachable and still exercises the mining→substrate→ecology chain.
- Chunks must be loaded by player proximity before `chunkinfo` returns substrate
  state; `absent` means unloaded/no state, not zero.

## 7. Logs and telemetry

- Client stdout (redirect target): `/tmp/opencode/exp002_client.log`.
- Repo log: `logs/latest.log` (the mod logs to the **cwd**, which is the repo).
- Causal telemetry: `utd_logs/causal_mutations/<session>/`
  - `session.json` is written at world load.
  - `mutations.jsonl` is created **lazily on the first emitted mutation**; its
    absence means no mutation has occurred yet, not that logging is broken.
- Experiment/semantic telemetry: `logs/utd_experiments/`,
  `utd_logs/semantic_telemetry/`.
- A mutation record is emitted by, e.g., `TensionEvents.playerBlockBreak`,
  `ResourceRegenerationActuator.placeOre`, and the ecology placement methods.

## 8. Graceful shutdown

1. `/save-all flush` (or just use the menu save).
2. Click window, press `Escape`, then click **Save and Quit to Title**
   (center button near the bottom of the pause menu).
3. Confirm the save in the log:
   `ThreadedAnvilChunkStorage: All dimensions are saved`.
4. The JVM stays alive at the title screen; it is then safe to `kill <pid>`.
5. Check `session.json` shows `"interrupted":false`.

## 9. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Keys do nothing | window not truly focused | click window center first |
| `t/utdharness ...` appears as chat | `t` double-fired / stale chat | `Ctrl+A` before paste (helper does this) |
| Command swallowed, pause menu opens | `Escape` pressed in gameplay | don't use Escape as reset |
| `Expected whitespace ... trailing data` | unquoted block id with `:` | quote the block id |
| Harness `FAILED`, 0 removals | Baritone API/impl version mismatch | use api+standalone 1.10.4 |
| Baritone "unable to find any path" | target buried/unreachable | expose or approach target |
| JVM dies with no crash report | memory pressure / process reaping | `setsid`, `-Xmx3584m` |
| `mutations.jsonl` missing | no mutation emitted yet | trigger a real block break/placement |

## 10. Dedicated-server mode (S3-B final gate and later live runs)

Singleplayer `--quickPlaySingleplayer` is **not** used when an independent
server-side observer is required (RCON state, region identity, server telemetry).
In that mode the world lives on the dedicated server and the client is a thin
controller that only issues the player-required commands.

### 10.1 Server

Server dir: `analysis/AWE_LIVE_VALIDATION/runtime/server`.

```bash
cd /home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime/server
# level-name, seed, online-mode=false, rcon 25575/awelive are already in
# server.properties; back it up before changing anything.
setsid ./start_server.sh logs/server.log > /dev/null 2>&1 < /dev/null & disown
```

Wait for `Done (` in `logs/server.log`, then confirm RCON:

```bash
python3 - <<'PY'
import sys; sys.path.insert(0,'analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon; print(Rcon().cmd('list'))
PY
```

### 10.2 Client (repo-local instance)

The dedicated-server client is the **repo-local** instance
`runtime/client_utd`, launched by `runtime/launch_client_local.py`. It uses
`--quickPlayMultiplayer` and the same corrected mod set as §1.

```bash
cd /home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime
setsid env DISPLAY=:0 UTD_SERVER=localhost:25565 UTD_USERNAME=Dev \
  python3 launch_client_local.py \
  > /home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/S3B_FINAL_GATE_CLEARANCE/logs/client_relaunch.log 2>&1 < /dev/null &
disown
```

Health checks (all three must pass):

```bash
ps aux | grep '[K]notClient'
grep -E 'Connecting to localhost|Dev joined the game' \
  /home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/S3B_FINAL_GATE_CLEARANCE/logs/client_relaunch.log
python3 -c "import sys;sys.path.insert(0,'analysis/AWE_LIVE_VALIDATION/runtime');from rcon import Rcon;print(Rcon().cmd('list'))"
```

### 10.3 Mandatory player setup (every join)

Run through RCON, not by hand, so it is recorded in the server log. Also run the
world-spawn baseline in **§12** on a fresh world before any experiment.

```text
time set day
gamerule doDaylightCycle false
effect give Dev minecraft:haste 999999 4 true
effect give Dev minecraft:resistance 999999 2 true
effect give Dev minecraft:regeneration 999999 1 true
effect give Dev minecraft:saturation 999999 1 true
give Dev minecraft:netherite_axe 1
give Dev minecraft:netherite_pickaxe 1
give Dev minecraft:netherite_shovel 1
give Dev minecraft:netherite_sword 1
give Dev minecraft:cooked_beef 16
give Dev minecraft:torch 64
```

Haste V is an operator convenience for cut density; it does **not** alter the
ecology rules and must be recorded as an experimental control. Day/night is
frozen (`doDaylightCycle false`) so lighting is constant across the run — record
this as an experimental control too.

### 10.4 Focus the actual game window

`xdotool search --name Minecraft` can return more than one id (splash + game).
Pick the **854x480** game window, raise it, then click its centre. A browser or
terminal in front of it will silently swallow `t`/WASD. Always confirm with a
screenshot before sending keys:

```bash
export DISPLAY=:0
for W in $(xdotool search --name Minecraft); do
  eval $(xdotool getwindowgeometry --shell "$W")
  echo "$W ${WIDTH}x${HEIGHT}"
done
W=<the 854x480 id>
xdotool windowactivate "$W"; xdotool windowraise "$W"
eval $(xdotool getwindowgeometry --shell "$W")
xdotool mousemove $((X+WIDTH/2)) $((Y+HEIGHT/2)) click 1
import -window root /tmp/opencode/shots/state.png
```

## 11. Resume / "client closed mid-run" recovery

**Do not restart the server or recreate the world.** The dedicated server keeps
running and the world/regions/telemetry survive a client close. Only the client
process and the player session are lost. Recovery is:

1. **Server check** — `ps aux | grep '[F]abricServerLauncher'`, then RCON `list`.
   If the server is up, leave it alone. If it is down, start it with §10.1; the
   world reloads from disk with its saved regions.
2. **Relaunch client** with the §10.2 command. It rejoins `localhost:25565` as
   `Dev` automatically.
3. **Wait for join** — RCON `list` must show `Dev`, and the client log must show
   `Dev joined the game`. Do not send chat before this.
4. **Re-apply §10.3 setup.** Effects usually persist with player data, but
   re-issuing is idempotent and guarantees day + Haste V after a restart.
5. **Restore position** — teleport to the recorded checkpoint for the current
   phase (e.g. treatment clear spot), then confirm with
   `data get entity Dev Pos`. Never assume the player respawned where they left.
6. **Re-verify world state before continuing** — this is the step that was
   missed and cost a cycle:
   ```text
   utdserver chunkinfo <treatX> <treatZ>
   utdserver chunkinfo <ctrlX> <ctrlZ>
   utdserver regions
   ```
   `regionIdentity=none` means no region exists yet, even if the world is old.
   Chunks must be loaded by player proximity first; `absent` = unloaded, not zero.
7. **Decide the phase from evidence, not from the clock:**
   - no regions in treatment/control → world is still at baseline; establish
     matched regions by movement (walk in each chunk until `T > 0.02`) before
     any intervention;
   - regions exist and match the recorded ids → resume at the recorded phase;
   - ids differ from the record → stop and reconcile; do not mix phases.
8. **Resume the monitor/telemetry readers** before issuing the next command, so
   the restart gap is visible in the record.

### 11.1 Known failure modes (seen in this campaign)

| Symptom | Cause | Fix |
|---|---|---|
| Screenshot shows browser/terminal, not game | game window behind another window | `windowactivate` + `windowraise` the 854x480 id, click centre |
| `t` does nothing, chat never opens | keys went to the wrong window | focus check via screenshot first |
| Client gone, world looks "reset" | client closed, server kept running | §11; never recreate the world |
| `regionIdentity=none` after restart | chunks unloaded / no region ever formed | load chunks, then movement-only region formation |
| Player at unexpected coords | respawn/teleport from earlier phase | teleport to recorded checkpoint, verify with `data get entity Dev Pos` |
| Two "Minecraft" window ids | splash + game window | pick the 854x480 one |
| Effects gone after relog | player data edge case | re-run §10.3 (idempotent) |

### 11.2 Pre-intervention checklist (run every time)

- [ ] server up, RCON responds, `list` shows `Dev`
- [ ] client window focused (screenshot shows gameplay)
- [ ] day frozen, Haste V + Resistance applied, axe/pickaxe/shovel + food present
- [ ] spawn biome is grass/trees (not swamp/ice) and spawn coordinates recorded (§12)
- [ ] player at the recorded checkpoint
- [ ] treatment and control `chunkinfo` both show a region, **distinct ids**
- [ ] baseline census written for both chunks
- [ ] monitor/telemetry reader started
- [ ] only then issue `/utdharness start ...`

## 12. World-spawn baseline (fresh world, before any experiment)

Experiment targets must be reachable and comparable. A swamp, ice, ocean or
desert spawn is not usable: we need **grass, trees and stone** within easy reach.
Do this immediately after a new world loads and before any `/utdharness` command.
Run the commands through RCON (server mode) or the §5 chat helper (singleplayer).

### 12.1 Check the spawn biome

Record the spawn position first — this is the coordinate everything else is
anchored to:

```text
data get entity Dev Pos
```

If the spawn is **not** a grass/tree biome (unacceptable: any `swamp`,
`mangrove_swamp`, `snowy_*`, `ice_spikes`, `frozen_*`, `desert`, `badlands`,
`ocean`, `beach`), relocate to the nearest acceptable biome and re-anchor spawn:

```text
locate biome minecraft:plains
locate biome minecraft:forest
locate biome minecraft:savanna
tp Dev <x> <spawnSurfaceY+1> <z>
setworldspawn <x> <y> <z>
```

Acceptable biomes (prefer in this order): `plains` / `sunflower_plains`,
`forest` / `birch_forest` / `flower_forest` / `dark_forest`, `meadow`,
`savanna` / `savanna_plateau`, and non-snowy `taiga`. They must provide grass
cover, trees and stone (surface or exposed) nearby. If `locate biome` is
unavailable, pick a new seed that spawns in one of these and record it.

**Prefer a seed whose natural spawn is already acceptable.** Relocating with
`tp` loads and initialises the destination chunks early, so never use the
relocation target (or any chunk it loaded) as an S2-A initialisation-test chunk
or an S4-A dormant-evolution chunk. Record every chunk visited during relocation
in the run log.

### 12.2 Freeze the clock and equip

```text
time set day
gamerule doDaylightCycle false
effect give Dev minecraft:haste 999999 4 true
effect give Dev minecraft:resistance 999999 2 true
effect give Dev minecraft:regeneration 999999 1 true
effect give Dev minecraft:saturation 999999 1 true
give Dev minecraft:netherite_axe 1
give Dev minecraft:netherite_pickaxe 1
give Dev minecraft:netherite_shovel 1
give Dev minecraft:netherite_sword 1
give Dev minecraft:cooked_beef 16
give Dev minecraft:torch 64
```

The world stays in permanent day (`doDaylightCycle false`), so light level is
constant for every measurement and screenshots are comparable. Record this as
an experimental control, together with the effect levels.

**Do NOT freeze or override weather.** `doWeatherCycle` must stay `true` and no
weather gamerule may be changed: S3-F drives rain/thunder from substrate stress
and requires the live weather cycle to observe transitions and hysteresis. The
only weather command permitted is the baseline `weather clear` inside S3-F.
Likewise do not change any other gamerule or UTD configuration value — see
live_campaign §3.2 and §14.

### 12.3 Record and confirm

After setup, write into the run record:

- spawn coordinates from `data get entity Dev Pos` (exact x/y/z)
- biome name at spawn (screenshot or `/locate` result)
- whether spawn was relocated, and from/to which biome
- the `setworldspawn` coordinate, if changed
- confirmation that `doDaylightCycle` is `false` and the clock reads day
- the list of effects and items actually granted

Confirm visually with a screenshot (§10.4) showing grass/trees. If the player
spawned in a swamp, ice, ocean or desert and was not relocated, **stop** — do not
run experiments from an unusable spawn.

### 12.4 Interference guardrails (mandatory)

This setup exists to make experiments easy, not to change what is being measured.
Do **not** let it leak into a system under test:

- **Weather is off-limits.** Never set `doWeatherCycle false`, `weather clear`
  outside S3-F, or any other weather override. S3-F needs the live cycle.
- **No UTD configuration changes.** `mob_conditioning_enabled`,
  `scriptor_actuation_enabled`, `scriptor_max_magnitude`, `modalEnabled`, etc.
  are only changed by the explicit live_campaign instructions (§3.2, §14).
- **Only the day cycle is frozen** (`doDaylightCycle false`, already canonical in
  §10.3). Change no other gamerule unless the experiment specifies it.
- **Do not pre-mine, pre-build or reset blocks** to "prepare" an area. Granting
  tools is fine; world edits before the baseline census are contamination.
- **Run S1-D's no-player baseline first** if that experiment is in scope; join
  the player and apply this setup only afterwards.
- Any deviation from these guardrails is a recorded experimental-control change,
  not a convenience.
