"""
field_ablation_config_v2.py
===========================

Loader/validator for the Stage 2b-D per-field observation-ablation V2 design configuration
(``FIELD_ABLATION_DESIGN_V2.json``).

This module carries design/configuration only.  It does not execute training or evaluation.
It deliberately avoids importing the protected ``stage2b_d_gate2_common`` module (whose
``G2.SEEDS == [0..5]`` must remain unmodified); the V2 seed set lives here and in the JSON.
"""
from __future__ import annotations

import hashlib
import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_DIAG = os.path.dirname(_HERE)
ROOT = os.path.dirname(_DIAG)                       # .../UTD_MARL_RESEARCH_RESUMPTION

DESIGN_PATH = os.path.join(_HERE, "FIELD_ABLATION_DESIGN_V2.json")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_design(path=None):
    p = path or DESIGN_PATH
    with open(p) as f:
        d = json.load(f)
    validate_design(d)
    return d


def validate_design(d):
    if d.get("schema") != "stage2b_d_field_ablation_design_v2":
        raise ValueError("unexpected design schema")
    seeds = d["seeds"]["registered"]
    if seeds != [0, 1, 2, 3, 4, 5, 7, 8, 9]:
        raise ValueError(f"unexpected registered seeds: {seeds}")
    if len(seeds) != len(set(seeds)):
        raise ValueError("duplicate seeds in design")
    if 6 in seeds:
        raise ValueError("seed 6 must be excluded (diagnostic pilot)")
    conds = d["conditions"]["all"]
    if conds != ["BASE", "A_ZERO", "M_ZERO", "D_ZERO", "B_ZERO", "S_ZERO",
                 "RESOURCE_ONLY", "SPATIAL_SHAM"]:
        raise ValueError(f"unexpected conditions: {conds}")
    if d["conditions"]["single_field_family"] != ["A_ZERO", "M_ZERO", "D_ZERO", "B_ZERO", "S_ZERO"]:
        raise ValueError("unexpected single-field family")
    if d["statistics"]["n_seeds"] != len(seeds):
        raise ValueError("statistics.n_seeds != len(seeds)")
    if d["expected_units"]["total"] != len(seeds) * len(conds):
        raise ValueError("expected_units.total mismatch")
    return True


_DESIGN = load_design()

SEEDS = list(_DESIGN["seeds"]["registered"])
LEGACY_SEEDS = list(_DESIGN["seeds"]["legacy"])
FRESH_SEEDS = list(_DESIGN["seeds"]["fresh"])
EXCLUDED_SEEDS = list(_DESIGN["seeds"]["excluded"])
CONDITIONS = list(_DESIGN["conditions"]["all"])
SINGLE_FIELD = list(_DESIGN["conditions"]["single_field_family"])
CONTEXTUAL = list(_DESIGN["conditions"]["contextual"])
FIELD_BLOCK_INDEX = dict(_DESIGN["conditions"]["field_block_index"])
PRIMARY_CONTRASTS = list(_DESIGN["conditions"]["primary_contrasts"])
ALPHA = float(_DESIGN["statistics"]["alpha"])
N_SEEDS = int(_DESIGN["statistics"]["n_seeds"])

DESIGN_SHA256 = sha256_file(DESIGN_PATH)

ROOT_RES = ROOT

# Artifact locations (resolved to absolute paths)
LEGACY_RUNS_DIR = os.path.join(ROOT, _DESIGN["artifacts"]["legacy_runs_dir"])
V2_OUTPUT_ROOT = os.path.join(ROOT, _DESIGN["artifacts"]["v2_output_root"])
V2_RUNS_DIR = os.path.join(ROOT, _DESIGN["artifacts"]["v2_runs_dir"])
EXTENSION_RUNS_ROOT = os.path.join(ROOT, _DESIGN["artifacts"]["extension_training_root"])
V2_PREFLIGHT_PATH = os.path.join(ROOT, _DESIGN["artifacts"]["v2_preflight_path"])
V2_DECISION_PATH = os.path.join(ROOT, _DESIGN["artifacts"]["v2_decision_path"])
V2_REPORT_PATH = os.path.join(ROOT, _DESIGN["artifacts"]["v2_report_path"])
V2_SPEC_PATH = os.path.join(ROOT, _DESIGN["artifacts"]["v2_spec_path"])
V2_RUNS_JSONL_PATH = os.path.join(ROOT, _DESIGN["artifacts"]["v2_runs_jsonl_path"])
V2_LOG_PATH = os.path.join(ROOT, _DESIGN["artifacts"]["v2_execution_log_path"])

SNAPSHOT_HASH = _DESIGN["integrity"]["snapshot_hash"]
CONFIG_FINGERPRINT = _DESIGN["integrity"]["config_fingerprint"]
SHAM_START_EPISODE_INDEX = int(_DESIGN["integrity"]["sham_anchor"]["value"])
SHAM_ANCHOR_MODE = _DESIGN["integrity"]["sham_anchor"]["mode"]

EXPECTED_E_PRIM_GEOMETRIES = int(_DESIGN["evaluation"]["E_prim_geometries"])
EXPECTED_E_GEN_GEOMETRIES = int(_DESIGN["evaluation"]["E_gen_geometries"])
PRIMARY_ENDPOINT = _DESIGN["evaluation"]["primary_endpoint"]
PRIMARY_SET = _DESIGN["evaluation"]["primary_set"]

LEGACY_UNIT_MANIFEST = dict(_DESIGN["integrity"]["legacy_unit_manifest"])
LEGACY_UNIT_SHA256 = dict(_DESIGN["integrity"]["legacy_unit_sha256"])
PROTECTED_SOURCE_ANCHORS = dict(_DESIGN["integrity"]["protected_source_anchors"])
FIELD_ABLATION_SOURCE_FILES = list(_DESIGN["integrity"]["field_ablation_source_files"])
CHECKPOINT_MANIFEST = dict(_DESIGN["integrity"]["checkpoint_manifest"])

# Historical single-field mapping (same as field_ablation_lib)
FIELD_NAMES = ("A", "M", "D", "B", "S")
SINGLE_FIELD_ABS_INDICES = {
    f: tuple(6 * b + i for b in range(5)) for f, i in FIELD_BLOCK_INDEX.items()
}
ABS_RESOURCE_IDX = tuple(6 * b + 5 for b in range(5))
ABS_POS_IDX = (30, 31)


def expected_zero_indices(cond):
    if cond == "BASE":
        return ()
    if cond == "RESOURCE_ONLY":
        return tuple(sorted(i for f in FIELD_BLOCK_INDEX for i in SINGLE_FIELD_ABS_INDICES[f]))
    if cond == "SPATIAL_SHAM":
        return None
    return SINGLE_FIELD_ABS_INDICES[cond[0]]


def expected_zero_fields(cond):
    if cond == "BASE":
        return ()
    if cond in ("RESOURCE_ONLY", "SPATIAL_SHAM"):
        return tuple(range(5)) if cond == "RESOURCE_ONLY" else (0, 1, 2, 3, 4)
    return (FIELD_BLOCK_INDEX[cond[0]],)


def checkpoint_relpath(seed):
    seed = int(seed)
    if seed in LEGACY_SEEDS:
        return CHECKPOINT_MANIFEST["legacy_arm_b"][str(seed)]["relpath"]
    return CHECKPOINT_MANIFEST["fresh_arm_b"][str(seed)]["relpath"]


def checkpoint_record(seed):
    seed = int(seed)
    if seed in LEGACY_SEEDS:
        return dict(CHECKPOINT_MANIFEST["legacy_arm_b"][str(seed)])
    if seed in FRESH_SEEDS:
        return dict(CHECKPOINT_MANIFEST["fresh_arm_b"][str(seed)])
    if str(seed) in CHECKPOINT_MANIFEST["fresh_arm_b"]:
        return dict(CHECKPOINT_MANIFEST["fresh_arm_b"][str(seed)])
    raise KeyError(f"no checkpoint record for seed {seed}")


def checkpoint_path(seed):
    return os.path.join(ROOT, checkpoint_relpath(seed))


def runs_root_for_seed(seed):
    """Training-run artifact root for arm-B seed (legacy vs extension)."""
    if int(seed) in LEGACY_SEEDS:
        return os.path.join(_DIAG, "stage2b_d_gate2_runs")
    return EXTENSION_RUNS_ROOT
