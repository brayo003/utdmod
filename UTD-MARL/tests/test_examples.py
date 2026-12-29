import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = [
    "01_substrate_basics.py",
    "02_single_agent_environment.py",
    "03_two_agent_transfer.py",
    "04_custom_environment.py",
]


class ExamplesTest(unittest.TestCase):
    def test_examples_run(self):
        env = dict(os.environ)
        for name in EXAMPLES:
            with self.subTest(example=name):
                proc = subprocess.run(
                    [sys.executable, str(ROOT / "examples" / name)],
                    cwd=str(ROOT), env=env, text=True, capture_output=True, timeout=240,
                )
                self.assertEqual(proc.returncode, 0, msg=proc.stdout + "\n" + proc.stderr)
                self.assertTrue(proc.stdout.strip(), f"{name} produced no output")


if __name__ == "__main__":
    unittest.main()
