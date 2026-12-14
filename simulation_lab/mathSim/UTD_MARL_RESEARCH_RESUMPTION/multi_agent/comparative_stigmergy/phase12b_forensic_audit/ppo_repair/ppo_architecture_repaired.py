# PPO Architecture for UTD-MARL Environment
"""
Implements Proximal Policy Optimization with actor-critic architecture.
Designed for the UTD-MARL environment with discrete action space (6 actions)
and 32-dimensional observations.

Key properties:
- Discrete action space: 6 actions (HARVEST, REST, MOVE_N/S/E/W)
- Observation space: 32-dim float32 box
- Centralized critic option (global state) or decentralized (per-agent observations)
- Standard PPO mathematics with clipping, entropy, GAE
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical


# ============================================================
# Actor Network
# ============================================================

class PPODiscreteActor(nn.Module):
    """
    Actor network for discrete action space (6 actions).

    Phase 12B repair: the input layer accepts the ACTUAL observation dimension.
    The original `nn.Linear(32, observation_dim)` projection was dimensionally
    inverted (it expects a 32-D input) and broke every native low-dimensional
    input (A1/A2=12, B=17, D=7).  No padding/truncation is applied: `forward`
    asserts the incoming feature width equals `observation_dim`.
    """
    def __init__(self, observation_dim=6, hidden_dim=64, n_actions=6):
        super().__init__()
        self.observation_dim = observation_dim
        self.n_actions = n_actions
        self.hidden_dim = hidden_dim
        self.feature_extractor = nn.Sequential(
            nn.Linear(self.observation_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )
        self.action_head = nn.Linear(hidden_dim, n_actions)
        self._initialize_weights()

    def _initialize_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight, gain=nn.init.calculate_gain('relu'))
                nn.init.zeros_(m.bias)

    def save(self, path):
        """Save actor state dict to file."""
        torch.save(self.state_dict(), path)

    def load(self, path):
        """Load actor state dict from file."""
        self.load_state_dict(torch.load(path, map_location='cpu'), strict=False)

    def forward(self, observation):
        if not isinstance(observation, torch.Tensor):
            observation = torch.tensor(observation, dtype=torch.float32)
        if observation.dim() == 1:
            observation = observation.unsqueeze(0)
            squeeze = True
        else:
            squeeze = False
        if observation.shape[-1] != self.observation_dim:
            raise ValueError(
                f"PPODiscreteActor expected observation_dim={self.observation_dim}, "
                f"got last dimension {observation.shape[-1]}")
        features = self.feature_extractor(observation)
        logits = self.action_head(features)
        if squeeze:
            logits = logits.squeeze(0)
        return logits

# ============================================================
# Critic Network
# ============================================================

class PPOCritic(nn.Module):
    """
    Critic network.

    Phase 12B repair: the input layer accepts the ACTUAL observation dimension and
    the hidden layers are consistently sized from `hidden_dim`.  The original had the
    same inverted 32->observation_dim projection as the actor, and a second layer
    `nn.Linear(hidden_dim, 64)` that mismatched when hidden_dim != 64.
    """
    def __init__(self, observation_dim=6, hidden_dim=64, normalize=True):
        super().__init__()
        self.normalize = normalize
        self.observation_dim = observation_dim
        self.hidden_dim = hidden_dim
        self.feature_extractor = nn.Sequential(
            nn.Linear(self.observation_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )
        self.value_head = nn.Linear(hidden_dim, 1)
        self._initialize_weights()

    def _initialize_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight, gain=nn.init.calculate_gain('relu'))
                nn.init.zeros_(m.bias)

    def save(self, path):
        """Save actor state dict to file."""
        torch.save(self.state_dict(), path)

    def load(self, path):
        """Load actor state dict from file."""
        self.load_state_dict(torch.load(path, map_location='cpu'), strict=False)

    def forward(self, observation):
        if not isinstance(observation, torch.Tensor):
            observation = torch.tensor(observation, dtype=torch.float32)
        if observation.dim() == 1:
            observation = observation.unsqueeze(0)
            squeeze = True
        else:
            squeeze = False
        if observation.shape[-1] != self.observation_dim:
            raise ValueError(
                f"PPOCritic expected observation_dim={self.observation_dim}, "
                f"got last dimension {observation.shape[-1]}")
        features = self.feature_extractor(observation)
        value = self.value_head(features)
        if squeeze:
            value = value.squeeze(0)
        return value

# ============================================================
# Rollout Buffer
# ============================================================

class RolloutBuffer:
    """
    Stores trajectories for PPO training.
    Stores transitions (obs, action, log_prob, reward, value, done, truncated)
    and computes GAE advantages and returns.
    
    Advantage estimator can be 'one_step_td' or 'gae'.
    """
    def __init__(self, observation_dim, n_actions, buffer_size, gamma=0.95, lam=0.95, estimator='one_step_td'):
        self.observation_dim = observation_dim
        self.n_actions = n_actions
        self.buffer_size = buffer_size
        self.gamma = gamma
        self.lam = lam
        self.estimator = estimator
 
        # Pre-allocate arrays
        self.observations = np.zeros((buffer_size, observation_dim), dtype=np.float32)
        self.actions = np.zeros(buffer_size, dtype=np.int32)
        self.log_probs = np.zeros(buffer_size, dtype=np.float32)
        self.rewards = np.zeros(buffer_size, dtype=np.float32)
        self.values = np.zeros(buffer_size, dtype=np.float32)
        self.dones = np.zeros(buffer_size, dtype=np.float32)      # termination flag
        self.truncations = np.zeros(buffer_size, dtype=np.float32) # truncation flag
        self.agent_ids = np.zeros(buffer_size, dtype=np.int32)
        self.episode_ids = np.zeros(buffer_size, dtype=np.int32)

        self.pos = 0
        self.full = False

    def add(self, observation, action, log_prob, reward, value, done=False, truncated=False, agent_id=0, episode_id=0):
        """Add a transition to the buffer."""
        if self.pos >= self.buffer_size:
            self.full = True
            return
        self.observations[self.pos] = observation
        self.actions[self.pos] = action
        self.log_probs[self.pos] = log_prob
        self.rewards[self.pos] = reward
        self.values[self.pos] = value
        self.dones[self.pos] = done
        self.truncations[self.pos] = truncated
        self.agent_ids[self.pos] = agent_id
        self.episode_ids[self.pos] = episode_id
        self.pos += 1

    def get_storage_info(self):
        """Return current storage status."""
        return self.pos, self.full

    def reset(self):
        """Reset buffer pointers."""
        self.pos = 0
        self.full = False

    def compute_advantages_and_returns(self, last_value=0.0):
        """
        Compute advantages and returns using the configured estimator.
        
        Estimator options:
        - 'one_step_td': One-step Temporal Difference advantage
          â_t = r_t + γV(s_{t+1}) - V(s_t)
        - 'gae': Generalized Advantage Estimation
          â_t = δ_t + γλ(1-d_t)â_{t+1}
          where δ_t = r_t + γV(s_{t+1}) - V(s_t)
        
        Terminal and truncation handling:
        - If transition t is terminal (done[t]=True), V(s_{t+1}) = 0, â_t = r_t - V(s_t)
        - If transition t is truncated (truncations[t]=True), V(s_{t+1}) = 0, â_t = r_t - V(s_t)
        - For GAE with truncation: the truncation mask stops the advantage bootstrap
          but the time-limit truncation is NOT treated as a genuine terminal state
          for the GAE recursion (the recursion stops at the truncation point).
        
        Returns:
            advantages: numpy array of shape (buffer_size,)
            returns: numpy array of shape (buffer_size,) (advantage + value)
        """
        advantages = np.zeros(self.buffer_size, dtype=np.float32)
        
        if self.estimator == 'one_step_td':
            # --- One-step TD advantage ---
            for t in range(self.buffer_size):
                # Determine if next state is terminal/truncated
                done_t = self.dones[t]
                truncated_t = self.truncations[t]
                
                # If transition is terminal, next value is 0
                if done_t:
                    next_value = 0.0
                elif truncated_t:
                    # Time-limit truncation: bootstrap from final observation value
                    if t + 1 < self.buffer_size:
                        next_value = self.values[t + 1]
                    else:
                        next_value = self.values[t]
                else:
                    # Use the next state's value from the buffer, or last_value for the final step
                    if t + 1 < self.buffer_size:
                        next_value = self.values[t + 1]
                    else:
                        next_value = last_value
                
                # TD error (one-step advantage)
                advantages[t] = self.rewards[t] + self.gamma * next_value - self.values[t]
        
        elif self.estimator == 'gae':
            # --- Generalized Advantage Estimation ---
            # GAE backward recursion: â_t = δ_t + γλ(1-d_t)â_{t+1}
            # where δ_t = r_t + γV(s_{t+1}) - V(s_t)
            # and d_t = done[t] or truncations[t] (terminal/truncation mask)
            
            # Initialize â_T = 0
            last_gae = 0.0
            
            for t in reversed(range(self.buffer_size)):
                # Determine if next state is terminal/truncated
                done_t = self.dones[t]
                truncated_t = self.truncations[t]
                
                # The advantage recursion stops at terminal/truncated transitions
                # (1 - done_t - truncation_t) gates the recursion
                non_terminal_gate = 1.0 - done_t - truncated_t + done_t * truncated_t  # both can't happen simultaneously
                
                # For GAE, we need V(s_{t+1})
                # If transition t is terminal, V(s_{t+1}) = 0
                # If transition t is truncated, V(s_{t+1}) = 0 (no bootstrap from time-limit)
                if done_t or truncated_t:
                    next_value = 0.0
                else:
                    if t + 1 < self.buffer_size:
                        next_value = self.values[t + 1]
                    else:
                        next_value = last_value
                
                # TD residual: δ_t = r_t + γV(s_{t+1}) - V(s_t)
                delta = self.rewards[t] + self.gamma * next_value - self.values[t]
                
                # GAE recursion: â_t = δ_t + γλ(1 - done_t - truncation_t)â_{t+1}
                # The recursion is gated by the non-terminal flag
                # Note: for truncation, we still bootstrap from V(s_{t+1}) but stop the
                # recursion at the truncation point per the MDP semantics
                last_gae = delta + self.gamma * self.lam * non_terminal_gate * last_gae
                advantages[t] = last_gae
        
        # Returns = advantages + values
        returns = advantages + self.values
        
        # Store as instance attributes
        self.advantages = advantages
        self.returns = returns
        
        return advantages, returns

# ============================================================
# PPO Agent
# ============================================================

class PPOAgent:
    """
    PPO agent with actor-critic architecture.
    Handles training updates, checkpoint save/load, and policy operations.
    """
    def __init__(self, actor_critic=None, actor=None, critic=None, lr=3e-4, gamma=0.95, lam=0.95, 
                 clip_epsilon=0.2, entropy_coeff=0.01, value_coeff=0.5,
                 grad_clip=0.5, device='cpu'):
        # Accept either actor_critic tuple or separate actor/critic
        if actor_critic is not None:
            self.actor = actor_critic[0]
            self.critic = actor_critic[1]
        elif actor is not None and critic is not None:
            self.actor = actor
            self.critic = critic
        else:
            raise ValueError("Either actor_critic tuple or separate actor and critic must be provided")
        
        self.gamma = gamma
        self.lam = lam
        self.clip_epsilon = clip_epsilon
        self.entropy_coeff = entropy_coeff
        self.value_coeff = value_coeff
        self.grad_clip = grad_clip
        self.device = device
        
        # Optimizer: separate optimizers for actor and critic
        self.actor_optimizer = torch.optim.Adam(self.actor.parameters(), lr=lr)
        self.critic_optimizer = torch.optim.Adam(self.critic.parameters(), lr=lr)
        
        # Training counters
        self.total_steps = 0
        self.update_count = 0
        self.epoch = 0
        
        # RNG state for reproducibility
        self.rng_state = None
        self.critic_rng_state = None

    def select_action(self, observation, deterministic=False):
        """Select an action given an observation."""
        with torch.no_grad():
            logits = self.actor(observation)
            # Build the distribution once so log_prob is defined on both paths.
            dist = Categorical(logits=logits)

            if deterministic:
                action = torch.argmax(dist.probs, dim=-1)
            else:
                action = dist.sample()

            # Log probability of the selected action
            log_prob = dist.log_prob(action).item()

        return action.item(), log_prob

    def update(self, buffer, epochs=3, mini_batch_size=64):
        """Perform PPO update using rollout buffer data."""
        n_transitions = buffer.get_storage_info()[0]
        if n_transitions < 2:
            return None
        
        # Get data from buffer
        observations = buffer.observations[:n_transitions]
        actions = buffer.actions[:n_transitions]
        old_log_probs = buffer.log_probs[:n_transitions]
        rewards = buffer.rewards[:n_transitions]
        values = buffer.values[:n_transitions]
        dones = buffer.dones[:n_transitions]
        truncations = buffer.truncations[:n_transitions]
        agent_ids = buffer.agent_ids[:n_transitions]
        episode_ids = buffer.episode_ids[:n_transitions]
        
        # Compute advantages and returns
        advantages, returns = buffer.compute_advantages_and_returns(last_value=0.0)
        # Normalize advantages (standard PPO stabilization; prevents premature collapse)
        if advantages.size > 1:
            advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
        
        # Convert to tensors
        observations = torch.tensor(observations, dtype=torch.float32).to(self.device)
        actions = torch.tensor(actions, dtype=torch.int64).to(self.device)
        old_log_probs = torch.tensor(old_log_probs, dtype=torch.float32).to(self.device)
        advantages = torch.tensor(advantages, dtype=torch.float32).to(self.device)
        returns = torch.tensor(returns, dtype=torch.float32).to(self.device)
        
        # Calculate number of mini-batches
        n_minibatches = n_transitions // mini_batch_size
        if n_minibatches == 0:
            n_minibatches = 1
            mini_batch_size = n_transitions
        
        # PPO update epochs
        for epoch in range(epochs):
            # Create random minibatch indices
            permutation = np.random.permutation(n_transitions)
            
            for i in range(n_minibatches):
                # Get minibatch indices
                start = i * mini_batch_size
                end = min(start + mini_batch_size, n_transitions)
                mb_indices = permutation[start:end]
                
                mb_observations = observations[mb_indices]
                mb_actions = actions[mb_indices]
                mb_old_log_probs = old_log_probs[mb_indices]
                mb_advantages = advantages[mb_indices]
                mb_returns = returns[mb_indices]
                
                # --- Critic update ---
                # Value function loss: MSE between predicted values and returns
                values_pred = self.critic(mb_observations).squeeze(-1)
                critic_loss = nn.MSELoss()(values_pred, mb_returns)
                
                self.critic_optimizer.zero_grad()
                critic_loss.backward()
                # Gradient clipping
                if self.grad_clip > 0:
                    nn.utils.clip_grad_norm_(self.critic.parameters(), self.grad_clip)
                self.critic_optimizer.step()
                
                # --- Actor update ---
                # Get new logits and probabilities
                logits = self.actor(mb_observations)
                probs = torch.softmax(logits, dim=-1)
                dist = Categorical(logits=logits)
                # Per-sample log-prob (shape [B]); summing here collapsed the batch and broke the ratio.
                new_log_probs = dist.log_prob(mb_actions)
                
                # Ratio: new/old probability
                ratio = torch.exp(new_log_probs - mb_old_log_probs)
                
                # PPO clipped surrogate
                surr1 = ratio * mb_advantages
                surr2 = torch.clamp(ratio, 1.0 - self.clip_epsilon, 1.0 + self.clip_epsilon) * mb_advantages
                actor_loss = -torch.min(surr1, surr2).mean()
                
                # Entropy bonus
                entropy = dist.entropy().mean()
                
                # Total actor loss
                total_actor_loss = actor_loss - self.entropy_coeff * entropy
                
                self.actor_optimizer.zero_grad()
                total_actor_loss.backward()
                if self.grad_clip > 0:
                    nn.utils.clip_grad_norm_(self.actor.parameters(), self.grad_clip)
                self.actor_optimizer.step()
        
        self.update_count += 1
        self.epoch += 1
        
        return {
            'actor_loss': float(actor_loss.item()),
            'critic_loss': float(critic_loss.item()),
            'entropy': float(entropy.item()),
            'approx_kl': float(torch.mean(
                mb_old_log_probs - new_log_probs
            ).item()),
        }

    def save_checkpoint(self, path, buffer=None, advantage_estimator=None):
        """Save model, optimizer, metadata and (optionally) the rollout buffer.

        Phase 12B repair: the original referenced an undefined local name `buffer`
        while building `config`, so every call raised NameError.  The advantage
        estimator is now resolved explicitly (argument -> attached buffer -> agent
        default), and the rollout buffer is serialized only when one is supplied.
        """
        if advantage_estimator is None:
            advantage_estimator = (getattr(buffer, "estimator", None)
                                   or getattr(self, "advantage_estimator", "one_step_td"))
        checkpoint = {
            'actor_state_dict': self.actor.state_dict(),
            'critic_state_dict': self.critic.state_dict(),
            'actor_optimizer_state_dict': self.actor_optimizer.state_dict(),
            'critic_optimizer_state_dict': self.critic_optimizer.state_dict(),
            'total_steps': self.total_steps,
            'update_count': self.update_count,
            'epoch': self.epoch,
            'actor_params': {n: p.clone().detach() for n, p in self.actor.named_parameters()},
            'critic_params': {n: p.clone().detach() for n, p in self.critic.named_parameters()},
            'rng_state': getattr(self, 'rng_state', None),
            'critic_rng_state': getattr(self, 'critic_rng_state', None),
            'config': {
                'gamma': self.gamma,
                'lam': self.lam,
                'clip_epsilon': self.clip_epsilon,
                'entropy_coeff': self.entropy_coeff,
                'value_coeff': self.value_coeff,
                'grad_clip': self.grad_clip,
                'advantage_estimator': advantage_estimator,
                'actor_observation_dim': getattr(self.actor, 'observation_dim', None),
                'critic_observation_dim': getattr(self.critic, 'observation_dim', None),
            },
        }
        if buffer is not None:
            n = int(getattr(buffer, 'pos', buffer.buffer_size))
            checkpoint['rollout_buffer'] = {
                'observation_dim': buffer.observation_dim,
                'n_actions': buffer.n_actions,
                'buffer_size': buffer.buffer_size,
                'gamma': buffer.gamma,
                'lam': buffer.lam,
                'estimator': buffer.estimator,
                'pos': buffer.pos,
                'full': buffer.full,
                'observations': np.array(buffer.observations[:n], copy=True),
                'actions': np.array(buffer.actions[:n], copy=True),
                'log_probs': np.array(buffer.log_probs[:n], copy=True),
                'rewards': np.array(buffer.rewards[:n], copy=True),
                'values': np.array(buffer.values[:n], copy=True),
                'dones': np.array(buffer.dones[:n], copy=True),
                'truncations': np.array(buffer.truncations[:n], copy=True),
                'agent_ids': np.array(buffer.agent_ids[:n], copy=True),
                'episode_ids': np.array(buffer.episode_ids[:n], copy=True),
            }
        torch.save(checkpoint, path)
        return path

    def load_checkpoint(self, path, strict=True, restore_buffer=True):
        """Load checkpoint and restore model and optimizer state."""
        checkpoint = torch.load(path, map_location=self.device, weights_only=False)
        
        self.actor.load_state_dict(checkpoint['actor_state_dict'], strict=strict)
        self.critic.load_state_dict(checkpoint['critic_state_dict'], strict=strict)
        self.actor_optimizer.load_state_dict(checkpoint['actor_optimizer_state_dict'])
        self.critic_optimizer.load_state_dict(checkpoint['critic_optimizer_state_dict'])
        self.total_steps = checkpoint.get('total_steps', 0)
        self.update_count = checkpoint.get('update_count', 0)
        self.epoch = checkpoint.get('epoch', 0)
        self.rng_state = checkpoint.get('rng_state', None)
        self.critic_rng_state = checkpoint.get('critic_rng_state', None)
        
        # Verify parameters match
        actor_params_match = True
        critic_params_match = True
        
        saved_actor_params = checkpoint.get('actor_params', {})
        saved_critic_params = checkpoint.get('critic_params', {})
        
        for name, param in self.actor.named_parameters():
            if name in saved_actor_params:
                if not torch.allclose(param, saved_actor_params[name], rtol=1e-5, atol=1e-5):
                    actor_params_match = False
                    break
        
        for name, param in self.critic.named_parameters():
            if name in saved_critic_params:
                if not torch.allclose(param, saved_critic_params[name], rtol=1e-5, atol=1e-5):
                    critic_params_match = False
                    break
        
        return {
            'actor_params_match': actor_params_match,
            'critic_params_match': critic_params_match,
            'config': checkpoint.get('config', {}),
            'rollout_buffer': checkpoint.get('rollout_buffer') if restore_buffer else None,
        }