# Historical evidence integrity checks

The existing AWE-7 and AWE-8 manifests were run with `sha256sum -c` after the AWE-9 implementation and benchmark.

- `analysis/AWE7_MANIFEST.sha256`: **25 entries, all OK**.
- `analysis/AWE8_VALIDATION/AWE8_MANIFEST.sha256`: **22 entries, all OK**.
- AWE-8 manifest file SHA-256 remained `086fbf89f9c172c559f8fb5abf1315f359e04d434eb106397856e9ae0df59141`.

The AWE-7 rerun wrote its report/evidence to `/tmp/awe8-awe7-replay/analysis/AWE7_VALIDATION`; it did not replace historical AWE-7 files. The AWE-8 report, CSVs, harness, raw samples and manifest were not modified. AWE-9 has its own new raw samples and output manifest.
