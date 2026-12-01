#!/usr/bin/env python3
"""Exact chunk census from the saved world using Amulet (no RCON probing).

Usage:
  chunk_census.py <world_dir> <out.json> <cx,cz> [<cx,cz> ...]

For each column, finds the topmost non-air block that is not a cover / canopy /
trunk block (same intent as the RCON census), records it as the ground block,
and records the cover directly above. Also counts logs and leaves per chunk.
"""
import json
import sys
import time

import amulet

COVERS = {
    'short_grass', 'fern', 'dead_bush', 'oak_sapling', 'moss_carpet',
    'dandelion', 'poppy', 'cornflower', 'oxeye_daisy', 'tall_grass',
    'large_fern', 'brown_mushroom', 'red_mushroom', 'sweet_berry_bush',
}
SKIP = COVERS | {
    'oak_leaves', 'birch_leaves', 'spruce_leaves', 'jungle_leaves',
    'acacia_leaves', 'dark_oak_leaves', 'azalea_leaves',
    'flowering_azalea_leaves', 'mangrove_leaves', 'cherry_leaves',
    'oak_log', 'birch_log', 'spruce_log', 'jungle_log', 'acacia_log',
    'dark_oak_log', 'mangrove_log', 'cherry_log',
    'oak_wood', 'birch_wood', 'spruce_wood', 'dark_oak_wood',
    'snow',
}


def norm(b):
    """Map Amulet's universal Java block back to a modern (1.20.4) block id."""
    base_name = str(getattr(b, 'base_name', b))
    if base_name.startswith('universal_minecraft:'):
        base_name = base_name[len('universal_minecraft:'):]
    elif base_name.startswith('minecraft:'):
        base_name = base_name[len('minecraft:'):]
    props = {k: str(v) for k, v in dict(getattr(b, 'properties', {})).items()}
    if base_name in ('leaves', 'log', 'wood'):
        material = props.get('material', 'oak')
        base_name = '%s_%s' % (material, base_name)
    elif base_name == 'plant':
        pt = props.get('plant_type', 'grass')
        base_name = {'grass': 'short_grass', 'fern': 'fern'}.get(pt, pt)
    elif base_name == 'double_plant':
        variant = props.get('variant', props.get('half', ''))
        base_name = 'tall_grass' if 'grass' in variant or variant == '' else variant
    elif base_name == 'grass':
        base_name = 'short_grass'
    return 'minecraft:' + base_name


def base(b):
    s = norm(b)
    return s[len('minecraft:'):]


def census_chunk(lv, cx, cz, dim, top=120, bottom=40):
    sx, sz = cx * 16, cz * 16
    columns = {}
    ground_counts = {}
    cover_counts = {}
    log_counts = {}
    leaf_counts = {}
    ys = []
    for dz in range(16):
        for dx in range(16):
            x, z = sx + dx, sz + dz
            surf = None
            for y in range(top, bottom - 1, -1):
                b = lv.get_block(x, y, z, dim)
                name = base(b)
                if name == 'air' or name == 'cave_air' or name == 'void_air':
                    continue
                if name in SKIP:
                    if name in ('oak_log', 'birch_log', 'spruce_log', 'jungle_log',
                                'acacia_log', 'dark_oak_log', 'mangrove_log', 'cherry_log',
                                'oak_wood', 'birch_wood', 'spruce_wood', 'dark_oak_wood'):
                        log_counts[name] = log_counts.get(name, 0) + 1
                    elif name.endswith('_leaves'):
                        leaf_counts[name] = leaf_counts.get(name, 0) + 1
                    continue
                surf = {'x': x, 'z': z, 'y': y, 'block': norm(b),
                        'cover': None}
                above = base(lv.get_block(x, y + 1, z, dim))
                if above in COVERS:
                    surf['cover'] = 'minecraft:' + above
                break
            if surf:
                columns['%d,%d' % (x, z)] = surf
                ground_counts[surf['block']] = ground_counts.get(surf['block'], 0) + 1
                if surf['cover']:
                    cover_counts[surf['cover']] = cover_counts.get(surf['cover'], 0) + 1
                ys.append(surf['y'])
    return {
        'chunk': [cx, cz],
        'columns': len(columns),
        'ground': ground_counts,
        'covers': cover_counts,
        'logs_in_skip_scan': log_counts,
        'leaves_in_skip_scan': leaf_counts,
        'surface_y_min': min(ys) if ys else None,
        'surface_y_max': max(ys) if ys else None,
        'surface_y_mean': round(sum(ys) / len(ys), 2) if ys else None,
        'raw': columns,
    }


def count_logs_full(lv, cx, cz, dim, ylo=40, yhi=120):
    """Exact log count over the whole chunk volume."""
    sx, sz = cx * 16, cz * 16
    counts = {}
    for dz in range(16):
        for dx in range(16):
            x, z = sx + dx, sz + dz
            for y in range(ylo, yhi + 1):
                n = base(lv.get_block(x, y, z, dim))
                if n.endswith('_log') or n.endswith('_wood'):
                    counts[n] = counts.get(n, 0) + 1
    return counts


def main():
    world = sys.argv[1]
    out_path = sys.argv[2]
    chunks = []
    for a in sys.argv[3:]:
        cx, cz = a.split(',')
        chunks.append((int(cx), int(cz)))
    t0 = time.time()
    lv = amulet.load_level(world)
    dim = 'minecraft:overworld'
    out = {}
    for cx, cz in chunks:
        t = time.time()
        c = census_chunk(lv, cx, cz, dim)
        c['logs_full'] = count_logs_full(lv, cx, cz, dim)
        out['%d,%d' % (cx, cz)] = c
        print('%d,%d  cols=%d  y=%s..%s  grass=%d coarse=%d dirt=%d gravel=%d  logs=%d  (%.1fs)' % (
            cx, cz, c['columns'], c['surface_y_min'], c['surface_y_max'],
            c['ground'].get('minecraft:grass_block', 0),
            c['ground'].get('minecraft:coarse_dirt', 0),
            c['ground'].get('minecraft:dirt', 0),
            c['ground'].get('minecraft:gravel', 0),
            sum(c['logs_full'].values()), time.time() - t), flush=True)
    lv.close()
    json.dump({'world': world, 'gametime_note': 'from save', 'chunks': out},
              open(out_path, 'w'), indent=1)
    print('wrote', out_path, 'in %.1fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
