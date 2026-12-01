# ANTIGRAVITY EXECUTION PROMPT — UTD SOURCE-TRUTH VERIFICATION AND BOUNDED NEXT STEP

**Project:** `brayo003/utdmod` — Minecraft 1.20.4, Fabric, Java 17  
**Role:** Independent verifier first; implementation agent only after explicit approval.  
**Authoritative context:** `UTD_ARCHITECTURE_AND_MATH_AUDIT.md`, `UTD_MASTER_HANDOVER.md`, the current checkout, and the user's uncommitted work. The audit is a strong starting hypothesis, not infallible truth. Recheck claims against the actual workspace.

## 0. Non-negotiable safety and honesty rules

1. **Start read-only. Do not edit source, tests, docs, configs, build files, Git metadata, or world data during Phase 0.**
2. Never run `git reset`, `git clean`, destructive checkout/restore, branch deletion, force-push, history rewrite, broad staging, or bulk overwrite. Do not “clean up” unrelated changes.
3. Before any proposed implementation, record `pwd`, branch, HEAD SHA, `git status --short`, staged and unstaged diff summaries, and untracked files. Preserve every existing user change.
4. Never claim a command/test/server run/source inspection occurred unless it actually did. For each command, provide the exact command, exit status, and relevant output. Distinguish source facts, calculations, historical report claims, and live runtime observations.
5. Do not treat a Python prototype as Java execution, compilation as gameplay proof, server startup as field correctness, or passing tests as proof that the tested behavior is the intended behavior.
6. Do not change equations or expected test values merely to make a test pass. State the invariant first, then derive the expected result independently.
7. Do not push, merge, create a PR, commit, or edit a GitHub milestone. Any Git mutation requires a separate explicit user approval after showing the exact file list and staged diff.
8. Do not launch a broad, indefinite audit. Answer the blocker questions below first, then present one bounded next step. Do not proceed to later phases automatically.
9. If the checkout differs from the supplied audit snapshot, preserve it and report the difference. Do not sync to public `main` or overwrite local-only changes.
10. If the full Gradle project/build scaffold is missing or a live server is unavailable, report that as BLOCKED. Do not invent substitute results.

## 1. Current blocker questions

The next work is not feature expansion. Establish which of these statements survive independent verification:

- The old `utd_scenarios.py` S06 result (`A≈0.000117, M=0, D≈0.001062, B≈0.000539, S=0` after “10 days”) is not a production-equivalent result.
- The archived calibration report's “150 passing parameter sets” is not proof of 150 production-valid configurations.
- The current source uses `memoryFormationThreshold=0.02`, `memoryDecayRate=0.0002`, `depthSelfDamping=0.0001`, and `v3FieldDepthDecay=0.00002`, but verify these against the actual checkout before relying on them.
- Production integration is scheduled every five server ticks. Any simulator that advances one Euler update per server tick changes the effective time scale.
- The production memory gate reads the pre-update A. A single clean stone event gives A≈0.00441 on the first step; with threshold 0.003, memory becomes positive on the next step. Therefore threshold 0.003 conflicts with “single stone leaves no memory” unless that product requirement is explicitly changed.
- Current movement injection can accumulate to 0.0075 per integration step when a player moves on all five server ticks; a source-equation local-only simulation crosses A=0.02 after roughly 8 seconds of continuous movement in one chunk. Confirm the exact event/tick path in the current checkout and do not generalize this to travel across many chunks without testing distribution.
- The target chunk only integrates when it is among the loaded/scheduled positions. Unloaded state may freeze and then be deleted by TTL pruning; that is not the same as smoothly decaying to zero over three offline days.
- The current incoming-only spatial transport may have a positive linearized activation eigenvalue on initialized grids. The audit selects one canonical pairwise redistributive activation edge-flux operator replacing incoming-only transport plus degree-normalized activation diffusion as the v1 target; do not reopen that design choice unless a source contradiction or new owner decision requires it. The source-transcription script currently computes +0.016249555531708544 per step for the 3×3 finite-grid Jacobian and reproduces a seeded no-input run; verify this independently before any parameter calibration or gameplay feature work.

## 2. Phase 0 — read-only source and report verification

### Step 0.1 — establish workspace identity

Run and report:

```bash
pwd
git branch --show-current
git rev-parse HEAD
git status --short
git diff --stat
git diff --cached --stat
```

List untracked files without deleting or staging them. Identify the actual build wrapper/build files and whether the server/world is accessible. Do not run a destructive or mutating Git command.

### Step 0.2 — trace the active production path

Read the current versions of at least:

- `TensionServerTick.java` (integration cadence, loaded chunk set, movement path, pruning schedule)
- `ChunkTensionData.java` (impulse accumulation/consumption, mining-rate decay, state integration, NBT, pruning)
- `ChunkTensionManager.java` (block impulse mapping and mining-rate multiplier)
- `FieldDerivative.java` (all five derivatives and memory gate)
- `ParameterSet.java` (constructor defaults and runtime overrides)
- `SubstrateState.java` (Euler update and clamps)
- `SpatialStencil.java` and `SubstrateTransport.java` (spatial stability)
- `TensionEvents.java`, `ResearchPerturbationBridge.java`, `PlayerStateIntegrator.java`, `RitualBlock.java` (every active injection path)

For every conclusion, cite the exact file and method/line range from the current checkout. Do not rely only on comments or old Markdown.

### Step 0.3 — audit the old 10-day scenario and calibration report

Inspect `utd_scenarios.py`, `utd_calibration.py`, `ALL_SCENARIOS.txt`, and `CALIBRATION_REPORT.txt` from the supplied legacy lab or current repository. Explicitly check:

1. Parameter parity with the current Java constructor.
2. Integration step frequency and units.
3. Whether mining is represented as discrete impulses or averaged continuous forcing.
4. Whether the production mining-rate multiplier and its 0.980 per-integration-step decay are represented.
5. Whether C1/C2 actually assert that a single stone event leaves M=0.
6. Whether `grid_search()` actually runs C7 and C8 before claiming a candidate passes.
7. Whether the offline scenario advances state while the production chunk would be unloaded.
8. Whether the report's final numbers agree with its own classification/verdict.

If reproducing the old S06, call only that scenario function rather than running unrelated long scenarios. Record the exact command and result. Do not call it a production replay.

### Step 0.4 — independently check the corrected local model

Use `utd_reproducibility.py` and `utd_spatial_reproducibility.py` from the audit package as comparisons, not as unquestionable truth. Run both scripts and compare their JSON outputs with the included results. Independently check its formulas against Java. Verify the following outputs by hand or a separate minimal script:

- clean stone event: first-step A=0.00441 and M=0 at that step;
- threshold 0.003: next step produces M>0;
- threshold 0.02: same clean event does not form M on the next step;
- integration clock: one state update per five server ticks;
- a one-chunk 20-breaks/min mining scenario with the production mining-rate recurrence;
- sensitivity to distributing events across 1, 2, 4, and 8 chunks;
- movement-only forcing aggregated over five server ticks;
- loaded zero-input decay versus unloaded/frozen state and TTL deletion.

Explicitly label the assumptions: one-chunk versus multi-chunk, which chunks remain loaded, whether non-mining actions affect the target chunk, event material mix, mining event schedule, and whether transport is disabled. Do not claim this is a live Minecraft run.

### Step 0.5 — verify spatial stability before calibration

Linearize the current A equation near zero using the actual transport code. Include the normalized-neighbor-average diffusion term in the finite-grid Jacobian; the audit addendum corrects the older adjacency-only shortcut. Test at least:

- isolated chunk;
- initialized 1×N line;
- initialized 3×3 grid;
- a seed followed by zero external input.

Report the Jacobian/eigenvalue or an equivalent reproducible stability argument. A simulation that stays bounded because of clamps is not proof that the zero state is stable. Do not tune unrelated parameters in this step.

## 3. Mandatory Phase 0 report format

Return only after doing the work. Use these headings:

1. **Status:** PASS / BLOCKED / FAILED.
2. **Workspace identity:** branch, HEAD, dirty state, build scaffold, server availability.
3. **Verified source facts:** each with file/method/line evidence.
4. **Legacy S06 audit:** exact defects and reproduced result.
5. **Calibration search audit:** which criteria were truly executed; whether 150 is a valid count for production (do not assume it is).
6. **Independent numerical checks:** exact inputs, timebase, equations, outputs, reproducibility command.
7. **Transport stability:** derived result and topology assumptions.
8. **Unresolved uncertainties:** especially chunk distribution, load lifecycle, and runtime overrides.
9. **Proposed next action:** one bounded change/test only, with exact file list and acceptance criteria.
10. **Gate:** explicitly state whether any source edit is justified yet. Do not edit files in Phase 0.

## 4. Stop conditions

Stop and report if:

- Current source contradicts the audit and the difference is not explained.
- The model cannot be matched to the Java timestep or event pipeline.
- The reported calibration criteria cannot be made internally consistent.
- The live source materially contradicts ADR-011’s selected pairwise redistributive activation edge-flux contract or implementing it reveals a new invariant conflict.
- The Java build scaffold or a required dependency is missing.
- A live runtime result is necessary but unavailable.

Do not begin S, generalized multi-aspect/provenance, or two-mod integration while a P0 transport stability issue or an unverified event-ingress path remains.

## 5. Approval gate for implementation

After Phase 0, provide the smallest proposed implementation plan and wait for the user's explicit approval before changing production files. The first implementation should address the single highest-priority confirmed defect only. Every change must include a source diff, regression test, independent numerical check, and acceptance result. No bulk refactor, no unrelated cleanup, no unapproved commit.
