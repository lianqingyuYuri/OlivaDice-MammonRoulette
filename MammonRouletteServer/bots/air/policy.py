# -*- encoding: utf-8 -*-

from __future__ import annotations

import os

import torch
from torch import nn

from .features import FEATURE_DIM, MAX_ACTIONS


class ActorCritic(nn.Module):
    def __init__(self, input_dim: int = FEATURE_DIM, action_dim: int = MAX_ACTIONS, hidden: int = 256):
        super().__init__()
        self.fc1 = nn.Linear(input_dim, hidden)
        self.fc2 = nn.Linear(hidden, hidden)
        self.actor = nn.Linear(hidden, action_dim)
        self.critic = nn.Linear(hidden, 1)
        self.activation = nn.Tanh()

    def forward(self, x: torch.Tensor):
        hidden = self.activation(self.fc1(x))
        hidden = self.activation(self.fc2(hidden))
        logits = self.actor(hidden)
        value = self.critic(hidden)
        return logits, value


def masked_logits(logits: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    """把非法/填充动作的 logit 置为极小值。"""
    return logits.masked_fill(mask <= 0.0, -1e9)


def greedy_action(logits: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    """贪心选择动作。"""
    return masked_logits(logits, mask).argmax(dim=-1)


def save_policy(policy: ActorCritic, path: str, config: dict | None = None) -> None:
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    torch.save(
        {
            "policy_state_dict": policy.state_dict(),
            "config": config or {},
            "input_dim": FEATURE_DIM,
            "action_dim": MAX_ACTIONS,
        },
        path,
    )


def load_policy(policy: ActorCritic, path: str) -> dict:
    checkpoint = torch.load(path, map_location="cpu")
    policy.load_state_dict(checkpoint["policy_state_dict"])
    return checkpoint.get("config", {})
