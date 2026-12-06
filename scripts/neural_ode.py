"""A small bidirectional Neural ODE that fills gaps in CGM data.

The readings of an episode sit on a regular 5-minute grid. Between two grid
points the hidden state follows dh/dt = f(h), solved with one Euler step; at
an observed reading a GRU cell updates the state with the measured value
(an ODE-RNN, Rubanova et al. 2019). One pass runs forward in time, one
backward, and a linear layer turns both states into a glucose prediction.
"""

import numpy as np
import torch
from torch import nn

STEP_HOURS = 5 / 60


def episode_grid(minutes, glucose):
    """Place the readings of one episode on a 5-minute grid; empty slots are NaN."""
    index = np.round((minutes - minutes[0]) / 5).astype(int)
    grid = np.full(index[-1] + 1, np.nan)
    grid[index] = glucose
    return grid, index


class ODERNN(nn.Module):
    def __init__(self, hidden_size):
        super().__init__()
        self.hidden_size = hidden_size
        self.drift = nn.Sequential(
            nn.Linear(hidden_size, hidden_size), nn.Tanh(), nn.Linear(hidden_size, hidden_size)
        )
        self.update = nn.GRUCell(1, hidden_size)

    def forward(self, y, observed):
        """Return the hidden state just before each reading is seen."""
        h = y.new_zeros(y.shape[0], self.hidden_size)
        states = []
        for t in range(y.shape[1]):
            h = h + STEP_HOURS * self.drift(h)
            states.append(h)
            h = torch.where(observed[:, t, None], self.update(y[:, t, None], h), h)
        return torch.stack(states, dim=1)


class BiNeuralODE(nn.Module):
    def __init__(self, hidden_size):
        super().__init__()
        self.forward_pass = ODERNN(hidden_size)
        self.backward_pass = ODERNN(hidden_size)
        self.readout = nn.Linear(2 * hidden_size, 1)

    def forward(self, y, observed):
        """y: scaled glucose (batch, time); observed: True where y may be used."""
        y = torch.where(observed, y, 0.0)
        h_forward = self.forward_pass(y, observed)
        h_backward = self.backward_pass(y.flip(1), observed.flip(1)).flip(1)
        return self.readout(torch.cat([h_forward, h_backward], dim=-1)).squeeze(-1)
