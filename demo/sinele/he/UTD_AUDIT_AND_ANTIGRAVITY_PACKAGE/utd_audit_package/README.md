# UTD audit package

This package separates current-source findings from historical reports and reproducible counterfactuals.

- `UTD_ARCHITECTURE_AND_MATH_AUDIT.md` — main forensic audit and defect register.
- `ANTIGRAVITY_EXECUTION_PROMPT.md` — bounded read-only verification contract for Antigravity, with an approval gate before edits.
- `utd_reproducibility.py` — standard-library Python reimplementation of the current local/zero-neighbour equations and scenario scheduler. It is not Java/Fabric execution.
- `results/utd_reproducibility_results.json` — output produced by running the script.
- `KIRO_EXECUTION_PROMPT_draft.md` — earlier prompt retained as historical context; use the Antigravity prompt for the next independent pass.
- `UTD_ARCHITECTURE_AND_MATH_AUDIT_draft.md` — earlier draft retained to preserve the audit's evolution; the non-draft audit is the current version.

## Reproduce

From this directory:

```bash
python3 utd_reproducibility.py
```

The simulation uses current values read from the supplied Java source archive, a single-cell/zero-neighbour stencil for local scenarios, and the production integration cadence of one update per five Minecraft server ticks. Multi-chunk scenarios distribute events among independent cells but deliberately omit transport. The full-activity scenario is an upper-bound concentration case that forces movement, mining, combat and building into one chunk. None of these is a live Minecraft run, and none resolves the known spatial transport stability defect.

The uploaded Java archive did not contain Git metadata or Gradle build files, so the audit does not claim that the full Java test suite was rerun.
