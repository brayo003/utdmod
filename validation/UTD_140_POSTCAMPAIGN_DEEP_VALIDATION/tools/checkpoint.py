#!/usr/bin/env python3
"""Checkpoint capture: save, then measure authoritative state read-only."""
import json, os, time, datetime
import roadstate as rs


def save(r, settle=1.2):
    r.cmd("save-all flush", timeout=60)
    time.sleep(settle)


def capture(r, ctl, label, outdir, boxes, extra=None, shot=True):
    """boxes: list of (name, x0, z0, x1, z1). Returns record dict + file path."""
    save(r)
    ledgers = rs.load_ledgers()
    regions = rs.load_regions()
    rec = {
        "label": label,
        "captured_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "regions": regions["regions"],
        "local_units": regions["localUnits"],
        "boxes": {},
    }
    for name, x0, z0, x1, z1 in boxes:
        a = rs.analyze_box(x0, z0, x1, z1, ledgers)
        rec["boxes"][name] = {
            "box": [x0, z0, x1, z1],
            "summary": rs.summarize(a),
            "cells": a["cells"],
            "columns": a["cols"],
        }
    if extra:
        rec["extra"] = extra
    if shot:
        rec["screenshot"] = ctl.shot(label)
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, label + ".json")
    with open(path, "w") as f:
        json.dump(rec, f, indent=1)
    return rec, path
