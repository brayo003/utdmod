#!/usr/bin/env python3
"""Read-only NBT dump for UTD persistent-state files.

`world/data/utd_region_state.dat` is a gzip-compressed NBT compound. This helper
decodes it with the same reader the Anvil measurement tools use and prints
authoritative counters directly from the save, independent of mod commands.

  nbtread.py <file>                 # summary of region state
  nbtread.py <file> --json <out>    # full JSON dump
"""
import gzip, json, os, sys

sys.path.insert(0, os.path.dirname(__file__))
import anvil


def load(path):
    with open(path, "rb") as f:
        raw = f.read()
    try:
        raw = gzip.decompress(raw)
    except OSError:
        pass
    return anvil.read_nbt(raw)


def regions_summary(root):
    # Minecraft wraps a PersistentState payload in a top-level "data" compound.
    if isinstance(root.get("data"), dict):
        root = root["data"]
    out = {
        "schemaVersion": root.get("schemaVersion"),
        "totalRegionsCreated": root.get("totalRegionsCreated"),
        "regions": [],
        "localUnits": len(root.get("localUnits") or []),
    }
    for r in root.get("regions") or []:
        out["regions"].append({
            "identityId": r.get("identityId"),
            "world": r.get("world"),
            "chunks": len(r.get("chunks") or []),
            "chunkList": [[c.get("x"), c.get("z")] for c in (r.get("chunks") or [])][:12],
            "state": r.get("state"),
            "age": r.get("age"),
            "maturity": r.get("maturity"),
            "meanTension": r.get("meanTension"),
            "stress": r.get("stress"),
            "lowTensionTicks": r.get("lowTensionTicks"),
            "history": r.get("history"),
            "succession": r.get("succession"),
            "savedAtMillis": r.get("savedAtMillis"),
        })
    return out


def local_units(root):
    """Per-chunk local ecological units exactly as persisted (the entities that degrade).

    Each unit carries the same succession variables as a region but is scoped to one chunk;
    `dist` is the recent local disturbance energy and `type` the dominant disturbance type.
    Reads only the save file, so it never influences runtime behaviour.
    """
    if isinstance(root.get("data"), dict):
        root = root["data"]
    out = []
    for u in root.get("localUnits") or []:
        eco = u.get("eco") or {}
        out.append({
            "x": u.get("x"), "z": u.get("z"), "world": u.get("world"),
            "stage": (eco.get("s") or {}).get("stage"),
            "degrade": (eco.get("s") or {}).get("degrade"),
            "recover": (eco.get("s") or {}).get("recover"),
            "ground": (eco.get("s") or {}).get("ground"),
            "veg": (eco.get("s") or {}).get("veg"),
            "regen": (eco.get("s") or {}).get("regen"),
            "stability": (eco.get("s") or {}).get("stability"),
            "updated": (eco.get("s") or {}).get("updated"),
            "dist": eco.get("dist"), "type": eco.get("type"), "tick": eco.get("tick"),
        })
    return out


def main():
    path = sys.argv[1]
    root = load(path)
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        with open(out, "w") as f:
            json.dump(regions_summary(root), f, indent=1)
        print("wrote", out)
        return
    print(json.dumps(regions_summary(root), indent=1, default=str))


if __name__ == "__main__":
    main()
