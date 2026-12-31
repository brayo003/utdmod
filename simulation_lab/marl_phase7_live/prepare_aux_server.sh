#!/usr/bin/env bash
set -euo pipefail

REPO=$(git rev-parse --show-toplevel)
SERVER=/tmp/utd-marl-phase7-aux
SOURCE_SERVER="$REPO/analysis/AWE_LIVE_VALIDATION/runtime/server"
ARTIFACT="$REPO/build/libs/utdmod-1.4.0-road-ecology.jar"
WORLD=${1:-phase7_aux_world}
TASKD_ENABLED=${2:-false}
SKELETON_ENABLED=${3:-false}
POLICY_MODE=${4:-recovered}
XMX=${5:-768M}

if [[ "$SERVER" != /tmp/utd-marl-phase7-aux ]]; then
  echo "refusing non-disposable aux server path: $SERVER" >&2
  exit 2
fi
if [[ ! -f "$ARTIFACT" || ! -f "$SOURCE_SERVER/fabric-server-launch.jar" \
      || ! -f "$SOURCE_SERVER/server.jar" ]]; then
  echo "missing built artifact or verified Fabric server inputs" >&2
  exit 2
fi
if [[ -f "$SERVER/server.properties" ]] && ( : >/dev/tcp/127.0.0.1/25596 ) 2>/dev/null; then
  echo "aux RCON is already listening; stop the aux server before preparing files" >&2
  exit 2
fi

mkdir -p "$SERVER/mods" "$SERVER/logs"
cp "$SOURCE_SERVER/fabric-server-launch.jar" "$SERVER/fabric-server-launch.jar"
cp "$SOURCE_SERVER/server.jar" "$SERVER/server.jar"
cp "$SOURCE_SERVER/fabric-server-launcher.properties" "$SERVER/fabric-server-launcher.properties"
cp "$SOURCE_SERVER/mods/fabric-api-0.97.3+1.20.4.jar" "$SERVER/mods/fabric-api-0.97.3+1.20.4.jar"
printf 'eula=true\n' > "$SERVER/eula.txt"

CONFIG_DIR=$(mktemp -d /tmp/utd-taskd-config-aux.XXXXXX)
trap 'rm -rf "$CONFIG_DIR"' EXIT
python3 - "$ARTIFACT" "$CONFIG_DIR/utd-mod-config.properties" \
  "$TASKD_ENABLED" "$SKELETON_ENABLED" "$POLICY_MODE" <<'PY'
from pathlib import Path
from zipfile import ZipFile
import sys

src, dst = map(Path, sys.argv[1:3])
taskd_enabled, skeleton_enabled, policy_mode = sys.argv[3:6]
name = "utd-mod-config.properties"
settings = {
    "marl_taskd_enabled": taskd_enabled,
    "marl_taskd_experiment_id": "phase7-aux",
    "marl_taskd_producer_role": "PRODUCER",
    "marl_taskd_receiver_role": "DECIDER",
    "marl_taskd_relay_placement": "correct",
    "marl_taskd_policy_seed": "4105",
    "marl_taskd_telemetry_enabled": "true",
    "marl_taskd_task_activation_enabled": taskd_enabled,
    "marl_skeleton_controller_enabled": skeleton_enabled,
    "marl_skeleton_policy_mode": policy_mode,
    "marl_skeleton_decision_cooldown_ticks": "5",
    "marl_skeleton_max_entities_per_chunk": "8",
}
with ZipFile(src) as archive:
    lines = archive.read(name).decode("utf-8").splitlines()
for key, value in settings.items():
    matching = [i for i, line in enumerate(lines) if line.startswith(key + "=")]
    if matching:
        lines[matching[-1]] = f"{key}={value}"
        for index in reversed(matching[:-1]):
            del lines[index]
    else:
        lines.append(f"{key}={value}")
config = ("\n".join(lines) + "\n").encode()
dst.write_bytes(config)
PY
cp "$ARTIFACT" "$SERVER/mods/utdmod-1.4.0-road-ecology.jar"
"${JAVA_HOME:-/usr/lib/jvm/java-17-openjdk-amd64}/bin/jar" \
  --update --file "$SERVER/mods/utdmod-1.4.0-road-ecology.jar" \
  -C "$CONFIG_DIR" utd-mod-config.properties

cat > "$SERVER/server.properties" <<EOF
motd=UTD Phase 7 auxiliary disposable validation only
level-name=$WORLD
level-seed=6819006
level-type=minecraft\\:normal
server-ip=127.0.0.1
server-port=25586
enable-rcon=true
rcon.port=25596
rcon.password=phase7-disposable-2026
online-mode=false
allow-cheats=true
spawn-protection=0
view-distance=6
simulation-distance=6
max-tick-time=-1
sync-chunk-writes=true
generate-structures=false
spawn-monsters=false
spawn-animals=false
spawn-npcs=false
white-list=false
EOF

cat > "$SERVER/start_server.sh" <<EOF
#!/usr/bin/env bash
set -euo pipefail
cd "\$(dirname "\$0")"
L=/home/lenovo/.minecraft/libraries
CP="\$L/org/ow2/asm/asm/9.9/asm-9.9.jar:\$L/org/ow2/asm/asm-analysis/9.9/asm-analysis-9.9.jar:\$L/org/ow2/asm/asm-commons/9.9/asm-commons-9.9.jar:\$L/org/ow2/asm/asm-tree/9.9/asm-tree-9.9.jar:\$L/org/ow2/asm/asm-util/9.9/asm-util-9.9.jar:\$L/net/fabricmc/sponge-mixin/0.16.5+mixin.0.8.7/sponge-mixin-0.16.5+mixin.0.8.7.jar:\$L/net/fabricmc/intermediary/1.20.4/intermediary-1.20.4.jar:\$L/net/fabricmc/fabric-loader/0.18.1/fabric-loader-0.18.1.jar"
LOG="\${1:-logs/phase7-aux-server.log}"
mkdir -p logs
exec /usr/lib/jvm/java-17-openjdk-amd64/bin/java -Xmx$XMX -Xms256M -cp "\$CP" \\
  net.fabricmc.loader.impl.launch.server.FabricServerLauncher nogui > "\$LOG" 2>&1
EOF
chmod +x "$SERVER/start_server.sh"
sha256sum "$ARTIFACT" "$SERVER/mods/utdmod-1.4.0-road-ecology.jar" \
  "$SERVER/fabric-server-launch.jar" "$SERVER/mods/fabric-api-0.97.3+1.20.4.jar"
printf 'Aux disposable server prepared at %s world=%s taskd=%s skeleton=%s mode=%s\n' \
  "$SERVER" "$WORLD" "$TASKD_ENABLED" "$SKELETON_ENABLED" "$POLICY_MODE"
