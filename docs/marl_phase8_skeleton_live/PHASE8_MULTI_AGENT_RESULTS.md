# Phase 8 — Multi-Agent Results

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`
**Experiment:** E3 — Two MARL skeletons
**Experiment date:** pending

## 1. Experiment summary

E3 tests two vanilla skeletons controlled by independent per-entity controller states, both in the same loaded chunk with the same player target. Verifies that UUID-keyed controller states are independent.

**Status**: `PENDING` — experiment not yet executed

## 2. Configuration

- `marl_skeleton_controller_enabled=true`
- `marl_skeleton_policy_mode=recovered` (default; Phase 2 also available)
- `marl_taskd_enabled=false` (default)
- Two skeletons in same chunk with player target
- Disposable overlay at `/tmp/utd-phase8-e3/` with above keys

## 3. Measurement protocol

See Section 4 of the Phase 8 Experiment Protocol for full measurements.

Key additions for E3:
- Record each skeleton separately (all E2 measurements per skeleton)
- Verify UUID-keyed controller states are independent (each skeleton has its own UUID in the controller's `Map<UUID, EntityState>`)
- Do not call this UTD-mediated coordination merely because two skeletons are active simultaneously
- Look for: congestion, repeated navigation conflicts, redundant shooting, independent repositioning, changes in target acquisition, survival and combat effectiveness

## 3. Success criterion

Two skeletons operate independently with distinguishable behavior patterns. If both skeletons produce identical HOLD-only decisions (as expected with recovered policy), this confirms independent control — but does not constitute UTD-mediated coordination.

## 4. Evidence to collect

- `simulation_lab/marl_phase8_skeleton_live/results/e3_*.json` (per-experiment record)
- Server and client logs for both skeletons
- Screenshots
- Entity UUID and position records per skeleton
- Decision and execution records per skeleton
- Substrate observation records per skeleton
- Experiment timeline

## 4. Status tracking

**Pending**: E3 execution setup and execution

## 5. Comparison with E2 (single agent)

- Single agent (E2): one skeleton, controller + recovered policy → HOLD-only decisions
- Two skeletons (E3): two skeletons, each with independent controller states + recovered policy → each produces HOLD-only decisions, confirming independent control states but no UTD coordination
- Key question: do the two skeletons' behavior patterns differ? (Expected: yes, due to independent UUID-keyed state, but both limited to HOLD by recovered policy schema mismatch)
