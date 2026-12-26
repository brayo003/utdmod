"""Capture protected after-audit snapshot and compare with the baseline.

Uses exactly the same scope and exclusions as capture_before.py: walks the
UTD_MARL_RESEARCH_RESUMPTION root, excluding this audit directory,
__pycache__, and *.pyc.  Read-only outside the audit directory.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from capture_before import snapshot, git_state  # type: ignore

# capture_before defines OUT locally; expose consistently without editing it.
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
RAW = OUT / "raw"


def compare_files(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
    bf = before["files"]
    af = after["files"]
    bkeys = set(bf)
    akeys = set(af)
    added = sorted(akeys - bkeys)
    removed = sorted(bkeys - akeys)
    common = sorted(bkeys & akeys)
    changed = [
        k for k in common
        if bf[k]["sha256"] != af[k]["sha256"] or bf[k]["size"] != af[k]["size"]
    ]
    return {
        "before_file_count": len(bf),
        "after_file_count": len(af),
        "common_file_count": len(common),
        "added_files": added,
        "added_count": len(added),
        "removed_files": removed,
        "removed_count": len(removed),
        "changed_files": changed,
        "changed_count": len(changed),
        "unchanged_count": len(common) - len(changed),
        "unchanged": len(added) == 0 and len(removed) == 0 and len(changed) == 0,
    }


def main() -> None:
    before_path = RAW / "protected_before_snapshot.json"
    before = json.loads(before_path.read_text())
    after_snap = snapshot()
    after_git = git_state()
    file_comparison = compare_files(before, after_snap)
    git_cmp = {
        "before_branch": before["git_before"]["branch"],
        "after_branch": after_git["branch"],
        "branch_unchanged": before["git_before"]["branch"] == after_git["branch"],
        "before_head": before["git_before"]["head"],
        "after_head": after_git["head"],
        "head_unchanged": before["git_before"]["head"] == after_git["head"],
        "before_porcelain_lines": len(before["git_before"]["porcelain"]),
        "after_porcelain_lines": len(after_git["porcelain"]),
        "porcelain_unchanged_exact": before["git_before"]["porcelain"] == after_git["porcelain"],
        "porcelain_added_lines": [
            x for x in after_git["porcelain"] if x not in before["git_before"]["porcelain"]
        ],
        "porcelain_removed_lines": [
            x for x in before["git_before"]["porcelain"] if x not in after_git["porcelain"]
        ],
    }
    result = {
        "scope_root": after_snap["scope_root"],
        "excluded": after_snap["excluded"],
        "file_count": after_snap["file_count"],
        "files": after_snap["files"],
        "git_after": after_git,
        "comparison_vs_protected_before": {
            "protected_files": file_comparison,
            "git": git_cmp,
        },
    }
    dst = RAW / "protected_after_snapshot.json"
    dst.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({
        "protected_files": file_comparison,
        "git": {k: v for k, v in git_cmp.items() if k != "porcelain_added_lines" and k != "porcelain_removed_lines"},
        "porcelain_added_lines": git_cmp["porcelain_added_lines"],
        "porcelain_removed_lines": git_cmp["porcelain_removed_lines"],
    }, indent=2))
    if not file_comparison["unchanged"] or not git_cmp["branch_unchanged"] or not git_cmp["head_unchanged"]:
        raise SystemExit("Protected files or Git branch/HEAD changed during audit")


if __name__ == "__main__":
    main()
