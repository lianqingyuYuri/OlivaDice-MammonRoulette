# -*- encoding: utf-8 -*-

from __future__ import annotations

import os

import torch

from . import features
from .policy import ActorCritic, greedy_action, load_policy, save_policy

BOT_MODEL = "死玉"

_policy = None
_model_dir = None


def configure(model_dir: str) -> None:
    global _model_dir
    _model_dir = model_dir


def load() -> None:
    global _policy
    if _policy is None:
        _policy = ActorCritic()
    model_path = os.path.join(_model_dir or ".", BOT_MODEL)
    if os.path.isfile(model_path):
        load_policy(_policy, model_path)
    else:
        print(f"[agent] model not found at {model_path}, using random policy")
    _policy.eval()


def save() -> None:
    model_path = os.path.join(_model_dir or ".", BOT_MODEL)
    if _policy is not None:
        save_policy(_policy, model_path)


def act(payload: dict) -> int:
    state = payload["state"]
    actions = payload["actions"]
    feature = features.encode_state(state)
    mask = features.action_mask(actions)
    if _policy is None:
        load()
    assert _policy is not None
    with torch.no_grad():
        logits, _value = _policy(torch.from_numpy(feature).unsqueeze(0))
    return int(greedy_action(logits, torch.from_numpy(mask).unsqueeze(0)).item())
