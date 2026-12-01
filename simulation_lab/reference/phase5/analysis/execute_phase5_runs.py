#!/usr/bin/env python3
"""Execute the pre-registered Phase 5 run matrix.

Reads phase5/manifests/run_matrix.csv in file order (families are already in the
mandated order F01 -> F12 -> F14 -> F11 -> F13 -> F05 -> F04) and executes one JVM
per replicate. Refuses to overwrite a non-empty run directory. Writes one log per
run to phase5/logs/<run_id>.log and an execution ledger to
phase5/manifests/execution_ledger.csv.
"""
import csv
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
MATRIX = ROOT / "manifests" / "run_matrix.csv"
LOGS = ROOT / "logs"
CLASSES = ROOT / "build" / "classes"
CP_FILE = Path("/tmp/opencode/ref_cp.txt")


def main() -> int:
    only = sys.argv[1] if len(sys.argv) > 1 else None
    cp = CLASSES.as_posix() + ":" + CP_FILE.read_text().strip()
    rows = list(csv.DictReader(open(MATRIX)))
    if only:
        rows = [r for r in rows if r["family"] == only]
    LOGS.mkdir(parents=True, exist_ok=True)
    ledger_path = ROOT / "manifests" / "execution_ledger.csv"
    new_ledger = not ledger_path.exists()
    ledger_fields = ["run_id", "family", "arm", "rep", "class", "overrides",
                     "returncode", "wall_s", "log", "contract", "parameters",
                     "trajectory_sha256", "output_dir"]
    ledger = open(ledger_path, "a", newline="")
    writer = csv.DictWriter(ledger, fieldnames=ledger_fields)
    if new_ledger:
        writer.writeheader()

    for index, row in enumerate(rows, 1):
        out = Path(row["output_dir"])
        log = LOGS / f"{row['run_id']}.log"
        if out.exists() and any(out.iterdir()):
            print(f"[{index}/{len(rows)}] SKIP existing {row['run_id']}", flush=True)
            continue
        cmd = ["java", "-cp", cp, "com.utdmod.reference.phase5.Phase5Run",
               "--config", row["config"], "--out", row["output_dir"],
               "--run-id", row["run_id"]]
        for override in filter(None, row["overrides"].split(",")):
            cmd.extend(["--override", override])
        start = time.time()
        with open(log, "w") as handle:
            handle.write("CMD " + " ".join(cmd) + "\n")
            handle.flush()
            proc = subprocess.run(cmd, stdout=handle, stderr=subprocess.STDOUT)
        wall = time.time() - start
        text = log.read_text()
        contract = ""
        parameters = ""
        traj = ""
        for line in text.splitlines():
            if line.startswith("CONTRACT:"):
                contract = line.split(":", 1)[1].strip()
            elif line.startswith("PARAMETERS:"):
                parameters = line.split(":", 1)[1].strip()
            elif line.startswith("trajectory.sha256="):
                traj = line.split("=", 1)[1].strip()
        entry = {
            "run_id": row["run_id"], "family": row["family"], "arm": row["arm"],
            "rep": row["rep"], "class": row["class"], "overrides": row["overrides"],
            "returncode": proc.returncode, "wall_s": f"{wall:.2f}",
            "log": log.as_posix(), "contract": contract, "parameters": parameters,
            "trajectory_sha256": traj, "output_dir": row["output_dir"],
        }
        writer.writerow(entry)
        ledger.flush()
        print(f"[{index}/{len(rows)}] {row['run_id']} rc={proc.returncode} "
              f"{wall:.1f}s {traj[:12]}", flush=True)
        if proc.returncode != 0:
            print(f"STOP: {row['run_id']} failed; see {log}", flush=True)
            ledger.close()
            return 1
    ledger.close()
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
