# Stage 2b-C — Reliable PPO Completion: Execution Preregistration and Plan

**Written before execution. This is a new execution preregistration, not a continuation of
Stage 2b-B. It preserves the scientific design and L1–L5 criteria and changes only execution
methodology.**

Nomenclature note: the project roadmap now names reliable completion of the learned-agent test
**Stage 2b-C**. This supersedes the earlier informal use of "2b-C" for generalisation; generalisation
and mechanism verification now sit in **Stage 3**. The scientific question is unchanged.

---

## 1. Relationship to Stage 2b-B (binding)

- The 12 Stage 2b-B run records (`stage2b_b_runs/`) and `stage2b_b_ppo.json` are **archived
  evidence**. They will not be overwritten, edited, deleted, or combined with this campaign.
- Stage 2b-B remains **INCONCLUSIVE** (execution ceiling exceeded); it is **not** retroactively
  completed by this campaign.
- This campaign is a **fresh, independent** 3-seed × 4-arm dataset. Only its own 12 runs enter the
  L1–L5 adjudication. Mixing old and new runs is prohibited.
- No selective rerun and no seed exclusion. Every run of this campaign is reported, including
  failures.

## 2. Scientific design (unchanged — do not alter)

| parameter | value |
|---|---|
| seeds | 0, 1, 2 |
| arms | A resource-only; B full; C spatially permuted sham; D M-ablation |
| training episodes | 16 per run |
| steps per episode | 800 |
| centre | (16,16) |
| start distance | D=6 |
| training starts | fixed cyclic 8-compass schedule, episode `e` → start `e mod 8` |
| eval starts | N, E, S |
| harvesting | structurally disabled (5-action head) |
| snapshot | Stage 1b farmer snapshot at (16,16), byte-identical across arms/seeds |
| PPO | unchanged architecture and frozen hyperparameters |
| baselines | B initial-policy (untrained) and calibrated random-policy |
| criteria | **L1–L5 unchanged**, conjunctive, as in `STAGE2B_B_PREREGISTRATION.md` |

Frozen sources, coefficients, and protocols are the ledger's §5 invariants; they must not change.

## 3. Why execution must change: measured contention

Stage 2b-B provides direct four-worker measurements (not an extrapolation):

| measurement | value |
|---|---|
| single-worker full arm-B benchmark | 127.7 s |
| 4-worker campaign, completed non-B runs | 214.7 – 221.9 s |
| 4-worker campaign, arm-B run (16 train + 2 eval) | 239.3 s |
| observed per-run contention factor | ≈1.7 – 1.9× |
| single-worker linear projection | 516 s |
| actual 12-run wall | 601.6 s (4 runs partial) |

Conclusion: a 12-run campaign cannot fit in one 600 s session on this 4-CPU machine. The failure
was the optimistic single-worker projection, not the scientific design.

## 4. Runtime-safe execution strategy: blocked campaign

**Primary strategy: three blocks of four runs — one seed per block.**

- Block k contains the four arms of seed k, executed concurrently on exactly **4 single-threaded
  workers** (one run per worker, one wave per block).
- Each block is an **independent execution session** with its own internal deadline (580 s) and
  the absolute 600 s ceiling. This is the explicitly preregistered different execution budget
  permitted when the full campaign cannot fit one session.
- Empirical projection per block (from §3): worst full run ≈260 s, so a block ≈260 s. Gate below.
- Total compute across three sessions ≈780 s, but **no single session exceeds 600 s**.

### 4.1 Per-block benchmark gate (timing only)

1. Check CPU and available memory; require 4 usable CPUs and ≥1.5 GB available.
2. Run block 1 (seed 0, four arms) as the **full-workload four-worker benchmark** — same code, same
   16×800 workload, same 4-worker pool, not a reduced probe and not a single-worker extrapolation.
3. Measure block wall `W1`.
4. If `W1 > 420 s`, **abort the campaign before launching blocks 2–3**. Classify INCONCLUSIVE and
   report. Do not reduce episodes/seeds/arms or alter the design.
5. If `W1 ≤ 420 s`, launch block 2 (seed 1) as a separate session.
6. After block 2, if `W2 > 420 s`, abort before block 3. Otherwise launch block 3 (seed 2).
7. Any block that would cross its 580 s internal deadline is stopped at an episode boundary and
   its runs are classified partial/skipped; the campaign is then INCONCLUSIVE.

**Rationale for 420 s:** ~1.6× the measured worst block (~260 s) and 70% of the 600 s ceiling,
leaving ≥180 s margin. The gate is timing-only and applied before results are examined.

### 4.2 No-fallback rule

If the gate fails at any block, the campaign stops. A different budget (e.g., 2 runs per block,
or a faster machine) requires a **new preregistration**; it is not adopted silently mid-campaign.

## 5. Execution controls (unchanged)

- 4 independent single-threaded worker processes per block (≤4 workers).
- Matched per-seed actor initialisation across arms; isolated per-episode action RNG; independent
  sham and baseline RNG streams; recorded seeds.
- Snapshot restored with `AccelGrid.from_states`; worker-rebuilt snapshot hash must equal the
  parent hash.
- Atomic per-run writes; per-run directories `diagnostics/stage2b_c_runs/` (new).
- Pre-run harness validation repeated (initial-state equality, actor-init hash match, sham
  marginals exact, M-ablation zero, action-invariant physics, zero HARVEST actions).
- Physical divergence expected exactly 0 (harvest disabled) and measured via state+resource hashes.
- Frozen-file hash verification immediately before each block.

## 6. Aggregation and adjudication

After all three blocks complete:

- Aggregate only the 12 **new** runs; recompute per-seed, per-start, and aggregate results.
- Apply L1–L5 verbatim from `STAGE2B_B_PREREGISTRATION.md`; do not relax thresholds or reinterpret
  post hoc.
- If all 12 runs are completed and controls valid, assign the registered label
  (PRELIMINARY POSITIVE / STRONG PRELIMINARY POSITIVE / PARTIAL / NO EVIDENCE).
- If any run is failed/skipped/partial, or any required control is invalid, label **INCONCLUSIVE**
  regardless of the observed pattern.

## 7. Runtime accounting targets

| block | runs | projected wall | gate | internal deadline |
|---|---|---|---|---|
| 1 (seed 0) | 4 | ≈260 s | ≤420 s | 580 s |
| 2 (seed 1) | 4 | ≈260 s | ≤420 s | 580 s |
| 3 (seed 2) | 4 | ≈260 s | ≤420 s | 580 s |

Measured values will be recorded in `stage2b_c_ppo.json`; the 600 s ceiling applies per session.

## 8. Completion condition

The milestone is complete when either:

1. all 12 new runs are completed, controls pass, and L1–L5 are adjudicated and reported; or
2. a timing gate aborts the campaign, with the reason, partial records, and INCONCLUSIVE label
   documented.

In either case, update `UTD_MASTER_EVIDENCE_AND_EXECUTION_LEDGER.md` with the new evidence class.
If the campaign completes as PRELIMINARY POSITIVE, the learned-agent ledger entry moves from
"Inconclusive" to "Positive but preliminary"; it still does **not** establish generalisation,
Minecraft validity, or general UTD utility.

## 9. Explicitly out of scope

No frozen-source edits, coefficient changes, hyperparameter tuning, Git operations, generalisation
testing, or Minecraft work. No combination with Stage 2b-B records. No selective reruns.
