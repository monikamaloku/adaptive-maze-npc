"""Tabular Q-learning, written from scratch with NumPy (Watkins and Dayan, 1992).

The Q-table has one row per state and one column per action.
Q[s, a] = the total future reward the guard expects if it takes action a in
state s and then keeps acting well.
"""

from pathlib import Path

import numpy as np


class QAgent:
    """A Q-table plus the rules for choosing actions and learning from rewards."""

    def __init__(self, n_states, n_actions, alpha, gamma, rng):
        """Start with every Q-value at 0 (the guard knows nothing yet)."""
        self.q = np.zeros((n_states, n_actions))
        self.alpha = alpha
        self.gamma = gamma
        self.rng = rng

    def greedy_action(self, state):
        """The action with the highest Q-value; ties are broken at random."""
        row = self.q[state]
        best = np.flatnonzero(row == row.max())
        return int(self.rng.choice(best))

    def choose_action(self, state, epsilon):
        """Epsilon-greedy: random action with probability epsilon, else the best one."""
        if self.rng.random() < epsilon:
            return int(self.rng.integers(self.q.shape[1]))
        return self.greedy_action(state)

    def update(self, state, action, reward, next_state, done):
        """One Bellman update:  Q(s,a) += alpha * (target - Q(s,a)).

        target = reward                                  if the game really ended
        target = reward + gamma * max_a' Q(next_state, a')   otherwise
        """
        target = reward
        if not done:
            target += self.gamma * self.q[next_state].max()
        self.q[state, action] += self.alpha * (target - self.q[state, action])

    def save(self, path):
        """Save the Q-table as a .npy file (creates the folder if needed)."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        np.save(path, self.q)

    def load(self, path):
        """Load a Q-table saved with save()."""
        self.q = np.load(path)
