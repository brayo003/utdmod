# UTD Stage C Calibration — Colab Execution Bundle

Portable, resumable, integrity-checked execution package for the **already-frozen**
Stage C calibration experiment (project SXC-IGC / UTD).

This is an **execution-infrastructure** package. It does **not** modify the substrate,
environment, PPO, rewards, action space, observation contract, budget, grid or any
threshold. The calibration it produces is **NON-CONFIRMATORY**.

---

## 1. What this package does

It runs the frozen 32-run calibration (8 seeds × 4 arms) across **four independent
Colab sessions**, each owning a **disjoint** seed subset and its **own output
directory**, with:

* **Run-level persistence** — a run's status JSON is written the moment it starts, and a
  `COMPLETE` run JSON is written atomically the instant the run finishes (never waiting
  for all 32).
* **Training-level persistence** — model, optimizers, Python/NumPy/PyTorch RNG state,
  episode index and evaluation progress are checkpointed at episode boundaries, so an
  interrupted run resumes **bit-identically** (proved by the infrastructure test).
* **Atomic writes** — every durable write is `tmp + os.replace`, so an interrupted write
  can never corrupt a completed record.
* **Collision-free aggregation** — sessions never share a file; a merge utility validates
  unique `(arm, seed)` combinations and hashes before anything enters the estimator.

---

## 2. Frozen identities (verified before packaging)

| File | Role | SHA-256 |
|---|---|---|
| `scripts/java_faithful_substrate.py` | Substrate (zero-divergence port) | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `scripts/faithful_marl_env.py` | Environment (obs/reward contract) | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `scripts/MARL_LEARNING/ppo_architecture.py` | PPO | `24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9` |

`start.py` verifies these hashes at startup and **refuses to execute on any mismatch**
(exit code 1). The same gate runs inside the Colab notebook before training.

Frozen experimental configuration (enforced by `start.py`; drift ⇒ exit code 3):

| Parameter | Value |
|---|---|
| Grid | 32 × 32 |
| Training budget | 100,000 env steps (200 episodes of 500 steps) |
| Calibration seeds | 0 – 7 |
| Arms | `A_resource_only`, `B_full`, `M_ablation`, `S_sham` |
| Total runs | 32 |
| Eval | 10 episodes, seed base 1000 |
| Within-pair Z | `[−1, −1, 1, −1, −1, 1, 1, 1]` for seeds 0…7 |

---

## 3. Bundle contents

```
UTD_STAGE_C_CALIBRATION/
├── start.py                  ← session entrypoint (run this in Colab)
├── checkpoint_manager.py     ← atomic, collision-free persistence layer
├── run_validator.py          ← identity / config / hash / integrity gatekeeper
├── merge_sessions.py         ← 4-session aggregation + FB-3 estimator entry
├── validate_bundle.py        ← infrastructure test suite (never runs calibration)
├── seed_allocation.json      ← session → seed manifest (+ frozen Z vector)
├── requirements.txt          ← pinned deps (numpy==1.26.4, torch>=2.1,<3 CPU)
├── README.md                 ← this file
├── UTD_STAGE_C_CALIBRATION_Colab.ipynb   ← Google Colab driver notebook
├── SHA256SUMS                ← digests of every shipped file (+ the ZIP)
└── scripts/                  ← frozen + analysis sources (byte-identical)
    ├── java_faithful_substrate.py, faithful_marl_env.py, stagec_env.py
    ├── stagec_harness.py, stagec_runner.py, stagec_ckpt_harness.py
    ├── stagec_analysis.py, stagec_calibration.py, stagec_power.py
    ├── stagec_sham_verify.py, stagec_verify.py
    └── MARL_LEARNING/ppo_architecture.py
```

The analysis loader `stagec_analysis.load_runs` globs `*__seed*.json` **non-recursively**.
Completed records therefore live at the top level of each session directory, while *all*
partial artifacts live under `_state/` and can never be mistaken for a completed run.

---

## 4. Quick start (Google Colab)

1. Upload `UTD_STAGE_C_CALIBRATION.zip` to your Google Drive (any folder).
2. Open `UTD_STAGE_C_CALIBRATION_Colab.ipynb` in Colab.
3. Set `SESSION_ID` (1–4) in the setup cell.
4. Run all cells. The notebook will:
   1. mount Google Drive,
   2. extract the ZIP into `/content/utd_bundle`,
   3. verify `SHA256SUMS`,
   4. install pinned dependencies (`numpy==1.26.4`, CPU torch),
   5. verify runtime + frozen identities,
   6. validate the session → seed allocation,
   7. run the assigned workload, persisting to
      `/content/drive/MyDrive/utd_stagec/session{ID}`,
   8. resume safely after a disconnect,
   9. write a session completion manifest.

**Open four Colab runtimes and set `SESSION_ID` to 1, 2, 3 and 4 respectively.** Each
writes only to its own Drive directory.

### Manual equivalent (advanced)

```bash
python start.py --session 1 --outdir /content/drive/MyDrive/utd_stagec/session1
```

Re-running the identical command after a disconnect resumes from the last checkpoint.

---

## 5. Session → seed allocation

| Session | Seeds | Arms (all four) | Output dir (Drive) |
|---|---|---|---|
| 1 | 0, 1 | A / B / M / Sham | `…/utd_stagec/session1` |
| 2 | 2, 3 | A / B / M / Sham | `…/utd_stagec/session2` |
| 3 | 4, 5 | A / B / M / Sham | `…/utd_stagec/session3` |
| 4 | 6, 7 | A / B / M / Sham | `…/utd_stagec/session4` |

`start.py` rejects any seed that is not in the allocation and rejects duplicate seeds
unless a validated recovery operation is explicitly requested. Each session writes to a
unique directory — no two runtimes ever touch the same file.

---

## 6. Persistence and recovery

### Output layout (per session directory)

```
<outdir>/
├── <arm>__seed<seed>.json          COMPLETE run record (atomic; never overwritten)
├── session_manifest.json           session completion manifest
└── _state/
    ├── <arm>__seed<seed>.ckpt.pt   training checkpoint (torch.save, atomic)
    ├── <arm>__seed<seed>.status.json   rolling status (IN_PROGRESS/COMPLETE/…)
    ├── session_status.json         rolling session status
    └── quarantine/                 rejected checkpoints/records (never deleted)
```

### Two-level persistence

* **Run level** — `status.json` is written before the first training step, so data exists
  even if the run never finishes. On completion the full record is written atomically.
* **Training level** — at every `--ckpt-every N` episodes (default 5) the checkpoint
  stores model parameters, optimizer state, current timestep/episode, **Python, NumPy and
  PyTorch RNG states**, evaluation progress, and configuration + source identities.

### Resume validation

Before resuming, `start.py` verifies the checkpoint's **identity, seed, arm, configuration
hash and source hashes** match the current job. Incompatible checkpoints are quarantined
(not deleted) and the run restarts from zero. A resumed run is **bit-identical** to an
uninterrupted run — the substrate and environment consume no global RNG, and only the PPO
agent uses global RNG (torch `Categorical.sample`, numpy `permutation`), both of which are
captured in the checkpoint. Each record also stores `resumed: true/false`.

If exact continuation can never be established (e.g. an identity-incompatible checkpoint),
the package **does not claim bit-identical replay**: it records the resumed run explicitly
and/or restarts from zero.

### Recovery after disconnect

Just re-run the same command (or the notebook). Completed runs are skipped
(`skipped_complete`); interrupted runs resume from the last checkpoint; nothing is
overwritten.

### Run states

`IN_PROGRESS` · `COMPLETE` · `INTERRUPTED` (resumable) · `RESUMED` (mirrored in the record
via `resumed`) · quarantined `invalid` artifacts. Only `COMPLETE` + integrity-checked +
configuration-consistent records enter the estimator.

---

## 7. Aggregation

Collect all four session directories and merge (collision-free):

```bash
python merge_sessions.py \
    --inputs session1 session2 session3 session4 \
    --merged-out stagec_calibration_merged \
    --analyze
```

The merge utility:

* accepts only `COMPLETE`, integrity-checked, calibration-eligible records with matching
  frozen hashes and configuration;
* rejects duplicate `(arm, seed)` combinations (identical **and** differing content);
* checks all 32 expected `(arm, seed)` combinations and requires all four arms per seed;
* emits `merge_manifest.json` with per-input accepts/rejects and round-trip hashes, and
  sets `ready_for_estimator` only when ≥ 2 complete seeds are present and no mismatches
  remain.

With `--analyze`, it estimates the **two distinct FB-3 quantities** and never substitutes
one for the other:

* **ΣΔ** — covariance of the paired `B − A` deltas (`Sigma_Delta`),
* **σd** — SD of the per-run TV displacement (reported separately for the ablation and
  sham comparisons: `sigma_d_ablation`, `sigma_d_sham`).

---

## 8. Infrastructure validation (before release)

```bash
python validate_bundle.py --out INFRA_VERIFICATION_REPORT.json
```

Runs only lightweight checks and short test runs (**never** the calibration). Covers:
source-hash verification, configuration verification, seed-allocation validation,
atomic-write, checkpoint save/restore, interrupted-run recovery (bit-identical),
duplicate-run rejection, completed-run skipping, artifact merge validation,
analysis-pipeline compatibility, and ZIP integrity + `SHA256SUMS`.

A short test run produced during validation is labelled a **test** (`study:"benchmark"`,
`calibration_eligible:false`) and is **excluded** from calibration evidence.

---

## 9. Benchmark

To measure the real cost of one frozen-config run (excluded from evidence):

```bash
python start.py --benchmark --outdir /content/drive/MyDrive/utd_stagec/benchmark
```

This executes **one** `B_full` run at the exact frozen configuration
(32×32, 100,000 steps), labelled `study:"benchmark"`, `calibration_eligible:false`, and
records `wall_s`. It cannot enter the calibration estimator. The measured runtime is
reported in the chat deliverables and in the infrastructure report.

---

## 10. Determinism note

The substrate draws from a deterministic hash (`_hash01`), `env.reset()` is deterministic,
and the sham permutation uses a **local** `np.random.default_rng([sham_seed, episode])`.
The **only** global-RNG consumers are torch (`Categorical.sample` in `select_action`) and
numpy (`np.random.permutation` in PPO `update`) — both captured in the checkpoint.
Therefore **episode-boundary checkpointing is bit-identical**, as demonstrated by the
interrupted-run recovery test.

---

## 11. Limitations (explicit)

1. **Not bit-identical across *different* host environments.** Bit-identity is guaranteed
   for an interrupted→resumed run on the *same* pinned stack (same numpy/torch build,
   same thread count). Cross-host bit-identity is **not** claimed; pin `numpy==1.26.4` and
   a fixed torch build, and keep `OMP_NUM_THREADS=1`/`MKL_NUM_THREADS=1`.
2. **The benchmark is not calibration evidence.** A `--benchmark` run is one arm of one
   seed, excluded from the estimator.
3. **The calibration is NON-CONFIRMATORY.** This package executes calibration only; it
   does **not** run confirmatory Stage C and does **not** authorize a Rev 6 freeze.
4. **No science was changed.** No substrate/env/PPO/reward/threshold modification, no
   budget or grid reduction.
5. **Short validation runs are tests.** The infrastructure suite uses reduced grid/budget
   in temporary directories; those records are not, and cannot be, calibration evidence.
6. **Drive durability.** Completed records are written atomically to the mounted Drive
   directory; durability depends on Google Drive sync completing. Re-running is always
   safe (completed runs are skipped).

---

## 12. Prohibitions (enforced)

No substrate modifications · no environment modifications · no PPO modifications · no
training-budget reductions · no grid-size reductions · no reward changes · no threshold
relaxation · no fabricated calibration records · no confirmatory Stage C execution · no
Rev 6 freeze based on infrastructure tests.

The calibration remains **non-confirmatory**.
