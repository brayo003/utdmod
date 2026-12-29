# Known Limitations

## Scientific / evidence limitations

1. **Gate C remains NOT PASSED.** No package artifact upgrades the original
   navigation/consequential exploitation criterion.
2. **Stage 5B did not execute an environment-facing receiver.** Its episode
   files are Stage 6 copies and its returns are null; `EXPLOITATION_NOT_DEMONSTRATED`.
3. **Stage 5C generalization is weak.** One training seed per condition; rows
   are translations of the same two cells; four-cell collapse p=0.25; C/E
   collapsed to constant west; no learned depositor; concurrent probe did not
   show coordination.
4. **Stage 5D has mixed scope.** Scheduled-trace endpoint succeeded, but the
   learned depositor failed (constant direction), depth-2 gap 0.353 was below
   frozen margin 0.5, depth-3 advantage disappeared, and concurrent
   coordination showed no UTD-specific gain over ordinary observation. B−E/F
   superiority applies only to this scheduled impulse-versus-harvest task, not
   stigmergy in general.
5. **Stage 5E is historically incomplete.** No `FINAL_REPORT.md`; `D3_removal`
   lacks a historical `summary.json`. Derived identification/return numbers were
   recomputed from episode files and labeled as derived.
6. **Stage 5E D3 practical return thresholds were not met for decay_200/600**
   (B−A 0.2522 and 0.0552 vs margin 0.5), despite retained identification
   (84.375% and 71.09375%). Distant B−A also missed margin (0.3488). The
   pre-registered distant-minus-removal contrast met margin (0.6928, p=0.0039).
   Do not describe this as passing practical recoverability under long decay.
7. **Stage 6 structural attribution is NOT ESTABLISHED.** Spatial scrambling
   did not reduce BA; temporal scrambling did not survive Holm correction.
8. **Stage 6/7/7A do not establish awareness, cognition, biological memory,
   agency, or universal behavioral utility.** Stage 7A restricts behavioral
   utility to decision-classification improvement in a frozen task. Stage 6 had
   no receiver policy.
9. **Historical designs used task-specific linear/two-head policies**, not
   general learned agents; original Gate C navigator was not revived.

## Software/package limitations

- **No historical trainer/checkpoints included.** The package provides stable
  interfaces and examples, not a reproduction of PPO/linear campaign training.
- **Environment snapshot/restore is limited** to shared-substrate arms without
  shadow-sender instrumentation. Private arm B and shadow instrumentation
  require manual state capture through `unwrapped`.
- **Accelerated backend requires Numba** and JIT compilation; first use may be
  slow, and Numba/TBB may emit a non-fatal threading warning.
- **Config validation rejects arbitrary new schemas** unless extended; the
  `experimental` profile is a disabled template, not an active runner.
- **`reference` profile explicitly sets `coupling=false`**, unlike the
  canonical factory default `coupling=true`. This matches Stage 5 validated
  tasks but users calling `make_ma_env` directly must know the difference.
- **Raw historical datasets are not bundled.** ~1.1 GB tree with tens of
  thousands of files is referenced by path/hash in source provenance, not
  copied. Historical reproduction of campaign statistics requires the original
  research tree or a separately archived dataset.
- **Clean-environment validation depends on local availability of numpy and
  numba wheels.** Results are recorded honestly in `clean_env_validation.json`;
  if dependency installation cannot be completed, do not claim full clean-env
  validation.
- **No Minecraft integration testing.** Only documentation is provided; the
  Minecraft mod was not edited, built, or launched.
- **No guarantees of cross-platform bit-identical floating-point behavior**
  beyond the tested Python/NumPy/Numba environment; tests cover local parity
  and deterministic snapshots.

## Future controls explicitly not active

Memory decay changes, depth decay changes, recovery eligibility threshold
changes, deposition dwell changes, and longer episodes are documented in the
experimental template but disabled and unimplemented. They are not validated and
must not be presented as reference behavior.
