# -*- encoding: utf-8 -*-
"""
@File      :    MammonRoulette/Defs/bot.py
@Author    :    lianqingyuYuri恋倾雨
@Contact   :    xinghu2408@foxmail.com
@License   :    AGPLv3
@Copyright :    (C) 2026 MammonRoulette
@Desc      :    Bot 定义 - 在此注册所有 Bot 子类
"""

from ..Core.base import BaseBot, BotAction, GameState, PlayerView
from ..Core.registry import bot_can_access, botDef, prop_can_use


@botDef()
class 达尔文(BaseBot):
    name = "达尔文"

    @staticmethod
    def _buy(msg_event, state, prop, target):
        me = state.pl_self
        if "金币" in me.props and prop not in me.props and prop_can_use(msg_event, prop, target):
            return BotAction.custom("purchase", prop=prop)
        return

    @classmethod
    def decide(cls, msg_event, state: GameState, memory):
        me: PlayerView = state.pl_self
        enemies = [pl for pl in state.players if pl.id != state.shooter and not pl.is_dead]
        pv_target = min(enemies, key=lambda p: p.hp)

        if action := cls._buy(msg_event, state, "手铐", pv_target.id):
            return action
        if "手铐" in me.props and prop_can_use(msg_event, "手铐", pv_target.id):
            return BotAction.use_prop("手铐", pv_target.id)
        for prop in ("红牛", "牛奶", "止疼药"):
            if action := cls._buy(msg_event, state, prop, me.id):
                return action
            if prop in me.props and prop_can_use(msg_event, prop):
                return BotAction.use_prop(prop, me.id)

        if action := cls._buy(msg_event, state, "口红", pv_target.id):
            return action
        if "口红" in me.props and prop_can_use(msg_event, "口红", pv_target.id):
            prop_enemies = [e for e in enemies if e.props]
            if prop_enemies:
                prop_enemy = min(prop_enemies, key=lambda p: p.hp)
                return BotAction.use_prop("口红", prop_enemy.id)
        if me.hp >= 2 and (action := cls._buy(msg_event, state, "烟花", pv_target.id)):
            return action
        if "烟花" in me.props and me.hp >= 2 and prop_can_use(msg_event, "烟花", pv_target.id):
            return BotAction.use_prop("烟花", me.id)

        if state.bullet_visible:  # 子弹可见
            if state.bullet == 1:
                if action := cls._buy(msg_event, state, "锯子", me.id):
                    return action
                if "锯子" in me.props and prop_can_use(msg_event, "锯子"):
                    return BotAction.use_prop("锯子", me.id, memory=memory)
            if state.bullet == 0:
                if action := cls._buy(msg_event, state, "扑克", me.id):
                    return action
                if "扑克" in me.props and prop_can_use(msg_event, "扑克"):
                    return BotAction.use_prop("扑克", me.id, memory={"bullet": 1, "bullet_visible": True})
                for prop in ("巧克力", "花生", "香烟", "转盘"):
                    if prop in me.props and prop_can_use(msg_event, prop):
                        return BotAction.use_prop(prop, me.id)
                return BotAction.shoot()
        else:  # 子弹不可见
            if action := cls._buy(msg_event, state, "放大镜", me.id):
                return action
            if "放大镜" in me.props and prop_can_use(msg_event, "放大镜"):
                return BotAction.use_prop("放大镜", me.id)
            if len(me.props) + 2 <= state.props_limit and (action := cls._buy(msg_event, state, "邀请函", me.id)):
                return action
            if (
                "邀请函" in me.props and prop_can_use(msg_event, "邀请函") and len(me.props) + 2 <= state.props_limit
            ):  # 道具栏未满
                return BotAction.use_prop("邀请函", me.id)

        if len(me.props) + 2 >= state.props_limit:  # 道具栏快满
            for prop in ("巧克力", "花生", "香烟", "转盘"):
                if prop in me.props and prop_can_use(msg_event, prop):
                    return BotAction.use_prop(prop, me.id)

        return BotAction.shoot(pv_target.id)


@botDef(
    helpDocDefault={"恶赌BOT Air": "仅可加入双人道具模式对局."},
    strCustomDefault={
        "strMrBotAirJoinRefused": ("Air BOT 拒绝加入", "Air只接受双人道具模式的对局."),
        "strMrBotAirOffline": ("Air BOT 未连接", "桥接服务未连接或未加载Air。"),
    },
)
class Air(BaseBot):
    name = "Air"

    @classmethod
    def can_join(cls, msg_event) -> bool:
        if not bot_can_access(cls.name):
            msg_event.val["bot_can_access"] = False
            return False
        game = msg_event.val.get("game", {})
        return game.get("mode", {}).get("name") == "道具" and game.get("seats") == 2

    @classmethod
    def join_refused(cls, msg_event) -> tuple[str, dict]:
        if not msg_event.val.get("bot_can_access", True):
            return "strMrBotAirOffline", {}
        return "strMrBotAirJoinRefused", {}

    @classmethod
    def decide(cls, msg_event, state: GameState, memory) -> BotAction:
        return state.request_action(msg_event, cls.name)


@botDef(
    helpDocDefault={"恶赌BOT 死玉": "支持经典、道具、金币、勇者、赌徒模式，限2～8人。擅长双人勇者。"},
    strCustomDefault={
        "strMrBotJadeJoinRefused": ("死玉 BOT 拒绝加入", "死玉只接受经典、道具、金币、勇者、赌徒模式的2～8人对局。"),
        "strMrBotJadeOffline": ("死玉 BOT 未连接", "桥接服务未连接或未加载死玉。"),
    },
)
class jade(BaseBot):
    name = "死玉"
    modes = ("经典", "道具", "金币", "勇者", "赌徒")

    @classmethod
    def can_join(cls, msg_event):
        if not bot_can_access(cls.name):
            msg_event.val["bot_can_access"] = False
            return False
        game = msg_event.val.get("game", {})
        return game.get("mode", {}).get("name") in cls.modes and 2 <= game.get("seats", 0) <= 8

    @classmethod
    def join_refused(cls, msg_event) -> tuple[str, dict]:
        if not msg_event.val.get("bot_can_access", True):
            return "strMrBotJadeOffline", {}
        return "strMrBotJadeJoinRefused", {}

    @classmethod
    def decide(cls, msg_event, state: GameState, memory) -> BotAction:
        return state.request_action(msg_event, cls.name)
