"""Small helpers for audit metric objects with explicit denominators/units."""
from __future__ import annotations

from typing import Any, Dict, Optional


def ratio(num: int, den: int, unit: str, definition: str,
          numerator_definition: Optional[str] = None,
          denominator_definition: Optional[str] = None,
          extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    obj: Dict[str, Any] = {
        "value": (float(num) / float(den)) if den else None,
        "numerator": int(num),
        "denominator": int(den),
        "unit": unit,
        "definition": definition,
        "numerator_definition": numerator_definition or "count satisfying the stated condition",
        "denominator_definition": denominator_definition or "count of eligible analysis units",
    }
    if den == 0:
        obj["missing_reason"] = "zero denominator; value is undefined and kept null"
    if extra:
        obj.update(extra)
    return obj


def count(value: int, unit: str, definition: str, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    obj: Dict[str, Any] = {
        "value": int(value),
        "numerator": int(value),
        "denominator": 1,
        "unit": unit,
        "definition": definition,
        "numerator_definition": definition,
        "denominator_definition": "single count (denominator 1 for reporting)",
    }
    if extra:
        obj.update(extra)
    return obj


def summary_stats(values, unit: str, definition: str,
                  extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    import numpy as np

    arr = np.asarray(values, dtype=np.float64)
    n = int(arr.size)
    obj: Dict[str, Any] = {
        "value_mean": float(arr.mean()) if n else None,
        "value_median": float(np.median(arr)) if n else None,
        "value_min": float(arr.min()) if n else None,
        "value_max": float(arr.max()) if n else None,
        "value_std_population": float(arr.std()) if n else None,
        "numerator": "statistic of the listed per-unit values (not a pooled count)",
        "denominator": n,
        "unit": unit,
        "definition": definition,
        "numerator_definition": "mean/median/min/max/std of per-unit values",
        "denominator_definition": f"number of {unit} units summarized",
    }
    if n == 0:
        obj["missing_reason"] = "no units available; values kept null"
    if extra:
        obj.update(extra)
    return obj
