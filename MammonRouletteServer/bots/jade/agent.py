"""从桥接提供的可见状态选择合法动作。"""

import json
from pathlib import Path
from typing import NamedTuple

from .duel import DuelStrategy, duel_action

BOT_MODEL = "死玉"


class Strategy(NamedTuple):
    risk: float
    saw: float
    invert: bool
    shop: str


MODEL_FILE = "jade"
GENERAL = Strategy(0.3, 0.6, False, "手铐")


def read_model(path: Path) -> Strategy | DuelStrategy:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") not in (1, 2) or data.get("bot_model") != BOT_MODEL:
        raise ValueError(f"死玉模型版本或名称不匹配: {path}")
    try:
        schema = DuelStrategy if data["version"] == 2 else Strategy
        policy = schema(**data["hero_duel"])
    except (KeyError, TypeError) as exc:
        raise ValueError(f"死玉模型字段不完整: {path}") from exc
    if isinstance(policy, DuelStrategy):
        for key, value in policy._asdict().items():
            if key == "danger_hp":
                valid = type(value) is int and 0 <= value <= 6
            else:
                valid = type(value) in (float, int) and 0 <= value <= 1
            if not valid:
                raise ValueError(f"死玉模型参数无效: {key}")
        return policy
    if (
        any(type(v) not in (int, float) or not 0 <= v <= 1 for v in (policy.risk, policy.saw))
        or type(policy.invert) is not bool
        or policy.shop not in ("放大镜", "手铐")
    ):
        raise ValueError(f"死玉模型参数无效: {path}")
    return policy


_model_dir: str | None = None
_policy: Strategy | DuelStrategy | None = None


def configure(model_dir: str) -> None:
    global _model_dir, _policy
    _model_dir = model_dir
    _policy = None


def load() -> None:
    global _policy
    path = Path(_model_dir or ".") / MODEL_FILE
    if not path.is_file():
        raise FileNotFoundError(f"Jade model not found: {path.resolve()}")
    _policy = read_model(path)


def act(payload: dict) -> int:
    if _policy is None:
        load()
    assert _policy is not None
    keys = [(a["kind"], a["prop"], a["slot"]) for a in payload["actions"]]
    return choose(payload["state"], keys, _policy)


def choose(state, keys, hero: Strategy | DuelStrategy):
    indices = {key: i for i, key in enumerate(keys)}
    me = next(p for p in state["players"] if p["id"] == state["shooter"])
    # 与 GameState._others 使用相同的槽位排序，6 点以上按 ID 排列。
    foes = sorted(
        (p for p in state["players"] if p != me and not p["is_dead"]),
        key=lambda p: (max(0, min(6, p["hp"])), p["id"]),
    )
    if not foes:
        return indices["shoot", None, -1]
    mode = state["mode_name"]
    duel = mode == "勇者" and state["player_count"] == 2
    if duel and isinstance(hero, DuelStrategy):
        return duel_action(state, indices, me, foes[0], hero)
    policy = hero if duel else GENERAL
    props = me["props"]
    free = (state["props_limit"] or 999) - len(props)
    events = state["props_event"]
    visible = state["bullet_visible"]
    prob = 0.5
    if visible:
        prob = state["bullet"]
    elif state["ammo_visible"] and state["ammo_total"] > 0:
        prob = state["ammo_live"] / state["ammo_total"]
    elif duel and "扑克" in events:
        # 本策略仅在确认实弹时反转，反转后立即兑现抽牌。
        return indices["shoot", None, -1]
    if mode == "赌徒":
        prob = (1 + prob) / 3

    target = min(range(len(foes)), key=lambda i: foes[i]["hp"])
    attack = indices["shoot", None, target]
    damage = state["dmg"] + int("锯子" in events)
    if prob == 1 and foes[target]["hp"] <= damage:
        return attack

    priorities = []

    def use(prop, slot=-1):
        priorities.append(("use_prop", prop, slot))

    def buy(prop):
        if prop not in props and prop not in events:
            priorities.append(("purchase", prop, -1))

    use("红牛")
    if free >= 2:
        use("牛奶")
    loot = [sum(p not in ("金币", "口红") for p in foe["props"]) for foe in foes]
    use("口红", loot.index(max(loot)) if any(loot) else -1)
    if not visible:
        use("放大镜")
    if prob == 0:
        priorities.append(("shoot", None, -1))

    order = state["order"]
    turn = order.index(me["id"])
    upcoming = sorted(range(len(foes)), key=lambda i: (order.index(foes[i]["id"]) - turn) % len(order))
    for slot in upcoming:
        use("手铐", slot)
    if prob == 1 and foes[target]["hp"] <= damage + 1:
        use("锯子")
        buy("锯子")
    if duel and policy.invert and prob == 1 and free >= 1 and "锯子" not in events:
        use("扑克")
    if prob >= policy.saw:
        use("锯子")
    if "金币" in props:
        if not visible and policy.shop == "放大镜":
            buy("放大镜")
        if any("束缚" not in dict(foe["effects"]) for foe in foes):
            buy("手铐")
        if not visible:
            buy("放大镜")
        if prob >= policy.saw:
            buy("锯子")
        buy("红牛")
    if not visible and "锯子" not in events:
        if mode == "勇者" and prob <= 0.6:
            use("花生")
        elif prob >= 0.5:
            use("香烟")
            use("巧克力")
        if free >= 2 and prob < 0.65:
            use("邀请函")
    if free >= 2 and all(p["actions"] < 0 for p in foes):
        use("邀请函")
    threshold = policy.risk if duel else (0.45 if mode == "勇者" else policy.risk)
    if mode == "赌徒" and visible and not state["bullet"]:
        threshold = 0.4
    if me["hp"] <= damage + int(mode in ("勇者", "赌徒")) or "锯子" in events:
        threshold = 0
    if prob <= threshold:
        priorities.append(("shoot", None, -1))
    return next((indices[key] for key in priorities if key in indices), attack)
