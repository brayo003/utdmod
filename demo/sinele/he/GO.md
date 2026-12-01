# GO — Implementation Approval

You have owner approval to begin implementation now.

## Your instructions

1. Your execution contract is `demo/hia/ANTIGRAVITY_BOUNDED_EXECUTION.md`. Read it in full before touching any file.

2. The supplementary issues you found in `cheki.md` are noted and correct. Incorporate them into the relevant defects:
   - 3.2 (double state creation in ExperimentLogger) → fix both paths when doing Defect 4
   - 3.3 (spectator/creative cache init) → fix when doing Defect 3
   - 3.7 (combat magnitude also 0.0) → fix when doing Defect 5

   The others (3.4, 3.5, 3.6, 3.8, 3.9, 3.10) are noted but are NOT part of this contract. Do not touch them now.

3. Fix the 7 defects in the order given in `ANTIGRAVITY_BOUNDED_EXECUTION.md`. One at a time. Do not jump ahead.

4. After each defect: run `./gradlew test`, paste the last 5 lines of output, and state the new total test count before moving to the next defect.

5. Kiro will independently verify each fix using only the commands listed in `ANTIGRAVITY_BOUNDED_EXECUTION.md`. Do not modify test expected values to force a pass.

6. The repo is at `/home/lenovo/Git/new_world`. Do not commit, push, or run any destructive git command.

Start now with Defect 1 (D-001 — transport stability). Go.
