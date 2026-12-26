# UTD Substrate Integrity Investigation — Stage 5 Full-Trajectory Forensic Audit

**Generated:** 2026-12-25 (UTC)  
**Investigation directory:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5_pilot_v2/utd_substrate_integrity_investigation/`  
**Scope:** Read-only forensic reconstruction and integrity audit of the 13 UTD substrate state variables and Stage 5 trajectories.  
**Gate status (preserved, not re-adjudicated):** **Stage 5 Gate C remains NOT PASSED.** This report does not declare Stage 5 success or failure and does not modify policy, reward, training, datasets, snapshots, Minecraft, or repository history.

---

## 0. Read-only integrity declaration

All work was performed strictly read-only with respect to protected evidence and source. No retraining, Minecraft run, dataset regeneration, overwrite of existing evidence, Git branch/commit/repository change, or Dropbox change was performed. All replay and analysis were deterministic; scratch/cache lived under `/tmp/opencode`. Replay was executed with `PYTHONDONTWRITEBYTECODE=1`, single-thread Numba/OpenMP/BLAS environment variables, and `NUMBA_CACHE_DIR=/tmp/opencode/numba_cache`.

Before-work protected snapshot: **5,964 files** under the research root (`UTD_MARL_RESEARCH_RESUMPTION`), excluding only the new investigation directory, `__pycache__`, and `*.pyc`.

- **Git before and after:** branch `defect-correction-baseline`; HEAD `7042bcdf4c9e490ac86000a6863cc9737349d78e`; porcelain-v1 status 33 lines in both snapshots; byte-for-byte match of status list.
- **Protected files:** 5,964 before, 5,964 after; **0 changed, 0 missing, 0 added**; all protected SHA-256 hashes unchanged. See `protected_before_snapshot.json`, `protected_after_snapshot.json`, and `protected_after_comparison.json`.
- **Output isolation:** every investigation artifact, script, and evidence JSON was written inside the new output directory. `integrity_manifest.json` records hashes of all investigation files except itself (self-hash cannot be embedded without changing the file) and states this exception explicitly.

This governance evidence is part of the final validation recorded in `integrity_manifest.json`.

---

## 1. Executive answer

1. **Substrate state equations are internally faithful and numerically reproduced.** A pure-Python one-step reconstruction of all 13 frozen state equations matched the executed accelerated backend on every target step in all 1,392 episodes with maximum absolute residual **1.1102230246251565e-16**; extra selected cells (1,501,992 reconstructed) had maximum residual **2.220446049250313e-16**; **0 impossible reconstructions** and **0 non-finite values**. Target \(A,M,D,B,S\) and all six auxiliary/timer fields were checked. The frozen scalar reference `java_faithful_substrate.Grid` and `accelerated_backend.AccelGrid` were bit-exact in parity tests (including impulse max absolute difference 0), and serial vs parallel execution was bit-equal.
2. **No substrate-state implementation discrepancy or substrate numerical/coupling defect was demonstrated.** The 13 state updates match the frozen equations and the executed backend to machine precision. Exact-zero values in the observed dynamics are legitimate zero states/events, not missing values.
3. **Three functional qualifications limit an unqualified "supported" label:**
   - **Memory (M) observability:** state dynamics are exact, but the frozen observation pipeline (float32 cast before the log transform) maps **52.98%** of non-zero full-grid memory values to exact zero globally (50.5%–57.0% by run/condition: 12.78% from float32 cast plus 40.20% additional log-transform cancellation). This is an observation-path numerical concealment, not a defect in the memory state update. It is relevant only where grid blocks are actually exposed; it is not a substitute for PRIVILEGED target-usability information.
   - **Depth/stability gating:** field depth `fieldDepth` is exact and non-zero, but its maximum never reaches `stable_D_min = 0.05` (grid maximum across episodes 0.013784; target maximum 0.00441832). Consequently `stabilityTimerSeconds` is exactly zero at every cell-step in all 1,392 episodes, the stability gate never opens, and `structuralResistance`'s organization-build term never activates. This is an unreached threshold/unexercised branch, not a reconstructed equation mismatch.
   - **Stability timer and structural build:** because the branch never occurs, the active increment/qualification behavior of `stabilityTimerSeconds` and the organization-build path of `structuralResistance` cannot be functionally validated from this corpus. The observed zero timer values are certain; the increment branch is unexercised.
4. **All reconstructed target HARVEST activity in the existing corpus occurred while the target was unusable.** Across 1,392 episodes there were **3,806 target HARVEST steps** (all target-impulse steps), in **28 episodes** with receiver HARVEST at target. Every one had logged post-step `target_usable = False`; **0** target HARVEST steps occurred while target-usable. In recovery data, both logged pre-step and post-step usability were unusable for all 794 target HARVEST steps. This is a substrate/timing observation that must be separated from prior policy and reward findings (§11).
5. **Final per-variable classifications are qualified and listed in §10.** Nine variables are `SUBSTRATE_INTEGRITY_SUPPORTED`; memory, fieldDepth, and structuralResistance are `SUBSTRATE_CONDITIONALLY_FUNCTIONAL`; stabilityTimerSeconds is `INSUFFICIENT_EVIDENCE`. No variable is classified as `SUBSTRATE_IMPLEMENTATION_DISCREPANCY` or `SUBSTRATE_NUMERICAL_OR_COUPLING_DEFECT` at the substrate-state-equation level. Observation concealment of memory is recorded separately as a preprocessing/numerical observability issue.

---

## 2. Evidence base and reconstruction method

### 2.1 Corpus inventory (all existing raw Stage 5 trajectory sets; no pooling of seeds for inference)

| Run group | Episodes | Role/evidence tier |
|---|---:|---|
| `original_stage5_eval` | 1,024 | Original Stage 5 evaluation trajectories |
| `corrective_pilot_final_pilot3_validation` | 144 | Corrective pilot final-pilot3 validation |
| `recovery_incentive_isolation` | 48 | Recovery-incentive isolation diagnostic evaluation |
| `exploratory_48ep` | 24 | Exploratory pilot evaluation root |
| `exploratory_48ep_v2` | 24 | Exploratory pilot evaluation root |
| `exploratory_learning` | 32 | Exploratory evaluation root |
| `exploratory_shaping` | 32 | Exploratory evaluation root |
| `exploratory_shaping_c01` | 32 | Exploratory evaluation root |
| `exploratory_shaping_strength_c0.1` | 8 | Exploratory evaluation root |
| `exploratory_shaping_strength_c0.25` | 8 | Exploratory evaluation root |
| `exploratory_shaping_strength_c0.5` | 8 | Exploratory evaluation root |
| `exploratory_shaping_strength_c1.0` | 8 | Exploratory evaluation root |
| **Total** | **1,392** | **1,113,600 post-action steps (800 per episode)** |

`run_group` and `evidence_tier` were kept separate in every record; seeds were never pooled into an inferential unit. Every per-episode row is present in the JSON deliverables. Aggregate ranges in this report are **descriptive envelopes of episode-level metrics**, not seed-pooled statistical tests.

### 2.2 Timeline, snapshots, actions, and replay policy

- Snapshot timeline is `post-dwell t=0 (global step 400 post-dwell) + 800 post-action steps (global 401..1200)`. The snapshot is the restored post-dwell `grid_state`, not a fresh default-initialized grid.
- A total of 110 replay tasks produced 1,392 episode records. Output `episode_audit_records.jsonl.gz` SHA-256: `12df2e960fbb88f336cabd85df9804334b677d8656ee8d791e32ee0cdcf6281a` (matches metadata; 6,993,470 bytes; 1,392 unique episode keys).
- Frozen snapshot SHA-256 values recorded by replay: `results/stage5_snapshots_d3.npz` and `results/stage5_snapshots_d6.npz` both `8f9d663f787aca45e0163fb45076aabeab514dae53dfb4fb5e0cc84af8583755`; `results/stage5_pilot_v2/validation_snapshots_d6.npz` `915408a2ef111578bca8c4a28c7ce07f1f4d52a8d08330f80769dd50adc88b80`.
- Logged receiver actions, movement/collision rules, sender schedule, HARVEST yield **0.1**, impulse **0.12**, extent block **1 per HARVEST**, and resource regeneration were used deterministically from frozen snapshots and logs. The executed harvest yield was verified as 0.1 (not a nominal 10.0), and impulse magnitude 0.12. The full raw-grid state was not logged in most files, so the reconstruction is explicitly a **deterministic replay** from snapshot + logged actions, not an assertion that every state field was directly logged.
- One-step equation reconstruction did not add or fit coefficients. It used fixed `JParams` defaults and re-expressed the executed frozen `AccelGrid._cell_step` operation order in scalar Python (`reconstruct_substrate.py`).
- Logged vs reconstructed distinction: raw target \(A,M,D,B,S\), target resource, positions, actions, usability, rewards, and observation inputs where present are logged; full-grid fields, timers, exposures, burst EMA, extent, and sender actions (where absent) are reconstructed. Missing fields are noted as missing/not applicable and are never imputed as zero.

### 2.3 Source files inspected (not modified)

- Frozen reference: `UTD_STAGE_C_CALIBRATION/scripts/java_faithful_substrate.py`.
- Executed backend: `accelerated_backend/accelerated_substrate.py`.
- Stage 5 env/wrapper/preprocessing: `multi_agent/ma_env.py`, `multi_agent/comprehensive_resolution/stage5/env_wrapper.py`, `stage5_pilot_v2/env_v2.py`, `stage5_pilot_v2/receiver_v2.py`, `preflight/scalar_observation_wrapper.py`.
- Prior policy/recovery evidence (read only, preserved): `results/stage5_pilot_v2/recovery_incentive_isolation/RECOVERY_INCENTIVE_ISOLATION_REPORT.md`, `results/stage5_pilot_v2/target_state_action_investigation/`, and `STAGE5_PILOT3_TRAJECTORY_FORENSIC_DIAGNOSIS.md`.

---

## 3. Implemented substrate inventory (what the executed code actually does)

### 3.1 State fields, storage, precision, and update order

Field order 0..12 in `AccelGrid`: `activation`, `memory`, `transport`, `fieldDepth`, `baseline`, `externalInput`, `structuralResistance`, `memoryTimerSeconds`, `stabilityTimerSeconds`, `burstEwma`, `activationExposure`, `flowExposure`, `extentE`.

- **Substrate storage/dtype:** contiguous **float64** state array `(13, W, H)` in the accelerated backend and float64 in the frozen reference. Snapshots are float64. Raw observation inputs are float32; raw target log arrays (`target_A/M/D/B/S`, `target_resource`) are float32 and introduce logging quantization only. Replay and one-step reconstruction execute in float64.
- **Grid:** 32×32 = 1,024 cells (1,024 cells × 800 steps = 819,200 grid cell-steps per episode). Integration uses double buffers (`src` read, `dst` written), so all cells use the same pre-step state; there is no in-cell/Gauss-Seidel feedback within a step.
- **Step order in `ma_env.step`:** (1) simultaneous movement with collision stay-put; (2) HARVEST at post-movement cell depletes resource by `min(0.1, resource)`, accumulates impulse `0.12` per HARVEST and extent block `1` per HARVEST; (3) capture pre-step target state; (4) synchronous substrate integration of all cells; (5) resource regeneration `resource = min(100, resource + 0.02/(1+A+D))` using post-step substrate; (6) reward records and step increment.
- **Dependence on actions/environment:** substrate is deterministic given pre-step state and HARVEST impulses/extent. The only action-driven substrate inputs are HARVEST impulses and extent blocks at harvested cells. Movement/collision changes the cell at which a HARVEST lands. The sender follows the logged/scripted schedule; the receiver action is logged. Resource itself does **not** feed back into the 13 substrate equations; it is affected by HARVEST and post-step \(A+D\), and feeds reward/regeneration.
- **Activation/decay/gating thresholds:** memory threshold 0.012, memory qualification 10.0 s, ramp 5.0 s; stability qualification uses the updated burst EMA; stability qualification 120 s, ramp 180 s; stable A range 0.08..1.0, stable M min 0.03, stable D min 0.05, burst rate threshold 0.04; impulse threshold 0.06; dispatch/qualification uses \(dt = 0.25\) s for timers/EMAs.
- **Clipping:** \(A,M,D,B \in [0,4]\); \(S \in [0,1]\); transport post-state `max(0, incoming)` (no upper clamp); externalInput equals nonnegative impulse sum (no decay); timers reset/increment with no explicit upper clamp; burst/activation exposure/flow exposure are nonnegative (`Ctx` `max(0,·)`, no upper clamp); extent \(E\) capped at 1 by construction/`clamp01`.

### 3.2 Exact equations and parameterization

Let \(A,M,D,B,S,E_j\) be pre-step values and let `ext = impulse`, `extent_delta = extent blocks` at the cell. Neighbor Laplacians/gradients are computed over the four cardinal neighbors `(0,-1),(0,1),(-1,0),(1,0)` with fixed order; `actLap = mean(neighbor A) - A`, `actGrad = max|neighbor A - A|`, etc. `actCurv = -actLap`, `memCurv = -memLap`. All reported residuals are for one step from the reconstructed pre-state.

| Field | Executed update (post-step clamp in brackets) | Initialization/conditions and coupling |
|---|---|---|
| **activation A** (0) | `effective_external = ext*(1 - 0.60*S)`; `susc = 0.15 + 0.35*M/(1+M) + 0.20*D/(1+D) + 0.20*B/(1+B) + 0.05*aspect_gate` (aspect hard-coded 0 in Grid.integrate); `input_drive = effective_external*susc`; `transport_drive = incoming + 0.35*(0.20*actLap)`; `response_gain = 0.70 + 0.20*M/(1+M) + 0.15*D/(1+D)`; `dissipation = (0.015 + 0.025*M/(1+M) + 0.020*D/(1+D))*A + 0.04*A^2`; `dA = response_gain*input_drive + 0.75*transport_drive - dissipation`; **[0,4]**. | Snapshot post-dwell target `A=0.3837043046247245`; grid initial min 1.1991e-14, max 0.383704, mean 0.00140733. Coupled to ext, S (attenuation), M/D/B (susceptibility/response), incoming transport, local spatial Laplacian, and dissipation. No exact zeros in post-state; impulse response positive. |
| **memory M** (1) | `F(A,D)= 0 if A<=0.012 else 0.02*((A-0.012)/(1+(A-0.012)))*(1+0.8*min(1,D/(1+D)))`; `peak = max(0,-actLap)/(0.1+abs(actLap))`; `formation = F(A,D)*(0.30+0.70*peak)*memory_gate`; `saturation = (1 - M/2)*formation`; `forgetting = -0.4*(0.0002/(1+0.8*max(0,D)))*M*(2+3*(1-min(1,max(0,A))))*(0.3+0.7*(1-(M/2)^2))`; `anti_diffusion = -0.15*0.02*(A/(1+A))*memLap`; `diffusion = 0.25*0.002*memLap`; `dM = saturation + forgetting + anti_diffusion + diffusion`; **[0,4]**. `memory_gate = 0` if `memoryTimer < 10`, else `min(1,(memoryTimer-10)/5)`. | Snapshot target `M=0.9142177873787605`; grid initial max 0.914218, min 3.3794e-71, mean 0.00163847. Formation requires `A>0.012` and qualified timer; memory feeds A susceptibility/response/dissipation, transport modifier, depth and baseline. No exact zeros post-step; tiny nonzero values are not missing. |
| **transport T** (2) | For neighbors within radius: `incoming = sum_flux * 0.08 * (1 - A/(1+A)) * (1 + 0.20*D/(0.1+D))`; `post T = max(0, incoming)`; `transport_drive` contributes `0.75*incoming` to `dA`. Flux uses `conductance*(nA-A)` where `k_ij = neighbor_stim*weight*gradient_boost*sym`, `k_ji = local_stim*weight*gradient_boost*sym`, `conductance=(k_ij+k_ji)/2`, `weight=exp(-distance/1.0)`, `neighbor_stim=(nA/(1+nA))*(1+2*nM/(nM+0.1))`, `local_stim` analogous, `gradient_boost=1+0.12*(|nD-D|*0.5)`, and symmetric `sym` is the mean of the state-compatibility modifier; modifier uses `state = A+0.35M+0.20D+0.15B`, sigmoid energies, `1+0.20*tanh(neighbor_state-local_state)`, depth feedback `D/(D+0.1)`, and clamp `[0.10,1.20]`. With default `v3FieldDepthRadius=0`, radius is 1 and only cardinal neighbors (distance 1; diagonal sqrt(2)>1) enter. | Snapshot target `T=0`; grid initial max 0.00164253, mean 7.8181e-6. Post transport is overwritten each step (no carry-over). Transport is coupled to A, M, D, B and spatial gradients; positive flux occurred in every episode and every target-impulse response was non-zero. |
| **fieldDepth D** (3) | `organization = _field_organization(actLap,actGrad,depGrad,incoming)` (weighted coherence/efficiency/alignment/agreement/smoothness, clamp [0,1]); `erosion = _field_erosion(actLap,actGrad,-actLap,memLap,memGrad,-memLap)`; `dynamic_dmax = 2 + D_memory/(1+D_memory)`; `growth = max(0,1-D/dynamic_dmax)`; `a_exp_sat=Aexp/(1+Aexp)`; `flow_sat=(flow/(flow+0.002))/(1+flow/(flow+0.002))`; `ledger = 0.00020*a_exp_sat + 0.00005*M/(1+M) + 0.00010*flow_sat + 0.00008*0 + 0.00015*E + 0.0020*organization*A/(1+A) + 0.00005*(regional_b/(1+regional_b))*(0.2*A/(1+A)+0.8*M/(1+M))`; `decay = (2e-5+1e-4)*D + 0.03*erosion*(D/(0.25+D))`; `diffusion = 2e-4*depLap`; `dD = ledger*growth - decay + diffusion`; **[0,4]**. `regional_b` is the 3×3 Moore radius-1 average of persistent contribution `0.4*M/(1+M)+0.4*D/(1+D)+0.2*max(0,0.5-S)*2`. | Snapshot target `D=0.0038760111223998784`; grid initial min 4.5618e-16, max 0.00879641. D feeds A susceptibility/response, transport modifier, memory retention, baseline, structural organization, and depth ledger. Observed maximum 0.013784 grid / 0.00441832 target; never reaches stable threshold 0.05. |
| **baseline B** (4) | `local_drive = 0.02*(0.25*A/(1+A) + 0.45*M/(1+M) + 0.30*D/(1+D))`; `regional_pull = (regional_b - B)*0.002`; `decay = -0.0005*B - 0.01*B`; `dB = local_drive + regional_pull + decay`; **[0,4]**. | Snapshot target `B=0.40681369417891944`; grid initial min 1.2217e-15, max 0.406814. B feeds A susceptibility and transport modifier; regional pull uses the same 3×3 persistent neighborhood. Non-zero all steps; no clamps. |
| **externalInput** (5) | `post externalInput = external` (accumulated HARVEST impulse at cell; 0.12 per HARVEST, nonnegative); no decay, no explicit upper clamp. | Snapshot target `externalInput=0.12`; grid initial non-zero only at target (mean 0.0001171875 = 0.12/1024). Event-driven input field; exact zero where no HARVEST. |
| **structuralResistance S** (6) | `organization_S = min(M/(1+M), D/(1+D))`; `impulse_excess = max(0,ext-0.06)`; `impulse_loss = 12*impulse_excess^2`; `burst_excess = max(0,burst-0.04)`; `rate_loss = 1.5*burst_excess^2`; `organization_build = 0.0015*organization_S*stability_gate*coherence_gate*(1-S)`; `recenter = -(S-0.5)*(1/86400)`; `dS = organization_build + recenter - impulse_loss - rate_loss`; **[0,1]**. `stability_gate=0` if stabilityTimer<120 else min(1,(stabilityTimer-120)/180); `coherence_gate=1/(1+disorder)`. | Snapshot target `S=0` (post-dwell target had been repeatedly harvested); grid initial min 0, max 0.5, mean 0.49951171875. S attenuates external input by `1-0.60*S` and contributes to depth's regional baseline. Target max 0.00449248; grid max 0.5. Organization-build branch never positive because stability gate never opens. |
| **memoryTimerSeconds** (7) | `timer = timer + 0.25 if preA >= 0.012 else 0.0`; no clamp. `memory_gate` is ramp from 0 at 10 s to 1 at 15 s. | Snapshot target `99.5`; grid initial max 99.5, mean 1.45361. Timer can reset to 0 on low A; 1,389/1,392 episodes have at least one reset. Non-zero and gate-qualified in every episode. |
| **stabilityTimerSeconds** (8) | `timer = timer + 0.25 if stable else 0.0`, where `stable = (preA in [0.08,1.0]) and (preM >= 0.03) and (preD >= 0.05) and (updated burstEwma < 0.04)`; no clamp. `stability_gate` ramp 0 at 120 s to 1 at 300 s. | Snapshot target `0`; observed min=max=0 at every cell-step in every episode. A, M, burst conditions occur, but D condition never occurs; timer and gate never activate. |
| **burstEwma** (9) | `alpha = min(1, dt/5.0)=0.05`; `burst = burst + (impulse - burst)*alpha`; nonnegative (`Ctx` max(0)). | Snapshot target `0.12`; grid initial max 0.12, mean 0.0001171875. Decays after input stops; returns near zero on unharvested cells. Feeds S rate loss and stability predicate. Target burst never exact zero but can be negligible. |
| **activationExposure** (10) | `alpha = min(1, dt/30)=1/120`; `Aexp = Aexp + (preA - Aexp)*alpha`; nonnegative. | Snapshot target `0.3283946640037285`; grid initial max 0.328395, mean 0.00115746. Target post min 4.972e-4, max 0.441523, non-zero all steps. Feeds depth ledger saturation term. |
| **flowExposure** (11) | `alpha = min(1, dt/20)=0.0125`; `flow = flow + (abs_throughput - flow)*alpha`; `abs_throughput` is computed from pre-step flux magnitude × 0.08 × depth modulation; nonnegative. | Snapshot target `0.007348684869256324`; grid initial min 8.9321e-31, max 0.00734868, mean 1.7039e-5. Target post min 3.449e-7, max 0.0127342, non-zero in every episode. |
| **extentE** (12) | `delta = max(0, extent_delta)`; if `delta>0`, `E = 1 - (1-E)*exp(-delta/10000)` then capped at 1; otherwise retains E; clamp [0,1]. One HARVEST contributes 1 extent block. | Snapshot target `0.03921056084767649`; grid initial min 0, max 0.0392106, mean 3.8292e-5. Monotone nondecreasing; target max 0.112547; feeds depth ledger only. |

**Frozen/default parameter values used without refitting:** `v2TransportGain=0.08`, `v2MemoryInfluence=2.0`, `v2MemoryEffectK=0.1`, `v3DepthTransportGain=0.20`, `v3DistanceDecay=1.0`, `v3FieldDepthRadius=0.0`, `v3FieldDepthEffectK=0.1`, `v3DepthGradientGain=0.12`; memory gains/maximum/threshold/decay/qualification/ramp `0.02/2.0/0.012/0.0002/10/5`; depth maximum/capacity/erosion/decay/diffusion/self-damping `2.0/1.0/0.03/2e-5/2e-4/1e-4`; clamp max `4.0`; S resistance `rho=0.60`, neutral `0.5`, build `0.0015`, impulse gain/threshold `12/0.06`, burst gain/threshold/EMA tau `1.5/0.04/5`, stability qualify/ramp `120/180`, stable A `0.08..1.0`, stable M min `0.03`, stable D min `0.05`; `dt=0.25`, activation-exposure tau 30, flow-exposure tau 20; depth ledger gains `2e-4,5e-5,1e-4,2e-3,5e-5,8e-5,1.5e-4` for activation/memory/flow/organization/baseline/aspect/extent; `extentK=10000`, baseline local gain `.02` with weights `.25/.45/.30`, regional pull `.002`, baseline self-damping `.01`, relaxation `.0005`, region radius `1`; `sRecenterRate=1/(6*3600/0.25)=1/86400`; `substrateEcologicalStructuralResistanceEnabled=False` (the standalone AWE-3 enable flag is not used to bypass S in the executed equations). Aspect exposure is hard-coded to 0 in `Grid.integrate`, so aspect terms are zero in this corpus.

---

## 4. Stage 5 trajectory audit for each substrate variable

All values below are post-action post-state statistics over `steps 1..800`; insertions are target HARVEST impulses. Complete per-run/condition/seed/config/distance/episode records (including initial grid stats, min/max/mean/SD, exact-zero fraction, below-threshold/negligible fraction, zero transitions, zero/non-zero run durations, perturbation responses, recovery/decay, activation satisfaction) are in `variable_dynamics_summary.json`. Target impulse response exists in **28 episodes** (the episodes with target HARVEST activity); no target-impulse episode had zero activation response.

| Variable | Target initial | Target post min..max | Target mean min..max | Grid max min..max | Target exact-zero frac | Grid exact-zero frac | Grid negligible (<1e-12) frac | Target impulse mean abs delta max (n=28) | Boundary hits target/grid max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| activation | 0.383704 | 1.873e-08 .. 0.444683 | 0.007714 .. 0.424120 | 0.383704 .. 0.454288 | 0 / 0 | 0 / 0 | 0.002715 .. 0.041383 | 0.036225 | 0 / 0 |
| memory | 0.914218 | 0.518295 .. 1.95742 | 0.714013 .. 1.55541 | 0.930366 .. 1.95742 | 0 / 0 | 0 / 0 | 0.678163 .. 0.843496 | 0.001598 | 0 / 0 |
| transport | 0 | 0 .. 0.00232298 | 0 .. 0.00177784 | 0.00164478 .. 0.00233268 | 0.02375 .. 1 | 0.000977 .. 0.116 | 0.654562 .. 0.905326 | 2.197e-04 | n/a / n/a |
| fieldDepth | 0.00387601 | 4.456e-04 .. 0.00441832 | 7.845e-04 .. 0.00423054 | 0.00902616 .. 0.013784 | 0 / 0 | 0 / 0 | 0.011003 .. 0.070051 | 6.773e-05 | 0 / 0 |
| baseline | 0.406814 | 0.266598 .. 0.617963 | 0.326165 .. 0.551449 | 0.411079 .. 0.617963 | 0 / 0 | 0 / 0 | 0.007649 .. 0.059421 | 6.395e-04 | 0 / 0 |
| externalInput | 0.12 | 0 .. 0.12 | 0 .. 0.1191 | 0.12 .. 0.12 | 0.0075 .. 1 | 0.999023 .. 1 | 0.999023 .. 1 | 0.12 | n/a / n/a |
| structuralResistance | 0 | 0 .. 0.00449248 | 0 .. 0.00219564 | 0.5 .. 0.5 | 0.025 .. 1 | 2.441e-05 .. 0.001122 | 2.441e-05 .. 0.001122 | 0.001363 | 1 / 0.001122 |
| memoryTimerSeconds | 99.5 | 0 .. 299.5 | 10.6641 .. 199.625 | 119 .. 299.5 | 0 .. 0.9025 | 0.979492 .. 0.998376 | 0.979492 .. 0.998376 | 0.25 | n/a / n/a |
| stabilityTimerSeconds | 0 | 0 .. 0 | 0 .. 0 | 0 .. 0 | 1 / 1 | 1 / 1 | 1 / 1 | 0 | n/a / n/a |
| burstEwma | 0.12 | 1.812e-19 .. 0.12 | 0.00285 .. 0.1191 | 0.12 .. 0.12 | 0 / 0 | 0.951299 .. 0.999023 | 0.960474 .. 0.999393 | 6.000e-03 | n/a / n/a |
| activationExposure | 0.328395 | 4.972e-04 .. 0.441523 | 0.056969 .. 0.407216 | 0.329016 .. 0.442308 | 0 / 0 | 0 / 0 | 0.005917 .. 0.051661 | 1.886e-03 | n/a / n/a |
| flowExposure | 0.00734868 | 3.449e-07 .. 0.0127342 | 7.934e-04 .. 0.010887 | 0.00736629 .. 0.0127342 | 0 / 0 | 0 / 0 | 0.461294 .. 0.784663 | 5.654e-05 | n/a / n/a |
| extentE | 0.0392106 | 0.0392106 .. 0.112547 | 0.0392106 .. 0.0761313 | 0.0392106 .. 0.112547 | 0 / 0 | 0.951299 .. 0.999023 | 0.951299 .. 0.999023 | 9.607e-05 | n/a / n/a |

`n/a` for boundary hits means no clamp-boundary metadata applies / zero was not flagged; no non-finite values were found in any field. Exact zero and negligible (<1e-12) are kept distinct throughout: for example memory has large negligible-but-nonzero fractions (67.8%–84.3% of grid values) and zero exact zeros, while transport has genuine exact zeros in 2.4%–100% of target steps depending on episode (no-flux episodes), and stabilityTimer is exactly zero everywhere. Boundary-hits flags reflect legitimate bound occupancy (for example S/event/timer zeros and extent/transport zero), not solver overshoot; there were no demonstrated unstable excursions.

Selected variable-level findings (per-episode records retain every seed/condition):

- **A:** Non-zero at every target and grid post-step; grid minima drop to ~6e-19 in isolated cells but target min across steps is 1.873e-8, no exact zeros. Target impulses always yield positive \(A\) delta (up to 0.036225 mean absolute; no `target_impulse_with_zero_A_delta` episode). Decay/recovery follows local dissipation when input stops.
- **M:** Non-zero everywhere post-step, target range 0.5183..1.9574; zero exact zeros; no clamp. Grid has very small non-zero tails. Observation concealment is a separate preprocessing issue (§8.3), not a state-update failure.
- **Transport:** Small-magnitude flux field; grid max 0.002333; target is exactly zero in no-flux episodes/steps, not missing. Every episode has some positive transport at some cell-step; zero transitions on target occur in episodes with intermittent flux (up to 4), and exact zeros are legitimate `max(0,incoming)` states.
- **D:** Non-zero everywhere, but tiny; target max 0.00441832 and grid max 0.013784. Observed D never approaches `stable_D_min=0.05`, explaining the fully absent stability timer/gate branch.
- **B:** Non-zero everywhere post-step; target 0.2666..0.6180; no clamps; responds to local/regional drives with small impulse response (mean abs delta up to 6.395e-4).
- **externalInput:** Exactly 0.12 at a cell on each HARVEST event (accumulated if multiple agents/cells same step), zero otherwise; grid exact-zero fraction 99.90%–100%; target varies from 0% to 100% zero depending on episode. Its zero transitions are expected event dynamics.
- **S:** Snapshot target starts at 0 (post-dwell repeated target HARVEST), grid starts mostly at 0.5; target never exceeds 0.00449248; grid clamps at 0/0.5 region and can be at lower/upper effects; impulse losses/recenter dominate observed nonzero periods. Target S often exact zero (up to 100% of steps); this is real state, not missing data.
- **memoryTimerSeconds:** Target begins qualified at 99.5 s; can reset on low \(A\), with post values 0..299.5; gate reaches positive and full ramp in every episode. No clamp.
- **stabilityTimerSeconds:** Exact zero everywhere; no increment branch observed. This is not an imputed value: the reconstructed timer is zero because the stable predicate is false at every cell-step (D condition fails).
- **burstEwma:** Target starts at 0.12 and decays under EMA (to ~1.8e-19 on target after long absence, never exact zero on target due float arithmetic; exact zeros on unharvested grid cells). Responds to impulse with max mean abs delta 0.006; feeds rate_loss when >0.04.
- **activationExposure / flowExposure:** Always non-zero on target; grid values can be negligible (<1e-12) but exact zero not observed; EMA decays/rises smoothly. Flow exposure responds indirectly via flux even where target transport is zero in a given step.
- **extentE:** Snapshot target 0.0392106; monotone increases only at HARVEST extent cells to max 0.112547; grid exact-zero fraction 95.1%–99.9% because most cells never harvested. No clamp issues (stays well below 1).

---

## 5. Activation-condition and mechanism audit

`activation_condition_audit.json` contains exact predicates, per-episode occurrence, first occurrence (step/cell), response magnitude, expected/actual response, discrepancy, and explicit missing/not-occurred markers. Conditions with `reconstructed_condition_cell_steps == 0` are recorded as **MISSING/NOT OCCURRED**, never as zero response.

### 5.1 Event occurrence across all 1,392 episodes

| Exact condition | Episodes with ≥1 occurrence | Total cell-steps | First-step range across episodes |
|---|---:|---:|---:|
| `external_input_positive` | 1,148 | 643,857 | 1..714 |
| `preA_ge_memoryFormationThreshold` (\(A \ge 0.012\)) | 1,392 | 11,866,600 | 1..1 |
| `post_memoryTimer_ge_10` | 1,392 | 10,390,306 | 1..1 |
| `post_memoryTimer_gt_10_gate_positive` | 1,392 | 10,356,611 | 1..1 |
| `post_memoryTimer_ge_15_gate_full` | 1,392 | 9,764,235 | 1..1 |
| `memory_timer_reset` | 1,389 | 57,634 | 9..53 |
| `memory_formation_drive_positive` | 1,392 | 10,356,611 | 1..1 |
| `stable_A_range` | 1,392 | 1,799,746 | 1..1 |
| `stable_M_min` | 1,392 | 14,344,943 | 1..1 |
| `stable_D_min` | **0** | **0** | **missing/not occurred** |
| `stable_burst_lt_0p04` | 1,392 | 1,139,638,256 | 1..1 |
| `stability_predicate_all` | **0** | **0** | **missing/not occurred** |
| `post_stabilityTimer_ge_120` | **0** | **0** | **missing/not occurred** |
| `post_stabilityTimer_gt_120_gate_positive` | **0** | **0** | **missing/not occurred** |
| `post_stabilityTimer_ge_300_gate_full` | **0** | **0** | **missing/not occurred** |
| `structural_organization_build_positive` | **0** | **0** | **missing/not occurred** |
| `effective_external_blocked_by_S` (S>0 at external-input cells) | 1,145 | 103,747 | 1..714 |
| `burst_ewma_ge_0p04` | 1,392 | 688,144 | 1..1 |
| `transport_positive` | 1,392 | 1,111,053,568 | 1..1 |
| `extent_positive` | 1,392 | 7,301,308 | 1..1 |

The `effective_external_blocked_by_S` label denotes attenuation under `1-0.60*S`, not complete blocking. The observed S on external-input cells reaches at most 0.5 (target S is near zero; grid background near 0.5), so the minimum effective factor is **0.70**; no episode shows total external-input extinction from S. Complete blocking by S did not occur.

### 5.2 Mechanism reconstructions (expected vs actual; exact residual/discrepancy)

| Mechanism | Occurring episodes | Condition cell-steps | Max absolute discrepancy | Max equation residual | Status |
|---|---:|---:|---:|---:|---|
| `external_impulse_to_activation` | 1,148 | 643,857 | 2.7755575615628914e-17 | 0.0 | Active; exact |
| `memory_gate_qualification` | 1,392 | 1,487,869 | 1.1145598333150986e-16 | 2.220446049250313e-16 | Active; exact to machine precision |
| `memory_formation_drive` | 1,392 | 1,485,529 | 1.1145598333150986e-16 | 2.220446049250313e-16 | Active; exact to machine precision |
| `depth_ledger_drive` | 1,392 | 2,615,592 | 8.673617379884035e-19 | 0.0 | Active; exact |
| `baseline_local_drive` | 1,392 | 2,615,592 | 5.551115123125783e-17 | 0.0 | Active; exact |
| `stability_gate_qualification` | **0** | **0** | n/a | n/a | **MISSING/NOT OCCURRED** |
| `stability_structural_build` | **0** | **0** | n/a | n/a | **MISSING/NOT OCCURRED** |

Example measured response magnitudes (per-episode range): impulse-to-A expected/actual derivative means 2.7526e-4..0.0224125; memory-formation actual delta mean -6.22e-5..0.001201 (signed net field change can be negative because other memory terms act simultaneously); depth ledger expected derivative mean -5.35e-6..5.44e-5; baseline local derivative mean -1.438e-4..3.412e-4. Details including first occurrences, cell coordinates, expected/actual magnitudes, and per-episode discrepancies are in the JSON.

### 5.3 Missing-data statement

Raw files vary in logged fields: original Stage 5 logs target A/M/D/B/S/resource/usable/harvest, actions, positions, rewards, and observation inputs, but not full-grid substrate, timers, exposures, or normalized observations; corrective/final and exploratory logs omit D/B/S or sender positions in some roots; recovery logs pre/post target A/M/D/B/S, pre/post positions, sender actions, usability pre/post, action probabilities/logits, and observation-processed fields. These gaps are enumerated per run group in `activation_condition_audit.json` and `numerical_integrity_audit.json`. Reconstructed trajectories fill analysis only from deterministic replay; they are labelled reconstructed, not logged. Nothing missing was inferred from field names or set to zero.

---

## 6. Coupling, propagation, activation ordering, and blocking

`coupling_propagation_audit.json` records the coupling map and per-episode perturbations for all fields.

- **Simultaneous vs sequential:** all grid cells are updated synchronously from the shared pre-step buffer. Within a step, movement/collision and HARVEST impulse/extent accumulation precede the substrate update; resource regeneration and reward recording follow it. Within `_cell_step`, gates/timers/EMAs/exposure and transport/regional baselines are computed from pre-step state before the new field values are written. HARVEST actions of both agents in the same step are accumulated; no within-step cell-to-cell propagation occurs.
- **Coupling map:** `externalInput -> activation` (with S attenuation and susceptibility/response dependence on A/M/D/B); `activation <-> memory` (memory formation/decay/diffusion and memory feedback into A and transport); `activation/memory/exposures/extent/baseline -> fieldDepth` (ledger, growth, decay, diffusion); `A/M/D -> baseline` (local drive plus regional persistent pull); `baseline/memory/depth/activation -> S` (organization build gated by stability timer/coherence, recenter, impulse/burst loss); `transport` (neighbor flux from A/M/D/B, feeds A); `exposures/extent` (EMAs and extent ledger, feed depth ledger); `resource coupling` (resource does not enter substrate fields directly; harvested substrate impulses/extent are the action coupling; regeneration uses post-step A+D).
- **Observed suppression/decay/blocking:** memory formation works, depth ledger works, baseline local drive works; all negative dissipation/forgetting/decay/recenter/impulse/rate losses are present in the equations and reflected in state ranges. The only never-active suppression mechanism is the stability-gated structural organization build (missing because gate is zero). S attenuation of external input is at most 30% in observed trajectories and never complete. Zero target impulse inputs (episodes with no receiver/sender impulse at target) are distinguished from nonzero input with absent response:
  - `target_impulse_with_zero_A_delta` did not occur: every target impulse produced a nonzero A response.
  - Target impulse responses had mean absolute A delta 2.7526e-4..0.036225 (28 episodes).
  - When target has zero input, target A still changes via transport/dissipation; this is input-zero evolution, not a missing response.
- **Coupled propagation examples:** target A/M impulses propagate through memory gates, depth ledger, baseline local drive, and flux. Off-target HARVEST events also create impulses/extents at their cells, so absence of target input does not imply absence of global field changes. Per-episode selected-event responses and `zero_input_vs_zero_response` flags are in the JSON; no response was silently replaced by zero where input was nonzero.
- **Stability-gating consequence:** because `stable_D_min` never occurs, the stability timer never increments, stability gate is exactly zero, structural organization build is exactly zero, and `stabilityTimerSeconds`-dependent paths remain unexercised. This is an absence-of-condition finding, not a zero-response assertion for an executed mechanism.

---

## 7. Numerical integrity, implementation parity, and observation preprocessing

All findings are in `numerical_integrity_audit.json` and `equation_reconstruction.json`.

### 7.1 Source/backend parity and one-step reconstruction

- Frozen `Grid` vs `AccelGrid`: bit-exact on C1v over 5 steps (including impulse max abs difference 0); parallel vs serial bit-equal; scalar `reconstruct_cell` vs backend across all 1,024 cells × 5 steps max abs difference **0**.
- In-memory replay one-step reconstruction across 1,392 episodes × 800 steps:
  - target reconstruction max absolute residual by field: **1.1102230246251565e-16** (all 13 fields; max across fields/episodes);
  - extra-cell reconstruction: **1,501,992 cells** reconstructed (timer/gate/ledger first occurrences, harvested cells), max absolute residual **2.220446049250313e-16**;
  - impossible reconstructions (residual >1e-12 or non-finite): **0**; non-finite values: **0**.
  - Per-episode residual summary, term decompositions, and mechanism responses are in `equation_reconstruction.json`.

### 7.2 Raw logged-field replay checks

- Target pre/post fields where logged replay exactly after float32 logging: all **1,113,600** post target A/M entries and **857,600** post B/D/S entries (in datasets that log them) matched after casting reconstruction to the logged float32 precision; recovery pre-fields **38,400** each matched exactly. Maximum residuals are float32 quantization/rounding magnitudes:
  - target A max 1.4888e-8, M max 5.9550e-8, B max 2.9759e-8, D max 2.3282e-10, S max 2.3257e-10, target_resource max 3.8147e-6; pre A/M/D/B/S max 0.
- Receiver positions, sender positions, and sender actions matched logged values in all checked steps (mismatch 0); optional position-field mismatches 0 where available. No raw logging mismatch triggered the anomaly rule.
- Observation replay verification is layout/condition aware:
  - exact all-step verification for H=1 UTD raw arms, PRIVILEGED, BLIND, SCRAMBLED block layouts, and the H=1 scalar/privileged cases where layout is defined; max error 0 where checked;
  - SCRAMBLED_RANDOM verified block multiset and positions (max error 0 in compared representation);
  - original Stage 5 H>1 history conditions with observation widths 96/160 (`A_H3`, `A_H5`, `C_H5`, `F_H5`: 512 episodes) are explicitly **not checked** at full observation width and marked `not_checked_history_observation_width_*`;
  - SCALAR conditions are marked **not applicable** to the 13-field substrate-grid observation because scalar-P observation is a separate field; no conclusion about scalar-P observation was inferred from the 13-field grid check.
- Raw logs omit `obs_processed`/normalized observations in most roots; this remains a logged-vs-reconstructed limitation and is not filled.

### 7.3 Observation preprocessing/concealment audit

The frozen pipeline casts raw observations to float32 before any preprocessing; for log preprocessing it then evaluates in float64:
`T(x) = sign(x) * log10(1 + |x|/1e-8) / 8`, rounded back to float32. For float32 \(x \le 1.110223\times10^{-24}\), `|x|/1e-8` underflows so the transform returns exact zero even though the true float64/raw-grid value was nonzero. This is distinct from float32 cast underflow.

Over all 1,392 episodes, using all non-zero full-grid values as the potential-exposure population:

| Observation-exposed field | True non-zero grid values | Lost to zero by float32 cast | Additional lost by log transform | Full-pipeline loss fraction |
|---|---:|---:|---:|---:|
| activation | 1,140,326,400 | 0 | 0 | 0% |
| memory | 1,140,326,400 | 145,722,867 (12.78%) | 458,400,032 (40.20%) | **52.98%** |
| fieldDepth | 1,140,326,400 | 0 | 0 | 0% |
| baseline | 1,140,326,400 | 0 | 0 | 0% |
| structuralResistance | 1,139,664,324 | 0 | 0 | 0% |

Per-run/condition full-pipeline memory loss ranges **50.5%–57.0%** (memory-only calculations; e.g. original A–F conditions ~50.5%–54.2%; final/exploratory/recovery ~51.7%–57.0%). The anomaly registry flags all 1,392 episodes with `memory_observation_underflow_high` because these full-grid potential loss fractions exceed 0.25.

**Important layout caveat:** these percentages are computed over **all grid values**, not only values actually exposed to the receiver by a condition. `UTD_RAW`/history UTD block conditions that carry substrate block fields under the log path can conceal memory; `SCRAMBLED` hides field identity/location, `BLIND` zeroes substrate blocks, `PRIVILEGED` uses a target-relative/position/constant layout with identity preprocessing, and `SCALAR` carries scalar-P rather than the 13-field grid. Thus the global memory loss is not directly an observed-channel loss for every condition and cannot by itself explain PRIVILEGED policy failures. It is a demonstrated numerical observability/reporting risk for the relevant block-exposed arms, not a defect in the memory state update. No preprocessing modification was made.

---

## 8. Anomaly registry and target usability timing

`anomalous_trajectory_registry.json` applies explicit rules and lists every flagged episode. Category episode counts (an episode may carry several flags):

| Anomaly category | Episodes |
|---|---:|
| `boundary_clamp_hits` | 1,392 |
| `memory_observation_underflow_high` | 1,392 |
| `stability_gate_never_opens` | 1,392 |
| `zero_transitions_nonzero` | 1,392 |
| `target_harvest_while_unusable_post` | 28 |
| `target_usable_never` | 16 |
| **Total anomaly entries** | **1,392** |

Interpretation of rules: `boundary_clamp_hits` flags legitimate bound occupancy (e.g., externalInput/timers/S/transport at zero or clamps) and has no non-finite/overflow implication; `zero_transitions_nonzero` is expected for event/timer/transport/structural fields, not a defect; `stability_gate_never_opens` is the unreached D threshold consequence; `memory_observation_underflow_high` is the full-grid potential calculation described above. No episode met the equation-residual anomaly, raw-replay mismatch, non-finite, or target-impulse-zero-response criteria.

Target usability and harvest timing were derived independently from logged raw usability/harvest fields and replay, with pre/post separation where available:

| Run group | Episodes | Episodes with target usable any step | Episodes target usable never | Total target usable steps | Total target HARVEST steps | HARVEST usable post / unusable post | HARVEST usable pre / unusable pre |
|---|---:|---:|---:|---:|---:|---:|---:|
| original_stage5_eval | 1,024 | 1,020 | 4 | 714,074 | 1,422 | 0 / 1,422 | n/a (no pre field) |
| corrective final_pilot3 validation | 144 | 141 | 3 | 100,677 | 796 | 0 / 796 | n/a (no pre field) |
| recovery_incentive_isolation | 48 | 43 | 5 | 29,391 | 794 | 0 / 794 | 0 / 794 |
| exploratory roots (all 8 roots) | 176 | 172 | 4 | 122,978 | 794 | 0 / 794 | n/a (no pre field) |
| **Total** | **1,392** | **1,376** | **16** | **967,120** | **3,806** | **0 / 3,806** | **0 / 794 (recovery only)** |

The 28 episodes with target HARVEST activity account for all 3,806 target HARVEST steps: original 23 episodes (1,422 steps across seeds/conditions: A_H3 951003=450, A_H3 951005=572, A_H5 951001=326, C_H5 951003=12, E_H1 951003=56, E_H1 951005=3, F_H5 951001=2, F_H5 951006=1), corrective final 3 episodes (796 steps; BLIND seed 952002 794 + UTD_RAW seed 952002 2), exploratory_v2 1 episode (794 steps; SCALAR seed 952001), recovery 1 episode (794 steps; PRIVILEGED_NO_RECOVERY seed 954002). For original/final, usability was logged post-step; recovery logs both pre and post, and both were unusable on every one of the 794 recovery HARVEST steps. No target HARVEST occurred in a usable-target interval in any dataset. This is a direct substrate/timing fact, not a policy-success inference.

---

## 9. Per-variable final classification (qualified)

Classification labels apply to the **13 substrate state variables** and their evidence in this corpus; they do not reclassify Stage 5 policy/reward performance and do not supersede the gate status.

| Variable | Final classification | Qualification / rationale |
|---|---|---|
| activation | **SUBSTRATE_INTEGRITY_SUPPORTED** | Equation exact to ≤1.11e-16; non-zero all 800 steps and all episodes; zero exact-zero/clamp hits; positive impulse response where impulses occur; active gating/susceptibility/transport coupling. |
| memory | **SUBSTRATE_CONDITIONALLY_FUNCTIONAL** | State equation exact and non-zero everywhere; however frozen observation pipeline conceals 50.5%–57.0% of non-zero full-grid values (float32 cast + log cancellation) where block fields are exposed. State dynamics supported; observability conditional. |
| transport | **SUBSTRATE_INTEGRITY_SUPPORTED** | Flux equation exact; positive transport on grid in every episode; impulse-coupled target responses non-zero; exact zeros are legitimate no-flux states. Small magnitude noted but no discrepancy. |
| fieldDepth | **SUBSTRATE_CONDITIONALLY_FUNCTIONAL** | Own equation exact and non-zero; but max 0.013784 grid / 0.00441832 target never reaches stable_D_min 0.05, so downstream stability-gating role is unexercised. |
| baseline | **SUBSTRATE_INTEGRITY_SUPPORTED** | Exact local/regional/decay update; non-zero all steps; impulse response and regional coupling active; no clamp/nonfinite issue. |
| externalInput | **SUBSTRATE_INTEGRITY_SUPPORTED** | Exact event input (0.12 per HARVEST, zero otherwise) and raw/reconstructed parity; exact zeros are events, not missing values. |
| structuralResistance | **SUBSTRATE_CONDITIONALLY_FUNCTIONAL** | Recenter/loss/attenuation math exact; organization_build is never exercised because stability gate never opens. Observed S target max 0.00449248; grid max 0.5. |
| memoryTimerSeconds | **SUBSTRATE_INTEGRITY_SUPPORTED** | Exact timer increments/resets; gate positive and full ramp reached in every episode; raw recovery target timers matched exactly. |
| stabilityTimerSeconds | **INSUFFICIENT_EVIDENCE** | Exact zero at every cell-step in all 1,392 episodes; stable predicate never true because stable_D_min never occurs. Observed zeros are certain, but active increment/qualification behavior is unexercised. |
| burstEwma | **SUBSTRATE_INTEGRITY_SUPPORTED** | Exact EMA with alpha 0.05; active target response/decay; no nonfinite values; zero/negligible grid tails expected from sparse HARVEST. |
| activationExposure | **SUBSTRATE_INTEGRITY_SUPPORTED** | Exact EMA with alpha 1/120; non-zero every episode; active response/decay; no clamps. |
| flowExposure | **SUBSTRATE_INTEGRITY_SUPPORTED** | Exact EMA of pre-step absolute flux; non-zero every episode; no exact zeros/clamps; degree of small negligible values noted. |
| extentE | **SUBSTRATE_INTEGRITY_SUPPORTED** | Exact saturating extent ledger; monotone increase only on extent blocks; stays in [0,1]; nonzero target every episode. |

**No variable is assigned `SUBSTRATE_IMPLEMENTATION_DISCREPANCY` or `SUBSTRATE_NUMERICAL_OR_COUPLING_DEFECT`.** The only demonstrated numerical concealment is in observation preprocessing (memory under float32+log), documented separately and reflected as a conditional functional qualification for memory observability. If one evaluates the observation pipeline itself, that is the concrete numerical preprocessing defect; it is not a state-equation/coupling defect in the 13 substrate variables.

---

## 10. Separation from prior policy, reward, and recovery findings

The following prior findings are preserved verbatim in substance and are **not** conflated with substrate integrity:

- **`PRIVILEGED` lacks target usability information.** Its observation is target-relative/position/constant information; it does not expose hidden target usability (`target_usable` predicate \(A<0.01\) and \(M>0.1\)). Prior target/action investigation concluded the policy could not observe usability, so identical at-target observations cannot distinguish usable from unusable states.
- **Recovery reward dominated the original objective.** The prior deterministic `PRIVILEGED` evaluation selected **zero HARVEST** actions across 24 held-out episodes / 19,200 steps and received **617.117 of 816.514** objective reward from recovery (**75.58%**). This is a prior policy/reward accounting result; the substrate replay confirms the field dynamics were functioning deterministically during those trajectories.
- **Recovery-removal isolation was inconclusive.** Removing recovery reward changed target HARVEST actions only in seed `954002` (`794` target HARVEST actions, all in `C6v`; baseline all seeds `0`; intervention seeds `954001` and `954003` also `0`). Under the pre-registered rule this was `increase_inconclusive` (only 1/3 intervention seeds exceeded baseline max), not evidence of successful timing/exploitation. Recovery reward became exactly zero in the intervention, but target action selection changed in one seed only.
- **Intervention harvesting occurred while target was unusable.** All 794 recovery intervention target HARVEST steps were pre-decision unusable and post-step unusable (`0` usable pre or post). Our full-corpus replay extends this observation: all 3,806 target HARVEST steps in 28 episodes across the existing corpus had post-step target unusable; usable-target HARVEST count is 0.
- **Gate status:** **Stage 5 Gate C remains NOT PASSED.** This substrate investigation is a read-only forensic diagnosis, not a Gate C confirmation or a substitute for a matched-observation/timing experiment. It does not declare Stage 5 successful or failed beyond preserving the existing gate status.
- **Implication, stated cautiously:** Because substrate equations and dynamics are reproduced to machine precision, the prior policy/reward failures should not be attributed to a hidden substrate-state-equation failure. The demonstrated factors are: (i) observation/timing limitations (including PRIVILEGED lacking usability and RL observation concealment for memory under float32+log in block-exposed arms), (ii) unreached substrate gating thresholds (D below 0.05, so stability/S build inactive), and (iii) previously found policy/reward-recovery behavior. These are distinct causes; this audit does not claim they fully explain policy outcomes.

---

## 11. Deliverables, reproducibility, and validation

Required deliverables in the investigation directory:

1. `UTD_SUBSTRATE_INTEGRITY_REPORT.md` — this report.
2. `variable_dynamics_summary.json` — 13-variable full per-episode dynamics, initialization, bounds, zero/negligible statistics, zero transitions, runs, perturbation/recovery, activation satisfaction, classifications.
3. `activation_condition_audit.json` — exact event predicates, occurrence/first occurrence, mechanism response reconstruction, expected vs actual, discrepancy, missing data.
4. `coupling_propagation_audit.json` — coupling map, per-seed/per-episode propagation, simultaneous/sequential ordering, suppression/blocking, zero-input vs zero-response separation.
5. `numerical_integrity_audit.json` — source/backend parity, raw/replay comparison, observation replay status, quantization/precision, float32+log concealment audit, logging gaps.
6. `equation_reconstruction.json` — 13-field equation terms, one-step target/extra-cell residuals, mechanism terms, impossible-reconstruction criterion/results.
7. `anomalous_trajectory_registry.json` — explicit anomaly rules, category counts/keys, usability/harvest timing by run/condition/seed, missing-data notes.
8. `integrity_manifest.json` — hashes of all investigation deliverables/supporting files (excluding itself, explicitly noted), protected evidence before/after comparison, Git state before/after, replay metadata, and read-only flags.

Supporting reproducibility artifacts also in the directory: `episode_audit_records.jsonl.gz`, `replay_run_metadata.json`, `protected_before_snapshot.json`, `protected_after_snapshot.json`, `protected_after_comparison.json`, `run_replay.py`, `analyze_episode.py`, `reconstruct_substrate.py`, `aggregate_integrity.py`, and `capture_protected_after.py`.

Final validation checks performed after writing this report and manifest: all eight required files present; all seven JSON files parse; manifest SHA-256 entries match files; protected comparison remains unchanged (5,964/5,964, 0 changed/missing/added); Git branch, HEAD, and porcelain status match before/after; no investigation `__pycache__` remains. The manifest self-exclusion is explicit because embedding a file's own SHA-256 is not possible in a static file; its integrity is covered by the accompanying process/validation record and the before/after governed inventory.
