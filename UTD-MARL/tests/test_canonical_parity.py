import hashlib
import unittest
from pathlib import Path

from utd_marl.substrate import canonical_digests

EXPECTED = {
    "java_faithful_substrate.py": "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5",
    "accelerated_substrate.py": "3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13",
    "stagec_backend.py": "39b1481d8f2fd91985fb7daa63aeb455621aaafae365e81a49ff68a3be4cbe5e",
    "faithful_marl_env.py": "e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377",
    "phase8_stage3_env.py": "6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7",
    "ma_env.py": "334dfd09f45f052600d1b54790a72ea192971dada57af8c75346dc090098ead5",
}


class CanonicalParityTest(unittest.TestCase):
    def test_packaged_digests_pinned(self):
        self.assertEqual(canonical_digests(), EXPECTED)

    def test_canonical_bytes_equal_source_when_present(self):
        pkg_root = Path(__file__).resolve().parents[1]
        res = pkg_root.parent / "simulation_lab" / "mathSim" / "UTD_MARL_RESEARCH_RESUMPTION"
        mapping = {
            "java_faithful_substrate.py": res / "scripts" / "java_faithful_substrate.py",
            "faithful_marl_env.py": res / "scripts" / "faithful_marl_env.py",
            "phase8_stage3_env.py": res / "scripts" / "phase8_stage3_env.py",
            "accelerated_substrate.py": res / "accelerated_backend" / "accelerated_substrate.py",
            "stagec_backend.py": res / "accelerated_backend" / "stagec_backend.py",
            "ma_env.py": res / "multi_agent" / "ma_env.py",
        }
        if not res.exists():
            self.skipTest("original research tree not present in clean install")
        for name, src in mapping.items():
            self.assertTrue(src.exists(), str(src))
            with open(src, "rb") as f:
                src_bytes = f.read()
            packaged = pkg_root / "src" / "utd_marl" / "_canonical" / name
            with open(packaged, "rb") as f:
                pkg_bytes = f.read()
            self.assertEqual(hashlib.sha256(src_bytes).hexdigest(), EXPECTED[name])
            self.assertEqual(pkg_bytes, src_bytes, name)

    def test_stagec_pin_matches_accelerated_module(self):
        import stagec_backend
        self.assertEqual(stagec_backend.accelerated_sha256(), EXPECTED["accelerated_substrate.py"])
        self.assertEqual(stagec_backend.ADOPTED_ACCEL_SHA256, EXPECTED["accelerated_substrate.py"])


if __name__ == "__main__":
    unittest.main()
