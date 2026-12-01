#!/usr/bin/env bash
# Session 0 server launch: same classpath as runtime/server/start_server.sh, bounded heap.
set -u
cd /home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime/server
L=/home/lenovo/.minecraft/libraries
CP="$L/org/ow2/asm/asm/9.9/asm-9.9.jar:$L/org/ow2/asm/asm-analysis/9.9/asm-analysis-9.9.jar:$L/org/ow2/asm/asm-commons/9.9/asm-commons-9.9.jar:$L/org/ow2/asm/asm-tree/9.9/asm-tree-9.9.jar:$L/org/ow2/asm/asm-util/9.9/asm-util-9.9.jar:$L/net/fabricmc/sponge-mixin/0.16.5+mixin.0.8.7/sponge-mixin-0.16.5+mixin.0.8.7.jar:$L/net/fabricmc/intermediary/1.20.4/intermediary-1.20.4.jar:$L/net/fabricmc/fabric-loader/0.18.1/fabric-loader-0.18.1.jar"
mkdir -p logs
exec /usr/lib/jvm/java-17-openjdk-amd64/bin/java -Xmx2G -Xms512M -cp "$CP" \
  net.fabricmc.loader.impl.launch.server.FabricServerLauncher nogui
