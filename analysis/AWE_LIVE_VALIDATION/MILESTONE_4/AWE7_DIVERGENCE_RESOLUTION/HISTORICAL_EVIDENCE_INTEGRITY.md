# Historical Evidence Integrity

**Date**: 2026-12-05

---

## Verified hashes (historical baseline, `6a997755`)

| File | SHA-256 |
|---|---|
| `numerical.csv` | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` |
| `chain.csv` | (from backup: `f8fa9e9edc17208d841ad42f8ba829b734bc395d9bb25a0db72af9e00b798f06`) |
| `SUMMARY.txt` | (from backup sha256 file) |

## Backup source

The backup at `/tmp/AWE7_VALIDATION_backup/` was created during the M4 investigation session and verified against `analysis/AWE7_VALIDATION/` at session start. It represents the evidence generated at clean revision `6a997755`.

An earlier copy also exists at:
- `analysis/FINAL_PRE_LIVE_CLOSURE/AWE7_ISOLATED_NUMERICAL.csv` (sha matches)
- `analysis/POST_G_COMPLETION_PROGRAMME/AWE7_ISOLATED_NUMERICAL.csv` (sha matches)
- `analysis/AWE_LIVE_VALIDATION/provenance/AWE7_ORIGINAL_20261124/` (complete set)

## Restoration events during this investigation

| Event | Action | Outcome |
|---|---|---|
| Corrected run wrote to `analysis/AWE7_VALIDATION/` | Saved to `corrected_run/`, then `rm -rf analysis/AWE7_VALIDATION && cp -r /tmp/AWE7_VALIDATION_backup analysis/AWE7_VALIDATION` | Restored byte-identical |

## Final verification

```
diff -r /tmp/AWE7_VALIDATION_backup analysis/AWE7_VALIDATION
(no output — byte-identical)
```

The historical evidence directory is intact and matches all previously recorded hashes.
