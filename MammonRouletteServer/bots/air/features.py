# -*- encoding: utf-8 -*-

from __future__ import annotations

import numpy as np

PROP_VOCAB = (
    "手铐",
    "锯子",
    "邀请函",
    "花生",
    "巧克力",
    "香烟",
    "红牛",
    "放大镜",
    "口红",
    "扑克",
    "转盘",
    "牛奶",
    "止疼药",
    "烟花",
    "金币",
    "和你爆了",
)

EFFECT_VOCAB = ("束缚", "神经麻痹")

MAX_PLAYERS = 8
MAX_ACTIONS = 256

GLOBAL_DIM = 10
PLAYER_DIM = 4 + len(PROP_VOCAB) + len(EFFECT_VOCAB)
FEATURE_DIM = GLOBAL_DIM + MAX_PLAYERS * PLAYER_DIM


def _clip(value, low, high):
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = low
    return max(low, min(high, value))


def _player_slots(state: dict) -> list[dict]:
    players = state.get("players", [])
    shooter_id = state.get("shooter")
    self_player = None
    for player in players:
        if player.get("is_shooter") or player.get("id") == shooter_id:
            self_player = player
            break
    if self_player is None and players:
        self_player = players[0]
    others = [p for p in players if p is not self_player and not p.get("is_dead", False)]
    others.sort(key=lambda p: (_clip(p.get("hp", 0), 0, 6), str(p.get("id", ""))))
    slots = ([self_player] if self_player is not None else []) + others
    return slots


def _player_vector(player: dict | None) -> list[float]:
    if player is None:
        return [0.0] * PLAYER_DIM
    props = list(player.get("props", []))
    effects = dict(player.get("effects", []) or [])
    prop_counts = [_clip(props.count(name), 0, 3) for name in PROP_VOCAB]
    effect_counts = [_clip(effects.get(name, 0), 0, 3) for name in EFFECT_VOCAB]
    return [
        float(_clip(player.get("hp", 0), 0, 6)),
        float(_clip(player.get("actions", 0), 0, 2)),
        float(int(bool(player.get("is_shooter", False)))),
        float(int(bool(player.get("is_dead", False)))),
        *prop_counts,
        *effect_counts,
    ]


def encode_state(state: dict) -> np.ndarray:
    """返回 shape=(FEATURE_DIM,) 的 float32 特征向量。"""
    vector: list[float] = [
        float(_clip(state.get("ammo_live", -1), -1, 6)),
        float(_clip(state.get("ammo_blank", -1), -1, 6)),
        float(_clip(state.get("ammo_total", -1), -1, 12)),
        float(_clip(state.get("bullet", -1), -1, 1)),
        float(_clip(state.get("dmg", 1), 1, 3)),
        float(int(bool(state.get("ammo_visible", False)))),
        float(int(bool(state.get("bullet_visible", False)))),
        float(_clip(state.get("player_count", 0), 0, MAX_PLAYERS)),
        float(_clip(state.get("alive_count", 0), 0, MAX_PLAYERS)),
        float(_clip(state.get("props_limit", 0), 0, 16)),
    ]
    slots = _player_slots(state)
    for index in range(MAX_PLAYERS):
        vector.extend(_player_vector(slots[index] if index < len(slots) else None))
    return np.asarray(vector, dtype=np.float32)


def action_mask(actions: list[dict], max_actions: int = MAX_ACTIONS) -> np.ndarray:
    """返回 shape=(max_actions,) 的合法动作掩码，合法为 1，其余为 0。"""
    mask = np.zeros(max_actions, dtype=np.float32)
    if actions:
        mask[: min(len(actions), max_actions)] = 1.0
    return mask
