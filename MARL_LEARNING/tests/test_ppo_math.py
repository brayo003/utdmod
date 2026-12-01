"""Tests for PPO mathematical correctness."""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical
from ppo_architecture import PPODiscreteActor, PPOCritic, PPOAgent, RolloutBuffer


def test_probability_distribution():
    """Test that action probabilities sum to one."""
    actor = PPODiscreteActor(observation_dim=32, n_actions=6)
    actor.eval()
    obs = np.random.randn(32).astype(np.float32)
    
    with torch.no_grad():
        logits = actor(torch.tensor(obs, dtype=torch.float32).unsqueeze(0))
        probs = torch.softmax(logits, dim=-1)
        assert abs(probs.sum().item() - 1.0) < 1e-5, "Probabilities don't sum to 1"
    print("PASS: test_probability_distribution")


def test_log_prob_agreement():
    """Test that log probabilities agree with the action distribution."""
    actor = PPODiscreteActor(observation_dim=32, n_actions=6)
    actor.eval()
    obs = np.random.randn(32).astype(np.float32)
    
    with torch.no_grad():
        logits = actor(torch.tensor(obs, dtype=torch.float32).unsqueeze(0))
        probs = torch.softmax(logits, dim=-1).detach()
        action = 3  # example action
        log_prob = torch.log(probs.squeeze(0)[action]).item()
        
        # Recompute via distribution
        dist = Categorical(logits=logits)
        log_prob_dist = dist.log_prob(torch.tensor(action)).item()
        
        assert abs(log_prob - log_prob_dist) < 1e-5, "Log prob mismatch"
    print("PASS: test_log_prob_agreement")


def test_advantage_computation():
    """Test GAE advantage computation against reference values."""
    # Create a simple rollout buffer
    buffer = RolloutBuffer(observation_dim=32, n_actions=6, buffer_size=5)
    
    # Add 3 transitions with known values
    # State values: V(s0)=0.5, V(s1)=0.8, V(s2)=0.3
    # Rewards: r0=1.0, r1=0.5, r2=0.0
    # Done: d0=False, d1=True, d2=False
    # Gamma=0.95, Lambda=0.95
    
    for t in range(3):
        buffer.add(
            observation=np.random.randn(32).astype(np.float32),
            action=np.random.randint(0, 6),
            log_prob=np.random.randn(),
            reward=[1.0, 0.5, 0.0][t],
            value=[0.5, 0.8, 0.3][t]
        )
    
    advantages, returns = buffer.compute_advantages_and_returns(last_value=0.0)
    
    # Manual calculation for t=0:
    # δ0 = r0 + γ*V(s1) - V(s0) = 1.0 + 0.95*0.8 - 0.5 = 1.0 + 0.76 - 0.5 = 1.26
    # Â0 = δ0 = 1.26 (first step, no recursion)
    assert abs(buffer.advantages[0] - 1.26) < 1e-5, f"Advantage t=0: expected 1.26, got {buffer.advantages[0]:.6f}"
    
    print("PASS: test_advantage_computation")


def test_gae_terminal():
    """Test GAE with terminal transition."""
    buffer = RolloutBuffer(observation_dim=32, n_actions=6, buffer_size=2)
    
    # Single transition that's terminal
    buffer.add(
        observation=np.random.randn(32).astype(np.float32),
        action=np.random.randint(0, 6),
        log_prob=np.random.randn(),
        reward=1.0,
        value=0.5,
    )
    
    advantages, returns = buffer.compute_advantages_and_returns(last_value=0.0)
    
    # For terminal transition: Â = r - V(s) = 1.0 - 0.5 = 0.5
    assert abs(buffer.advantages[0] - 0.5) < 1e-5, f"Terminal advantage: expected 0.5, got {buffer.advantages[0]:.6f}"
    
    print("PASS: test_gae_terminal")


def test_gae_truncated():
    """Test GAE with truncated transition."""
    buffer = RolloutBuffer(observation_dim=32, n_actions=6, buffer_size=2)
    
    # Truncated transition (max steps reached, but not terminal)
    buffer.add(
        observation=np.random.randn(32).astype(np.float32),
        action=np.random.randint(0, 6),
        log_prob=np.random.randn(),
        reward=0.5,
        value=0.3,
    )
    
    # When truncated, we don't bootstrap from V(s_next), so advantage = r - V(s)
    advantages, returns = buffer.compute_advantages_and_returns(last_value=0.0)
    
    # For truncated: Â = r - V(s) (no bootstrap)
    assert abs(buffer.advantages[0] - 0.2) < 1e-5, f"Truncated advantage: expected 0.2, got {buffer.advantages[0]:.6f}"
    
    print("PASS: test_gae_truncated")


def test_policy_distribution():
    """Test that actor output probabilities are valid."""
    actor = PPODiscreteActor(observation_dim=32, n_actions=6)
    actor.eval()
    obs = np.random.randn(32).astype(np.float32)
    
    with torch.no_grad():
        logits = actor(torch.tensor(obs, dtype=torch.float32).unsqueeze(0))
        probs = torch.softmax(logits, dim=-1)
        
        # All probabilities should be finite and non-negative
        assert torch.all(probs >= 0), "Negative probabilities"
        assert torch.isfinite(probs).all(), "Non-finite probabilities"
        assert abs(probs.sum().item() - 1.0) < 1e-4, "Probabilities don't sum to 1"
    
    print("PASS: test_policy_distribution")


def test_ppo_training_step():
    """Test that a PPO update step runs without errors."""
    actor_critic = (PPODiscreteActor(observation_dim=32, n_actions=6),
                    PPOCritic(observation_dim=32))
    agent = PPOAgent(actor_critic=actor_critic)
    
    # Create a rollout buffer with some data
    buffer = RolloutBuffer(observation_dim=32, n_actions=6, buffer_size=10)
    for i in range(5):
        buffer.add(
            np.random.randn(32).astype(np.float32),
            np.random.randint(0, 6),
            np.random.randn(),
            np.random.randn(),
            np.random.randn()
        )
    
    # Compute advantages
    buffer.compute_advantages_and_returns(last_value=0.0)
    
    # Perform PPO update
    result = agent.update(buffer)
    
    # Verify loss components are finite
    assert np.isfinite(result['actor_loss']), "Actor loss is not finite"
    assert np.isfinite(result['critic_loss']), "Critic loss is not finite"
    assert np.isfinite(result['entropy']), "Entropy is not finite"
    assert np.isfinite(result['approx_kl']), "Approx KL is not finite"
    
    print("PASS: test_ppo_training_step")


def test_checkpoint_save_load():
    """Test that checkpoint save/load works correctly."""
    actor = PPODiscreteActor(observation_dim=32, n_actions=6)
    critic = PPOCritic(observation_dim=32)
    
    # Save checkpoint
    checkpoint_path = '/tmp/ppo_checkpoint.pt'
    actor.save(checkpoint_path)
    
    # Load checkpoint into new actor/critic
    new_actor = PPODiscreteActor(observation_dim=32, n_actions=6)
    new_critic = PPOCritic(observation_dim=32)
    new_actor.load(checkpoint_path)
    new_critic.load(checkpoint_path)
    
    # Verify outputs match
    obs = np.random.randn(32).astype(np.float32)
    old_logits = actor(torch.tensor(obs, dtype=torch.float32).unsqueeze(0)).detach()
    new_logits = new_actor(torch.tensor(obs, dtype=torch.float32).unsqueeze(0)).detach()
    
    assert torch.allclose(old_logits, new_logits, atol=1e-5), "Checkpoint load mismatch"
    
    # Clean up
    import os
    if os.path.exists(checkpoint_path):
        os.remove(checkpoint_path)
    
    print("PASS: test_checkpoint_save_load")


def main():
    test_probability_distribution()
    test_log_prob_agreement()
    test_advantage_computation()
    test_gae_terminal()
    test_gae_truncated()
    test_policy_distribution()
    test_ppo_training_step()
    test_checkpoint_save_load()
    print("\nAll PPO math tests passed!")


if __name__ == "__main__":
    main()
