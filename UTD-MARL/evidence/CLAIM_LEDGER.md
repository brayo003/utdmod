# Claim Ledger

Evidence levels are kept separate. "Historical" means reported by preserved
historical artifacts; "derived" means read-only recomputation from existing
files; "package" means software validation only.

| Claim / endpoint | Level | Status | Evidence basis | Scope / limitations |
| --- | --- | --- | --- | --- |
| Canonical substrate/environment preservation | Package | Established for release | `PACKAGE_AUDIT.md`, canonical SHA-256 pins, parity tests | Software provenance, not a scientific claim |
| Reference vs accelerated substrate parity | Package + historical | Established | `tests/`, `evidence/accelerated/ACCEL_VALIDATION_envdiff.json` (0 divergences) | Tested configurations; accelerated digest pinned |
| Interaction trace production | Production | `INTERACTION_TRACE_PRODUCTION_ESTABLISHED` | `stage6_FINAL_REPORT.md`, production results | Stage 6 P/S/N design; not general field production |
| Substrate information content | Content | `SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED` | Stage 6 decoder BA 1.0 on held-out T1 | Decoder/local observation task; not awareness |
| Incremental substrate information | Content | `INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED` | Stage 6 combined vs ordinary ΔBA +0.5 | Stage 6 task; ordinary features constant by design |
| Structural attribution | Content | `SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED` | Stage 6 spatial/temporal scramble tests | Scrambling rule not met after correction |
| Persistence | Persistence | `PERSISTENCE_SUPPORTED` | Stage 6 persistence (~0.78 after 400 rest steps) | State persistence supported, not behavioral utility |
| Independent decision classification | Identification/Utility | `DECISION_TASK_VALIDATED`; restricted `BEHAVIOURAL_UTILITY_ESTABLISHED` | Stage 7; Stage 7A reassessment | Decision-classification improvement in frozen task only; not agency/cognition/universal utility |
| Causal substrate information use (decision task) | Utility | `CAUSAL_SUBSTRATE_INFORMATION_USE_ESTABLISHED` | Stage 7/7A ablation BA 1.0→0.5; shuffle 1.0→0.875 | Frozen-policy intervention in Stage 7 task |
| Held-out decision generalization | Generalization | `INFORMATION_USE_GENERALIZES` | Stage 7/7A 16 test seeds and held-out configs | Within Stage 7 task design |
| Gate C navigation/exploitation | Transfer/Utility | **NOT PASSED** | `STAGE5_CORRECTED_AUDIT.md`, Stage 5B report | Unchanged by later stages |
| Environment-facing exploitation in Stage 5B | Utility | `EXPLOITATION_NOT_DEMONSTRATED` | Stage 5B report; Stage 5C status correction | No environment-facing receiver executed; null returns |
| Stage 5C row-level sequential transfer | Transfer/Identification | Positive at row level only | `stage5c_FINAL_REPORT.md`: B−A 1.075, p=0.00390625 | One training seed; translation rows; four-cell collapse p=0.25; no learned depositor/coordination |
| Stage 5C causal destruction of payoff | Utility | Directional pattern survives, payoff collapses | B still identifies 16/16; return 0.089737 after scripted harvest | Demonstrates distinction information vs recoverable payoff |
| Stage 5D scheduled trace advantage | Transfer/Identification | Established on defined task | B−A 0.542, p=0.0039; B side 54/96 vs A 24/96; 8 seeds | Scheduled depositor; policy linear two-head; uneven seeds |
| Stage 5D superiority vs pheromone baselines | Superiority | Task-scoped only | B−E 0.525, p=0.0078; B−F 0.541, p=0.0078 | Only scheduled impulse-vs-harvest; not general stigmergy superiority |
| Stage 5D learned depositor | Transfer | **Not established** | Constant direction; B−A 0 | Task paid equally for any harvest; not substrate-mediated transfer |
| Stage 5D depth-2 chain | Transfer | Incomplete | B−A 0.353 below margin 0.5 | p=0.0078 but margin not met; new weights, not loaded |
| Stage 5D depth-3 chain | Transfer | **Not established** | B−A 0.087, p=0.18; side 33/96 | Advantage gone |
| Stage 5D concurrent coordination | Coordination | **Not established as UTD-specific** | Collision 0, joint B−A 0.165 below margin; 4/8 seeds zero | Beats forced same-cell baseline only; not coordination gain over ordinary |
| Stage 5E D3 decay_200 identification | Identification (derived) | 84.375% (432/512) | Episodes via `stage5e_derived_identification_rates.json`; D3 summary | Derived read-only; historical directory incomplete |
| Stage 5E D3 decay_200 practical return | Utility (derived/historical summary) | **Margin not met** | B−A 0.2522 < 0.5, p=0.00390625 | Comparisons B-A/B-C/B-E/B-F all below margin |
| Stage 5E D3 decay_600 identification | Identification (derived) | 71.0938% (364/512) | Derived episodes; D3 summary | Information retained after 600 rest steps; not recovery threshold pass |
| Stage 5E D3 decay_600 practical return | Utility | **Margin not met** | B−A 0.0552 < 0.5 | Decline from decay_200 |
| Stage 5E D3 distant identification | Identification (derived) | 93.75% (480/512) | Derived episodes; D3 summary | High identification after distant activity |
| Stage 5E D3 distant B−A return | Utility | **Margin not met** | 0.3488 < 0.5, p=0.00390625 | High identification does not imply practical return margin |
| Stage 5E D3 causal removal contrast | Utility (pre-registered) | Margin met | distant−removal B diff 0.6928068, p=0.00390625, CI [0.319,1.226] | Removal has high ID 93.75% but return 0.5899; demonstrates separation of information and recoverability |
| Stage 5E completeness | Evidence integrity | Incomplete historically | No FINAL_REPORT.md; D3_removal summary.json absent | Preserved honestly; derived file marked |
| Minecraft integration | Integration | **Not done** | `MINECRAFT_INTEGRATION_GUIDE.md` | Documentation only; no mod edits/build/launch |

## Rule for future entries

Add new rows with explicit evidence level, historical vs derived vs package
status, source report/summary/script, and scope limitations. Never rewrite a
negative or restricted historical claim as a stronger claim.
