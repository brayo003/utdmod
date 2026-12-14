"""Build the Phase 12A evidence manifest (relative paths + SHA-256 + sizes)."""
from __future__ import annotations

import json
import os
import time

import p12a_common as P


def category(path: str) -> str:
    rel = os.path.relpath(path, P.EXEC_DIR)
    if rel.startswith("reports" + os.sep):
        return "report"
    if rel.startswith("plots" + os.sep):
        return "plot"
    if rel.startswith("logs" + os.sep):
        return "log"
    if rel.startswith("results" + os.sep):
        return "result"
    return "code"


def main() -> int:
    entries = []
    for root, dirs, files in os.walk(P.EXEC_DIR):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git")]
        for name in sorted(files):
            if name.endswith((".pyc", ".tmp")):
                continue
            path = os.path.join(root, name)
            rel = os.path.relpath(path, P.EXEC_DIR)
            entries.append({
                "path": rel,
                "category": category(path),
                "bytes": os.path.getsize(path),
                "sha256": P.sha256_file(path),
            })
    entries.sort(key=lambda e: e["path"])
    by_cat = {}
    for e in entries:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + 1
    manifest = {
        "phase": "12A",
        "title": "Comparative stigmergy — evidence manifest",
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "execution_dir": P.EXEC_DIR,
        "file_count": len(entries),
        "counts_by_category": by_cat,
        "files": entries,
        "frozen_sources": P.source_manifest(),
        "note": "Hashes cover every non-pycache artifact produced by this execution directory.",
    }
    P._atomic_json(os.path.join(P.EXEC_DIR, "PHASE12A_EVIDENCE_MANIFEST.json"), manifest)

    lines = ["# Phase 12A — Evidence Manifest\n",
             f"Generated: `{manifest['generated']}`  ",
             f"Execution directory: `{P.EXEC_DIR}`  ",
             f"Files: `{len(entries)}`  ",
             f"By category: `{by_cat}`\n",
             "| path | category | bytes | sha256 |",
             "|---|---|---|---|"]
    for e in entries:
        lines.append(f"| `{e['path']}` | {e['category']} | {e['bytes']} | `{e['sha256']}` |")
    lines.append("")
    lines.append("Frozen production sources (sha256):\n")
    lines.append("| source | path | sha256 |")
    lines.append("|---|---|---|")
    for name, info in sorted(manifest["frozen_sources"].items()):
        lines.append(f"| {name} | `{info['path']}` | `{info['sha256']}` |")
    lines.append("")
    with open(os.path.join(P.EXEC_DIR, "PHASE12A_EVIDENCE_MANIFEST.md"), "w") as f:
        f.write("\n".join(lines))
    print(f"wrote {len(entries)} entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
