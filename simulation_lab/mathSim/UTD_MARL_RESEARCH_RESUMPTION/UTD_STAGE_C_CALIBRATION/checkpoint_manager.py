"""
checkpoint_manager.py
=====================

Atomic, collision-free persistence for Stage C calibration runs.

SESSION OUTPUT LAYOUT (one directory per Colab session — never shared)
---------------------------------------------------------------------
    <outdir>/<arm>__seed<seed>.json            COMPLETED run record (top level).
                                               Filename/keys are compatible with
                                               `stagec_analysis.load_runs`, which globs
                                               `*__seed*.json` in a single directory.
    <outdir>/_state/<arm>__seed<seed>.ckpt.pt  training checkpoint (torch.save).
    <outdir>/_state/<arm>__seed<seed>.status.json
                                               rolling run status (IN_PROGRESS / COMPLETE /
                                               INTERRUPTED / RESUMED). Written from the
                                               FIRST step so data exists even if the run
                                               never completes.
    <outdir>/_state/session_status.json        rolling session status.
    <outdir>/session_manifest.json             final session manifest.

WHY `_state/` IS A SUBDIRECTORY
-------------------------------
`stagec_analysis.load_runs` globs `*__seed*.json` NON-recursively. Keeping every partial
artifact inside `_state/` guarantees that in-progress/checkpoint files can never be
mistaken for a completed run, and that no two records collide.

ATOMICITY
---------
Every durable write goes through `atomic_write_json` / `atomic_torch_save`, which write
to a `.tmp` sibling and `os.replace` it into place. `os.replace` is atomic on POSIX
(including Colab's Drive FUSE mount for same-directory renames), so a reader either sees
the previous valid file or the new complete file — never a truncated one.
"""

from __future__ import annotations

import hashlib
import json
import os
import time

STATE_DIRNAME = "_state"


# ------------------------------------------------------------------ hashing
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_sha256(obj):
    """SHA-256 over the canonical JSON encoding of `obj`."""
    blob = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(blob).hexdigest()


def integrity_hash(payload):
    """Integrity hash of a run record, ignoring any pre-existing integrity field."""
    body = {k: v for k, v in payload.items() if k != "integrity_sha256"}
    return canonical_sha256(body)


# ------------------------------------------------------------------ paths
def state_dir(outdir):
    return os.path.join(outdir, STATE_DIRNAME)


def completed_path(outdir, arm, seed):
    return os.path.join(outdir, f"{arm}__seed{int(seed)}.json")


def ckpt_path(outdir, arm, seed):
    return os.path.join(state_dir(outdir), f"{arm}__seed{int(seed)}.ckpt.pt")


def status_path(outdir, arm, seed):
    return os.path.join(state_dir(outdir), f"{arm}__seed{int(seed)}.status.json")


def session_status_path(outdir):
    return os.path.join(state_dir(outdir), "session_status.json")


def ensure_dirs(outdir):
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(state_dir(outdir), exist_ok=True)


# ------------------------------------------------------------------ atomic writes
def atomic_write_bytes(path, data: bytes):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def atomic_write_json(path, obj):
    atomic_write_bytes(path, json.dumps(obj, indent=2, default=str).encode())


def atomic_torch_save(path, obj):
    import torch
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    torch.save(obj, tmp)
    os.replace(tmp, path)


def load_json(path):
    with open(path) as f:
        return json.load(f)


def utc_now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ------------------------------------------------------------------ status records
def write_status(outdir, arm, seed, status, **fields):
    """Write (atomically) a run-level status JSON. Safe to call from the first step."""
    ensure_dirs(outdir)
    rec = {"arm": arm, "run_seed": int(seed), "status": status, "updated_utc": utc_now()}
    rec.update(fields)
    atomic_write_json(status_path(outdir, arm, seed), rec)
    return rec


def write_session_status(outdir, **fields):
    ensure_dirs(outdir)
    p = session_status_path(outdir)
    prev = load_json(p) if os.path.exists(p) else {}
    prev.update(fields)
    prev["updated_utc"] = utc_now()
    atomic_write_json(p, prev)
    return prev


def read_status(outdir, arm, seed):
    p = status_path(outdir, arm, seed)
    return load_json(p) if os.path.exists(p) else None
