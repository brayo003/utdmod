import unittest

import numpy as np

from utd_marl import UTDEnvironment, load_config, make_environment, validate_config


class EnvironmentTest(unittest.TestCase):
    def test_config_contracts(self):
        for name in ("reference", "training", "evaluation"):
            cfg = load_config(name)
            self.assertTrue(validate_config(cfg), name)
            self.assertFalse(cfg["environment"]["coupling"])
        cfg = load_config("experimental")
        with self.assertRaises(ValueError):
            validate_config(cfg)
        self.assertTrue(validate_config(cfg, allow_experimental=True))
        self.assertFalse(cfg["future_experimental_controls"]["enabled"])
        self.assertFalse(cfg["future_experimental_controls"]["implemented"])

    def test_basic_episode_and_observation_modes(self):
        env = make_environment("reference", arm="A", seed=0, grid_size=(6, 6), n_agents=2, max_steps=5)
        obs = env.reset()
        self.assertIsInstance(env, UTDEnvironment)
        self.assertEqual(len(obs), 2)
        self.assertEqual(obs[0].shape, (32,))
        self.assertEqual(obs[0].dtype, np.float32)
        rng = np.random.RandomState(0)
        total = [0.0, 0.0]
        for t in range(5):
            actions = [int(rng.randint(0, 6)), int(rng.randint(0, 6))]
            obs, rewards, dones, info = env.step(actions)
            self.assertEqual(len(rewards), 2)
            self.assertEqual(len(dones), 2)
            self.assertEqual(all(dones), t == 4)
            total[0] += rewards[0]
            total[1] += rewards[1]
        self.assertEqual(env.get_state()["t"], 5)
        self.assertTrue(np.isfinite(total).all())

    def test_reset_reproducible_and_seed(self):
        env = UTDEnvironment("reference", arm="A", seed=11, grid_size=(5, 5), n_agents=1, max_steps=4)
        obs1 = env.reset()
        seq = [1, 0, 4, 2]
        out1 = []
        for a in seq:
            obs, rewards, _, _ = env.step([a])
            out1.append((obs[0].copy(), list(rewards)))
        obs2 = env.reset()
        self.assertTrue(np.array_equal(obs1[0], obs2[0]))
        for (o1, r1), a in zip(out1, seq):
            obs, rewards, _, _ = env.step([a])
            self.assertTrue(np.array_equal(o1, obs[0]))
            self.assertEqual(r1, list(rewards))
        self.assertEqual(env.seed, 11)

    def test_observation_modes_masking(self):
        base = UTDEnvironment("reference", arm="A", grid_size=(5, 5), n_agents=1, max_steps=200)
        base.unwrapped.pos[0] = (2, 2)
        for _ in range(150):
            base.step([0])
        full = base.observe()[0]
        m_abl = UTDEnvironment("reference", arm="A", grid_size=(5, 5), n_agents=1,
                               max_steps=200, obs_mode="m_ablation")
        # Recreate same trajectory in m_ablation mode.
        m_abl.reset(); m_abl.unwrapped.pos[0] = (2, 2)
        for _ in range(150):
            m_abl.step([0])
        obs_m = m_abl.observe()[0]
        self.assertTrue(np.array_equal(full[[6, 12, 18, 24, 30]], obs_m[[6, 12, 18, 24, 30]]))
        self.assertTrue(np.all(obs_m[[1, 7, 13, 19, 25]] == 0.0))

    def test_snapshot_restore_exact_next_step(self):
        env = UTDEnvironment("reference", arm="A", grid_size=(6, 6), n_agents=2, max_steps=30)
        env.reset()
        for a in ([0, 1], [4, 2], [0, 0], [1, 5]):
            env.step(a)
        snap = env.snapshot()
        obs_a, rew_a, _, _ = env.step([1, 0])
        env.restore(snap)
        obs_b, rew_b, _, _ = env.step([1, 0])
        for a, b in zip(obs_a, obs_b):
            self.assertTrue(np.array_equal(a, b))
        self.assertEqual(rew_a, rew_b)

    def test_reference_accelerated_environment_lockstep(self):
        ref = UTDEnvironment("reference", arm="A", backend="reference", grid_size=(5, 5),
                             n_agents=2, max_steps=8)
        acc = UTDEnvironment("reference", arm="A", backend="accelerated", grid_size=(5, 5),
                             n_agents=2, max_steps=8)
        rng = np.random.RandomState(123)
        ref.reset(); acc.reset()
        for _ in range(8):
            actions = [int(rng.randint(0, 6)), int(rng.randint(0, 6))]
            o1, r1, d1, _ = ref.step(actions)
            o2, r2, d2, _ = acc.step(actions)
            self.assertEqual(r1, r2)
            self.assertEqual(d1, d2)
            for a, b in zip(o1, o2):
                self.assertTrue(np.array_equal(a, b))
            rs = ref.get_state(include_substrate=True)["substrate"]
            as_ = acc.get_state(include_substrate=True)["substrate"]
            self.assertEqual(rs["params"], as_["params"])
            self.assertEqual(rs["cells"], as_["cells"])

    def test_step_validation(self):
        env = UTDEnvironment("reference", arm="A", grid_size=(4, 4), n_agents=2, max_steps=2)
        with self.assertRaises(ValueError):
            env.step([0])
        with self.assertRaises(ValueError):
            env.step([0, 6])

    def test_private_arm_snapshot_unsupported(self):
        env = UTDEnvironment("reference", arm="B", grid_size=(4, 4), n_agents=2, max_steps=2)
        with self.assertRaises(NotImplementedError):
            env.snapshot()


if __name__ == "__main__":
    unittest.main()
