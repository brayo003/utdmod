# Final verdict — UTD road–ecology closure

## Engineering

| Check | Result |
|---|---|
| Full JUnit suite | **896 tests, 0 failures, 0 skipped** |
| `verifyReference` | **16/16 PASS**, contract manifest `e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5` |
| `verifyPhase3` | **failures=0** |
| Registration order bytecode proof | present (`bytecode/REGISTRATION_PROOF_REPAIRED.txt`) |
| Production candidate | `utdmod-1.4.0-road-ecology.jar` SHA-256 `110283ff44c3bd111482e3a2a8493571146811a3718f1f79d2a25337fd5e75be` |
| Installed client / experimental server jar | identical hash `110283ff…` |

## Gameplay

| Defect | Engineering | Gameplay |
|---|---|---|
| D1 ecology activation | PASS | PASS (activation + world mutation); region-level stage excursion NOT EXERCISED, local stage PASS |
| D2 per-cell sampled road ledger | PASS | PASS (partial row multiplicity explained) |
| D3 cover-aware surface | PASS | PASS |
| D4 monotone composition lattice | PASS | PASS (1 unsampled band column) |
| D5 restart continuity | PASS | PASS (graceful and crash restart) |

## Residual, explicitly not repaired

* `dirt → grass_block` (1 column) at the road site has no ecology region and `randomTickSpeed=0`;
  cause unexplained, reported rather than normalised (`R2_ANALYSIS.md`).
* One band column in a road-stage cell never received a band write (unsampled, 33/34 coarse).
* Regional ecological stage is not observable as ≠ HEALTHY under genuine single-player mining at
  the calibrated weights; local per-chunk units are the degraded entities (`PROTOCOL_AMENDMENT_02.md`).
* Performance under load: mean MSPT 15.5 ms, p99 62.1 ms, 20 TPS held, `overrun50=464`,
  `warning100=90` over 1381 s (includes world generation and the mining campaign). This is the
  measured baseline the visual-system campaign must not regress.

## Verdict

**The repaired candidate passes the pre-registered road–ecology closure for D1–D5 at the stated
scope.** No claim is made that the ecological model is correctly calibrated for gameplay; the
rates remain provisional, as documented in the source.
