"""跨回合事件以及同一动作内的多次伤害结算。"""

import random

import pytest
from fakes import FakePluginEvent, RandSeq, add_player, build_game, msg_event_for

from MammonRoulette import msgReply
from MammonRoulette.Core.base import Moment
from MammonRoulette.Core.registry import effectReg, propReg
from MammonRoulette.Core.work import GameWork


def make_turn(ids="abc"):
    game = build_game("道具", len(ids), start=True)
    for uid in ids:
        add_player(game, uid, hp=4, actions=int(uid == "a"))
    game["data"].update(shooter="a", ammo_live=2, ammo_blank=2, bullet=True)
    return GameWork.from_event(msg_event_for(game))


def test_event_checks_victory_after_mode_hook(monkeypatch, roulette_db):
    work = make_turn("ab")
    monkeypatch.setattr(work.mode, "shoot", staticmethod(lambda event: work.players["b"].update(is_dead=True)))
    work.shoot("b")
    assert work.flag_over and work.alive == ["a"]
    assert work.ammo_live == 2
    assert work.players["b"]["hp"] == 4


def test_events_respect_deferred_victory(roulette_db):
    work = make_turn("ab")
    work.tmp["is_check_over"] = False
    work.damage("a", 4, "a")
    work.handle_event(Moment.RELOAD)
    assert not work.flag_over and work.shooter == "a"
    work.damage("b", 4, "a")
    assert not work.flag_over and not work.alive
    assert work.try_over()
    assert work.tmp["is_check_over"] is True


def add_pending_damage(work, target, source, amount):
    work.tmp["source"] = source
    effectReg.get("神经麻痹").apply(work.msg_event, target, amount)
    if target == work.shooter:
        # 标记上回合应用的效果已过首次延迟。
        work.players[target]["effects_event"]["神经麻痹"]["settle_due"] = True
    work.tmp.clear()


@pytest.mark.parametrize("bullet", [False, True])
@pytest.mark.parametrize("target", ["b", "c"])
def test_opponent_action_spends_only_actors_turn(bullet, target):
    work = make_turn()
    work.data["bullet"] = bullet
    work.shoot(target)
    assert work.shooter == "b"
    assert [work.players[p]["actions"] for p in work.order] == [0, 1, 0]
    assert work.players[target]["hp"] == 4 - int(bullet)


@pytest.mark.parametrize("delayed", [False, True])
def test_actor_death_passes_control_once(delayed):
    work = make_turn()
    work.players["a"]["hp"] = 1
    if delayed:
        add_pending_damage(work, "a", "c", 1)
        work.tmp["consume_action"] = 1
        work.done()
    else:
        work.shoot("a")
    assert work.alive == ["b", "c"]
    assert work.shooter == "b"
    assert [work.players[p]["actions"] for p in work.order] == [0, 1, 0]


def test_switch_skips_dead_and_bound_players_and_wraps():
    work = make_turn("abcd")
    work.shooter = "d"
    work.players["d"]["actions"] = 1
    work.players["a"].update(is_dead=True, actions=0)
    propReg.get("手铐").apply(work.msg_event, "b")
    work.dead("d", "d")
    assert work.shooter == "d"
    work.done()
    assert work.shooter == "c"
    assert work.players["b"]["actions"] == 0
    assert work.players["c"]["actions"] == 1
    assert work.order == list("abcd")


@pytest.mark.parametrize("quitter,expected", [("a", "b"), ("b", "a")])
def test_surrender_switches_only_for_current_player(quitter, expected):
    work = make_turn()
    work.msg_event.user_id = quitter
    msgReply.surrender(FakePluginEvent(), None, work.msg_event, ())
    assert not work.flag_over
    assert work.players[quitter]["is_dead"]
    assert work.shooter == expected
    assert work.players[expected]["actions"] == 1
    assert work.players["c"]["actions"] == 0


@pytest.mark.parametrize("delayed", [False, True])
def test_next_players_delayed_damage_waits_for_their_own_done(delayed):
    work = make_turn()
    add_pending_damage(work, "b", "c", 1)
    work.players["a"]["hp"] = 1
    if delayed:
        add_pending_damage(work, "a", "c", 1)
        work.tmp["consume_action"] = 1
        work.done()
    else:
        work.shoot("a")
    assert work.shooter == "b"
    assert work.players["b"]["hp"] == 4
    assert "神经麻痹" in work.players["b"]["effects_event"]
    work.tmp.clear()
    work.done()
    assert work.players["b"]["hp"] == 3


@pytest.mark.parametrize("rolls, survivors", [([1, 2, 3, 3], ["b"]), ([1, 1, 3, 3, 3, 3], [])])
def test_firework_finishes_after_chain(monkeypatch, roulette_db, rolls, survivors):
    work = make_turn("ab")
    for player in work.players.values():
        player["hp"] = 1
    monkeypatch.setattr(random, "randint", RandSeq(rolls, default=3))
    work.players["a"]["props"] = ["烟花"]
    propReg.apply(work.msg_event, "烟花", "a", "a")
    assert work.flag_over
    assert work.alive == survivors
    assert not work.props_event
    assert all(not p["props"] for p in work.players.values())


def test_firework_chain_keeps_original_damage_source(monkeypatch):
    work = make_turn("abcd")
    work.players["a"]["hp"] = work.players["c"]["hp"] = 1
    monkeypatch.setattr(random, "randint", RandSeq([1, 2, 1, 2], default=3))
    propReg.get("烟花").apply(work.msg_event, "a")
    assert work.alive == ["b", "d"]
    assert work.shooter == "b"
    assert work.players["b"]["actions"] == 1
    assert work.players["a"]["kills"] == 1
    assert not work.players["c"]["suicide"]
    assert work.players["b"]["kills"] == 0


def test_firework_does_not_reuse_self_damage_flag(monkeypatch):
    work = make_turn()
    work.players["b"]["hp"] = 1
    monkeypatch.setattr(random, "randint", RandSeq([1, 1, 2], default=3))
    propReg.get("烟花").apply(work.msg_event, "a")
    assert work.shooter == "a"
    assert work.alive == ["a", "c"]
    assert not work.players["b"]["suicide"]
    assert work.players["a"]["kills"] == 1
