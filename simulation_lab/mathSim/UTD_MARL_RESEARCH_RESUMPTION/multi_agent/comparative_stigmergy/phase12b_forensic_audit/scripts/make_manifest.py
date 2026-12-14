"""
Build the Phase 12B SHA-256 evidence manifest and re-verify Phase 12A integrity.
Writes PHASE12B_EVIDENCE_MANIFEST.json / .md at the phase12b root.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import p12b_common as B

ROOT = B._B2
P12A = B._P12A
MANIFEST_NAME = "PHASE12B_EVIDENCE_MANIFEST.json"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def categorize(rel):
    if rel.startswith("scripts/") or rel.startswith("ppo_repair/"):
        return "code"
    if rel.startswith("logs/"):
        return "log"
    if rel.startswith("results/"):
        return "result"
    if rel.endswith(".md"):
        return "report"
    if rel.endswith(".json"):
        return "result"
    return "other"


def verify_p12a():
    man = json.load(open(os.path.join(P12A, "PHASE12A_EVIDENCE_MANIFEST.json")))
    bad = []
    for f in man["files"]:
        p = os.path.join(P12A, f["path"])
        if not os.path.exists(p) or sha256(p) != f["sha256"]:
            bad.append(f["path"])
    return {"file_count": man["file_count"], "unmodified": not bad, "bad": bad}


def main():
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for fn in sorted(filenames):
            if fn in (MANIFEST_NAME, "PHASE12B_EVIDENCE_MANIFEST.md") or fn.endswith(".pyc"):
                continue
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, ROOT)
            files.append({
                "path": rel,
                "category": categorize(rel),
                "bytes": os.path.getsize(p),
                "sha256": sha256(p),
            })
    files.sort(key=lambda x: x["path"])
    counts = {}
    for f in files:
        counts[f["category"]] = counts.get(f["category"], 0) + 1
    p12a = verify_p12a()
    man = {
        "phase": "12B",
        "execution_dir": ROOT,
        "file_count": len(files),
        "counts_by_category": counts,
        "phase12a_evidence": p12a,
        "phase12a_untouched": p12a["unmodified"],
        "files": files,
    }
    with open(os.path.join(ROOT, MANIFEST_NAME), "w") as f:
        json.dump(man, f, indent=2, sort_keys=True)
    # markdown
    L = ["# Phase 12B Evidence Manifest\n",
         f"- execution dir: `{ROOT}`",
         f"- files: **{len(files)}**  ({', '.join(f'{k}={v}' for k, v in sorted(counts.items()))})",
         f"- Phase 12A evidence: {p12a['file_count']} files, unmodified: **{p12a['unmodified']}**\n",
         "| path | category | bytes | sha256 |", "|---|---|---|---|"]
    for f in files:
        L.append(f"| `{f['path']}` | {f['category']} | {f['bytes']} | `{f['sha256']}` |")
    with open(os.path.join(ROOT, "PHASE12B_EVIDENCE_MANIFEST.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("wrote manifest:", len(files), "files;", counts)
    print("phase12a untouched:", p12a["unmodified"], "bad:", p12a["bad"][:5])
    return 0


if __name__ == "__main__":
    sys.exit(main())
