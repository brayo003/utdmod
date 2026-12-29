import unittest

import numpy as np

from utd_marl import Agent, RandomAgent, RestAgent, ScriptedAgent
from utd_marl.interfaces import AgentProtocol


class AgentTest(unittest.TestCase):
    def test_protocol_and_random_reset(self):
        agent = RandomAgent(seed=4)
        self.assertIsInstance(agent, Agent)
        self.assertIsInstance(agent, AgentProtocol)
        obs = np.zeros(32, dtype=np.float32)
        seq1 = [agent.act(obs) for _ in range(10)]
        agent.reset()
        seq2 = [agent.act(obs) for _ in range(10)]
        self.assertEqual(seq1, seq2)
        self.assertTrue(all(0 <= a < 6 for a in seq1))

    def test_scripted_cycle_and_policy(self):
        s = ScriptedAgent(actions=[0, 1, 2])
        self.assertEqual([s.act(np.zeros(32)) for _ in range(5)], [0, 1, 2, 0, 1])
        s.reset()
        self.assertEqual(s.act(np.zeros(32)), 0)
        p = ScriptedAgent(policy=lambda obs, info: 4 if obs[0] > 0 else 1)
        self.assertEqual(p.act(np.array([1.0])), 4)
        self.assertEqual(p.act(np.array([0.0])), 1)
        with self.assertRaises(ValueError):
            ScriptedAgent()

    def test_rest_agent(self):
        r = RestAgent()
        self.assertEqual(r.act(np.zeros(32)), 1)
        self.assertIn("metadata", dir(r))
        self.assertEqual(r.metadata()["class"], "RestAgent")


if __name__ == "__main__":
    unittest.main()
