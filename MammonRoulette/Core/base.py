# -*- encoding: utf-8 -*-
"""
@File      :    MammonRoulette/Core/base.py
@Author    :    lianqingyuYuri恋倾雨
@Contact   :    xinghu2408@foxmail.com
@License   :    AGPLv3
@Copyright :    (C) 2026 MammonRoulette
@Desc      :    None
"""

from dataclasses import dataclass, field
from enum import Enum

import MammonRoulette as MR


class Moment(str, Enum):
    RELOAD = "reload"
    SHOOT = "shoot"
    DAMAGE = "damage"
    DEAD = "dead"
    DONE = "done"
    SWITCH = "switch"


class BaseMode:
    name: str = ""
    points: int = 0
    bots_allowed: tuple = ()

    class seats:
        default: int = 2
        max: int = 8
        min: int = 2

    class props:
        pool: tuple = ()
        allowed: tuple = ()
        banned: tuple = ()
        limit: int = 0

    class modify:
        dmg: int = 1
        ammo_visible: bool = True
        bullet_visible: bool = False

    @classmethod
    def init(cls):
        pass

    @classmethod
    def init_after(cls):
        pass

    @classmethod
    def start(cls, msg_event):
        pass

    @classmethod
    def join(cls, msg_event, user_id):
        pass

    @classmethod
    def try_over(cls, msg_event) -> bool:
        return False

    # 装弹
    @classmethod
    def reload(cls, msg_event):
        pass

    # 开枪
    @classmethod
    def shoot(cls, msg_event):
        pass

    # 受伤
    @classmethod
    def damage(cls, msg_event):
        pass

    # 死亡
    @classmethod
    def dead(cls, msg_event):
        pass

    # 回合结束
    @classmethod
    def done(cls, msg_event):
        pass

    # 换人
    @classmethod
    def switch(cls, msg_event):
        pass


class BaseProp:
    name: str = ""
    allowed: bool = True

    @classmethod
    def init(cls):
        pass

    @classmethod
    def init_after(cls):
        pass

    @classmethod
    def can_use(cls, msg_event, target) -> bool:
        return True

    # 使用
    @classmethod
    def apply(cls, msg_event, target) -> bool | None:
        return False

    # 回调
    @classmethod
    def on_moment(cls, msg_event, moment, prop_data=None):
        pass

    # 卸载
    @classmethod
    def on_unregister(cls, msg_event, prop_data=None):
        pass

    # 持久化
    @classmethod
    def sustain(cls, msg_event, prop_data=None):
        pass


class BaseEffect:
    name: str = ""

    @classmethod
    def init(cls):
        pass

    @classmethod
    def init_after(cls):
        pass

    # 应用
    @classmethod
    def apply(cls, msg_event, target, stacks):
        return False

    # 回调
    @classmethod
    def on_moment(cls, msg_event, moment, target, effect_data):
        pass

    # 卸载
    @classmethod
    def on_unregister(cls, msg_event):
        pass


# region bot
def _bucket(value, low, high):
    return max(low, min(high, int(value)))


@dataclass
class PlayerView:
    id: str = ""
    name: str = ""
    hp: int = 0
    actions: int = 0

    props: tuple = ()
    effects: tuple = ()

    is_shooter: bool = False
    is_dead: bool = False

    @property
    def descriptor(self) -> tuple:
        return (
            _bucket(self.hp, 0, 6),
            _bucket(self.actions, 0, 2),
            sorted(self.props),
            sorted((effect, _bucket(stacks, 0, 3)) for effect, stacks in self.effects),
        )


@dataclass
class BotAction:
    type: str = ""
    target: str = ""
    prop: str = ""
    memory: dict = field(default_factory=dict)

    SHOOT = "shoot"
    USE_PROP = "use_prop"

    @classmethod
    def shoot(cls, target: str | int = "", memory: dict | None = None):
        return cls(type=cls.SHOOT, target=str(target), memory=memory or {})

    @classmethod
    def use_prop(cls, prop: str, target: str | int = "", memory: dict | None = None):
        return cls(type=cls.USE_PROP, prop=prop, target=str(target), memory=memory or {})


@dataclass
class GameState:
    pl_self: PlayerView = field(default_factory=PlayerView)

    # 模式参数
    mode_name: str = ""
    props_pool: tuple = ()
    props_allowed: tuple = ()
    props_banned: tuple = ()
    props_limit: int = 0

    players: tuple = ()
    props_event: tuple = ()

    # 状态参数
    shooter: str = ""
    order: tuple = ()
    player_count: int = 0
    alive_count: int = 0

    ammo_live: int = -1
    ammo_blank: int = -1
    ammo_total: int = -1
    bullet: int = -1
    dmg: int = 1
    ammo_visible: bool = False
    bullet_visible: bool = True

    @property
    def _others(self):
        others = [player for player in self.players if player.id != self.pl_self.id and not player.is_dead]
        return sorted(others, key=lambda player: (_bucket(player.hp, 0, 6), player.id))

    def state_key(self) -> tuple:
        """返回与具体玩家身份无关、可哈希的通用状态键。"""
        return (
            self.mode_name,
            self.props_pool,
            self.props_allowed,
            self.props_banned,
            self.props_limit,
            _bucket(self.ammo_live, -1, 6),
            _bucket(self.ammo_blank, -1, 6),
            _bucket(self.bullet, -1, 1),
            _bucket(self.dmg, 1, 3),
            int(self.ammo_visible),
            int(self.bullet_visible),
            self.pl_self.descriptor,
            tuple(player.descriptor for player in self._others),
            tuple(sorted((event.get("name", "")) for event in self.props_event)),
        )

    def legal_actions(self, msg_event) -> tuple:
        """枚举当前所有合法动作，动作键为可哈希元组。"""
        me = self.pl_self
        others = self._others
        actions = [("shoot", None, -1)]
        actions.extend(("shoot", None, slot) for slot in range(len(others)))

        held_props = sorted(set(me.props))
        targets = [(-1, me.id)]
        targets.extend((slot, player.id) for slot, player in enumerate(others))

        for prop in held_props:
            for slot, target_id in targets:
                can_use = MR.Core.registry.prop_can_use(msg_event, prop, target_id)
                if can_use:
                    actions.append(("use_prop", prop, slot))
        return tuple(actions)

    def action_to_bot_action(self, action_key: tuple) -> BotAction:
        """把动作键还原为可被 Bot 注册器执行的 BotAction。"""
        kind, prop, slot = action_key
        others = self._others
        target = self.pl_self.id if slot == -1 else others[slot].id
        if kind == "shoot":
            if slot == -1:
                return BotAction.shoot()
            target = others[slot].id
            return BotAction.shoot(target)
        return BotAction.use_prop(prop, target)


class BaseBot:
    name: str = ""
    allowed: bool = True

    @classmethod
    def init(cls):
        pass

    @classmethod
    def init_after(cls):
        pass

    @classmethod
    def decide(cls, msg_event, state: GameState, memory: dict) -> BotAction:
        raise NotImplementedError

    @classmethod
    def load(cls):
        pass

    @classmethod
    def save(cls):
        pass


# endregion
