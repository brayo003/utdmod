# Phase 12C — Natural Co-location and Inter-Agent Economic Feasibility (Stage 1)

Read-only Stage-1 feasibility audit answering: **can the Phase-12 joint-deposition benefit
emerge from agents interacting naturally with the frozen environment, rather than being
imposed through experimental positioning?**

Contents:

- `PHASE12C_STAGE1_FEASIBILITY_REPORT.md` — the audit report and Stage-2 decision.
- `PHASE12C_EVIDENCE_MANIFEST.json` / `.md` — SHA-256 manifest of every artifact this audit
  produced plus the frozen sources and historical inputs it cites.
- `scripts/`
  - `scan_natural_colocation.py` — exact trajectory reconstruction + joint-deposition scan
    over all 360 Phase-12A Stage-2 episode records and the 128 Phase-13A mechanistic
    trajectories (no environment instantiated; frozen collision semantics replayed).
  - `verify_shared_recovery.py` — instrumented frozen-env arms testing whether BOTH agents
    can individually receive recovery from the same shared cell (simultaneous, sequential,
    adjacent, gate-conflict, single-builder control).
  - `debug_b2_corridor.py` — per-step trace proving the head-on corridor deadlock under the
    frozen contested-destination rule.
- `results/`
  - `phase12c_natural_colocation_scan.json`
  - `phase12c_shared_recovery_check.json`
  - `phase12c_b2_debug_trace.json`
  - `phase12c_campaign_recovery_scan.json`

Boundaries honored: no production equation, coefficient, reward, observation, adapter, or
frozen artifact was modified; no PPO training; no Minecraft session; nothing committed. New
code and outputs live only in this directory.
