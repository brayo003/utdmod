# Handoff to the Next Coding Agent

## Entry point

Start in `UTD-MARL/`:

1. Read `README.md` and `PACKAGE_AUDIT.md`.
2. Read `docs/ARCHITECTURE.md`, `docs/KNOWN_LIMITATIONS.md`, and
   `evidence/CLAIM_LEDGER.md` before changing anything.
3. Run `scripts/validate.sh` (or `scripts/clean_env_validate.sh` with an
   existing Python) to confirm the local baseline.
4. Inspect `INTEGRITY_MANIFEST.json` and `dist/ARTIFACT_MANIFEST.json` for
   file-level provenance and artifact sizes/hashes.

If you need to continue research rather than maintain the package, start with
`docs/EXTENSION_GUIDE.md` and `docs/RESEARCH_EVIDENCE.md`. Do **not** silently
modify canonical files in `src/utd_marl/_canonical/`; make new experimental
modules/profiles and keep the reference digest pins intact.

## Frozen invariants (must not be broken)

- Six canonical files in `src/utd_marl/_canonical/` are byte-identical to the
  source research tree and hash-pinned in `tests/test_canonical_parity.py`.
- Do not edit equations, coefficients, integration order, state fields,
  observation layout, reward semantics, action mapping, or validated
  conditions to make a test pass.
- Do not activate future controls (memory/depth decay changes, recovery
  thresholds, dwell duration, longer episodes) in `reference`, `training`, or
  `evaluation` profiles.
- Preserve historical evidence as read-only. If new evidence is produced, put
  it in a new clearly named directory and update the claim ledger and index;
  never overwrite existing report/summary files.
- Keep the distinction between original evidence and derived analysis
  explicit (see `stage5e_derived_identification_rates.json`).

## Current release status and known gaps

- Final verdict: **`PACKAGE_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`**.
- Gate C: **NOT PASSED**; Stage 5B: **EXPLOITATION_NOT_DEMONSTRATED**.
- Stage 5E has no historical final report and `D3_removal` has no historical
  summary JSON; episodes exist and derived identification/return numbers are
  recorded in `evidence/summaries/stage5e_derived_identification_rates.json`.
- Stage 5E D3 shows retained directional identification (84.375% after 200 rest
  steps, 71.09375% after 600, 93.75% distant/removal) but decay practical
  return thresholds were not met. Do not tune the reference config to hide this.
- Stage 6/7/7A establish substrate information content/persistence and a
  restricted decision-classification utility, not agency, awareness, cognition,
  or general behavioral utility.
- Minecraft integration is documentation only. No Minecraft mod changes or
  launches are part of this release.
- Reference config explicitly uses `coupling=false`; the canonical factory's
  default is `coupling=true`. Keep this distinction documented.

## Validation records

See `docs/RESEARCH_EVIDENCE.md` for scientific numbers and
`clean_env_validation.json` (written by `scripts/clean_env_validate.sh`) for the
latest independent clean-venv results. The release archive is under
`UTD-MARL/dist/`; if you rebuild it, rerun `scripts/build_release.sh` and
`scripts/clean_env_validate.sh` and update the manifest and this file's status.

## Suggested next work (choose explicitly)

- **Packaging maintenance:** add CI, typed interfaces, or richer docs without
  touching canonical modules.
- **Scientific follow-up:** create a new profile/experiment branch for controls
  such as long-horizon persistence, learned depositors with asymmetric reward,
  or concurrent coordination; pre-register endpoints and keep reference
  evidence untouched.
- **Minecraft integration:** follow `docs/MINECRAFT_INTEGRATION_GUIDE.md`; any
  port must be separately validated for parity before claiming integration.

## Safety/cleanup checklist before finishing a follow-up

- Run `git status` in the parent repository to ensure original user changes
  were not overwritten.
- Run `scripts/validate.sh`.
- Rebuild artifacts and verify clean-env install.
- Update `INTEGRITY_MANIFEST.json`, `dist/ARTIFACT_MANIFEST.json`, evidence
  index, and the final report honestly; never claim independent validation
  unless the clean-environment check actually succeeded.
