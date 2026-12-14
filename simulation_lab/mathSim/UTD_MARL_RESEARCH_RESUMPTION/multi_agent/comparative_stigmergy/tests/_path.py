"""
tests/_path.py -- put the package root + subpackages on sys.path before any import.
Imported first by every test module (the tests/ dir is sys.path[0] when run as a script).
"""
import os
import sys

_TESTS = os.path.dirname(os.path.abspath(__file__))
_PKG = os.path.dirname(_TESTS)
for _p in (_PKG, os.path.join(_PKG, "interfaces"), os.path.join(_PKG, "models"),
           os.path.join(_PKG, "environment")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
