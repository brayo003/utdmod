import hashlib
import json
import unittest

import numpy as np

from utd_marl import Substrate, UTDEnvironment


class ReproducibilityTest(unittest.TestCase):
    def test_fixed_substrate_trajectory_digest(self):
        # Regression anchor for canonical dynamics: deterministic 20-step small grid.
        s = Substrate((4, 4), backend="accelerated")
        for i in range(20):
            s.advance({(i % 4, (i // 4) % 4): 0.12}, {(i % 4, (i // 4) % 4): 1.0})
        snap = s.snapshot()
        payload = json.dumps(snap, sort_keys=True, separators=(",", ":")).encode()
        digest = hashlib.sha256(payload).hexdigest()
        self.assertEqual(digest, "6def6187b3196f43e72354564cfe21b530c4646c8b0161569559a24ebe8bd46d")
        st = s.get_state((1, 1))
        self.assertGreater(st["activation"], 0.0)
        # Snapshot is deterministic when repeated.
        s2 = Substrate((4, 4), backend="accelerated")
        for i in range(20):
            s2.advance({(i % 4, (i // 4) % 4): 0.12}, {(i % 4, (i // 4) % 4): 1.0})
        self.assertEqual(s.snapshot(), snap)

    def test_environment_rollout_digest_reproducible(self):
        def rollout():
            env = UTDEnvironment("reference", arm="A", seed=5, grid_size=(5, 5),
                                 n_agents=2, max_steps=12)
            env.reset()
            rng = np.random.RandomState(99)
            rewards = []
            obs_rows = []
            for _ in range(12):
                obs, rewards_step, _, _ = env.step([int(rng.randint(0, 6)),
                                                    int(rng.randint(0, 6))])
                rewards.append([float(v) for v in rewards_step])
                obs_rows.append([o.tolist() for o in obs])
            payload = json.dumps({"rewards": rewards, "obs": obs_rows}, sort_keys=True).encode()
            return hashlib.sha256(payload).hexdigest()

        first = rollout()
        second = rollout()
        self.assertEqual(first, second)

    def test_reference_config_has_no_unvalidated_controls(self):
        from utd_marl import load_config
        cfg = load_config("reference")
        self.assertNotIn("future_experimental_controls", cfg)
        self.assertFalse(cfg["environment"]["coupling"])
        self.assertEqual(cfg["environment"]["impulse_magnitude"], 0.12)
        self.assertEqual(cfg["environment"]["harvest_yield"], 0.1)
        self.assertEqual(cfg["environment"]["resource_regen_rate"], 0.02)


if __name__ == "__main__":
    unittest.main()
