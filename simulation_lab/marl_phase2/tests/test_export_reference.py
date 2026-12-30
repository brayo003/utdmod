#!/usr/bin/env python3
"""Frozen Phase 2 artifact, provenance and Python reference checks."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE_ROOT = HERE.parent
REPO_ROOT = PHASE_ROOT.parents[1]
SCRIPTS = PHASE_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from phase2_core import (  # noqa: E402
    ACTION_SCHEMA_ID,
    FULL_SCHEMA_ID,
    MODEL_SCHEMA,
    load_model_doc,
    validate_model_doc,
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    artifact = PHASE_ROOT / "artifacts/phase2_B_seed2001.model.json"
    resource = (REPO_ROOT / "src/main/resources/com/utdmod/marl/phase2/"
                "phase2_B_seed2001.model.json")
    provenance = json.loads((PHASE_ROOT / "artifacts/provenance.json").read_text())
    doc = load_model_doc(artifact)
    assert doc["schema"] == MODEL_SCHEMA
    assert doc["observation_schema_id"] == FULL_SCHEMA_ID
    assert doc["action_schema_id"] == ACTION_SCHEMA_ID
    assert doc["observation_dimension"] == 55
    assert doc["hidden_size"] == 32
    assert doc["numeric_dtype"] == "float64"
    assert doc["metadata"]["condition"] == "B"
    assert doc["metadata"]["training_seed"] == 2001
    assert doc["metadata"]["episodes"] == 3000
    assert doc["metadata"]["stage5e_parameters_used"] is False
    assert doc["provenance"]["stage5e_parameters_used"] is False
    validate_model_doc(doc)
    # Byte-identical packaged Java resource.
    assert artifact.read_bytes() == resource.read_bytes()
    # Provenance hashes match actual files.
    assert provenance["java_resource"]["sha256"] == sha(resource)
    for entry in provenance["artifacts"]:
        p = REPO_ROOT / entry["path"]
        assert p.is_file(), entry["path"]
        assert sha(p) == entry["sha256"], entry["path"]
    corpus_entry = provenance["corpus"]
    assert sha(REPO_ROOT / corpus_entry["path"]) == corpus_entry["sha256"]
    # Selected checkpoint hash matches provenance.
    ckpt = PHASE_ROOT / "results/checkpoints/B_seed2001.model.json"
    assert sha(ckpt) == doc["provenance"]["source_checkpoint_sha256"]
    # Parameters canonical hash.
    barrier = {
        "W1": doc["W1"], "b1": doc["b1"], "W2": doc["W2"], "b2": doc["b2"],
        "Wv": doc["Wv"], "bv": doc["bv"],
        "input_offset": doc["input_offset"], "input_scale": doc["input_scale"],
    }
    canonical = json.dumps(barrier, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == doc["parameters_sha256"]
    # Historical Stage 5E policy and Phase 1 artifact remain unchanged.
    historical = (REPO_ROOT / "src/main/resources/com/utdmod/marl/"
                  "receiver_seed2000_B.model.json")
    assert sha(historical) == sha(
        REPO_ROOT / "simulation_lab/marl_phase1/artifacts/receiver_seed2000_B.model.json")
    # Independent Python reference passes corpus.
    proc = subprocess.run([sys.executable, str(SCRIPTS / "reference_inference.py")],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PASS" in proc.stdout
    print("Export/provenance/reference PASS: hashes verified, "
          "Stage 5E resource untouched, Python reference corpus passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
