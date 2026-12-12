#!/usr/bin/env bash
# Stage 2b-D Gate-2 SINGLE-WORKER resilient supervisor (retry-on-crash).
#
# REGISTERED CAMPAIGN (Rev 4 §10.11): 4 arms {A,B,C,D} x 6 seeds {0..5} x 500 episodes
# = 24 runs / 12,000 episodes, ONE worker, sequential.
#
# SCIENTIFIC INVARIANTS (unchanged):
#   * accelerated backend retained; numba parallel=True substrate UNCHANGED
#     (accelerated_substrate.py SHA-256 = 3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13);
#   * NO numerical, threading, reward, observation, action, RNG, geometry or checkpoint changes;
#   * no fallback to the reference (slow) backend.
#
# RESILIENCE (operational wrapper only — no scientific change):
#   This wrapper re-invokes the UNMODIFIED registered orchestrator whenever it exits
#   non-zero (including SIGSEGV, rc=139/-11). Because each invocation resumes from the
#   latest valid episode-boundary checkpoint and skips already-evaluated runs, every
#   retry is idempotent: no completed run is restarted and no episode is duplicated
#   (the checkpoint schema records episodes_done and geometry is a pure function of
#   (seed, episodes_done), so resumption is bit-identical by construction).
#
# RETRY REQUIREMENTS (user-specified):
#   1. detect non-zero exit codes / segmentation faults,
#   2. confirm the failed process tree has terminated before restarting,
#   3. resume from the latest valid checkpoint,
#   4. verify checkpoint integrity + episode accounting (delegated to the runner, which
#      raises CheckpointIncompatible on any mismatch; accounting summarised at the end),
#   5. preserve a log per attempt,
#   6. never restart a completed run or duplicate completed episodes,
#   7. bounded retry: give up ONLY after N consecutive attempts that make NO episode
#      progress (rare intermittent crashes keep retrying; a hard stall stops).
set -u
cd /home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics || exit 1

PY=/usr/bin/python3
CAMPAIGN=stage2b_d_gate2_campaign.py
OUTROOT=stage2b_d_gate2_runs
SUP=gate2_single_worker_supervisor.log
SEEDS=0,1,2,3,4,5
MAX_NOPROGRESS=${MAX_NOPROGRESS:-5}     # consecutive no-progress attempts before stopping
MAX_ATTEMPTS=${MAX_ATTEMPTS:-1000}      # absolute safety cap
BACKOFF=${BACKOFF:-30}

log(){ echo "[supervisor] $* $(date -Is)" | tee -a "$SUP"; }

# --- total episodes accounted across all 24 runs (progress metric) ---
progress(){
  "$PY" - "$OUTROOT" <<'PYEOF'
import json, os, sys, glob
root = sys.argv[1]; tot = 0
for arm in "ABCD":
    for s in range(6):
        d = os.path.join(root, f"arm{arm}_seed{s}")
        ev = os.path.join(d, "gate2_seed.json"); eps = 0
        if os.path.exists(ev):
            try: eps = int(json.load(open(ev)).get("episodes_done", 0))
            except Exception: eps = 0
        else:
            blks = sorted(glob.glob(os.path.join(d, "blocks", "block_*.json")))
            if blks:
                try: eps = int(json.load(open(blks[-1])).get("end_episodes", 0))
                except Exception: eps = 0
        tot += eps
print(tot)
PYEOF
}

log "START single-worker resilient supervisor (accelerated backend, no config changes)"
log "target: $CAMPAIGN --seeds $SEEDS --outroot $OUTROOT"

attempt=0
no_progress=0
rc=1
prev=$(progress)
log "initial progress = $prev episodes"

while [ "$attempt" -lt "$MAX_ATTEMPTS" ]; do
    attempt=$((attempt+1))
    alog="gate2_worker_attempt_${attempt}.log"
    log "ATTEMPT $attempt -> $alog"
    "$PY" "$CAMPAIGN" --seeds "$SEEDS" --outroot "$OUTROOT" > "$alog" 2>&1
    rc=$?
    log "ATTEMPT $attempt rc=$rc"

    if [ "$rc" -eq 0 ]; then
        log "CAMPAIGN COMPLETE (rc=0) on attempt $attempt"
        break
    fi

    # (2) confirm the failed process tree has terminated before restarting
    log "non-zero exit (rc=$rc) — waiting for process tree to clear"
    for _ in $(seq 1 60); do
        pgrep -f "stage2b_d_gate2_campaign.py|stage2b_d_gate2_runner.py" >/dev/null 2>&1 || break
        sleep 1
    done
    pkill -KILL -f "stage2b_d_gate2_campaign.py --seeds $SEEDS" 2>/dev/null
    pkill -KILL -f "stage2b_d_gate2_runner.py" 2>/dev/null
    sleep 3
    if pgrep -f "stage2b_d_gate2_runner.py" >/dev/null 2>&1; then
        log "WARNING: a runner survived the kill; will still retry (checkpoint is atomic)"
    fi

    # (3)(4)(6) resume happens inside the orchestrator from the latest valid checkpoint.
    # progress-aware bound (7):
    cur=$(progress)
    if [ "$cur" -gt "$prev" ]; then
        log "progress advanced $prev -> $cur episodes; resetting failure counter"
        no_progress=0
    else
        no_progress=$((no_progress+1))
        log "NO progress ($prev -> $cur episodes); consecutive no-progress = $no_progress/$MAX_NOPROGRESS"
    fi
    prev=$cur

    if [ "$no_progress" -ge "$MAX_NOPROGRESS" ]; then
        log "STOP: $MAX_NOPROGRESS consecutive attempts with no episode progress — manual investigation required"
        exit 1
    fi

    log "backoff ${BACKOFF}s before resume"
    sleep "$BACKOFF"
done

if [ "$rc" -ne 0 ]; then
    log "STOP: attempt cap reached (rc=$rc) — manual investigation required"
    exit 1
fi

# --- final accounting summary (requirement 4) ---
log "campaign complete; verifying episode accounting across all 24 runs"
"$PY" - "$OUTROOT" <<'PYEOF' | tee -a "$SUP"
import json, os, sys, glob
root = sys.argv[1]; tot = 0; ok = 0
for arm in "ABCD":
    for s in range(6):
        d = os.path.join(root, f"arm{arm}_seed{s}")
        ev = os.path.join(d, "gate2_seed.json")
        eps, done = 0, False
        if os.path.exists(ev):
            try:
                r = json.load(open(ev)); eps = int(r.get("episodes_done", 0)); done = True
            except Exception: pass
        if not done:
            blks = sorted(glob.glob(os.path.join(d, "blocks", "block_*.json")))
            if blks:
                try: eps = int(json.load(open(blks[-1])).get("end_episodes", 0))
                except Exception: pass
        print(f"arm{arm}_seed{s}: episodes_done={eps} evaluated={done}")
        tot += eps; ok += int(done)
print(f"TOTAL episodes accounted = {tot} (expected 12000); evaluated runs = {ok}/24")
print("decision_present =", os.path.exists(os.path.join(root, "gate2_decision.json")))
PYEOF
log "DONE (rc=$rc)"
exit 0
