# -*- encoding: utf-8 -*-
"""Core/base.py 的 request_action 桥接客户端单元测试。"""

from types import SimpleNamespace

from fakes import add_player, build_game, msg_event_for

from MammonRoulette.Core.base import requests as bridge_requests
from MammonRoulette.Core.registry import bot_can_access, requests as registry_requests
from MammonRoulette.Core.work import GameWork


def bridge_game(bullet=True, bullet_visible=True, enemy=True):
    game = build_game("经典")
    add_player(game, "bot_1", name="BOT", hp=4, actions=1, bot_model="强化学习")
    if enemy:
        add_player(game, "u2", name="敌人", hp=4, actions=0)
    game["data"].update({"shooter": "bot_1", "bullet": bool(bullet), "ammo_live": 1, "ammo_blank": 1})
    game["data"]["modify"].update({"bullet_visible": bullet_visible, "ammo_visible": True})
    msg_event = msg_event_for(game)
    return game, msg_event, GameWork.from_event(msg_event)


def fake_response(status_code, index):
    return SimpleNamespace(status_code=status_code, json=lambda: {"index": index})


def health_response(status_code=200, ok=True, bot_models=None):
    payload = {"ok": ok, "bot_models": ["Air"] if bot_models is None else bot_models}
    return SimpleNamespace(status_code=status_code, json=lambda: payload)


def test_can_access_accepts_loaded_model(monkeypatch):
    monkeypatch.setattr(registry_requests, "get", lambda *a, **k: health_response())
    assert bot_can_access("Air") is True


def test_can_access_rejects_unavailable_model(monkeypatch):
    monkeypatch.setattr(registry_requests, "get", lambda *a, **k: health_response(bot_models=[]))
    assert bot_can_access("Air") is False
    monkeypatch.setattr(registry_requests, "get", lambda *a, **k: health_response(ok=False))
    assert bot_can_access("Air") is False


def test_can_access_rejects_bad_response_and_network_error(monkeypatch):
    monkeypatch.setattr(registry_requests, "get", lambda *a, **k: health_response(status_code=500))
    assert bot_can_access("Air") is False

    def boom(*args, **kwargs):
        raise RuntimeError("connection refused")

    monkeypatch.setattr(registry_requests, "get", boom)
    assert bot_can_access("Air") is False


def test_request_action_maps_valid_index(monkeypatch):
    _game, msg_event, work = bridge_game()
    monkeypatch.setattr(bridge_requests, "post", lambda *a, **k: fake_response(200, 0))
    action = work.get_state().request_action(msg_event, "强化学习")
    assert action.type == "shoot"
    assert action.target == "bot_1"


def test_request_action_falls_back_on_out_of_range_index(monkeypatch):
    _game, msg_event, work = bridge_game()
    monkeypatch.setattr(bridge_requests, "post", lambda *a, **k: fake_response(200, 99))
    action = work.get_state().request_action(msg_event, "强化学习")
    assert action.type == "shoot"
    assert action.target == "u2"


def test_request_action_falls_back_on_non_200(monkeypatch):
    _game, msg_event, work = bridge_game()
    monkeypatch.setattr(bridge_requests, "post", lambda *a, **k: fake_response(500, 0))
    action = work.get_state().request_action(msg_event, "强化学习")
    assert action.type == "shoot"
    assert action.target == "u2"


def test_request_action_falls_back_on_network_error(monkeypatch):
    _game, msg_event, work = bridge_game()

    def boom(*a, **k):
        raise RuntimeError("connection refused")

    monkeypatch.setattr(bridge_requests, "post", boom)
    action = work.get_state().request_action(msg_event, "强化学习")
    assert action.type == "shoot"
    assert action.target == "u2"


def test_request_action_falls_back_to_self_shoot_on_visible_blank(monkeypatch):
    _game, msg_event, work = bridge_game(bullet=False, bullet_visible=True, enemy=True)

    def boom(*a, **k):
        raise RuntimeError("connection refused")

    monkeypatch.setattr(bridge_requests, "post", boom)
    action = work.get_state().request_action(msg_event, "强化学习")
    assert action.type == "shoot"
    assert action.target == ""


def test_request_action_payload_contains_bot_model(monkeypatch):
    _game, msg_event, work = bridge_game()
    captured = {}

    def capture(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return fake_response(200, 0)

    monkeypatch.setattr(bridge_requests, "post", capture)
    work.get_state().request_action(msg_event, "强化学习")
    assert captured["payload"]["bot_model"] == "强化学习"
    assert "state" in captured["payload"]
    assert isinstance(captured["payload"]["actions"], list)
