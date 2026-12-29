"""
stagec_backend.py
=================

Non-frozen activation switch for the adopted Stage C accelerated backend.

WHAT THIS DOES
--------------
Installs (or removes) the runtime rebinding

    faithful_marl_env.Grid = accelerated_substrate.AccelGrid        # accelerated
    faithful_marl_env.Grid = java_faithful_substrate.Grid           # reference

The frozen environment constructs its substrate in ``FaithfulMARLEnv.reset()`` through the
module-global ``Grid`` that ``faithful_marl_env`` bound at import time
(``from java_faithful_substrate import Grid, JParams``). Rebinding that module global swaps the
substrate implementation WITHOUT editing any frozen file. ``AccelGrid`` is a drop-in for ``Grid``,
so the observation/resource/reward paths are untouched; only the substrate step changes.

GOVERNANCE
----------
* No frozen file is imported for its math or modified. ``java_faithful_substrate`` /
  ``faithful_marl_env`` are imported read-only so the frozen ``Grid`` stays available as the
  reference.
* The adopted accelerated artifact is pinned by SHA-256. ``activate`` refuses to install the switch
  if the on-disk accelerated module does not match the validated digest.
* Idempotent: re-activating the same mode is a no-op and returns the same record.

The function returns a plain-dict activation record suitable for JSON provenance.
"""

from __future__ import annotations

import hashlib
import os
import platform
import socket
import sys
import time
from typing import Optional

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

# Pinned identity of the adopted accelerated artifact (set at adoption; see
# STAGEC_ACCELERATED_ADOPTION_DECISION.md §2/§8). Must equal accelerated_substrate.py's digest.
ADOPTED_ACCEL_SHA256 = "3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13"

VALID_MODES = ("accelerated", "reference")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def accelerated_sha256() -> str:
    return sha256_file(os.path.join(_HERE, "accelerated_substrate.py"))


def host_block() -> dict:
    info = {
        "hostname": socket.gethostname(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_logical_cores": os.cpu_count(),
        "python": sys.version.split()[0],
    }
    try:
        import numpy
        info["numpy"] = numpy.__version__
    except Exception:
        pass
    try:
        import numba
        info["numba"] = numba.__version__
    except Exception:
        pass
    return info


def active_backend() -> str:
    """Report the substrate implementation currently bound into ``faithful_marl_env``."""
    try:
        import faithful_marl_env as fe
    except Exception:
        return "unknown"
    try:
        import java_faithful_substrate as ref
    except Exception:
        ref = None
    try:
        import accelerated_substrate as acc
    except Exception:
        acc = None
    g = getattr(fe, "Grid", None)
    if g is None:
        return "unknown"
    if acc is not None and g is acc.AccelGrid:
        return "accelerated"
    if ref is not None and g is ref.Grid:
        return "reference"
    return "unknown"


# ------------------------------------------------ frozen-driver parallel-branch compatibility fix
_EXEC_ORIG = None
_WORKER_THREADS_LIMITED = False


def parallel_shim(*a):
    """Drop-in for the frozen driver's ``_execute_job`` (fixes the workers>1 arg packing).

    Frozen ``start.run_session``'s workers>1 branch calls
    ``pool.imap_unordered(_execute_job, [(job, cfg), ...])`` — passing a single PACKED
    ``(job, cfg)`` tuple to a function whose signature is ``_execute_job(job, cfg)``. This wrapper
    accepts either the packed tuple (parallel branch) or two positional args (workers<=1 branch)
    and dispatches to the captured original.

    Defined at module level so the multiprocessing Pool can pickle it by reference
    (``stagec_backend.parallel_shim``) into forked workers. The original is captured under a
    DIFFERENT name (``_EXEC_ORIG``) so rebinding ``start._execute_job`` cannot make the pickled
    original resolve back to this shim. The frozen source is never edited.

    Post-fork thread pinning: this runs INSIDE each forked worker (the Pool pickles it and calls it
    per job). We pin numba + torch to 1 thread here, once per worker, AFTER the fork — never in the
    parent (initializing GNU OpenMP before fork aborts the child). See the launcher header.
    """
    global _WORKER_THREADS_LIMITED
    if not _WORKER_THREADS_LIMITED:
        limit_threads(1)
        _WORKER_THREADS_LIMITED = True
    if len(a) == 1 and isinstance(a[0], tuple):
        return _EXEC_ORIG(a[0][0], a[0][1])
    return _EXEC_ORIG(*a)


def install_parallel_shim(start_module):
    global _EXEC_ORIG
    _EXEC_ORIG = start_module._execute_job
    start_module._execute_job = parallel_shim
    return True


def limit_threads(n: int = 1) -> dict:
    """Pin numba + torch to ``n`` threads in THIS process (call before the first parallel kernel).

    With W concurrent worker processes, multi-threaded kernels oversubscribe the host. At 32x32 the
    prange kernel is also faster single-threaded, so 1 thread per worker is both correct and faster.
    BLAS backends are pinned via environment variables set before import (see the launcher header).
    Returns what was applied, for provenance.
    """
    applied = {"requested": int(n)}
    try:
        import numba
        numba.set_num_threads(int(n))
        applied["numba_threads"] = int(numba.get_num_threads())
    except Exception as e:  # pragma: no cover - environment dependent
        applied["numba_error"] = f"{type(e).__name__}: {e}"
    try:
        import torch
        torch.set_num_threads(int(n))
        applied["torch_threads"] = int(torch.get_num_threads())
    except Exception as e:  # pragma: no cover - environment dependent
        applied["torch_error"] = f"{type(e).__name__}: {e}"
    return applied


def activate(mode: str = "accelerated", verify: bool = True,
             expected_sha: Optional[str] = None, verbose: bool = True) -> dict:
    """Install the requested substrate backend into the frozen env module.

    Parameters
    ----------
    mode : {"accelerated", "reference"}
    verify : bool
        When True (default), refuse to install the accelerated backend unless its SHA-256 equals
        ``expected_sha`` (defaulting to the adopted digest).
    expected_sha : str | None
        Override the pinned digest (for re-validation only).

    Returns
    -------
    dict  — the activation record (mode, resolved module paths, sha, host, utc).
    """
    if mode not in VALID_MODES:
        raise ValueError(f"mode must be one of {VALID_MODES}, got {mode!r}")

    import faithful_marl_env as fe  # frozen env module (read-only use)
    import java_faithful_substrate as ref

    accel_sha = None
    if mode == "accelerated":
        got = accelerated_sha256()
        want = expected_sha or ADOPTED_ACCEL_SHA256
        if verify and got != want:
            raise RuntimeError(
                "accelerated backend SHA mismatch — refusing to activate: "
                f"on-disk {got} != adopted {want}")
        import accelerated_substrate as acc
        fe.Grid = acc.AccelGrid
        bound = "AccelGrid"
        accel_sha = got
    else:
        fe.Grid = ref.Grid
        bound = "Grid"

    rec = {
        "backend": mode,
        "bound_to": bound,
        "env_module": getattr(fe, "__file__", None),
        "reference_module": getattr(ref, "__file__", None),
        "accelerated_sha256": accel_sha,
        "adopted_sha256": ADOPTED_ACCEL_SHA256,
        "sha_verified": (accel_sha == ADOPTED_ACCEL_SHA256) if accel_sha else None,
        "host": host_block(),
        "activated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if verbose:
        print(f"[backend] activated mode={mode} bound={bound} "
              f"accel_sha256={accel_sha}", flush=True)
    return rec


if __name__ == "__main__":
    # Minimal self-check: round-trip the switch and confirm the frozen reference stays importable.
    import json
    # When run directly, ensure the frozen bundle's modules are importable.
    _BUNDLE_SCRIPTS = os.path.normpath(os.path.join(_HERE, "..", "UTD_STAGE_C_CALIBRATION",
                                                    "scripts"))
    for _p in (_BUNDLE_SCRIPTS, os.path.join(_BUNDLE_SCRIPTS, "MARL_LEARNING")):
        if os.path.isdir(_p) and _p not in sys.path:
            sys.path.insert(0, _p)
    a = activate("accelerated")
    assert active_backend() == "accelerated", active_backend()
    r = activate("reference")
    assert active_backend() == "reference", active_backend()
    a2 = activate("accelerated")
    assert active_backend() == "accelerated", active_backend()
    a2["round_trip_ok"] = True
    print(json.dumps(a2, indent=2))
