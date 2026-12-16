# -*- encoding: utf-8 -*-
"""行动钩子与购买动作补全测试。"""

import pytest
from fakes import add_player, build_game, msg_event_for

from MammonRoulette.Core.base import BotAction, GameState, PlayerView
from MammonRoulette.Core.hook import actionsHook, register_action_hook
from MammonRoulette.Core.registry import botReg
from MammonRoulette.Core.work import GameWork
from MammonRoulette.custom import dictPropCustom
from MammonRoulette.Defs.prop import 金币


def test_purchase_hook_uses_custom_action():
    action = BotAction.custom("purchase", prop="锯子")
    assert action.type == "purchase"
    assert action.prop == "锯子"


def test_legal_actions_includes_purchase_when_holding_gold():
    game = build_game("勇者")
    add_player(game, "u1", name="甲", hp=5, actions=1)
    game["data"]["players"]["u1"]["props"] = ["金币"]
    game["data"]["shooter"] = "u1"
    msg_event = msg_event_for(game)
    state = GameWork.from_event(msg_event).get_state()
    actions = state.legal_actions(msg_event)
    assert ("purchase", "锯子", -1) in actions
    assert all(action[0] != "purchase" or action[1] != "金币" for action in actions)


def test_legal_actions_omits_purchase_without_gold():
    game = build_game("勇者")
    add_player(game, "u1", name="甲", hp=5, actions=1)
    game["data"]["players"]["u1"]["props"] = []
    game["data"]["shooter"] = "u1"
    msg_event = msg_event_for(game)
    state = GameWork.from_event(msg_event).get_state()
    actions = state.legal_actions(msg_event)
    assert not any(action[0] == "purchase" for action in actions)


def test_to_action_maps_purchase():
    state = GameState(
        pl_self=PlayerView(id="p0", is_shooter=True),
        players=(PlayerView(id="p0", is_shooter=True),),
        shooter="p0",
        player_count=1,
        alive_count=1,
    )
    action = state.to_action(("purchase", "锯子", -1))
    assert action.type == "purchase"
    assert action.prop == "锯子"


def test_execute_purchase_consumes_gold(monkeypatch):
    game = build_game("勇者")
    add_player(game, "u1", name="甲", hp=5, actions=1)
    game["data"]["players"]["u1"]["props"] = ["金币"]
    game["data"]["shooter"] = "u1"
    msg_event = msg_event_for(game)
    work = GameWork.from_event(msg_event)
    import random

    monkeypatch.setattr(random, "randint", lambda a, b: 1)
    金币.execute(msg_event, BotAction.custom("purchase", prop="锯子"))
    assert "金币" not in game["data"]["players"]["u1"]["props"]
    assert work.get_prop_data(prop_name="锯子")


@pytest.mark.parametrize("reset", [None, "allowed", "手铐"])
def test_darwin_purchases_missing_handcuffs(monkeypatch, reset):
    game = build_game("勇者")
    add_player(game, "bot_1", name="BOT", hp=5, actions=1, bot_model="达尔文")
    add_player(game, "u2", name="敌人", hp=5, actions=0)
    game["data"]["players"]["bot_1"]["props"] = ["金币"]
    game["data"]["shooter"] = "bot_1"
    msg_event = msg_event_for(game)
    props = dictPropCustom[msg_event.bot_hash]
    if reset == "allowed":
        monkeypatch.delitem(props["手铐"], "allowed")
    elif reset == "手铐":
        monkeypatch.delitem(props, "手铐")
    work = GameWork.from_event(msg_event)
    state = work.get_state()
    assert ("purchase", "手铐", -1) in state.legal_actions(msg_event)
    action = botReg.get("达尔文").decide(msg_event, state, {})
    assert action.type == "purchase"
    assert action.prop == "手铐"
    金币.execute(msg_event, action)
    assert work.players["bot_1"]["props"] == ["手铐"]
    assert work.get_prop("u2", "手铐") == "手铐"


def test_custom_action_hook_is_enumerated():
    def enumerate_custom(msg_event, state):
        return [("custom", "x", -1)]

    def execute_custom(msg_event, action):
        return None

    register_action_hook("custom", execute_custom, enumerate_custom)
    try:
        state = GameState(
            pl_self=PlayerView(id="p0", is_shooter=True),
            players=(PlayerView(id="p0", is_shooter=True),),
            shooter="p0",
            player_count=1,
            alive_count=1,
        )
        actions = state.legal_actions(None)
        assert ("custom", "x", -1) in actions
    finally:
        actionsHook.pop("custom", None)
