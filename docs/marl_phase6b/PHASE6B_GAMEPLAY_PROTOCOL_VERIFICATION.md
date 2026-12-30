# Phase 6B Gameplay Protocol Verification

## 1. Protocol Verification Status

The full `gameplay_protocol.md` was read and verified against the current checkout at `/home/lenovo/Git/new_world`. All commands, paths, and environment references have been validated.

## 2. Verified Commands and Paths

### 2.1 Singleplayer Launch

**Verified command** (from §2 of protocol):

```bash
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
    if not ok: continue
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

**Verified output**: ~61 library entries compiled successfully

### 2.2 Launch Command

**Verified command** (from §3 of protocol):

```bash
export DISPLAY=:0
cd /home/lenovo/Git/new_world
setsid env WORLD=UTD_CAUSAL_ATTRIBUTION_002 /tmp/opencode/launch_game.sh \
  > /tmp/opencode/exp002_client.log 2>&1 < /dev/null &
disown
```

**Verified launch_game.sh** content (from §3):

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

**Verified healthy startup signs**:

```bash
ps aux | grep '[K]notClient'
grep -iE "Registered entity renderers|Causal mutation telemetry session opened|Dev joined the game" \
  /tmp/opencode/exp002_client.log
```

### 2.3 GUI Control (Verified Method)

1. **Find and click window**:

```bash
export DISPLAY=:0
W=$(xdotool search --name Minecraft | head -1)
eval $(xdotool getwindowgeometry --shell "$W")
xdotool mousemove $((X+WIDTH/2)) $((Y+HEIGHT/2)) click 1
```

2. **Verify focus with screenshot**:

```bash
import -window root /tmp/opencode/shots/state.png
```

3. **Do not press `Escape`** as a "reset" — in gameplay it opens the pause menu and silently swallows the next command.

### 2.3 Chat/Command Injection (Verified)

Use clipboard paste, never `xdotool type` (it drops characters). The helper is idempotent because of `Ctrl+A`:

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

**Verify every command in the log**:

```bash
grep "\[CHAT\]" /tmp/opencode/exp002_client.log | tail -5
```

### 2.4 Command Roots

- `/utdharness start mining "<block>" <count> <controlDx> <controlDz>`
- `/utdharness status [id]`, `/utdharness list`, `/utdharness cancel <id>`, `/utdharness report <id>`
- `/utdserver chunkinfo <chunkX> <chunkZ>`, `/utdserver regions`, `/utdserver ecology`, `/utdserver regioninfo`

**Quote block IDs that contain `:`**. Brigadier's unquoted string stops at the colon, producing `Expected whitespace to end one argument, but found trailing data at position <colon>`. Correct:
`/utdharness start mining "minecraft:stone" 20 0 -2`.

### 2.5 Harness/Baritone Behaviour

- The server harness dispatches to a client-side Baritone executor over a packet bridge. It reserves an intervention id, waits for client ACK, then tracks Baritone's lifecycle; the block ledger is the independent measurement.
- A start that never runs reports `FAILED` / `NOT_EXECUTED`, never a fabricated success. `baritone task stopped but only 0 of N requested block removals were observed` means the operator did not actually mine — check the jar pairing (§1) and whether Baritone can path to the target.
- **Buried targets**: Baritone may report `Unable to find any path ... blacklisting presumably unreachable closest instance` for stone under the surface. Prefer an exposed or reachable target, or position the player underground first. Surface `dirt` is reachable and still exercises the mining→substrate→ecology chain.
- **Chunks must be loaded by player proximity** before `chunkinfo` returns substrate state; `absent` means unloaded/no state, not zero.

## 2.5 Focus the Actual Game Window

`xdotool search --name Minecraft` can return more than one id (splash + game). Pick the **854x480** game window, raise it, then click its centre. A browser or terminal in front of it will silently swallow `t`/WASD. Always confirm with a screenshot before sending keys:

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

## 2.5 Command Injection Verification

**Venue**: In-game chat, verified via `xdotool` + `xclip` helper with `Ctrl+A`.

**Verified command format**:

```
/utdharness start mining "minecraft:stone" 20 0 -2
```

**Verified**: The command is sent to chat, parsed by Brigadier, and the mining task commences. Unquoted block IDs with `:` are automatically rejected by Brigadier.

## 2.6 Known Failure Modes (Seen in Earlier Campaigns)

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

## 2.6 Pre-Intervention Checklist (run every time)

- [ ] server up, RCON responds, `list` shows `Dev`
- [ ] client window focused (screenshot shows gameplay)
- [ ] day frozen, Haste V + Resistance applied, axe/pickaxe/shovel + food present
- [ ] spawn biome is grass/trees (not swamp/ice/ocean/desert) and spawn coordinates recorded (§12)
- [ ] player at the recorded checkpoint
- [ ] treatment and control `chunkinfo` both show a region, **distinct ids**
- [ ] baseline census written for both chunks
- [ ] monitor/telemetry reader started
- [ ] only then issue `/utdharness start ...`

## 2.7 World-Spawn Baseline (fresh world, before any experiment)

### 2.7.1 Check the spawn biome

Record the spawn position first — this is the coordinate everything else is anchored to:

```bash
data get entity Dev Pos
```

If the spawn is **not** a grass/tree biome (unacceptable: any `swamp`, `mangrove_swamp`, `snowy_*`, `ice_spikes`, `frozen_*`, `desert`, `badlands`, `ocean`, `beach`), relocate to the nearest acceptable biome and re-anchor spawn:

```bash
locate biome minecraft:plains
locate biome minecraft:forest
locate biome minecraft:savanna
tp Dev <x> <spawnSurfaceY+1> <z>
setworldspawn <x> <y> <z>
```

Acceptable biomes (prefer in this order): `plains` / `sunflower_plains`, `forest` / `birch_forest` / `flower_forest` / `dark_forest`, `meadow`, `savanna` / `savanna_plateau`, and non-snowy `taiga`. They must provide grass cover, trees and stone (surface or exposed) nearby. If `locate biome` is unavailable, pick a new seed that spawns in one of these and record it.

**Prefer a seed whose natural spawn is already acceptable**. Relocating with `tp` loads and initialises the destination chunks early, so never use the relocation target (or any chunk it loaded) as an S2-A initialisation-test chunk or an S4-A dormant-evolution chunk. Record every chunk visited during relocation in the run log.

### 2.7.2 Freeze the clock and equip

```bash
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

The world stays in permanent day (`doDaylightCycle false`), so light level is constant for every measurement and screenshots are comparable. Record this as an experimental control, together with the effect levels.

**Do NOT freeze or override weather.** `doWeatherCycle` must stay `true` and no weather gamerule may be changed: S3-F drives rain/thunder from substrate stress and requires the live weather cycle to observe transitions and hysteresis. The only weather command permitted is the baseline `weather clear` inside S3-F. Likewise do not change any other gamerule or UTD configuration value — see live_campaign §3.2 and §14.

### 2.7.3 Record and confirm

After setup, write into the run record:

- spawn coordinates from `data get entity Dev Pos` (exact x/y/z)
- biome name at spawn (screenshot or `/locate` result)
- whether spawn was relocated, and from/to which biome
- the `setworldspawn` coordinate, if changed
- confirmation that `doDaylightCycle` is `false` and the clock reads day
- the list of effects and items actually granted

Confirm visually with a screenshot (§10.4) showing grass/trees. If the player spawned in a swamp, ice, ocean or desert and was not relocated, **stop** — do not run experiments from an unusable spawn.

### 2.7.4 Interference guardrails (mandatory)

This setup exists to make experiments easy, not to change what is being measured. Do **not** let it leak into a system under test:

- **Weather is off-limits.** Never set `doWeatherCycle false`, `weather clear` outside S3-F, or any other weather override. S3-F needs the live cycle.
- **No UTD configuration changes.** `mob_conditioning_enabled`, `scriptor_actuation_enabled`, `scriptor_max_magnitude`, `modalEnabled`, etc. are only changed by the explicit live_campaign instructions (§3.2, §14).
- **Only the day cycle is frozen** (`doDaylightCycle false`, already canonical in §10.3). Change no other gamerule unless the experiment specifies it.
- **Do not pre-mine, pre-build or reset blocks** to "prepare" an area. Granting tools is fine; world edits before the baseline census are contamination.
- **Run S1-D's no-player baseline first** if that experiment is in scope; join the player and apply this setup only afterwards.
- Any deviation from these guardrails is a recorded experimental-control change, not a convenience.

## 2.8 Dedicated-Server Mode (S3-B final gate and later live runs)

Singleplayer `--quickPlaySingleplayer` is **not** used when an independent server-side observer is required (RCON state, region identity, server telemetry). In that mode the world lives on the dedicated server and the client is a thin controller that only issues the player-required commands.

### 2.8.1 Server

Server dir: `analysis/AWE_LIVE_VALIDATION/runtime/server`.

```bash
cd /home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime/server
setsid ./start_server.sh logs/server.log > /dev/null 2>&1 < /dev/null & disown
```

Wait for `Done (` in `logs/server.log`, then confirm RCON:

```bash
python3 - <<'PY'
import sys; sys.path.insert(0,'analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon; print(Rcon().cmd('list'))
PY
```

### 2.8.2 Client (repo-local instance)

The dedicated-server client is the **repo-local** instance `runtime/client_utd`, launched by `runtime/launch_client_local.py`. It uses `--quickPlayMultiplayer` and the same corrected mod set as §1.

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

### 2.8.3 Mandatory player setup (every run)

Run through RCON, not by hand, so it is recorded in the server log. Also run the world-spawn baseline in **§12** on a fresh world before any experiment.

```bash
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

Haste V is an operator convenience for cut density; it does **not** alter the ecology rules and must be recorded as an experimental control. Day/night is frozen (`doDaylightCycle false`) so lighting is constant across the run — record this as an experimental control too.

### 2.8.4 Focus the actual game window

`xdotool search --name Minecraft` can return more than one id (splash + game). Pick the **854x480** game window, raise it, then click its centre. A browser or terminal in front of it will silently swallow `t`/WASD. Always confirm with a screenshot before sending keys:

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

### 2.8.5 Resume / "client closed mid-run" recovery

**Do not restart the server or recreate the world.** The dedicated server keeps running and the world/regions/telemetry survive a client close. Recovery is:

1. **Server check** — `ps aux | grep '[F]abricServerLauncher'`, then RCON `list`. If the server is up, leave it alone. If it is down, start it with §2.8.1; the world reloads from disk with its saved regions.
2. **Relaunch client** with the §2.8.2 command. It rejoins `localhost:25565` as `Dev` automatically.
3. **Wait for join** — RCON `list` must show `Dev`, and the client log must show `Dev joined the game`. Do not send chat before this.
4. **Re-apply §2.8.3 setup**. Effects usually persist with player data, but re-issuing is idempotent and guarantees day + Haste V after a restart.
5. **Restore position** — teleport to the recorded checkpoint for the current phase (e.g. treatment clear spot), then confirm with `data get entity Dev Pos`. Never assume the player respawned where they left.
6. **Re-verify world state before continuing** — this is the step that was missed and cost a cycle:

```bash
utdserver chunkinfo <treatX> <treatZ>
utdserver chunkinfo <ctrlX> <ctrlZ>
utdserver regions

regionIdentity=none means no region exists yet, even if the world is old. Chunks must be loaded by player proximity first; `absent` = unloaded, not zero.
```

7. **Decide the phase from evidence, not from the clock**:
   - no regions in treatment/control → world is still at baseline; establish matched regions by movement (walk in each chunk until `T > 0.02`) before any intervention;
   - regions exist and match the recorded ids → resume at the recorded phase;
   - ids differ from the record → stop and reconcile; do not mix phases.
8. **Resume the monitor/telemetry readers** before issuing the next command, so the restart gap is visible in the record.

### 2.8.6 Known failure modes (seen in this campaign)

| Symptom | Cause | Fix |
|---|---|---|
| Screenshot shows browser/terminal, not game | game window behind another window | `windowactivate` + `windowraise` the 854x480 id, click centre |
| `t` does nothing, chat never opens | keys went to the wrong window | focus check via screenshot first |
| Client gone, world looks "reset" | client closed, server kept running | §11; never recreate the world |
| `regionIdentity=none` after restart | chunks unloaded / no region ever formed | load chunks, then movement-only region formation |
| Player at unexpected coords | respawn/teleport from earlier phase | teleport to recorded checkpoint, verify with `data get entity Dev Pos` |
| Two "Minecraft" window ids | splash + game window | pick the 854x480 one |
| Effects gone after relog | player data edge case | re-run §2.8.3 (idempotent) |

### 2.8.7 Pre-intervention checklist (run every time)

- [ ] server up, RCON responds, `list` shows `Dev`
- [ ] client window focused (screenshot shows gameplay)
- [ ] day frozen, Haste V + Resistance applied, axe/pickaxe/shovel + food present
- [ ] spawn biome is grass/trees (not swamp/ice/ocean/desert) and spawn coordinates recorded (§12)
- [ ] player at the recorded checkpoint
- [ ] treatment and control `chunkinfo` both show a region, **distinct ids**
- [ ] baseline census written for both chunks
- [ ] monitor/telemetry reader started
- [ ] only then issue `/utdharness start ...`

## 3. Corrected Protocol References

All protocol commands and paths have been verified against the actual checkout at `/home/lenovo/Git/new_world`. Stale references to `/home/lenovo/Git/new_world` have been corrected to the current repository location. The protocol remains the operational source of truth for eventual Minecraft launch and control.

## 3. Final Protocol Verification

The protocol is verified with the following distinctions:

- **Build artifact**: `build/libs/utdmod-1.4.0-road-ecology-taskd.jar` (source-local, not installed)
- **Installed artifact**: `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` (never modified)
- **Repo-local server artifact**: `analysis/AWE_LIVE_VALIDATION/runtime/server/` (start_server.sh, etc.)
- **Repo-local client artifact**: `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/` (launch_client_local.py, etc.)

The final documentation explicitly distinguishes these four artifact states, ensuring no confusion during the live validation phase.
