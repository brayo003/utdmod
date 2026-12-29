import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from utd_marl import Substrate


class SubstrateTest(unittest.TestCase):
    def test_initialize_and_interaction(self):
        s = Substrate((4, 4), backend="accelerated")
        before = s.get_state((2, 2))
        self.assertEqual(before["activation"], 0.0)
        self.assertEqual(before["structuralResistance"], 0.5)
        s.apply_interaction((2, 2), impulse=0.12, extent=1.0)
        after = s.get_state((2, 2))
        self.assertGreater(after["activation"], before["activation"])
        self.assertGreater(after["extentE"], 0.0)
        spatial = s.get_spatial_state()
        self.assertEqual(spatial["grid_size"], [4, 4])
        self.assertEqual(len(spatial["cells"]), 16)

    def test_reset_restores_initial_state(self):
        s = Substrate((3, 3), backend="accelerated")
        s.apply_interaction((1, 1))
        s.reset()
        st = s.get_state((1, 1))
        self.assertEqual(st["activation"], 0.0)
        self.assertEqual(st["memory"], 0.0)
        self.assertEqual(st["fieldDepth"], 0.0)
        self.assertEqual(st["structuralResistance"], 0.5)

    def test_snapshot_roundtrip_and_json_file(self):
        s = Substrate((4, 4), backend="accelerated")
        for _ in range(8):
            s.apply_interaction((1, 1))
            s.apply_interaction((2, 1), impulse=0.05, extent=1.0)
        before = s.snapshot()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "snap.json"
            s.save_snapshot(path)
            loaded = json.loads(path.read_text())
            self.assertEqual(loaded["format"], before["format"])
            for _ in range(4):
                s.advance({(0, 0): 0.12}, {(0, 0): 1.0})
            s.load_snapshot(path)
            self.assertEqual(s.snapshot(), before)
        # Reference backend can also restore the snapshot.
        r = Substrate((4, 4), backend="reference")
        r.restore_snapshot(before)
        self.assertEqual(r.get_state((1, 1))["memory"], s.get_state((1, 1))["memory"])

    def test_reference_accelerated_bit_identical(self):
        ref = Substrate((5, 5), backend="reference")
        acc = Substrate((5, 5), backend="accelerated")
        events = [
            ({(1, 1): 0.12}, {(1, 1): 1.0}),
            ({(1, 1): 0.12, (2, 1): 0.05}, {(1, 1): 1.0, (2, 1): 1.0}),
            ({}, {}),
            ({(3, 3): 0.037}, {(3, 3): 1.0}),
            ({(0, 0): 0.30}, {(0, 0): 2.0}),
        ]
        for imp, ext in events:
            ref.advance(imp, ext)
            acc.advance(imp, ext)
        for y in range(5):
            for x in range(5):
                rs = ref.get_state((x, y))
                as_ = acc.get_state((x, y))
                for field in ("activation", "memory", "transport", "fieldDepth", "baseline",
                              "externalInput", "structuralResistance", "memoryTimerSeconds",
                              "stabilityTimerSeconds", "burstEwma", "activationExposure",
                              "flowExposure", "extentE"):
                    self.assertEqual(rs[field], as_[field], f"{field} at {(x, y)}")

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            Substrate((3, 3), backend="bogus")
        with self.assertRaises(ValueError):
            Substrate((3, 3), params={"notAParameter": 1.0})
        s = Substrate((3, 3))
        with self.assertRaises(ValueError):
            s.apply_interaction((3, 0))
        with self.assertRaises(ValueError):
            s.apply_interaction((0, 0), impulse=-1.0)

    def test_field_array(self):
        s = Substrate((4, 3), backend="reference")
        s.apply_interaction((2, 1))
        arr = s.field_array("activation")
        self.assertEqual(arr.shape, (3, 4))
        self.assertAlmostEqual(arr[1, 2], s.get_state((2, 1))["activation"], places=15)


if __name__ == "__main__":
    unittest.main()
