"""双人勇者。只使用当前对局公开的信息，返回桥接动作列表中的下标。"""

from functools import lru_cache
from typing import NamedTuple


class DuelStrategy(NamedTuple):
    risk: float
    saw: float
    peanut: float
    invitation: float
    wheel: float
    scope: float
    danger_hp: int
    draw_bonus: float


@lru_cache(maxsize=16384)
def _value(hp, enemy, live, blank, bonus, depth):
    if hp <= 0:
        return 0.0
    if enemy <= 0:
        return 1.0
    if not depth or not live:
        # 截断或重新装填时按生命比例估值，加上先行动的优势。
        return (hp + 0.65) / (hp + enemy + 0.65)
    return max(_options(hp, enemy, live, blank, bonus, depth))


def _options(hp, enemy, live, blank, bonus, depth=5):
    """近似比较两个动作。换人时反转视角，勇者的魔弹额外伤害概率为 1/3。"""
    def after_turn(other, current, left, empty):
        return 1 - _value(other, current, left, empty, bonus, depth - 1)

    attack = draw = 0.0
    if live:
        for damage, weight in ((1, 2 / 3), (2, 1 / 3)):
            attack += live * weight * after_turn(enemy - damage, hp, live - 1, blank)
            draw += live * weight * after_turn(enemy, hp - damage, live - 1, blank)
    if blank:
        attack += blank * after_turn(enemy, hp, live, blank - 1)
        draw += blank * min(1, _value(hp, enemy, live, blank - 1, bonus, depth - 1) + bonus)
    total = live + blank
    return attack / total, draw / total


def duel_action(state, indices, me, foe, policy):
    attack = indices["shoot", None, 0]
    draw = indices["shoot", None, -1]
    events = state["props_event"]
    visible = state["bullet_visible"]
    # 本策略只在确认实弹时反转，反转后立即抽牌。
    if "扑克" in events and not visible:
        return draw
    known = state["ammo_visible"] and state["ammo_total"] > 0
    p = 0.5
    if visible:
        p = state["bullet"]
    elif known:
        p = state["ammo_live"] / state["ammo_total"]
    if p == 0:
        return draw
    props = me["props"]
    free = (state["props_limit"] or 999) - len(props)
    damage = state["dmg"] + int("锯子" in events)
    hp = foe["hp"]
    if p == 1 and hp <= damage:
        return attack
    skipped = foe["actions"] < 0
    can_take = any(item not in ("金币", "口红") for item in foe["props"])
    priorities = []

    def use(prop, target=-1):
        priorities.append(("use_prop", prop, target))

    def buy(prop):
        if prop not in props and prop not in events:
            priorities.append(("purchase", prop, -1))

    if p == 1 and hp == damage + 1 and "锯子" not in events:
        use("锯子")
        buy("锯子")
    use("红牛")
    if can_take:
        use("口红", 0)
    if free >= 2:
        use("牛奶")
    if not can_take:
        use("口红")
    if not visible:
        if known and state["ammo_blank"] == 1:
            use("香烟")
        use("放大镜")
    if any(x in foe["props"] for x in ("手铐", "放大镜", "锯子", "红牛")):
        buy("口红")
    if not visible and p <= policy.peanut:
        use("花生")
    if not visible and p <= policy.scope:
        buy("放大镜")
    if p == 1 and free >= 1 and "锯子" not in events:
        use("扑克")
        if "放大镜" in events and known and state["ammo_blank"] >= 1:
            use("花生")
    if not visible:
        if p <= policy.wheel and p <= 0.6 and (p > policy.risk or me["hp"] <= policy.danger_hp):
            use("转盘")
        if p > policy.peanut:
            use("香烟")
            use("巧克力")
    use("手铐", 0)
    if not skipped and "束缚" not in dict(foe["effects"]):
        buy("手铐")
    buy("红牛")
    if free >= 2 and policy.risk < p <= policy.invitation and not visible:
        use("邀请函")
    if p >= policy.saw:
        use("锯子")
    if not skipped and (p >= 0.4 or me["hp"] <= 2):
        use("止疼药")
    for key in priorities:
        if key in indices:
            return indices[key]

    if not visible and known and "锯子" not in events and not skipped and p <= policy.risk:
        attack_value, draw_value = _options(me["hp"], hp, state["ammo_live"], state["ammo_blank"], policy.draw_bonus)
        if draw_value > attack_value:
            return draw
    return attack
