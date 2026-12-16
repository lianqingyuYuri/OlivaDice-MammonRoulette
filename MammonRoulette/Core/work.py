# -*- encoding: utf-8 -*-
"""
@File      :    MammonRoulette/Core/work.py
@Author    :    lianqingyuYuri恋倾雨
@Contact   :    xinghu2408@foxmail.com
@License   :    AGPLv3
@Copyright :    (C) 2026 MammonRoulette
@Desc      :    None
"""

import random
import time
from dataclasses import dataclass

from AmorLib import DataBase, MsgEvent

import MammonRoulette as MR

from .. import config
from .base import BaseMode, GameState, Moment, PlayerView


def data_mirror(key):
    def getter(self):
        return self.data[key]

    def setter(self, value):
        self.data[key] = value

    getter.__name__ = f"get_{key}"
    getter.__qualname__ = f"data_mirror.<locals>.get_{key}"
    setter.__name__ = f"set_{key}"
    setter.__qualname__ = f"data_mirror.<locals>.set_{key}"
    return property(getter, setter)


def modify_mirror(key):
    def getter(self):
        return self.modify[key]

    def setter(self, value):
        self.modify[key] = value

    getter.__name__ = f"get_{key}"
    getter.__qualname__ = f"modify_mirror.<locals>.get_{key}"
    setter.__name__ = f"set_{key}"
    setter.__qualname__ = f"modify_mirror.<locals>.set_{key}"
    return property(getter, setter)


@dataclass
class GameWork:
    # region index
    msg_event: MsgEvent
    mode: type[BaseMode]
    props_pool: list
    props_allowed: list
    props_banned: list
    props_limit: int

    game: dict
    data: dict
    reply: dict
    tmp: dict

    modify: dict
    players: dict
    order: list
    props_event: list

    shooter = data_mirror("shooter")  # 枪手

    ammo_live = data_mirror("ammo_live")  # 实弹数
    ammo_blank = data_mirror("ammo_blank")  # 空弹数
    ammo_visible = modify_mirror("ammo_visible")  # 显示弹药

    bullet = data_mirror("bullet")  # 当前子弹
    bullet_visible = modify_mirror("bullet_visible")  # 显示子弹

    dmg = modify_mirror("dmg")  # 伤害

    @property
    def ammo_total(self) -> int:  # 总弹药数
        return self.ammo_live + self.ammo_blank

    @property
    def flag_bot(self) -> bool:  # BOT标识
        return self.players[self.shooter]["bot_model"] is not None

    @property
    def next_id(self) -> int:  # 下一个ID
        self.game["IdStore"] += 1
        return self.game["IdStore"]

    @property
    def flag_over(self) -> bool:  # 游戏结束标识
        return self.game["over"]

    @property
    def alive(self) -> list:  # 存活玩家
        return [user_id for user_id in self.order if not self.players[user_id].get("is_dead", False)]

    @classmethod
    def from_event(cls, msg_event) -> "GameWork":
        game = msg_event.val["game"]
        data = game["data"]
        props = game["mode"]["props"]
        mode = MR.Core.registry.modeReg.get(game["mode"]["name"])
        return cls(
            msg_event=msg_event,
            mode=mode,
            props_pool=props["pool"],
            props_allowed=props["allowed"],
            props_banned=props["banned"],
            props_limit=props["limit"],
            game=game,
            data=data,
            reply=game["reply"],
            tmp=game["tmp"],
            modify=data["modify"],
            players=data["players"],
            order=data["order"],
            props_event=data["props_event"],
        )

    def get_name(self, user_id: str | None = None) -> str:  # 获取玩家昵称
        if not user_id:
            user_id = self.shooter
        return self.players[user_id]["name"]

    def get_target(self, target=None):  # 获取目标ID
        alive = self.alive
        if not target:
            return alive[(alive.index(self.shooter) + 1) % len(alive)]
        if target in alive:
            return target
        target = int(target)
        if target > len(alive) or target < 1:
            return
        return alive[target - 1]

    def get_state(self):  # 获取状态切片
        t_players = []
        for user_id, pl in self.players.items():
            pv = PlayerView(
                id=user_id,
                name=pl["name"],
                hp=pl["hp"],
                actions=pl["actions"],
                props=tuple(pl["props"]),
                effects=tuple((name, data["stacks"]) for name, data in pl["effects_event"].items()),
                is_shooter=(user_id == self.shooter),
                is_dead=pl.get("is_dead", False),
            )
            t_players.append(pv)
            if user_id == self.shooter:
                pl_self = pv
        bullet_visible = self.bullet_visible or self.ammo_visible and self.ammo_blank == 0
        return GameState(
            pl_self=pl_self,
            # 模式参数
            mode_name=self.mode.name,
            props_pool=tuple(self.props_pool),
            props_allowed=tuple(self.props_allowed),
            props_banned=tuple(self.props_banned),
            props_limit=self.props_limit,
            players=tuple(t_players),
            props_event=tuple(self.props_event),
            # 状态参数
            shooter=self.shooter,
            order=tuple(self.order),
            player_count=len(self.players),
            alive_count=len(self.alive),
            ammo_live=self.ammo_live if self.ammo_visible else -1,
            ammo_blank=self.ammo_blank if self.ammo_visible else -1,
            ammo_total=(self.ammo_live + self.ammo_blank) if self.ammo_visible else -1,
            ammo_visible=self.ammo_visible,
            bullet=(1 if self.bullet else 0) if bullet_visible else -1,
            bullet_visible=bullet_visible,
            dmg=self.dmg,
        )

    # endregion
    # region reply
    def upsert_info(self, info: str = "", info_id: int | None = None) -> int:
        if info_id:
            info_flag = False
            for item in self.reply["info"]:
                if item["id"] == info_id:
                    item["data"] = info
                    info_flag = True
                    break
            if not info_flag:
                self.reply["info"].append({"id": info_id, "data": info})
        else:
            info_id = self.next_id
            self.reply["info"].append({"id": info_id, "data": info})
        return info_id

    def format_reply(self) -> str:  # 格式化回复消息
        if not self.reply["override"]:
            info, below = self.reply["info"], self.reply["below"]
            t_value = {}
            t_value.update({"tInfo": "\n".join([item["data"] for item in info if item["data"]])})
            if below["show_ammo"]:
                # 子弹
                t_value.update(
                    {"tNowBulletType": self.msg_event.msg_format("strMrAmmoLive" if self.bullet else "strMrAmmoBlank")}
                )
                t_value.update(
                    {
                        "tGameNowBullet": (
                            self.msg_event.msg_format("strMrGameNowBulletShow", t_value)
                            if self.bullet_visible
                            else self.msg_event.msg_format("strMrGameNowBulletHide", t_value)
                        )
                    }
                )
                # 弹药
                t_value.update(
                    {
                        "tAmmoLiveCount": self.ammo_live,
                        "tAmmoBlankCount": self.ammo_blank,
                        "tAmmoCount": self.ammo_live + self.ammo_blank,
                    }
                )
                t_value.update(
                    {
                        "tGameAmmo": (
                            self.msg_event.msg_format("strMrGameAmmoShow", t_value)
                            if self.ammo_visible
                            else self.msg_event.msg_format("strMrGameAmmoHide", t_value)
                        )
                    }
                )
            if below["show_shooter"] and self.shooter in self.alive:
                # 枪手
                t_value.update(
                    {
                        "tShooter": self.msg_event.msg_format(
                            "strMrGameShooter",
                            {
                                "tGamblerIdx": self.alive.index(self.shooter) + 1,
                                "tGamblerName": self.get_name(),
                            },
                        )
                    }
                )
            msg_reply = self.msg_event.msg_format("strMrGameReplyInfo", t_value) if info else ""
            if not self.flag_over and (below["show_ammo"] or below["show_shooter"]):
                msg_reply += "\n" + self.msg_event.msg_format("strMrGameReplyBelow", t_value)
        else:
            msg_reply = self.reply["override"]
        self.reply.update(
            {"info": [], "below": {"show_ammo": self.ammo_visible or self.bullet_visible, "show_shooter": False}, "override": ""}
        )
        self.tmp.clear()
        return msg_reply

    # endregion
    # region 事件
    def get_prop_data(self, prop_id: int | None = None, prop_name: str | None = None):
        search = []
        if prop_id:
            for prop_data in self.props_event:
                if prop_data["id"] == prop_id:
                    search.append(prop_data)
        if prop_name:
            for prop_data in self.props_event:
                if prop_data["name"] == prop_name:
                    search.append(prop_data)
        return search

    def get_effect_data(self, target: str, effect_name: str):
        return self.players[target]["effects_event"].get(effect_name)

    def register_prop_event(self, prop_data: dict):
        prop_id = self.next_id
        prop_data["id"] = prop_id
        prop_data.setdefault("expired", False)
        self.props_event.append(prop_data)
        return

    def register_effect_event(self, target: str, effect_name: str, effect_data: dict):
        effect_data.setdefault("expired", False)
        self.players[target]["effects_event"][effect_name] = effect_data
        return

    def unregister_prop_event(self, prop_id: int | None = None, prop_name: str | None = None):
        if not prop_id and not prop_name:
            return
        if prop_id:
            search = prop_id
            search_key = "id"
        else:
            search = prop_name
            search_key = "name"
        for prop_data in reversed(self.props_event):
            if prop_data[search_key] == search:
                MR.Core.registry.propReg.get(prop_data["name"]).on_unregister(self.msg_event, prop_data)
                self.props_event.remove(prop_data)
        return

    def unregister_effect_event(self, effect_name, target, stacks: int = 0):
        effects_event = self.players[target]["effects_event"]
        if effect_name in effects_event:
            effect_data = effects_event[effect_name]
            effect_data["stacks"] -= stacks
            if effect_data["stacks"] <= 0 or stacks == 0:
                MR.Core.registry.effectReg.get(effect_name).on_unregister(self.msg_event)
                del effects_event[effect_name]
        return

    def handle_event(self, moment: Moment, **kwargs):
        self.tmp.update(kwargs)
        for prop_data in self.props_event:
            MR.Core.registry.propReg.get(prop_data["name"]).on_moment(self.msg_event, moment, prop_data)
        for prop_data in self.props_event:
            MR.Core.registry.propReg.get(prop_data["name"]).sustain(self.msg_event, prop_data)
        for prop_data in list(self.props_event):
            if prop_data.get("expired", False):
                self.unregister_prop_event(prop_data["id"])
        for target in self.players:
            effects_event = self.players[target]["effects_event"]
            effects_event_list = list(effects_event.keys())
            for effect_name in effects_event_list:
                MR.Core.registry.effectReg.get(effect_name).on_moment(self.msg_event, moment, target, effects_event[effect_name])
            for effect_name in effects_event_list:
                if effects_event[effect_name].get("expired", False):
                    self.unregister_effect_event(effect_name, target, 0)
        MR.Core.registry.modeReg.trigger(self.msg_event, moment)
        if self.tmp.get("is_check_over", True):
            self.try_over()
        return

    # endregion
    # region 道具
    def get_prop(self, user_id, prop):
        pl_props = self.players[user_id]["props"]
        prop_cfg = MR.custom.dictPropCustom[self.msg_event.bot_hash].get(prop, {})
        prop_allowed = prop_cfg.get("allowed", MR.Core.registry.propReg.get(prop).allowed)
        if self.props_limit > 0 and len(pl_props) >= self.props_limit:
            return None
        elif prop in self.props_banned or not prop_allowed and prop not in self.props_allowed:
            prop = random.choice(self.props_pool)
        pl_props.append(prop)
        return prop

    def remove_prop(self, user_id, prop):
        pl_props = self.players[user_id]["props"]
        if prop not in pl_props:
            return False
        pl_props.remove(prop)
        return True

    def draw_prop(self, user_id, count, pool=None):
        t_pool = pool or self.props_pool
        t_draw_props = []
        for _ in range(count):
            prop = random.choice(t_pool)
            actual_prop = self.get_prop(user_id, prop)
            if not actual_prop:
                break
            t_draw_props.append(actual_prop)
        if t_draw_props:
            link = self.msg_event.msg_format("strMrLink")
            self.upsert_info(
                self.msg_event.msg_format(
                    "strMrGamblerPropsDraw",
                    {
                        "tGamblerName": self.get_name(user_id),
                        "tDrawProps": link.join(t_draw_props),
                    },
                ),
            )
        return

    # endregion
    # region action
    def join(self, user_id, bot_model=None):
        if bot_model is None:
            with DataBase(config.dbPath) as db:
                name = db.select("gambler", "name", "user_id = ?", user_id)[0][0]
        else:
            name = bot_model + str(random.randint(0, 9999))
        self.order.append(user_id)
        self.players[user_id] = {
            "name": name,
            "hp": 3,
            "actions": 0,
            "props": [],
            "effects_event": {},
            "kills": 0,
            "suicide": False,
            "surrender": False,
            "points_mult": 0,
            "is_dead": False,
            "bot_model": bot_model,
        }
        self.mode.join(self.msg_event, user_id)
        return

    def start(self, plugin_event):
        self.game["start"] = True
        self.game["expireTime"] = int(time.time()) // 60 + 120
        self.chamber()
        random.shuffle(self.order)
        self.shooter = self.order[0]
        self.players[self.shooter]["actions"] = 1
        self.mode.start(self.msg_event)
        # 清空初始信息 构建对局时发送局势信息, 初始信息不需要
        self.reply.update({"info": [], "below": {"show_ammo": False, "show_shooter": False}, "override": ""})
        if self.flag_bot:
            MR.Core.registry.botReg.action(self.msg_event)
            msg_reply = self.format_reply()
            plugin_event.reply(msg_reply)
        return

    def chamber(self):
        if self.flag_over:
            return
        if self.ammo_live < 1:
            ammo_live, ammo_blank = self.reload()
        else:
            ammo_live, ammo_blank = self.ammo_live, self.ammo_blank
        self.bullet = random.randint(1, ammo_live + ammo_blank) > ammo_blank
        self.reply["below"]["show_ammo"] = True
        return

    def reload(self):
        if self.flag_over:
            return 0, 0
        ammo_live, ammo_blank = random.randint(1, 4), random.randint(1, 4)
        self.data["ammo_live"], self.data["ammo_blank"] = ammo_live, ammo_blank
        self.upsert_info(self.msg_event.msg_format("strMrGameAmmoRanOut"))
        self.handle_event(Moment.RELOAD)
        self.reply["below"]["show_ammo"] = True
        return ammo_live, ammo_blank

    def shoot(self, target):
        source = self.shooter
        self.handle_event(
            Moment.SHOOT,
            target=target,
            source=self.tmp.get("source", source),
            is_shoot_me=self.tmp.get("is_shoot_me", target == source),
            dmg=self.tmp.get("dmg", self.dmg),
            dmg_type=self.tmp.get("dmg_type", ""),
            consume_action=self.tmp.get("consume_action", None),
        )
        if self.flag_over:
            return
        target, source, is_shoot_me, dmg, _dmg_type, consume_action = (
            self.tmp["target"],
            self.tmp["source"],
            self.tmp["is_shoot_me"],
            self.tmp["dmg"],
            self.tmp["dmg_type"],
            self.tmp["consume_action"],
        )
        pl_target = self.players[target]
        t_reply_id = self.upsert_info()
        if self.bullet:
            if consume_action is None:
                consume_action = 1
            self.ammo_live -= 1
            self.damage(target, dmg, source)
            if self.tmp["new_hp"] > 0:
                self.upsert_info(
                    self.msg_event.msg_format(
                        "strMrGamblerWasShotWithLiveAmmo",
                        {
                            "tTargetName": pl_target["name"],
                            "tSourceName": self.get_name(source),
                            "tOldHp": self.tmp["old_hp"],
                            "tNewHp": self.tmp["new_hp"],
                        },
                    ),
                    t_reply_id,
                )
        else:
            self.ammo_blank -= 1
            if consume_action is None:
                consume_action = 0 if is_shoot_me else 1
            self.upsert_info(
                self.msg_event.msg_format(
                    "strMrGamblerWasShotWithBlankAmmo",
                    {
                        "tTargetName": pl_target["name"],
                        "tSourceName": self.get_name(source),
                        "tOldHp": pl_target["hp"],
                        "tNewHp": pl_target["hp"],
                    },
                ),
                t_reply_id,
            )
        self.tmp["consume_action"] = consume_action
        self.chamber()
        self.done()
        return

    def damage(self, target, dmg, source):
        if self.flag_over:
            return
        self.handle_event(
            Moment.DAMAGE,
            target=target,
            source=source,
            is_attack_me=target == source,
            dmg=dmg,
            dmg_type=self.tmp.get("dmg_type", ""),
            is_check_dead=self.tmp.get("is_check_dead", True),
        )
        target, source, _is_attack_me, dmg, _dmg_type, is_check_dead = (
            self.tmp["target"],
            self.tmp["source"],
            self.tmp["is_attack_me"],
            self.tmp["dmg"],
            self.tmp["dmg_type"],
            self.tmp["is_check_dead"],
        )
        pl_target = self.players[target]
        self.tmp["old_hp"] = pl_target["hp"]
        pl_target["hp"] -= dmg
        self.tmp["new_hp"] = pl_target["hp"]
        self.tmp["is_dead"] = False
        if pl_target["hp"] <= 0 and not pl_target["is_dead"] and is_check_dead:
            self.tmp["is_dead"] = True
            self.dead(target, source)
        return

    def dead(self, target, source):
        if self.flag_over:
            return
        if not source:
            source = self.shooter
        is_attack_me = self.tmp.get("is_attack_me", target == source)

        pl_target, pl_source = self.players[target], self.players[source]
        if pl_target["surrender"]:  # 投降
            self.upsert_info(self.msg_event.msg_format("strMrGamblerSurrender", {"tGamblerName": pl_target["name"]}))
        elif is_attack_me:  # 自杀
            pl_target["suicide"] = True
            self.upsert_info(self.msg_event.msg_format("strMrGamblerSuicide", {"tGamblerName": pl_target["name"]}))
        else:  # 被杀
            pl_source["kills"] += 1
            pl_target["suicide"] = False
            self.upsert_info(
                self.msg_event.msg_format(
                    "strMrGamblerKilled",
                    {"tTargetName": pl_target["name"], "tSourceName": pl_source["name"]},
                ),
            )
        pl_target["is_dead"] = True
        self.handle_event(Moment.DEAD, target=target, source=source, is_attack_me=is_attack_me)
        return

    def done(self):
        if self.flag_over:
            return
        self.handle_event(Moment.DONE, consume_action=self.tmp.get("consume_action", 0))
        if self.flag_over:
            return
        consume_action = self.tmp.get("consume_action", 0)
        pl_shooter = self.players[self.shooter]
        pl_shooter["actions"] -= consume_action
        if pl_shooter["actions"] < 1 or pl_shooter["is_dead"]:
            self.switch()
        return

    def switch(self):
        if self.flag_over or not self.alive:
            return
        order = self.order
        shooter = self.shooter
        order_count = len(order)
        while True:
            shooter = order[(order.index(shooter) + 1) % order_count]
            pl_shooter = self.players[shooter]
            # 跳过死亡玩家
            if pl_shooter["is_dead"]:
                continue
            pl_shooter["actions"] += 1
            if pl_shooter["actions"] > 0:
                break
        if self.shooter != shooter:
            self.shooter = shooter
            self.reply["below"]["show_shooter"] = True
            self.handle_event(Moment.SWITCH, shooter=shooter)
        return

    def try_over(self):
        if self.flag_over:
            return True
        self.tmp["is_check_over"] = True
        flag_over = self.mode.try_over(self.msg_event)
        alive = self.alive
        if len(alive) == 1:
            self.upsert_info(self.msg_event.msg_format("strMrGameOver", {"tWinnerName": self.get_name(alive[0])}))
            flag_over = True
        elif len(alive) < 1:
            self.upsert_info(self.msg_event.msg_format("strMrGameTied"))
            flag_over = True
        if flag_over:
            self.over()
        return flag_over

    def over(self):
        self.game["over"] = True
        with DataBase(config.dbPath) as db:
            for pl in self.players:
                pl_target = self.players[pl]
                mult = pl_target["points_mult"] + pl_target["kills"]
                if pl_target["is_dead"]:
                    mult -= 1
                    wl = "losses"
                else:
                    mult += 1
                    wl = "wins"
                if pl_target["bot_model"] is None:
                    db.update(
                        "gambler",
                        {
                            "points": self.game["mode"]["points"] * mult,
                            "kills": pl_target["kills"],
                            "suicide": 1 if pl_target["suicide"] else 0,
                            "surrender": 1 if pl_target["surrender"] else 0,
                            wl: 1,
                        },
                        "user_id = ?",
                        pl,
                        increment=("points", "kills", "suicide", "surrender", wl),
                    )
                else:
                    db.update(
                        "bot",
                        {
                            "points": self.game["mode"]["points"] * mult,
                            "kills": pl_target["kills"],
                            "suicide": 1 if pl_target["suicide"] else 0,
                            "surrender": 1 if pl_target["surrender"] else 0,
                            wl: 1,
                        },
                        "bot_model = ?",
                        pl_target["bot_model"],
                        increment=("points", "kills", "suicide", "surrender", wl),
                    )
        return

    # endregion
