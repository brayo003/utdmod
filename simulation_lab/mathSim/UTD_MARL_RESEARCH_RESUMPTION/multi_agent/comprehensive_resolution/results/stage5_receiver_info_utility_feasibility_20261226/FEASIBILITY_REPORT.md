# UTD-MARL — Receiver Information Utility Experiment
## Step 2: Feasibility, Matching and Observation Sufficiency Audit

### 1. Objective

Determine whether the UTD substrate contains information that allows a receiver to distinguish:

- **Condition A:** A patch constructed using 600 harvest impulses at one source location.
- **Condition B:** A patch constructed using 300 harvest impulses at each of two nearby source locations.

Both conditions have the same nominal total input: 600 impulses.

The central hypothesis is that the resulting substrate contains spatial or transport information that distinguishes the two-source construction from the one-source construction, beyond what can be explained by total input or peak memory alone.

This is a functional information-utility investigation. Do not turn it into another general substrate-characterisation exercise.

The immediate objective is to determine whether the proposed task is identifiable, properly matched and statistically testable in the actual 32×32 UTD-MARL environment.

### 2. Strict scope restrictions

This is a read-only investigation of existing implementation, followed by a narrowly scoped feasibility experiment.

Before running anything:

1. Inspected the existing UTD-MARL environment implementation (`ma_env.py`, `stage5/env_wrapper.py`).
2. Identified the exact substrate update equations and execution order.
3. Identified how harvest impulses are applied.
4. Identified transport, decay, memory, saturation and boundary handling.
5. Identified the existing five-cell receiver observation construction.
6. Identified the exact production parameters corresponding to the 32×32 environment and 0.12 impulse.
7. Identified the existing deterministic seed and experiment-recording conventions.

Do not modify existing equations, coefficients, environment behaviour, observation definitions or historical experiment files.

Do not modify the Minecraft Java mod.

Do not change Git branches, commits or working-tree contents outside the designated new experiment directory.

Do not introduce PPO, reinforcement learning, policy optimisation, reward shaping or agent training.

Do not proceed to the full 400-pair experiment.

### 3. Experimental conditions

**Condition A — Single source:**

- Apply 600 harvest impulses at one source location.

**Condition B — Two sources:**

- Apply 300 harvest impulses at each of two nearby source locations.

Use the actual 32×32 UTD-MARL substrate and the production impulse magnitude of 0.12.

The source locations must be selected using a documented, deterministic layout-generation procedure.

The two-source separation must be fixed and reported. Do not choose a separation after inspecting classification performance.

Use identical initial substrate states, environmental conditions, update schedules and boundary conditions for each matched pair.

Randomise or systematically counterbalance source placement so that the classifier cannot exploit fixed coordinates, orientation, edge proximity or other layout artefacts.

Document the exact temporal schedule of impulse application. If impulses are sequential, the order and spacing must be identical in principle across conditions.

### 4. First feasibility question: does equal input produce comparable substrate states?

Equal impulse count does not imply equal total memory.

The substrate may respond differently because of transport, decay, overlap, saturation and spatial geometry.

For every generated patch, record at least:

- Total applied impulse count.
- Total substrate memory.
- Mean memory.
- Maximum memory.
- Memory distribution quantiles.
- Spatial memory distribution.
- Total transport.
- Transport distribution.
- Relevant A, M, D, B and S field summaries, where available.
- Source coordinates and source separation.
- Initial state identifier.
- Random seed.
- Simulation parameters.
- Simulation duration.

Do not silently treat missing variables as zero.

Compare the two conditions on:

1. Total memory.
2. Peak memory.
3. Mean memory.
4. Memory distribution.
5. Spatial concentration and dispersion.
6. Total transport.
7. Transport distribution.

Determine whether the conditions can be matched sufficiently to prevent trivial classification using total memory or peak memory alone.

### 5. Matching procedure

Do not adjust substrate coefficients or alter the physical model to force matching.

If matching is required, use a documented, predeclared procedure that operates on experimental design variables only, such as:

- Source separation, provided it is fixed before confirmatory data collection.
- Source placement.
- Permitted initial-state selection.
- Permitted predeclared timing parameters.

Do not select or discard samples based on their classifier labels or eventual classification performance.

Report the matching distributions and residual differences.

Establish feasibility tolerances before evaluating classifier performance. Explain why the selected tolerances are appropriate relative to natural variation in the substrate.

If total memory or peak memory remains sufficiently different that either can trivially distinguish the conditions, the task has not passed matching feasibility.

Do not conceal this by normalising away the difference without reporting it.

If the conditions cannot be adequately matched under the existing substrate dynamics, declare the proposed experiment infeasible in its current form.

### 6. Observation construction

The proposed receiver observation is a five-cell observation extracted around the highest-memory cell.

Inspect the existing observation implementation before reproducing this rule.

Determine whether selecting the highest-memory cell independently in each patch removes, distorts or biases the spatial information needed to distinguish the two-source construction.

Do not silently change the proposed evaluation.

Evaluate and document:

- The exact five-cell geometry.
- Cell-selection rule.
- Whether the observation is centred on the maximum-memory cell.
- Whether cell ordering preserves spatial orientation.
- Whether absolute or relative coordinates are exposed.
- Whether the observation contains A, M, D, B and S.
- Whether transport is currently omitted.
- Whether any observation preprocessing changes field relationships.

If the five-cell observation loses the relevant two-source structure, report that as a design failure.

Do not redesign the observation merely to obtain a positive result. Any alternative observation must be reported separately as a proposed future experiment.

### 7. Classifier feasibility checks

Only after the matching and observation checks should a small exploratory classifier feasibility check be performed.

Use logistic regression. Do not use neural networks or reinforcement learning.

Compare these input configurations:

| Configuration | Inputs |
|---|---|
| C1 | Patch aggregate summaries only |
| C2 | Own-cell memory only |
| C3 | Five-cell observation containing all existing current fields |
| C4 | Same as C3, with transport |
| C5 | Same as C3, with transport shuffled between samples |

The shuffled-transport control must preserve the marginal transport distribution while breaking the correspondence between a patch and its transport observation.

Use a split grouped by source layout. No source layout, mirrored version, translated duplicate or related paired sample may leak between training and test sets.

The purpose at this stage is not to establish final statistical significance. It is to determine whether the proposed task has a plausible information signal and whether transport appears to contribute information beyond the other fields.

Report:

- Accuracy.
- Balanced accuracy.
- Confusion matrix.
- ROC-AUC where meaningful.
- Confidence intervals.
- Train/test layout separation.
- Logistic regression configuration.
- Any convergence or numerical issues.

Report the sample count and class balance.

Do not tune classifier settings against the held-out test set.

Do not describe exploratory performance as confirmatory evidence.

### 8. Feasibility gate

The proposed task may proceed to the full experiment only if all of the following are satisfied:

1. Both conditions can be generated reproducibly in the actual 32×32 environment.

2. Total memory and peak memory are sufficiently matched.

3. Aggregate-only and own-cell-memory controls do not trivially solve the task.

4. The five-cell observation retains the relevant spatial information.

5. The transport-inclusive observation shows a plausible advantage over the same observation without transport.

6. The shuffled-transport control does not reproduce the transport-inclusive advantage.

7. The result is not explained by source coordinates, layout leakage, edge effects, initial-state differences or other identifiable confounds.

The previously proposed confirmatory thresholds are:

- Transport-inclusive accuracy of at least 65%.
- At least a 10-percentage-point advantage over every other configuration.
- A 95% confidence interval for each relevant performance margin entirely above zero.

These thresholds are provisional until the feasibility audit establishes that the task and matching design make them meaningful. Do not change them after inspecting confirmatory results.

### 9. Failure conditions and stopping rules

Stop and report failure if:

- Equal nominal input cannot produce adequately matched conditions.
- Aggregate or peak-memory controls solve the task.
- The five-cell observation discards the relevant information.
- Transport provides no identifiable incremental information.
- Shuffled transport performs similarly to correctly paired transport.
- Performance depends on a layout artefact or data leakage.
- Reproducibility is inadequate.

Do not respond to failure by repeatedly adjusting source separation, timing, substrate coefficients, feature selection or classifier settings until a positive result appears.

A failed feasibility gate is a valid scientific outcome.

If the proposed task is infeasible, explain precisely which assumption failed and what that means for the original hypothesis.

### 10. Deliverables

Create a new, isolated experiment directory. Do not overwrite existing research outputs.

Produce:

1. `FEASIBILITY_REPORT.md`
   - Objective.
   - Implementation inspection.
   - Exact experimental construction.
   - Matching results.
   - Observation sufficiency analysis.
   - Classifier feasibility results.
   - Confound analysis.
   - Explicit pass/fail decision.

2. `experiment_config.json`
   - All parameters.
   - Source geometry.
   - Timing.
   - Initial-state specification.
   - Seed schedule.
   - Matching tolerances.
   - Classifier configuration.

3. Machine-readable raw results.
   - One record per generated patch.
   - One record per matched pair.
   - Full field summaries.
   - Observation vectors.
   - Source layouts.
   - Seeds and configuration identifiers.

4. `reproducibility_manifest.json`
   - Code revision.
   - File hashes.
   - Runtime and dependency versions.
   - Commands used.
   - Seed information.
   - Output inventory.

5. A concise decision:
   - `PASS_FEASIBILITY`
   - `FAIL_MATCHING`
   - `FAIL_OBSERVATION`
   - `FAIL_INFORMATION_SIGNAL`
   - `FAIL_TRANSPORT_SPECIFICITY`
   - `INCONCLUSIVE`

### 11. Final reporting requirements

Separate:

- Directly observed results.
- Results calculated from recorded data.
- Interpretations.
- Unresolved assumptions.

Do not claim that a learned agent benefits from the substrate.

Do not claim that the substrate supports useful multi-agent coordination.

Do not claim that the experiment demonstrates natural source recognition.

The only question this stage is authorised to answer is:

**Can the one-source versus two-source task be constructed as a properly matched, reproducible receiver-information test in the actual UTD-MARL substrate, and is there preliminary evidence that transport contributes identifiable information to the receiver's observation?**

Stop after delivering the feasibility report. Await explicit approval before collecting the full confirmatory dataset or beginning any PPO experiment.

### Final decision

**FAIL_MATCHING**
