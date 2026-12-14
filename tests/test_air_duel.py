"""Check the shipped Air model and its bridge contract."""

from pathlib import Path

import numpy as np
import pytest
import torch
from bots.air import agent, duel
from bots.registry import AgentRegistry
from server import app


def sample():
    players = [
        {"is_shooter": True, "hp": 4, "props": ["锯子", "手铐"], "effects": [], "actions": 1},
        {"is_shooter": False, "hp": 2, "props": [], "effects": [], "actions": 0},
    ]
    return {
        "mode_name": "道具",
        "player_count": 2,
        "alive_count": 2,
        "players": players,
        "ammo_live": 2,
        "ammo_blank": 0,
        "bullet": 1,
        "props_event": [],
    }


def test_air_rejects_bad_actions_and_unsupported_mode():
    state = sample()
    with pytest.raises(ValueError):
        duel.encode(state, [])
    with pytest.raises(ValueError):
        duel.encode(state, [duel.KEYS[0]] * 2)
    with pytest.raises(KeyError):
        duel.encode(state, [("use_prop", "金币", -1)])
    with pytest.raises(ValueError):
        duel.encode({**state, "mode_name": "经典"}, duel.KEYS)


def test_air_released_model(monkeypatch):
    for key in ("_policy", "_model_dir", "_config"):
        monkeypatch.setattr(agent, key, getattr(agent, key))
    folder = Path(__file__).resolve().parents[1] / "MammonRoulette" / "data" / "botModel"
    if not (folder / "air").is_file():
        pytest.skip("released Air model is not included in the source checkout")
    monkeypatch.setitem(app.config, "REGISTRY", AgentRegistry(str(folder)))
    assert agent._config["version"] == duel.VERSION
    assert agent._config["steps"] > 0
    state = sample()
    keys = duel.KEYS[:6]
    x, mask, ids = duel.encode(state, keys)
    assert set(np.flatnonzero(mask)) == set(ids)
    with torch.no_grad():
        w1, b1, w2, b2, wa, ba, _, _ = (p.numpy() for p in agent._policy.parameters())
        h = np.tanh(w2 @ np.tanh(w1 @ x + b1) + b2)
        expected = keys[int((wa @ h + ba)[ids].argmax())]
    client = app.test_client()
    for order in [keys, keys[::-1], keys[1:] + keys[:1]]:
        actions = [{"kind": a, "prop": b, "slot": c} for a, b, c in order]
        payload = {"bot_model": "Air", "actions": actions, "state": state}
        response = client.post("/act", json=payload)
        assert response.status_code == 200
        assert order[response.get_json()["index"]] == expected
