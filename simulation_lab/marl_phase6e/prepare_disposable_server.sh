#!/usr/bin/env bash
set -euo pipefail

REPO=$(git rev-parse --show-toplevel)
SERVER=/tmp/utd-marl-phase6e-server
SOURCE_SERVER="$REPO/analysis/AWE_LIVE_VALIDATION/runtime/server"
ARTIFACT="$REPO/build/libs/utdmod-1.4.0-road-ecology.jar"
TASKD_ENABLED=${1:-true}
SKELETON_ENABLED=${2:-false}
if [[ "$TASKD_ENABLED" != true && "$TASKD_ENABLED" != false ]] \
   || [[ "$SKELETON_ENABLED" != true && "$SKELETON_ENABLED" != false ]]; then
  echo "usage: $0 [taskd-enabled:true|false] [skeleton-enabled:true|false]" >&2
  exit 2
fi

if [[ "$SERVER" != /tmp/utd-marl-phase6e-server ]]; then
  echo "refusing non-disposable server path: $SERVER" >&2
  exit 2
fi
if [[ ! -f "$ARTIFACT" || ! -f "$SOURCE_SERVER/fabric-server-launch.jar" \
      || ! -f "$SOURCE_SERVER/server.jar" ]]; then
  echo "missing built artifact or verified Fabric server inputs" >&2
  exit 2
fi
if [[ -f "$SERVER/server.properties" ]] && ( : >/dev/tcp/127.0.0.1/25595 ) 2>/dev/null; then
  echo "RCON is already listening; stop the disposable server before preparing files" >&2
  exit 2
fi

mkdir -p "$SERVER/mods" "$SERVER/logs"
cp "$SOURCE_SERVER/fabric-server-launch.jar" "$SERVER/fabric-server-launch.jar"
cp "$SOURCE_SERVER/server.jar" "$SERVER/server.jar"
cp "$SOURCE_SERVER/fabric-server-launcher.properties" "$SERVER/fabric-server-launcher.properties"
cp "$SOURCE_SERVER/mods/fabric-api-0.97.3+1.20.4.jar" "$SERVER/mods/fabric-api-0.97.3+1.20.4.jar"
cp "$ARTIFACT" "$SERVER/mods/utdmod-1.4.0-road-ecology.jar"
printf 'eula=true\n' > "$SERVER/eula.txt"

CONFIG_DIR=$(mktemp -d /tmp/utd-taskd-config.XXXXXX)
trap 'rm -rf "$CONFIG_DIR"' EXIT
python3 - "$ARTIFACT" "$CONFIG_DIR/utd-mod-config.properties" "$TASKD_ENABLED" "$SKELETON_ENABLED" <<'PY'
from pathlib import Path
from zipfile import ZipFile
import sys

src, dst = map(Path, sys.argv[1:3])
taskd_enabled, skeleton_enabled = sys.argv[3:5]
name = "utd-mod-config.properties"
settings = {
    "marl_taskd_enabled": taskd_enabled,
    "marl_taskd_experiment_id": "phase6e-disposable",
    "marl_taskd_producer_role": "PRODUCER",
    "marl_taskd_receiver_role": "DECIDER",
    "marl_taskd_relay_placement": "correct",
    "marl_taskd_policy_seed": "4105",
    "marl_taskd_telemetry_enabled": "true",
    "marl_taskd_task_activation_enabled": taskd_enabled,
    "marl_skeleton_controller_enabled": skeleton_enabled,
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

cat > "$SERVER/server.properties" <<'EOF'
motd=UTD Phase 6E disposable integration only
level-name=phase6e_disposable_world
level-seed=6819006
level-type=minecraft\:normal
server-ip=127.0.0.1
server-port=25585
enable-rcon=true
rcon.port=25595
rcon.password=phase6e-disposable-2026
online-mode=false
allow-cheats=true
spawn-protection=0
view-distance=6
simulation-distance=6
max-tick-time=-1
sync-chunk-writes=true
generate-structures=false
spawn-monsters=true
spawn-animals=false
spawn-npcs=false
white-list=false
EOF

cat > "$SERVER/start_server.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
L=/home/lenovo/.minecraft/libraries
CP="$L/org/ow2/asm/asm/9.9/asm-9.9.jar:$L/org/ow2/asm/asm-analysis/9.9/asm-analysis-9.9.jar:$L/org/ow2/asm/asm-commons/9.9/asm-commons-9.9.jar:$L/org/ow2/asm/asm-tree/9.9/asm-tree-9.9.jar:$L/org/ow2/asm/asm-util/9.9/asm-util-9.9.jar:$L/net/fabricmc/sponge-mixin/0.16.5+mixin.0.8.7/sponge-mixin-0.16.5+mixin.0.8.7.jar:$L/net/fabricmc/intermediary/1.20.4/intermediary-1.20.4.jar:$L/net/fabricmc/fabric-loader/0.18.1/fabric-loader-0.18.1.jar"
LOG="${1:-logs/phase6e-server.log}"
mkdir -p logs
exec /usr/lib/jvm/java-17-openjdk-amd64/bin/java -Xmx"${UTD_XMX:-1G}" -Xms512M -cp "$CP" \
  net.fabricmc.loader.impl.launch.server.FabricServerLauncher nogui > "$LOG" 2>&1
EOF
chmod +x "$SERVER/start_server.sh"
sha256sum "$ARTIFACT" "$SERVER/mods/utdmod-1.4.0-road-ecology.jar" \
  "$SERVER/fabric-server-launch.jar" "$SERVER/mods/fabric-api-0.97.3+1.20.4.jar"
printf 'Disposable server prepared at %s\n' "$SERVER"
printf 'No existing world directory was copied or removed.\n'
