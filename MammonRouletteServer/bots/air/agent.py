# -*- encoding: utf-8 -*-

from __future__ import annotations

import os

import torch

from . import duel, features
from .policy import ActorCritic, greedy_action, load_policy, save_policy

BOT_MODEL = "Air"
MODEL_FILE = "air"

_policy = None
_model_dir = None
_config = {}


def configure(model_dir: str) -> None:
    global _model_dir
    _model_dir = model_dir


def load() -> None:
    global _policy, _config
    policy = ActorCritic()
    model_path = os.path.join(_model_dir or ".", MODEL_FILE)
    if not os.path.isfile(model_path):
        raise FileNotFoundError(f"Air model not found: {os.path.abspath(model_path)}")
    config = load_policy(policy, model_path)
    if config.get("version") != duel.VERSION or config.get("props") != duel.PROPS:
        raise ValueError("Air 模型版本或道具表不匹配")
    _policy, _config = policy.eval(), config


def save() -> None:
    model_path = os.path.join(_model_dir or ".", MODEL_FILE)
    if _policy is not None:
        save_policy(_policy, model_path, _config)


def act(payload: dict) -> int:
    state = payload["state"]
    actions = payload["actions"]
    if _policy is None:
        load()
    assert _policy is not None
    ids = None
    if _config.get("version") == duel.VERSION:
        keys = [(a["kind"], a["prop"], a["slot"]) for a in actions]
        feature, mask, ids = duel.encode(state, keys)
    else:
        feature = features.encode_state(state)
        mask = features.action_mask(actions)
    with torch.no_grad():
        logits, _value = _policy(torch.from_numpy(feature).unsqueeze(0))
    idx = int(greedy_action(logits, torch.from_numpy(mask).unsqueeze(0)).item())
    return ids.index(idx) if ids is not None else idx
