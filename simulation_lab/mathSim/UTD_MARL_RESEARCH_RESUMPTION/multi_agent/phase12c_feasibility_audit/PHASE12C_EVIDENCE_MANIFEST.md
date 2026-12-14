# Phase 12C — Evidence Manifest

Isolation directory: `multi_agent/phase12c_feasibility_audit/`

## Audit outputs (SHA-256)

| file | sha256 |
|---|---|
| `PHASE12C_STAGE1_FEASIBILITY_REPORT.md` | `ba1466ec31f5e099b3907aed30d713e0af01cce88398b5f0a347e47c19479f8e` |
| `README.md` | `2889817aa08ead481c828051920083912d5f7d9b601a63891bf55c7975a42c68` |
| `results/phase12c_b2_debug_trace.json` | `ebe1d96dd4d2754588b3a5460c899fc42fc82b540ef64e6be92db672d1daf703` |
| `results/phase12c_campaign_recovery_scan.json` | `5fded7fad99899047eea141e935c4ac79fdab809a382d171fcb9788da5957256` |
| `results/phase12c_natural_colocation_scan.json` | `cfcc8b983446d7aee2329ea7f0fa09b4958af3760e51f87f2ea9438067a0d8c1` |
| `results/phase12c_shared_recovery_check.json` | `442def393e539a5f7141603aa375a6f55d56b48feaa5ad678ecbd72616692b81` |
| `scripts/debug_b2_corridor.py` | `a040484795198913279576c91f69127287df5fdb223d22222a1f1094db874585` |
| `scripts/scan_natural_colocation.py` | `26aa1e96fea2e8e10c42fa125855fcb2cba3afbf0b9a42c2bc10cc53ca8aa388` |
| `scripts/verify_shared_recovery.py` | `708b1b4453fbd12ff2a7edd8adc9862f5118c5b7838d978e2a0b78dfdda2cec6` |

## Frozen / historical sources hashed (SHA-256)

| source | sha256 |
|---|---|
| `multi_agent/comparative_stigmergy/environment/comparative_environment.py` | `500ebf660c3ad3032a19519371c76bd0849e898b9fc94f19661d2947bfbe2cd8` |
| `multi_agent/comparative_stigmergy/environment/observation_adapter.py` | `f901e8c5de89a2e13bf08b4b69acc2797871b7892699a8cb773016ce3c3aa246` |
| `multi_agent/comparative_stigmergy/models/utd_adapter.py` | `e267e03d1d3a32a2f4ddf4e9528b44a9064553d0aed1ebc9a9320dd9d22aedd1` |
| `multi_agent/comparative_stigmergy/phase12a_execution/p12a_common.py` | `dd5522e066ecf088385ce8a11c014d849c70e14fcd69747fe589f6bdc3a4a7b4` |
| `multi_agent/ma_env.py` | `334dfd09f45f052600d1b54790a72ea192971dada57af8c75346dc090098ead5` |
| `multi_agent/phase12_substrate_economics/p12_common.py` | `f81b5cf6582abde2671281867e70bac4a0b1f44daefc27546f3ff141a2350b98` |
| `multi_agent/phase12_substrate_economics/p12_joint_deposition.py` | `5bdf3fa7e1e6b399a1eee0cde3047b86534f973203f7bdaad5ada3ddc69a8caa` |
| `multi_agent/self_conditioning_experiment/sce_common.py` | `2a232c1fde60ae1c3efeacdb29515a9d98a5d94f4309fa3cdc353619fcdd864a` |
| `multi_agent/self_conditioning_experiment/sce_env.py` | `874cc5598a6a5dbd9b024ffd32aa14da02d02b316d4ae802de8dee98a9316eab` |
| `scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `scripts/phase8_stage3_env.py` | `6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7` |

## Phase-12 manifest cross-check (16-hex prefixes)

| source | manifest | current | match |
|---|---|---|---|
| `multi_agent/ma_env.py` | `334dfd09f45f0526` | `334dfd09f45f0526` | yes |
| `scripts/faithful_marl_env.py` | `e06d3878b7e03d0b` | `e06d3878b7e03d0b` | yes |
| `scripts/java_faithful_substrate.py` | `52bacdac6565ed5c` | `52bacdac6565ed5c` | yes |
| `scripts/phase8_stage3_env.py` | `6bb4f5f1a2dcb733` | `6bb4f5f1a2dcb733` | yes |

## Historical inputs read

- `phase12a_stage2_run_records`: `multi_agent/comparative_stigmergy/phase12a_execution/results/stage2/runs` (360 scanned)
- `phase13a_mechanistic_trajectories`: `multi_agent/comparative_stigmergy/phase13a_slow_memory_functional_advantage/trajectories/mechanistic.npz` (128 scanned)
- `phase12_joint_deposition_results`: `multi_agent/phase12_substrate_economics/results/phase12_joint_deposition.json`
- `campaign_and_oracle_run_summaries`: `multi_agent/campaign_runs, multi_agent/campaign_greedy_runs, multi_agent/campaign_preflight_runs, multi_agent/pre_b6_oracle_feasibility/oracle_runs, multi_agent/pre_b6_oracle_v2` (169 scanned)

## Guarantees
- No production equation, coefficient, reward, observation, adapter, or frozen artifact modified.
- PPO training updates executed: 0. Minecraft sessions launched: 0. Commits/pushes: 0.
- `verify_shared_recovery.py` runs instrumented frozen-env episodes (Phase-12 audit method class) writing only inside this directory.
