import json
import random
from pathlib import Path
from types import SimpleNamespace

import pytest
from bots.jade import agent as jade_agent
from bots.jade.agent import read_model
from bots.jade.duel import _options
from bots.registry import AgentRegistry
from fakes import FakePluginEvent, build_game, msg_event_for
from server import app

from MammonRoulette.Core import base, registry
from MammonRoulette.Core.work import GameWork
from MammonRoulette.Defs.bot import jade


@pytest.fixture(scope="module")
def agents():
    return AgentRegistry(str(Path(__file__).resolve().parents[1] / "MammonRoulette/data/botModel"))


@pytest.mark.parametrize("mode", ["经典", "道具", "金币", "勇者", "赌徒"])
@pytest.mark.parametrize("seats", range(2, 9))
def test_jade_game(monkeypatch, agents, mode, seats):
    monkeypatch.setitem(app.config, "REGISTRY", agents)
    client = app.test_client()
    calls = []
    errors = []

    def post(url, json, timeout):
        response = client.post("/act", json=json)
        if response.status_code != 200:
            errors.append(response.get_json())
            return SimpleNamespace(status_code=response.status_code, json=response.get_json)
        index = response.get_json()["index"]
        if type(index) is not int or not 0 <= index < len(json["actions"]):
            errors.append(index)
            return SimpleNamespace(status_code=500)
        calls.append(json["actions"][index])
        return SimpleNamespace(status_code=200, json=response.get_json)

    def get(url, timeout):
        response = client.get("/health")
        return SimpleNamespace(status_code=response.status_code, json=response.get_json)

    monkeypatch.setattr(base, "requests", SimpleNamespace(post=post))
    original_decide = jade.decide

    def checked_decide(event, state, memory):
        before = len(calls)
        assert before < 1024, "单局超过 1024 次决策"
        action = original_decide(event, state, memory)
        assert not errors
        assert len(calls) == before + 1
        key = calls[-1]
        assert action == state.to_action((key["kind"], key["prop"], key["slot"]))
        return action

    monkeypatch.setattr(jade, "decide", staticmethod(checked_decide))
    monkeypatch.setattr(registry, "requests", SimpleNamespace(get=get))
    monkeypatch.setattr(GameWork, "over", lambda w: w.game.update(over=True))
    monkeypatch.setattr(GameWork, "format_reply", lambda w: "")
    event = msg_event_for(build_game(mode, seats))
    event.msg_format = lambda *args, **kwargs: ""
    assert registry.botReg.can_join(event, "死玉")
    work = GameWork.from_event(event)
    original = random.getstate()
    try:
        random.seed(1024 + seats)
        for i in range(seats):
            work.join(f"p{i}", "死玉")
        work.start(FakePluginEvent())
    finally:
        random.setstate(original)
    assert not errors
    assert calls and work.flag_over and len(work.alive) == 1
    if mode == "金币":
        assert any(a["kind"] == "purchase" for a in calls)


@pytest.mark.parametrize("mode,seats", [("经典", 1), ("勇者", 9)])
def test_jade_refuses_unsupported(mode, seats, monkeypatch):
    monkeypatch.setattr("MammonRoulette.Defs.bot.bot_can_access", lambda name: True)
    event = msg_event_for(build_game(mode, seats))
    assert not jade.can_join(event)
    assert jade.join_refused(event)[0] == "strMrBotJadeJoinRefused"


def test_jade_offline(monkeypatch):
    monkeypatch.setattr(registry, "requests", SimpleNamespace())
    event = msg_event_for(build_game("勇者"))
    assert not jade.can_join(event)
    assert jade.join_refused(event)[0] == "strMrBotJadeOffline"


def test_jade_shop_respects_bans(monkeypatch):
    event = msg_event_for(build_game("金币"))
    work = GameWork.from_event(event)
    work.join("a", "死玉")
    work.join("b", "死玉")
    work.shooter = "a"
    work.players["a"]["props"].append("金币")
    work.props_banned.append("手铐")
    state = work.get_state()
    original = state.props_allowed

    def request(view, event, model):
        actions = view.legal_actions(event)
        assert ("purchase", "手铐", -1) not in actions
        assert ("purchase", "放大镜", -1) in actions
        return view.to_action(("purchase", "放大镜", -1))

    monkeypatch.setattr(base.GameState, "request_action", request)
    assert jade.decide(event, state, {}).prop == "放大镜"
    assert state.props_allowed == original


def test_hero_duel_uses_visible_information_only(agents):
    event = msg_event_for(build_game("勇者"))
    work = GameWork.from_event(event)
    work.join("a", "死玉")
    work.join("b", "死玉")
    work.shooter = "a"
    state = work.get_state().to_json
    actions = [{"kind": "shoot", "prop": None, "slot": slot} for slot in (0, -1)]
    payload = {"bot_model": "死玉", "state": state, "actions": actions}
    state.update(ammo_visible=False, bullet_visible=False)
    for hidden in (0, 1):
        state.update(bullet=hidden, ammo_live=hidden, ammo_total=1)
        assert agents.act(payload) == 0
    state.update(bullet_visible=True, bullet=0)
    assert agents.act(payload) == 1


def test_jade_disk_model_controls_decision(tmp_path, agents, monkeypatch):
    path = tmp_path / "jade"
    model = json.loads((Path(agents.model_dir) / "jade").read_text(encoding="utf-8"))
    event = msg_event_for(build_game("勇者"))
    work = GameWork.from_event(event)
    work.join("a", "死玉")
    work.join("b", "死玉")
    work.shooter = "a"
    state = work.get_state().to_json
    state.update(ammo_visible=True, bullet_visible=False, ammo_live=1, ammo_blank=1, ammo_total=2)
    actions = [{"kind": "shoot", "prop": None, "slot": slot} for slot in (0, -1)]
    payload = {"bot_model": "死玉", "state": state, "actions": actions}
    assert agents.act(payload) == 0
    model["hero_duel"]["risk"] = 0.6
    path.write_text(json.dumps(model), encoding="utf-8")
    with monkeypatch.context() as patch:
        patch.setattr(jade_agent, "_model_dir", jade_agent._model_dir)
        patch.setattr(jade_agent, "_policy", jade_agent._policy)
        jade_agent.configure(str(tmp_path))
        assert jade_agent._policy is None
        assert agents.act(payload) == 1
        assert jade_agent._policy.risk == 0.6
    assert agents.act(payload) == 0


@pytest.mark.parametrize("invalid", ["{", "{}", '{"version": 999}', '{"version": 1, "bot_model": "死玉", "hero_duel": {}}'])
def test_jade_rejects_invalid_model(tmp_path, invalid):
    path = tmp_path / "jade"
    path.write_text(invalid, encoding="utf-8")
    with pytest.raises(ValueError):
        read_model(path)


def test_v2_only_changes_hero_duels(tmp_path, agents):
    legacy = {"risk": 0.3, "saw": 0.75, "invert": True, "shop": "放大镜"}
    path = tmp_path / "jade"
    path.write_text(json.dumps({"version": 1, "bot_model": "死玉", "hero_duel": legacy}), encoding="utf-8")
    old = read_model(path)
    for mode, seats in [("勇者", 2), ("勇者", 3), ("经典", 2), ("道具", 2), ("金币", 2), ("赌徒", 2)]:
        event = msg_event_for(build_game(mode, seats))
        work = GameWork.from_event(event)
        for player in "abc"[:seats]:
            work.join(player, "死玉")
        work.shooter = "a"
        state = work.get_state().to_json
        state.update(ammo_visible=True, bullet_visible=False, ammo_live=2, ammo_blank=1, ammo_total=3)
        state["players"][0]["props"] = ["香烟", "放大镜"]
        actions = [{"kind": "shoot", "prop": None, "slot": slot} for slot in (0, -1)]
        actions += [{"kind": "use_prop", "prop": prop, "slot": -1} for prop in ("香烟", "放大镜")]
        payload = {"bot_model": "死玉", "state": state, "actions": actions}
        keys = [(a["kind"], a["prop"], a["slot"]) for a in actions]
        assert jade_agent.choose(state, keys, old) == 3
        assert agents.act(payload) == (2 if (mode, seats) == ("勇者", 2) else 3)


@pytest.mark.parametrize("key,value", [("risk", -1), ("danger_hp", True), ("draw_bonus", 1.1)])
def test_v2_model_bounds(tmp_path, agents, key, value):
    model = json.loads((Path(agents.model_dir) / "jade").read_text(encoding="utf-8"))
    model["hero_duel"][key] = value
    path = tmp_path / "jade"
    path.write_text(json.dumps(model), encoding="utf-8")
    with pytest.raises(ValueError, match=key):
        read_model(path)


def test_v2_search_terminal_and_magic_damage():
    attack, draw = _options(1, 1, 1, 0, 0.12)
    assert attack == pytest.approx(1)
    assert draw == 0
    attack, draw = _options(2, 2, 1, 0, 0.12)
    # 最后一次判定有 1/3 概率直接结束，另外 2/3 按剩余生命和先手估值。
    assert attack == pytest.approx(1 / 3 + 2 / 3 * (1 - 1.65 / 3.65))
    assert draw == pytest.approx(2 / 3 * (1 - 2.65 / 3.65))


def test_v2_search_cache_separates_model_parameters():
    low = _options(5, 5, 1, 3, 0)
    high = _options(5, 5, 1, 3, 0.25)
    assert high[1] > low[1]
    assert _options(5, 5, 1, 3, 0) == low


@pytest.mark.parametrize(
    "bullet,hp,props,expected",
    [
        (0, 1, ["红牛", "扑克"], ("shoot", None, -1)),
        (1, 1, ["红牛", "扑克"], ("shoot", None, 0)),
        (1, 2, ["锯子", "扑克"], ("use_prop", "锯子", -1)),
        (1, 2, ["金币"], ("purchase", "锯子", -1)),
        (1, 5, ["扑克"], ("use_prop", "扑克", -1)),
    ],
)
def test_v2_actions_independent_of_enumeration_order(agents, bullet, hp, props, expected):
    event = msg_event_for(build_game("勇者"))
    work = GameWork.from_event(event)
    work.join("a", "死玉")
    work.join("b", "达尔文")
    work.shooter = "a"
    work.players["a"]["props"] = props
    work.players["b"]["hp"] = hp
    state = work.get_state()
    state.bullet_visible = True
    state.bullet = bullet
    keys = state.legal_actions(event)
    for order in (keys, keys[::-1]):
        actions = [{"kind": k, "prop": p, "slot": s} for k, p, s in order]
        payload = {"bot_model": "死玉", "state": state.to_json, "actions": actions}
        assert order[agents.act(payload)] == expected


def test_v2_does_not_offer_banned_purchase(agents):
    event = msg_event_for(build_game("勇者"))
    work = GameWork.from_event(event)
    work.join("a", "死玉")
    work.join("b", "达尔文")
    work.shooter = "a"
    work.players["a"]["props"] = ["金币"]
    work.players["b"]["hp"] = 2
    work.props_banned.extend(["锯子", "手铐"])
    state = work.get_state()
    state.bullet_visible = True
    state.bullet = 1
    keys = state.legal_actions(event)
    actions = [{"kind": k, "prop": p, "slot": s} for k, p, s in keys]
    i = agents.act({"bot_model": "死玉", "state": state.to_json, "actions": actions})
    assert keys[i] == ("purchase", "红牛", -1)
