# -*- encoding: utf-8 -*-
"""
@File      :    MammonRoulette/Defs/prop.py
@Author    :    lianqingyuYuri恋倾雨
@Contact   :    xinghu2408@foxmail.com
@License   :    AGPLv3
@Copyright :    (C) 2026 MammonRoulette
@Desc      :    None
"""

import random
import string

from .. import command
from ..Core.base import BaseProp, BotAction, GameState
from ..Core.hook import register_action_hook
from ..Core.registry import effectReg, propDef, propReg
from ..Core.work import GameWork
from ..custom import dictModeCustom, dictPropCustom


# region 道具
@propDef(
    helpDocDefault={"恶赌道具 手铐": "不能选枪手为目标. 束缚目标行动 1 回合, 且在目标恢复行动前无法将其再次选为手铐目标."},
    strCustomDefault={
        "strMrPropHandcuffs_1": ("手铐道具 使用成功", "{tGamblerName}被銬住了{limb}."),
        "strMrPropHandcuffs_2": ("手铐道具 使用失败", "{tGamblerName}已經被銬住了."),
        "strMrPropHandcuffsLimb": ("手铐道具 随机描述", "双手|双手|双手|双腿"),
    },
)
class 手铐(BaseProp):
    name = "手铐"

    @classmethod
    def can_use(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        alive = game_work.alive
        if target == game_work.shooter:
            target = alive[(alive.index(game_work.shooter) + 1) % len(game_work.alive)]
        return not game_work.get_effect_data(target, "束缚")

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        # 默认目标为下一个玩家
        if target == game_work.shooter:
            alive = game_work.alive
            target = alive[(alive.index(game_work.shooter) + 1) % len(alive)]
        pl_target = game_work.players[target]
        if not game_work.get_effect_data(target, "束缚"):
            pl_target["actions"] -= 1
            msg_reply = msg_event.msg_format(
                "strMrPropHandcuffs_1",
                {
                    "tGamblerName": pl_target["name"],
                    "limb": msg_event.msg_format("strMrPropHandcuffsLimb", flagSplit=True),
                },
            )
            game_work.upsert_info(msg_reply)
            effectReg.get("束缚").apply(msg_event, target, 1)
            return True
        msg_reply = msg_event.msg_format("strMrPropHandcuffs_2", {"tGamblerName": pl_target["name"]})
        game_work.upsert_info(msg_reply)
        return False


@propDef(
    helpDocDefault={"恶赌道具 锯子": "每次开枪前只能使用 1 次. 下一发子弹若为实弹则伤害 +1."},
    strCustomDefault={
        "strMrPropSaw_1": ("锯子道具 使用成功", "槍管被鋸斷."),
        "strMrPropSaw_2": ("锯子道具 使用失败", "槍管早已被鋸斷."),
    },
)
class 锯子(BaseProp):
    name = "锯子"

    @classmethod
    def can_use(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        return not game_work.get_prop_data(prop_name=cls.name)

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        if not game_work.get_prop_data(prop_name=cls.name):
            msg_reply = msg_event.msg_format("strMrPropSaw_1")
            game_work.upsert_info(msg_reply)
            prop_data = {"name": cls.name}
            game_work.register_prop_event(prop_data)
            return True
        msg_reply = msg_event.msg_format("strMrPropSaw_2")
        game_work.upsert_info(msg_reply)
        return False

    @classmethod
    def on_moment(cls, msg_event, moment, prop_data):
        if moment != "shoot":
            return
        game_work = GameWork.from_event(msg_event)
        game_work.tmp["dmg"] += 1
        prop_data["expired"] = True


@propDef(
    helpDocDefault={"恶赌道具 邀请函": "在特定道具池中, 使目标抽取 2 个道具, 并结束枪手回合."},
    strCustomDefault={
        "strMrPropInvite_1": ("邀请函道具 对自己使用", "{tGamblerName}將邀請函撕碎."),
        "strMrPropInvite_2": ("邀请函道具 对目标使用", "{tSourceName}邀請{tTargetName}參加宴會."),
    },
)
class 邀请函(BaseProp):
    name = "邀请函"
    pool = ("手铐", "锯子", "红牛", "放大镜", "口红", "牛奶", "止疼药")

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        name = game_work.get_name()
        if target == game_work.shooter:
            msg_reply = msg_event.msg_format("strMrPropInvite_1", {"tGamblerName": name})
        else:
            msg_reply = msg_event.msg_format(
                "strMrPropInvite_2",
                {"tSourceName": name, "tTargetName": game_work.get_name(target)},
            )
        game_work.upsert_info(msg_reply)
        game_work.draw_prop(target, 2, cls.pool)
        game_work.tmp["consume_action"] = 1
        game_work.done()
        return True


@propDef(
    helpDocDefault={"恶赌道具 花生": "装填 1 发空弹, 然后重新上膛."},
    strCustomDefault={
        "strMrPropPeanut_1": ("花生道具 使用成功", "{tGamblerName}花生被塞進彈倉."),
    },
)
class 花生(BaseProp):
    name = "花生"

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        msg_reply = msg_event.msg_format("strMrPropPeanut_1", {"tGamblerName": game_work.get_name()})
        game_work.upsert_info(msg_reply)
        game_work.ammo_blank += 1
        game_work.chamber()
        return True


@propDef(
    helpDocDefault={"恶赌道具 巧克力": "装填 1 发实弹, 然后重新上膛."},
    strCustomDefault={
        "strMrPropChocolate_1": ("巧克力道具 使用成功", "{heart}巧克力被塞進彈倉."),
        "strMrPropChocolateHeart": ("巧克力道具 随机描述", "酒心|果仁|果醬|奶油|焦糖|咖啡|抹茶|香草|芝士|辣味|慕斯|奶油"),
    },
)
class 巧克力(BaseProp):
    name = "巧克力"

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        msg_reply = msg_event.msg_format(
            "strMrPropChocolate_1",
            {"heart": msg_event.msg_format("strMrPropChocolateHeart", flagSplit=True)},
        )
        game_work.upsert_info(msg_reply)
        game_work.ammo_live += 1
        game_work.chamber()
        return True


@propDef(
    helpDocDefault={"恶赌道具 香烟": "取出 1 发空弹, 然后重新上膛. 若弹仓内只有实弹, 则取出 1 发实弹."},
    strCustomDefault={
        "strMrPropSmoke_1": ("香烟道具 使用成功", "{tGamblerName}扔掉香煙, 取出一發{tNowBulletType}."),
    },
)
class 香烟(BaseProp):
    name = "香烟"

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        if game_work.ammo_blank > 0:
            game_work.ammo_blank -= 1
            bullet = False
        else:
            game_work.ammo_live -= 1
            bullet = True
        t_value = {
            "tGamblerName": game_work.get_name(),
            "tNowBulletType": msg_event.msg_format("strMrAmmoLive" if bullet else "strMrAmmoBlank"),
        }
        msg_reply = msg_event.msg_format("strMrPropSmoke_1", t_value)
        game_work.upsert_info(msg_reply)
        game_work.chamber()
        return True


@propDef(
    helpDocDefault={"恶赌道具 红牛": "目标HP +1."},
    strCustomDefault={
        "strMrPropRedCow_1": (
            "红牛道具 对自己使用",
            "{tGamblerName}將混著{ingredients}的紅牛將其一飲而盡[hp {tOldHp}->{tNewHp}].",
        ),
        "strMrPropRedCow_2": (
            "红牛道具 对他人使用",
            "{tSourceName}將混著{ingredients}的紅牛喂給{tTargetName}[hp {tOldHp}->{tNewHp}].",
        ),
        "strMrPropRedCowIngredients": ("红牛道具 随机描述", "胰岛素|白開水|辣椒粉|薯片|益達|紅牛?"),
    },
)
class 红牛(BaseProp):
    name = "红牛"

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        game_work.tmp["dmg_type"] = cls.name
        game_work.damage(target, -1, game_work.shooter)
        name = game_work.get_name()
        if target == game_work.shooter:
            msg_reply = msg_event.msg_format(
                "strMrPropRedCow_1",
                {
                    "tGamblerName": name,
                    "ingredients": msg_event.msg_format("strMrPropRedCowIngredients", flagSplit=True),
                    "tOldHp": game_work.tmp["old_hp"],
                    "tNewHp": game_work.tmp["new_hp"],
                },
            )
        else:
            msg_reply = msg_event.msg_format(
                "strMrPropRedCow_2",
                {
                    "tSourceName": name,
                    "ingredients": msg_event.msg_format("strMrPropRedCowIngredients", flagSplit=True),
                    "tTargetName": game_work.get_name(target),
                    "tOldHp": game_work.tmp["old_hp"],
                    "tNewHp": game_work.tmp["new_hp"],
                },
            )
        game_work.upsert_info(msg_reply)
        return True


@propDef(
    helpDocDefault={"恶赌道具 放大镜": "每次开枪前只能使用 1 次. 在开枪前持续显示当前子弹的虚实."},
    strCustomDefault={
        "strMrPropMagnifier_1": ("放大镜道具 使用成功", "{tGamblerName}砸碎放大鏡, 發現槍膛裏是{tNowBulletType}."),
        "strMrPropMagnifier_2": ("放大镜道具 使用失败", "已用放大镜, 开枪前可查看子弹虚实."),
    },
)
class 放大镜(BaseProp):
    name = "放大镜"

    @classmethod
    def can_use(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        return not game_work.get_prop_data(prop_name=cls.name)

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        if not game_work.get_prop_data(prop_name=cls.name):
            t_value = {
                "tGamblerName": game_work.get_name(),
                "tNowBulletType": msg_event.msg_format("strMrAmmoLive" if game_work.bullet else "strMrAmmoBlank"),
            }
            msg_reply = msg_event.msg_format("strMrPropMagnifier_1", t_value)
            game_work.upsert_info(msg_reply)
            prop_data = {"name": cls.name}
            cls.sustain(msg_event, prop_data)
            game_work.register_prop_event(prop_data)
            return True
        msg_reply = msg_event.msg_format("strMrPropMagnifier_2")
        game_work.upsert_info(msg_reply)
        return False

    @classmethod
    def on_moment(cls, msg_event, moment, prop_data):
        if moment == "shoot":
            prop_data["expired"] = True

    @classmethod
    def on_unregister(cls, msg_event, prop_data):
        game_work = GameWork.from_event(msg_event)
        bot_hash = msg_event.bot_hash
        modf_cfg = dictModeCustom[bot_hash][game_work.game["mode"]["name"]]
        game_work.ammo_visible = modf_cfg["modify"]["ammo_visible"]
        game_work.bullet_visible = modf_cfg["modify"]["bullet_visible"]
        return

    @classmethod
    def sustain(cls, msg_event, prop_data):
        game_work = GameWork.from_event(msg_event)
        game_work.ammo_visible = True
        game_work.bullet_visible = True


@propDef(
    helpDocDefault={"恶赌道具 口红": "夺取目标口红和金币以外的 1 个道具, 或重新抽取 1 个道具."},
    strCustomDefault={
        "strMrPropLipstick_1": ("口红道具 对自己使用或目标无道具", "{tGamblerName}{usage}{color}的口紅, 神明贈予{tPropName}."),
        "strMrPropLipstick_2": ("口红道具 对目标使用", "{tSourceName}給{usage}{color}的口紅, {tTargetName}以{tPropName}回贈."),
        "strMrPropLipstickUsage": ("口红道具 随机描述", "塗上|塗上|吃下"),
        "strMrPropLipstickColor": (
            "口红道具 随机色号",
            "複古正紅|牛血色|姨妈紅|梅子紅|磚紅色|楓葉紅|車厘子紅|酒紅色|山楂紅|朱砂紅|元氣橙色|珊瑚色|西柚色|南瓜色|胡蘿蔔色|髒橘色|赤陶色|焦糖色|芒果色|柿子色|淺粉色|桃粉色|玫瑰色|煙熏玫瑰|幹枯玫瑰|豆沙紅|幹枯玫瑰|豆沙粉|薔薇粉|奶茶玫瑰|蜜桃缤纷的黑|顔色正在變幻?",
        ),
    },
)
class 口红(BaseProp):
    name = "口红"

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        props_list = [prop for prop in game_work.players[target]["props"] if prop not in ("口红", "金币")]
        name = game_work.get_name()
        usage = msg_event.msg_format("strMrPropLipstickUsage", flagSplit=True)
        color = msg_event.msg_format("strMrPropLipstickColor", flagSplit=True)
        if target == game_work.shooter or not props_list:
            prop = random.choice(game_work.props_pool)
            msg_reply = msg_event.msg_format(
                "strMrPropLipstick_1",
                {"tGamblerName": name, "usage": usage, "color": color, "tPropName": prop},
            )
            game_work.upsert_info(msg_reply)
        else:
            prop = random.choice(props_list)
            target_name = game_work.get_name(target)
            msg_reply = msg_event.msg_format(
                "strMrPropLipstick_2",
                {"tSourceName": name, "usage": usage, "color": color, "tTargetName": target_name, "tPropName": prop},
            )
            game_work.upsert_info(msg_reply)
            game_work.remove_prop(target, prop)
        game_work.remove_prop(game_work.shooter, cls.name)
        game_work.get_prop(game_work.shooter, prop)
        return False


@propDef(
    helpDocDefault={"恶赌道具 扑克": "反转子弹虚实, 并在效果期间隐藏弹仓."},
    strCustomDefault={
        "strMrPropPoker_1": ("扑克道具 使用成功", "{tGamblerName}從牌堆抽到[{poker}], 命運已然改變."),
        "strMrPropPoker_2": ("扑克道具 失效", "迷霧被驅散了."),
        "strMrPropPokerSuits": ("扑克道具 花色", "方片♦️|梅花♣️|紅桃♥️|黑桃♠️"),
        "strMrPropPokerRanks": ("扑克道具 点数", "A|2|3|4|5|6|7|8|9|10|J|Q|K"),
        "strMrPropPokerJoker": ("扑克道具 大小王", "JOKER|joker"),
    },
)
class 扑克(BaseProp):
    name = "扑克"

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        if random.randint(1, 54) > 2:
            poker = msg_event.msg_format("strMrPropPokerSuits", flagSplit=True) + msg_event.msg_format(
                "strMrPropPokerRanks", flagSplit=True
            )
        else:
            poker = msg_event.msg_format("strMrPropPokerJoker", flagSplit=True)
        msg_reply = msg_event.msg_format(
            "strMrPropPoker_1",
            {
                "tGamblerName": game_work.get_name(),
                "poker": poker,
            },
        )
        game_work.upsert_info(msg_reply)
        prop_data = {"name": cls.name}
        if not game_work.get_prop_data(prop_name=cls.name):
            game_work.register_prop_event(prop_data)
        if game_work.bullet:
            game_work.ammo_blank += 1
            game_work.ammo_live -= 1
        else:
            game_work.ammo_blank -= 1
            game_work.ammo_live += 1
        game_work.bullet = not game_work.bullet
        cls.sustain(msg_event, prop_data)
        return True

    @classmethod
    def on_moment(cls, msg_event, moment, prop_data):
        if moment in ["shoot", "reload"]:
            prop_data["expired"] = True

    @classmethod
    def on_unregister(cls, msg_event, prop_data):
        game_work = GameWork.from_event(msg_event)
        bot_hash = msg_event.bot_hash
        modf_cfg = dictModeCustom[bot_hash][game_work.game["mode"]["name"]]
        game_work.ammo_visible = modf_cfg["modify"]["ammo_visible"]
        game_work.bullet_visible = modf_cfg["modify"]["bullet_visible"]
        msg_reply = msg_event.msg_format("strMrPropPoker_2")
        game_work.upsert_info(msg_reply)
        return

    @classmethod
    def sustain(cls, msg_event, prop_data):
        game_work = GameWork.from_event(msg_event)
        game_work.ammo_visible = False
        game_work.bullet_visible = False
        return


@propDef(
    helpDocDefault={"恶赌道具 转盘": "以特殊比例重新装填弹仓, 并卸载特定道具."},
    strCustomDefault={
        "strMrPropRoulette_1": ("转盘道具 使用成功", "鏽迹斑斑的轉盤開始變換……現在是世界線[{garbled}]."),
    },
)
class 转盘(BaseProp):
    name = "转盘"
    clear_prop = ("扑克",)

    @staticmethod
    def garbled():
        return "".join(random.choice(string.ascii_letters + string.digits + string.punctuation) for _ in range(8))

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        msg_reply = msg_event.msg_format(
            "strMrPropRoulette_1",
            {"garbled": cls.garbled()},
        )
        game_work.upsert_info(msg_reply)
        ammo = random.randint(1, 6)
        ammo_blank = ammo - random.randint(1, ammo)
        ammo_live = ammo - ammo_blank
        game_work.ammo_live, game_work.ammo_blank = ammo_live, ammo_blank
        game_work.chamber()
        for clear_prop in cls.clear_prop:
            prop_data = game_work.get_prop_data(prop_name=clear_prop)
            if prop_data:
                game_work.unregister_prop_event(prop_data[0]["id"])
        game_work.reply["below"]["show_ammo"] = True
        return True


@propDef(
    helpDocDefault={"恶赌道具 牛奶": "在特定道具池中, 使目标抽取 2 个道具, 其余赌徒抽取 1 个道具."},
    strCustomDefault={
        "strMrPropMilk_1": ("牛奶道具 对自己使用", "{tGamblerName}飲下{milk}, 在暈眩中神明降下賜福.."),
        "strMrPropMilk_2": ("牛奶道具 对目标使用", "{tSourceName}讓{tTargetName}飲下{milk}, 在暈眩中神明降下賜福.."),
        "strMrPropMilkType": (
            "牛奶道具 随机描述",
            "生鮮牛乳|酸奶|純牛奶|調味奶|炼乳|奶昔|奶酪|複原乳|濃縮牛乳|變質牛乳|冷凍牛乳",
        ),
    },
)
class 牛奶(BaseProp):
    name = "牛奶"
    pool = ("手铐", "锯子", "邀请函", "花生", "巧克力", "香烟", "红牛", "放大镜", "口红", "扑克", "转盘")

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        name = game_work.get_name()
        milk = msg_event.msg_format("strMrPropMilkType", flagSplit=True)
        if target == game_work.shooter:
            msg_reply = msg_event.msg_format("strMrPropMilk_1", {"tGamblerName": name, "milk": milk})
        else:
            msg_reply = msg_event.msg_format(
                "strMrPropMilk_2", {"tSourceName": name, "tTargetName": game_work.get_name(target), "milk": milk}
            )
        game_work.upsert_info(msg_reply)
        game_work.draw_prop(target, 2, cls.pool)
        for pl in game_work.alive:
            if pl != target:
                game_work.draw_prop(pl, 1, cls.pool)
        return True


@propDef(
    helpDocDefault={"恶赌道具 金币": "兑换任意 1 个道具, 部分道具兑换后将直接使用. 增加指令: 购买(道具名)."},
    strCustomDefault={
        "strMrPropGold_1": ("金币道具 使用成功", "{tGamblerName}向自動販賣機投入一枚{quality}的金幣, 自動販賣機吐出{tPropName}."),
        "strMrPropGold_2": (
            "金币道具 使用成功",
            "{tGamblerName}向自動販賣機投入一枚{quality}的金幣, 結果沒有任何反應, {tGamblerName}將其砸爛，取出{tPropName}.",
        ),
        "strMrPropGold_3": ("金币道具 禁售提示", "{tPropName}被禁售了."),
        "strMrPropGoldQuality": ("金币道具 随机描述", "嶄新|啞暗|磨損|變形|鏽蝕|斑駁|鏤空|黏膩|沾血"),
    },
)
class 金币(BaseProp):
    name = "金币"
    direct_use = ("锯子", "花生", "巧克力", "香烟", "放大镜", "扑克", "转盘", "牛奶")

    @classmethod
    def purchase_prop(cls, msg_event, user_id, prop):
        """用金币购买道具；成功时返回 None，命令调用方负责 format_reply。"""
        game_work = GameWork.from_event(msg_event)
        inventory = game_work.players[user_id]["props"]
        if cls.name not in inventory:
            return msg_event.msg_format("strMrGamblerPropNone", {"tPropName": cls.name})
        config = dictPropCustom[msg_event.bot_hash].get(prop, {})
        prop_cls = propReg.get(prop)
        if (
            prop == cls.name
            or prop_cls is BaseProp
            or prop in game_work.props_banned
            or (not config.get("allowed", prop_cls.allowed) and prop not in game_work.props_allowed)
        ):
            game_work.upsert_info(msg_event.msg_format("strMrPropGold_3", {"tPropName": prop}))
            return
        inventory.remove(cls.name)
        inventory.append(prop)
        t_value = {
            "tGamblerName": game_work.get_name(user_id),
            "tPropName": prop,
            "quality": msg_event.msg_format("strMrPropGoldQuality", flagSplit=True),
        }
        if random.randint(1, 4) == 1:
            game_work.upsert_info(msg_event.msg_format("strMrPropGold_1", t_value))
        else:
            game_work.upsert_info(msg_event.msg_format("strMrPropGold_2", t_value))
        # 部分道具直接使用
        if prop in cls.direct_use:
            propReg.apply(msg_event, prop, user_id, user_id)
        return

    @staticmethod
    def enumerate(msg_event, state: GameState):
        if "金币" not in state.pl_self.props:
            return ()

        props = dictPropCustom[msg_event.bot_hash]
        return tuple(
            ("purchase", prop, -1)
            for prop in sorted(propReg.list())
            if prop != "金币"
            and prop not in state.props_banned
            and (props.get(prop, {}).get("allowed", propReg.get(prop).allowed) or prop in state.props_allowed)
        )

    @classmethod
    def execute(cls, msg_event, action):
        game_work = GameWork.from_event(msg_event)
        cls.purchase_prop(msg_event, game_work.shooter, action.prop)

    @staticmethod
    def to_action(state, action_key):
        return BotAction.custom("purchase", prop=action_key[1])

    @classmethod
    def init_after(cls):
        register_action_hook("purchase", cls.execute, cls.enumerate, cls.to_action)

        prop_list = (prop for prop in propReg.list() if prop != cls.name)

        @command.plState("play")
        @command.msgRegex(f"^(?:购买|購買) *({'|'.join(prop_list)})$", "[购买,購買](道具名) //使用金币兑换道具.")
        def purchase(plugin_event, Proc, msg_event, groups):
            user_id = msg_event.user_id
            game_work = GameWork.from_event(msg_event)
            if user_id != game_work.shooter:
                msg_reply = msg_event.msg_format(
                    "strMrGamblerTurn",
                    {"tGamblerName": game_work.get_name()},
                )
                plugin_event.reply(msg_reply)
                return
            reply = cls.purchase_prop(msg_event, user_id, groups[0])
            if reply is not None:
                plugin_event.reply(reply)
                return
            plugin_event.reply(game_work.format_reply())
            return


@propDef(
    helpDocDefault={"恶赌道具 止疼药": "目标在其回合结束前受到的伤害转变为等值的神经麻痹. 若对枪手使用时, 效果延长到下回合结束."},
    strCustomDefault={
        "strMrPropPain_1": ("止疼药道具 对自己使用", "{tGamblerName}服用止疼药."),
        "strMrPropPain_2": ("止疼药道具 对目标使用", "{tSourceName}喂{tTargetName}服用止疼药."),
        "strMrPropPain_3": ("止疼药道具 使用失败", "{tGamblerName}已服用止疼药."),
    },
)
class 止疼药(BaseProp):
    name = "止疼药"

    @classmethod
    def can_use(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        return not game_work.get_effect_data(target, "神经麻痹")

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        if game_work.get_effect_data(target, "神经麻痹"):
            msg_reply = msg_event.msg_format("strMrPropPain_3", {"tGamblerName": game_work.get_name(target)})
            game_work.upsert_info(msg_reply)
            return False
        if target == game_work.shooter:
            msg_reply = msg_event.msg_format("strMrPropPain_1", {"tGamblerName": game_work.get_name(target)})
        else:
            msg_reply = msg_event.msg_format(
                "strMrPropPain_2",
                {
                    "tSourceName": game_work.get_name(),
                    "tTargetName": game_work.get_name(target),
                },
            )
        game_work.upsert_info(msg_reply)
        effectReg.get("神经麻痹").apply(msg_event, target, 0)
        return True


@propDef(
    helpDocDefault={
        "恶赌道具 烟花": "所有赌徒各有1/2的概率HP -1. 每杀死一名赌徒, 重新生效一次, 且概率提高至2/3. 每生效一次, 所有赌徒抽取 1 个道具."
    },
    strCustomDefault={
        "strMrPropFirework_1": ("烟花道具 使用成功", "{tGamblerName}燃放煙花, 天空變得五彩斑斕."),
    },
)
class 烟花(BaseProp):
    name = "烟花"

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        msg_reply = msg_event.msg_format("strMrPropFirework_1", {"tGamblerName": game_work.get_name(target)})
        game_work.upsert_info(msg_reply)
        prop_data = {"name": cls.name, "data": {"reactivation": 0, "draws": 1}}
        game_work.register_prop_event(prop_data)
        game_work.tmp["is_check_over"] = False
        alive = game_work.alive
        for pl in alive:
            c_hp = game_work.players[pl]["hp"]
            game_work.tmp[f"{pl}_old_hp"] = c_hp
            game_work.tmp[f"{pl}_new_hp"] = c_hp
            if random.randint(1, 2) == 1:
                game_work.damage(pl, 1, game_work.shooter)
                game_work.tmp[f"{pl}_new_hp"] = game_work.tmp["new_hp"]
        cls.explosion(msg_event, alive)
        game_work.unregister_prop_event(prop_name=cls.name)
        situation = [
            f"{game_work.get_name(pl)}[hp {game_work.tmp[f'{pl}_old_hp']}->{game_work.tmp[f'{pl}_new_hp']}]."
            for pl in alive
            if game_work.tmp[f"{pl}_old_hp"] != game_work.tmp[f"{pl}_new_hp"]
        ]
        situation_str = "\n".join(situation)
        game_work.upsert_info(situation_str)
        if not game_work.try_over():
            draws = prop_data["data"]["draws"]
            for pl in game_work.alive:
                game_work.draw_prop(pl, draws)
            if game_work.players[game_work.shooter]["is_dead"]:
                game_work.done()
        return True

    @classmethod
    def on_moment(cls, msg_event, moment, prop_data):
        if moment != "dead":
            return
        game_work = GameWork.from_event(msg_event)
        current_data = game_work.get_prop_data(prop_name=cls.name)[0]
        current_data["data"]["reactivation"] += 1
        current_data["data"]["draws"] += 1

    @classmethod
    def explosion(cls, msg_event, alive):
        game_work = GameWork.from_event(msg_event)
        current_data = game_work.get_prop_data(prop_name=cls.name)[0]
        while current_data["data"]["reactivation"] > 0:
            current_data["data"]["reactivation"] -= 1
            for pl in alive:
                if random.randint(1, 3) != 3:
                    game_work.damage(pl, 1, game_work.shooter)
                    game_work.tmp[f"{pl}_new_hp"] = game_work.tmp["new_hp"]
        return


# endregion
# @propDef(
#     helpDocDefault={"恶赌道具 和你爆了": "所有赌徒投掷d6, 点数最大者移除所有道具并受到 999伤害. 随即使用者受到 1点伤害."},
#     strCustomDefault={
#         "strMrPropBoom_Dice": ("和你爆了道具 骰子点数", "{tGamblerName}擲出[{tDice}]."),
#         "strMrPropBoom_1": ("和你爆了道具 使用成功", "骰聲迴響, {tAllGamblerDice}\n{tAllMaxDiceGambler}被炸飛了."),
#     },
# )
class 和你爆了(BaseProp):
    name = "和你爆了"
    allowed = False

    @classmethod
    def apply(cls, msg_event, target):
        game_work = GameWork.from_event(msg_event)
        t_value = {}
        link = msg_event.msg_format("strMrLink")
        pls_dice = {}
        for pl in game_work.alive:
            pls_dice[pl] = random.randint(1, 6)
        max_dice = max(pls_dice.values())
        max_dice_pl = [pl for pl, v in pls_dice.items() if v == max_dice]
        t_value = {
            "tAllGamblerDice": "\n".join(
                [
                    msg_event.msg_format("strMrPropBoom_Dice", {"tGamblerName": game_work.get_name(pl), "tDice": v})
                    for pl, v in pls_dice.items()
                ]
            ),
            "tAllMaxDiceGambler": link.join([game_work.get_name(pl) for pl in max_dice_pl]),
        }
        game_work.upsert_info(msg_event.msg_format("strMrPropBoom_1", t_value))

        user_id = game_work.shooter
        game_work.tmp["is_check_over"] = False
        game_work.tmp["dmg_type"] = cls.name
        for pl in max_dice_pl:
            game_work.players[pl]["props"] = []
            game_work.tmp["is_attack_me"] = True
            game_work.damage(pl, 999, user_id)
        if not game_work.players[user_id]["is_dead"]:
            game_work.damage(user_id, 1, user_id)
        if not game_work.try_over():
            game_work.done()
        return True
