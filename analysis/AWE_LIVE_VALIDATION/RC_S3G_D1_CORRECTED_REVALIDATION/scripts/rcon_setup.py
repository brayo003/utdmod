#!/usr/bin/env python3
import datetime, os, sys
sys.path.insert(0, '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon
OUT = '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION/scenarios/setup_and_spawn_baseline.txt'
r = Rcon()
cmds = [
 'list',
 'time query gametime',
 'time set day',
 'gamerule doDaylightCycle false',
 'gamerule doDaylightCycle',
 'gamerule doWeatherCycle',
 'data get entity Dev Pos',
 'locate biome minecraft:forest',
 'locate biome minecraft:plains',
 'effect give Dev minecraft:haste 999999 4 true',
 'effect give Dev minecraft:resistance 999999 2 true',
 'effect give Dev minecraft:regeneration 999999 1 true',
 'effect give Dev minecraft:saturation 999999 1 true',
 'give Dev minecraft:netherite_axe 1',
 'give Dev minecraft:netherite_pickaxe 1',
 'give Dev minecraft:netherite_shovel 1',
 'give Dev minecraft:netherite_sword 1',
 'give Dev minecraft:cooked_beef 16',
 'give Dev minecraft:torch 64',
 'data get entity Dev',
 'gamerule doDaylightCycle',
 'gamerule doWeatherCycle',
 'time query gametime',
 'time query daytime',
]
with open(OUT, 'a') as f:
    f.write('=== CORRECTED D1 REVALIDATION JOIN + MANDATORY PLAYER SETUP §10.3 + §12 ===\n')
    for c in cmds:
        ts = datetime.datetime.now().strftime('%H:%M:%S')
        resp = r.cmd(c, drain=0.05)
        f.write(f'\n[{ts}] > {c}\n{resp}\n')
        f.flush()
        print(f'[{ts}] > {c}\n{resp}\n')
