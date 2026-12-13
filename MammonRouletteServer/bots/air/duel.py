"""双人道具局的公开特征和稳定动作编号。"""

import numpy as np

from .features import PROP_VOCAB, FEATURE_DIM, MAX_ACTIONS

PROPS = PROP_VOCAB[:14]
KEYS = (("shoot", None, -1), ("shoot", None, 0)) + tuple(("use_prop", p, slot) for p in PROPS for slot in (-1, 0))
IDS = {k: i for i, k in enumerate(KEYS)}
VERSION = "air-duel-1"


def encode(state, keys):
    if state["mode_name"] != "道具" or state["player_count"] != 2 or state["alive_count"] != 2:
        raise ValueError("Air 模型只支持双人道具局")
    ids = [IDS[k] for k in keys]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("empty or duplicate actions")
    mask = np.zeros(MAX_ACTIONS, dtype=np.float32)
    mask[ids] = 1
    me, other = sorted(state["players"], key=lambda pl: not pl["is_shooter"])
    live, blank = state["ammo_live"], state["ammo_blank"]
    b = state["bullet"]
    p = b if b >= 0 else live / max(1, live + blank) if live >= 0 else 0.5
    events = state["props_event"]
    x = [
        p,
        b == 0,
        b == 1,
        b < 0,
        live / 4,
        blank / 4,
        live == 1,
        blank == 1,
        live < 0,
        p < 0.5,
        p < 0.67,
        p < 0.8,
        p < 0.4,
        p >= 1,
        other["actions"] < 0,
        "锯子" in events,
        "放大镜" in events,
        "扑克" in events,
        (me["hp"] - other["hp"]) / 4,
        other["hp"] <= 2 and "锯子" in me["props"],
    ]
    for pl in (me, other):
        hp = pl["hp"]
        props = pl["props"]
        effects = dict(pl["effects"])
        x.extend(
            [
                hp / 5,
                hp == 1,
                hp == 2,
                len(props) / 6,
                not props,
                "神经麻痹" in effects,
                effects.get("神经麻痹", 0),
                "束缚" in effects,
            ]
        )
        x.extend(props.count(prop) * 0.5 for prop in PROPS)
    vector = np.zeros(FEATURE_DIM, dtype=np.float32)
    vector[: len(x)] = x
    return vector, mask, ids
