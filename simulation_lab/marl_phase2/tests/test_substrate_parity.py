#!/usr/bin/env python3
"""Java-authored substrate fixture parity for the Python read-only adapter."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from phase2_core import (  # noqa: E402
    load_trace_bank,
    substrate_features_from_trace,
)

FIXTURES = HERE.parent / "substrate_traces/parity_fixtures.json"


def main() -> int:
    doc = json.loads(FIXTURES.read_text(encoding="utf-8"))
    assert doc["schema"] == "utd-phase2-substrate-parity-fixtures-v1"
    assert doc["generator"] == "com.utdmod.marl.phase2.Phase2SubstrateBridge"
    fixtures = doc["fixtures"]
    by_name = {f["name"]: f for f in fixtures}
    assert "missing_cardinals" in by_name
    assert "startup_fallback_working_state" in by_name
    assert "all_cardinals_present" in by_name
    assert "negative_chunk" in by_name

    for f in fixtures:
        java_features = np.asarray(f["features"], dtype=np.float64)
        assert java_features.shape == (32,)
        assert np.all(np.isfinite(java_features))
        # Resource sentinel must be exactly zero for every block.
        for b in range(5):
            assert java_features[b * 6 + 5] == 0.0
        # Reconstruct the read-only trace slice exactly as Java supplied it.
        synthetic_trace = {
            "features30": [java_features[:30].tolist()],
            "presence_mask": [int(f["chunk_presence_mask"])],
            "published_epoch_ids": [int(f["published_epoch_id"])],
            "published_ticks": [int(f["published_tick"])],
        }
        py = substrate_features_from_trace(
            synthetic_trace, 0, float(f["entity_x"]), float(f["entity_z"]),
            int(f["chunk_x"]), int(f["chunk_z"]))
        assert np.allclose(py["features32"], java_features, atol=1e-12, rtol=0.0), f["name"]
        assert py["presence_mask"] == int(f["chunk_presence_mask"])
        # Missing chunks have zero feature blocks.
        mask = int(f["chunk_presence_mask"])
        for b in range(5):
            if not (mask & (1 << b)):
                assert np.all(java_features[b * 6:(b + 1) * 6] == 0.0)
        # Local position matches Java Phase 1 formula.
        exp_x = (float(f["entity_x"]) - int(f["chunk_x"]) * 16.0) / 16.0
        exp_z = (float(f["entity_z"]) - int(f["chunk_z"]) * 16.0) / 16.0
        assert abs(java_features[30] - exp_x) < 1e-12
        assert abs(java_features[31] - exp_z) < 1e-12
        assert f["resource_supported"] is False

    # Specific fixture semantics.
    missing = by_name["missing_cardinals"]
    assert int(missing["chunk_presence_mask"]) == 1  # only SELF
    assert missing["features"][0] > 0.0
    assert all(missing["features"][i] == 0.0 for i in range(6, 30))

    startup = by_name["startup_fallback_working_state"]
    assert startup["published_epoch_id"] == 0
    assert startup["chunk_presence_mask"] == 1
    assert startup["features"][0] > 0.0

    neg = by_name["negative_chunk"]
    assert abs(neg["features"][30] - ((-13.0 - (-16.0)) / 16.0)) < 1e-12

    # Boundary/rejection checks in the Python adapter.
    tr = json.loads(FIXTURES.read_text(encoding="utf-8"))
    sample = by_name["all_cardinals_present"]
    synthetic = {
        "features30": [np.asarray(sample["features"], dtype=np.float64)[:30].tolist()],
        "presence_mask": [int(sample["chunk_presence_mask"])],
        "published_epoch_ids": [1], "published_ticks": [11],
    }
    for bad_x in (float("nan"), float("inf"), float("-inf")):
        try:
            substrate_features_from_trace(synthetic, 0, bad_x, 8.0)
            raise AssertionError("non-finite position accepted")
        except ValueError:
            pass
    bad_trace = json.loads(json.dumps(synthetic))
    bad_trace["features30"][0][0] = float("nan")
    try:
        substrate_features_from_trace(bad_trace, 0, 8.0, 8.0)
        raise AssertionError("non-finite substrate accepted")
    except ValueError:
        pass

    # Trace banks: authoritative Java schema/generator and resource sentinel.
    for name in ("train_traces.json", "heldout_traces.json"):
        bank = load_trace_bank(HERE.parent / "substrate_traces" / name)
        assert bank["generator"] == "com.utdmod.marl.phase2.Phase2SubstrateBridge"
        assert bank["authoritative_source"].startswith("ChunkTensionData")
        activations = np.concatenate([
            np.asarray(t["features30"], dtype=np.float64).reshape(-1, 5, 6)[:, 0, 0]
            for t in bank["traces"]])
        assert activations.std() > 1e-4, "substrate activation must vary"

    print(f"Substrate parity PASS: {len(fixtures)} Java fixtures, "
          f"2 trace banks validated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
