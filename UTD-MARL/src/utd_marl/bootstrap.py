"""Bootstrap canonical modules without modifying their absolute imports."""
from __future__ import annotations

import sys
from pathlib import Path

_CANONICAL_DIR = Path(__file__).resolve().parent / "_canonical"
_INSTALLED = False


def install_canonical_path() -> Path:
    global _INSTALLED
    p = str(_CANONICAL_DIR)
    if p not in sys.path:
        sys.path.insert(0, p)
    _INSTALLED = True
    return _CANONICAL_DIR


def is_installed() -> bool:
    return _INSTALLED
