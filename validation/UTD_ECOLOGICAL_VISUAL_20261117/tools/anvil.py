#!/usr/bin/env python3
"""Minimal read-only Minecraft 1.20.4 Anvil region reader.

Reads block_states palettes from region files; used only for measurement.
Fixed: int/long array cursor advance and top-down column scan.
"""
import gzip, io, json, os, struct, sys, zlib
from collections import Counter, defaultdict

# ---------- NBT ----------
TAG_END, TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG, TAG_FLOAT, TAG_DOUBLE = range(7)
TAG_BYTE_ARRAY, TAG_STRING, TAG_LIST, TAG_COMPOUND, TAG_INT_ARRAY, TAG_LONG_ARRAY = range(7, 13)

AIR = ("minecraft:air", "minecraft:cave_air", "minecraft:void_air")
# non-solid decoration that should not count as the walking surface
DECOR = {
    "minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern", "minecraft:large_fern",
    "minecraft:dandelion", "minecraft:poppy", "minecraft:cornflower", "minecraft:azure_bluet",
    "minecraft:oxeye_daisy", "minecraft:allium", "minecraft:blue_orchid", "minecraft:lily_of_the_valley",
    "minecraft:torchflower", "minecraft:pink_petals", "minecraft:sunflower", "minecraft:lilac",
    "minecraft:rose_bush", "minecraft:peony", "minecraft:dead_bush", "minecraft:vine",
    "minecraft:oak_leaves", "minecraft:birch_leaves", "minecraft:spruce_leaves",
    "minecraft:jungle_leaves", "minecraft:acacia_leaves", "minecraft:dark_oak_leaves",
    "minecraft:mangrove_leaves", "minecraft:cherry_leaves", "minecraft:azalea_leaves",
    "minecraft:flowering_azalea_leaves", "minecraft:sugar_cane", "minecraft:water",
    "minecraft:seagrass", "minecraft:tall_seagrass", "minecraft:kelp", "minecraft:kelp_plant",
    "minecraft:snow", "minecraft:wheat", "minecraft:carrots", "minecraft:potatoes",
    "minecraft:beetroots", "minecraft:torch", "minecraft:wall_torch",
}
# plants/decoration ignored when looking for the top solid surface block
TOP_IGNORE = set(AIR) | DECOR


class NBT:
    def __init__(self, data):
        self.b = data
        self.i = 0

    def u1(self):
        v = self.b[self.i]; self.i += 1; return v

    def i1(self):
        v = struct.unpack_from(">b", self.b, self.i)[0]; self.i += 1; return v

    def u2(self):
        v = struct.unpack_from(">H", self.b, self.i)[0]; self.i += 2; return v

    def i2(self):
        v = struct.unpack_from(">h", self.b, self.i)[0]; self.i += 2; return v

    def i4(self):
        v = struct.unpack_from(">i", self.b, self.i)[0]; self.i += 4; return v

    def i8(self):
        v = struct.unpack_from(">q", self.b, self.i)[0]; self.i += 8; return v

    def f4(self):
        v = struct.unpack_from(">f", self.b, self.i)[0]; self.i += 4; return v

    def f8(self):
        v = struct.unpack_from(">d", self.b, self.i)[0]; self.i += 8; return v

    def string(self):
        n = self.u2()
        s = self.b[self.i:self.i + n].decode("utf-8", "replace")
        self.i += n
        return s

    def payload(self, t):
        if t == TAG_BYTE: return self.i1()
        if t == TAG_SHORT: return self.i2()
        if t == TAG_INT: return self.i4()
        if t == TAG_LONG: return self.i8()
        if t == TAG_FLOAT: return self.f4()
        if t == TAG_DOUBLE: return self.f8()
        if t == TAG_BYTE_ARRAY:
            n = self.i4(); v = self.b[self.i:self.i + n]; self.i += n; return v
        if t == TAG_STRING: return self.string()
        if t == TAG_LIST:
            et = self.u1(); n = self.i4()
            return [self.payload(et) for _ in range(n)]
        if t == TAG_COMPOUND:
            out = {}
            while True:
                tt = self.u1()
                if tt == TAG_END: return out
                name = self.string()
                out[name] = self.payload(tt)
        if t == TAG_INT_ARRAY:
            n = self.i4()
            if n <= 0:
                return []
            v = list(struct.unpack_from(">%di" % n, self.b, self.i))
            self.i += 4 * n
            return v
        if t == TAG_LONG_ARRAY:
            n = self.i4()
            if n <= 0:
                return []
            v = list(struct.unpack_from(">%dq" % n, self.b, self.i))
            self.i += 8 * n
            return v
        raise ValueError("tag %d at %d" % (t, self.i))


def read_nbt(data):
    n = NBT(data)
    t = n.u1()
    if t != TAG_COMPOUND:
        raise ValueError("root not compound")
    n.string()
    return n.payload(TAG_COMPOUND)


# ---------- region ----------
def region_path(world_dir, cx, cz):
    return os.path.join(world_dir, "region", "r.%d.%d.mca" % (cx >> 5, cz >> 5))


def read_chunk_raw(path, cx, cz):
    """Return NBT root for chunk (cx,cz) or None."""
    idx = (cx & 31) + (cz & 31) * 32
    with open(path, "rb") as f:
        f.seek(idx * 4)
        off = struct.unpack(">I", f.read(4))[0]
        if off == 0:
            return None
        off = (off >> 8) * 4096
        f.seek(off)
        length = struct.unpack(">I", f.read(4))[0]
        comp = f.read(1)[0]
        payload = f.read(length - 1)
    if comp == 1:
        raw = gzip.decompress(payload)
    elif comp == 2:
        raw = zlib.decompress(payload)
    elif comp == 3:
        raw = payload
    else:
        raise ValueError("unknown compression %d" % comp)
    return read_nbt(raw)


def iter_chunks(path, min_sy=None, max_sy=None):
    """Yield (cx, cz, nbt_root) for each present chunk in a .mca file."""
    with open(path, "rb") as f:
        header = f.read(8192)
        if len(header) < 8192:
            return
        for idx in range(1024):
            off = struct.unpack_from(">I", header, idx * 4)[0]
            if off == 0:
                continue
            off = (off >> 8) * 4096
            f.seek(off)
            length = struct.unpack(">I", f.read(4))[0]
            comp = f.read(1)[0]
            payload = f.read(length - 1)
            try:
                if comp == 1:
                    raw = gzip.decompress(payload)
                elif comp == 2:
                    raw = zlib.decompress(payload)
                elif comp == 3:
                    raw = payload
                else:
                    continue
                root = read_nbt(raw)
            except Exception as e:
                print("chunk decode error at idx %d: %s" % (idx, e), file=sys.stderr)
                continue
            yield (root.get("xPos", idx % 32), root.get("zPos", idx // 32), root)


def unpack_section(bs):
    """Return list of 4096 block-state names in section-local order (y,z,x)."""
    pal = bs.get("palette") or []
    names = [p.get("Name", "minecraft:air") for p in pal]
    if not names:
        return ["minecraft:air"] * 4096
    if len(names) == 1:
        return [names[0]] * 4096
    bits = max(4, (len(names) - 1).bit_length())
    longs = bs.get("data") or []
    per_long = 64 // bits
    mask = (1 << bits) - 1
    out = []
    for l in longs:
        v = l & 0xFFFFFFFFFFFFFFFF
        for k in range(per_long):
            idx = (v >> (k * bits)) & mask
            if idx < len(names):
                out.append(names[idx])
        if len(out) >= 4096:
            break
    while len(out) < 4096:
        out.append("minecraft:air")
    return out[:4096]


def chunk_columns(root, x0, z0, x1, z1, ymin=-64, ymax=320, skip=TOP_IGNORE):
    """Return {(x,z): (y, block)} topmost non-skipped block per column in box."""
    cx, cz = root.get("xPos"), root.get("zPos")
    if cx is None or cz is None:
        return {}
    bx0, bx1 = cx * 16, cx * 16 + 15
    bz0, bz1 = cz * 16, cz * 16 + 15
    if bx1 < x0 or bx0 > x1 or bz1 < z0 or bz0 > z1:
        return {}
    out = {}
    sy_lo = ymin >> 4
    sy_hi = ymax >> 4
    sections = {}
    for sec in root.get("sections") or []:
        sy = sec.get("Y", 0)
        if sy_lo <= sy <= sy_hi:
            sections[sy] = sec
    for sy in sorted(sections.keys(), reverse=True):
        bs = sections[sy].get("block_states")
        if not bs:
            continue
        blocks = unpack_section(bs)
        for li in range(4095, -1, -1):
            name = blocks[li]
            if name in skip:
                continue
            ly = li >> 8
            lz = (li >> 4) & 15
            lx = li & 15
            wx = cx * 16 + lx
            wz = cz * 16 + lz
            wy = sy * 16 + ly
            if wx < x0 or wx > x1 or wz < z0 or wz > z1 or wy < ymin or wy > ymax:
                continue
            if (wx, wz) in out:
                continue
            out[(wx, wz)] = (wy, name)
    return out


def surface_blocks(path, min_y=-64, max_y=320, skip=TOP_IGNORE):
    """Return dict (x,z)->(y, block) top non-skipped block per column."""
    out = {}
    for cx, cz, root in iter_chunks(path):
        out.update(chunk_columns(root, -30000000, -30000000, 30000000, 30000000,
                                 min_y, max_y, skip))
    return out


def box_surface(world_dir, x0, z0, x1, z1, ymin=40, ymax=120):
    """Snapshot-free box scan. Reads only region files overlapping the box."""
    out = {}
    regions = set()
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            regions.add((cx >> 5, cz >> 5))
    for rx, rz in sorted(regions):
        p = os.path.join(world_dir, "region", "r.%d.%d.mca" % (rx, rz))
        if not os.path.exists(p):
            continue
        for cx in range(rx * 32, rx * 32 + 32):
            for cz in range(rz * 32, rz * 32 + 32):
                if (cx * 16 + 15) < x0 or (cx * 16) > x1:
                    continue
                if (cz * 16 + 15) < z0 or (cz * 16) > z1:
                    continue
                try:
                    root = read_chunk_raw(p, cx, cz)
                except Exception:
                    continue
                if root is None:
                    continue
                out.update(chunk_columns(root, x0, z0, x1, z1, ymin, ymax))
    return out


def box_census(world_dir, x0, z0, x1, z1, ymin=40, ymax=120, names=None):
    """Count block names in a y-band over a box (all blocks, not just surface)."""
    c = Counter()
    regions = set()
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            regions.add((cx >> 5, cz >> 5))
    sy_lo, sy_hi = ymin >> 4, ymax >> 4
    for rx, rz in sorted(regions):
        p = os.path.join(world_dir, "region", "r.%d.%d.mca" % (rx, rz))
        if not os.path.exists(p):
            continue
        for cx in range(rx * 32, rx * 32 + 32):
            for cz in range(rz * 32, rz * 32 + 32):
                if (cx * 16 + 15) < x0 or (cx * 16) > x1:
                    continue
                if (cz * 16 + 15) < z0 or (cz * 16) > z1:
                    continue
                try:
                    root = read_chunk_raw(p, cx, cz)
                except Exception:
                    continue
                if root is None:
                    continue
                for sec in root.get("sections") or []:
                    sy = sec.get("Y", 0)
                    if sy < sy_lo or sy > sy_hi:
                        continue
                    bs = sec.get("block_states")
                    if not bs:
                        continue
                    pal = bs.get("palette") or []
                    plist = [p2.get("Name") for p2 in pal]
                    if len(plist) == 1:
                        # only count the part of the section inside the box/band
                        name = plist[0]
                        if names and name not in names:
                            continue
                        for ly in range(16):
                            wy = sy * 16 + ly
                            if wy < ymin or wy > ymax:
                                continue
                            for lz in range(16):
                                wz = cz * 16 + lz
                                if wz < z0 or wz > z1:
                                    continue
                                for lx in range(16):
                                    wx = cx * 16 + lx
                                    if x0 <= wx <= x1:
                                        c[name] += 1
                        continue
                    blocks = unpack_section(bs)
                    for li, name in enumerate(blocks):
                        if names and name not in names:
                            continue
                        ly = li >> 8
                        wy = sy * 16 + ly
                        if wy < ymin or wy > ymax:
                            continue
                        lz = (li >> 4) & 15
                        lx = li & 15
                        wx = cx * 16 + lx
                        wz = cz * 16 + lz
                        if x0 <= wx <= x1 and z0 <= wz <= z1:
                            c[name] += 1
    return c


def count_blocks(path, names=None):
    c = Counter()
    for cx, cz, root in iter_chunks(path):
        for sec in root.get("sections") or []:
            bs = sec.get("block_states")
            if not bs:
                continue
            pal = bs.get("palette") or []
            plist = [p.get("Name") for p in pal]
            if len(plist) == 1:
                if names and plist[0] not in names:
                    continue
                c[plist[0]] += 4096
                continue
            for name in unpack_section(bs):
                if names and name not in names:
                    continue
                c[name] += 1
    if names:
        return {n: c.get(n, 0) for n in names}
    return c


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "count":
        path = sys.argv[2]
        names = sys.argv[3:] or None
        r = count_blocks(path, names)
        if isinstance(r, dict) and names:
            for k, v in sorted(r.items()):
                print("%-40s %d" % (k, v))
        else:
            for k, v in r.most_common(40):
                print("%-40s %d" % (k, v))
    elif mode == "surface":
        out = surface_blocks(sys.argv[2])
        print(len(out), "columns")
        c = Counter(v[1] for v in out.values())
        for k, v in c.most_common(20):
            print("%-30s %d" % (k, v))
    elif mode == "box":
        # box <world> x0 z0 x1 z1
        wd = sys.argv[2]
        x0, z0, x1, z1 = map(int, sys.argv[3:7])
        s = box_surface(wd, x0, z0, x1, z1)
        c = Counter(v[1] for v in s.values())
        print(len(s), "columns")
        for k, v in c.most_common(20):
            print("%-30s %d" % (k, v))
