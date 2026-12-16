# -*- encoding: utf-8 -*-
"""MammonRouletteServer 服务端代码的单元测试。"""

from pathlib import Path

import torch
import pytest

from bots.air import agent as air_agent
from bots.air import duel, features
from bots.air.policy import ActorCritic, greedy_action, load_policy, save_policy
from bots.jade import agent as jade_agent
from bots.registry import AgentRegistry
import server as server_module
from server import app, app_base_dir, read_config, resolve_config_path


def make_state() -> dict:
    return {
        "mode_name": "道具",
        "props_pool": ["锯子"],
        "props_allowed": [],
        "props_banned": [],
        "props_limit": 16,
        "shooter": "p0",
        "order": ["p0", "p1"],
        "player_count": 2,
        "alive_count": 2,
        "ammo_live": 1,
        "ammo_blank": 1,
        "ammo_total": 2,
        "bullet": -1,
        "dmg": 1,
        "ammo_visible": True,
        "bullet_visible": False,
        "players": [
            {
                "id": "p0",
                "name": "p0",
                "hp": 5,
                "actions": 1,
                "props": [],
                "effects": [],
                "is_shooter": True,
                "is_dead": False,
            },
            {
                "id": "p1",
                "name": "p1",
                "hp": 5,
                "actions": 0,
                "props": [],
                "effects": [],
                "is_shooter": False,
                "is_dead": False,
            },
        ],
        "props_event": [],
    }


def shoot_actions() -> list[dict]:
    return [{"kind": "shoot", "prop": None, "slot": -1}]


def test_features_encode_state_and_action_mask():
    vector = features.encode_state(make_state())
    assert vector.shape == (features.FEATURE_DIM,)
    mask = features.action_mask(shoot_actions())
    assert mask.shape == (features.MAX_ACTIONS,)
    assert mask[0] == 1
    assert mask[1] == 0


def test_features_tolerate_missing_shooter_and_bad_numeric_values():
    state = make_state()
    state.update(ammo_live="bad", shooter="missing")
    for player in state["players"]:
        player["is_shooter"] = False
    state["players"][0].update(hp=99, actions=None, props=["锯子"] * 5, effects=[("束缚", 9)])
    vector = features.encode_state(state)
    assert vector[0] == -1
    assert vector[features.GLOBAL_DIM] == 6
    assert vector[features.GLOBAL_DIM + 1] == 0


def test_action_mask_empty_and_truncated():
    assert not features.action_mask([]).any()
    mask = features.action_mask([{}] * 5, max_actions=3)
    assert mask.tolist() == [1.0, 1.0, 1.0]


def test_policy_greedy_respects_mask():
    logits = torch.zeros(1, features.MAX_ACTIONS)
    logits[0, 3] = 5.0
    mask = torch.zeros(1, features.MAX_ACTIONS)
    mask[0, 0] = 1.0
    assert int(greedy_action(logits, mask).item()) == 0


def test_policy_save_load_roundtrip(tmp_path):
    policy = ActorCritic()
    path = tmp_path / "air"
    save_policy(policy, str(path), {"steps": 7})
    restored = ActorCritic()
    config = load_policy(restored, str(path))
    assert config == {"steps": 7}
    for left, right in zip(policy.parameters(), restored.parameters()):
        assert torch.equal(left, right)


def test_agent_save_load_roundtrip(tmp_path):
    air_agent._policy = ActorCritic()
    air_agent._model_dir = str(tmp_path)
    air_agent._config = {"version": "air-duel-1", "props": air_agent.duel.PROPS}
    air_agent.save()
    assert (tmp_path / "air").exists()
    air_agent._policy = None
    air_agent.load()
    assert air_agent._policy is not None


def test_agent_rejects_missing_model(tmp_path):
    air_agent._policy = None
    air_agent._model_dir = str(tmp_path)
    with pytest.raises(FileNotFoundError, match="Air model not found"):
        air_agent.load()


def test_agent_rejects_incompatible_model(tmp_path):
    policy = ActorCritic()
    save_policy(policy, str(tmp_path / "air"), {"version": "old", "props": []})
    air_agent._policy = None
    air_agent._model_dir = str(tmp_path)
    with pytest.raises(ValueError, match="版本或道具表不匹配"):
        air_agent.load()


def test_agent_save_is_noop_without_policy(tmp_path):
    air_agent._policy = None
    air_agent._model_dir = str(tmp_path)
    air_agent.save()
    assert not (tmp_path / "air").exists()


@pytest.fixture
def model_dir(tmp_path):
    save_policy(ActorCritic(), str(tmp_path / "air"), {"version": duel.VERSION, "props": duel.PROPS})
    model = Path(__file__).resolve().parents[1] / "MammonRoulette/data/botModel/jade"
    (tmp_path / "jade").write_bytes(model.read_bytes())
    return str(tmp_path)


def test_agent_registry_registers_both_modules(model_dir):
    registry = AgentRegistry(model_dir=model_dir)
    assert registry.bot_models() == ["Air", "死玉"]
    assert registry.agents == {"Air": air_agent, "死玉": jade_agent}
    assert jade_agent._policy is not None
    assert jade_agent._model_dir == model_dir
    index = registry.act({"bot_model": "Air", "state": make_state(), "actions": shoot_actions()})
    assert index == 0


def test_registry_requires_jade_model(tmp_path, monkeypatch):
    save_policy(ActorCritic(), str(tmp_path / "air"), {"version": duel.VERSION, "props": duel.PROPS})
    monkeypatch.setattr(jade_agent, "_policy", jade_agent.GENERAL)
    monkeypatch.setattr(jade_agent, "_model_dir", None)
    with pytest.raises(FileNotFoundError, match="Jade model not found"):
        AgentRegistry(model_dir=str(tmp_path))
    assert jade_agent._policy is None


def test_agent_registry_rejects_unknown_bot(model_dir):
    registry = AgentRegistry(model_dir=model_dir)
    try:
        registry.act({"bot_model": "不存在", "state": make_state(), "actions": shoot_actions()})
    except KeyError as exc:
        assert "不存在" in str(exc)
    else:
        raise AssertionError("expected KeyError")


def test_read_config(tmp_path):
    config = tmp_path / "config.ini"
    config.write_text(
        "[bridge]\nhost = 127.0.0.2\nport = 9090\ntimeout = 7\n"
        "[dir]\nbotModelDir = botModel\n",
        encoding="utf-8-sig",
    )
    result = read_config(str(tmp_path))
    assert result["host"] == "127.0.0.2"
    assert result["port"] == 9090
    assert result["timeout"] == 7
    assert result["model_dir"] == str(tmp_path / "botModel")


def test_read_config_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="required config file not found"):
        read_config(str(tmp_path))


@pytest.mark.parametrize(
    "content",
    [
        "[bridge]\nhost = 127.0.0.1\nport = 8080\ntimeout = 10\n",
        "[dir]\nbotModelDir = data/botModel\n",
        "[bridge]\nhost = 127.0.0.1\nport = invalid\ntimeout = 10\n[dir]\nbotModelDir = data/botModel\n",
    ],
)
def test_read_config_rejects_incomplete_or_invalid_values(tmp_path, content):
    (tmp_path / "config.ini").write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="invalid or incomplete config file"):
        read_config(str(tmp_path))


@pytest.mark.parametrize(
    "key, value, message",
    [
        ("host", "", "bridge.host must not be empty"),
        ("port", "0", "bridge.port must be between"),
        ("timeout", "0", "bridge.timeout must be greater than 0"),
        ("botModelDir", "", "dir.botModelDir must not be empty"),
    ],
)
def test_read_config_rejects_invalid_ranges_and_empty_values(tmp_path, key, value, message):
    values = {"host": "127.0.0.1", "port": "8080", "timeout": "10", "botModelDir": "data/botModel"}
    values[key] = value
    (tmp_path / "config.ini").write_text(
        f"[bridge]\nhost = {values['host']}\nport = {values['port']}\ntimeout = {values['timeout']}\n"
        f"[dir]\nbotModelDir = {values['botModelDir']}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match=message):
        read_config(str(tmp_path))


def test_resolve_model_path_from_deployed_exe_layout(tmp_path):
    root = tmp_path / "OlivaDice"
    data_dir = root / "plugin" / "data" / "MammonRoulette"
    model_dir = root / "plugin" / "data" / "MammonRoulette" / "botModel"
    data_dir.mkdir(parents=True)
    model_dir.mkdir()
    assert resolve_config_path(str(data_dir), "plugin/data/MammonRoulette/botModel") == str(model_dir)


def test_resolve_config_path_absolute_and_fallback(tmp_path):
    absolute = tmp_path / "models"
    assert resolve_config_path(str(tmp_path / "data"), str(absolute)) == str(absolute)
    expected = tmp_path / "data" / "relative-models"
    assert resolve_config_path(str(tmp_path / "data"), "relative-models") == str(expected)


def test_app_base_dir_frozen_path(monkeypatch, tmp_path):
    executable = tmp_path / "app" / "MammonRouletteServer.exe"
    monkeypatch.setattr("server.sys.frozen", True, raising=False)
    monkeypatch.setattr("server.sys.executable", str(executable), raising=False)
    assert app_base_dir() == str(executable.parent.resolve())


def test_server_main_wiring(monkeypatch):
    calls = {}

    class FakeAgentRegistry:
        def __init__(self, model_dir):
            calls["model_dir"] = model_dir

    monkeypatch.setattr(server_module, "AgentRegistry", FakeAgentRegistry)
    monkeypatch.setattr(server_module, "read_config", lambda base_dir: {"host": "127.0.0.1", "port": 1234, "model_dir": "m"})
    monkeypatch.setattr(server_module.app, "run", lambda **kwargs: calls.update(kwargs))
    monkeypatch.setattr(server_module.sys, "argv", ["server.py"])
    server_module.main()
    assert calls["model_dir"] == str(Path(server_module.app_base_dir()) / "m")
    assert calls["host"] == "127.0.0.1"
    assert calls["port"] == 1234


class _FakeRegistry:
    model_dir = "fake-model-dir"

    def __init__(self, index=0):
        self.index = index

    def bot_models(self):
        return ["Air"]

    def act(self, payload):
        return self.index


def test_server_health(monkeypatch):
    monkeypatch.setitem(app.config, "REGISTRY", _FakeRegistry())
    response = app.test_client().get("/health")
    assert response.status_code == 200
    assert response.get_json()["bot_models"] == ["Air"]


def test_server_act_returns_index(monkeypatch):
    monkeypatch.setitem(app.config, "REGISTRY", _FakeRegistry(index=0))
    response = app.test_client().post(
        "/act",
        json={"bot_model": "Air", "state": make_state(), "actions": shoot_actions()},
    )
    assert response.status_code == 200
    assert response.get_json() == {"index": 0}


def test_server_act_rejects_non_object_body(monkeypatch):
    monkeypatch.setitem(app.config, "REGISTRY", _FakeRegistry())
    response = app.test_client().post("/act", json=[])
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_server_act_rejects_out_of_range_index(monkeypatch):
    monkeypatch.setitem(app.config, "REGISTRY", _FakeRegistry(index=99))
    response = app.test_client().post(
        "/act",
        json={"bot_model": "Air", "state": make_state(), "actions": shoot_actions()},
    )
    assert response.status_code == 500
    assert "error" in response.get_json()


def test_server_act_returns_error_on_agent_exception(monkeypatch):
    class ExplodingRegistry(_FakeRegistry):
        def act(self, payload):
            raise RuntimeError("boom")

    monkeypatch.setitem(app.config, "REGISTRY", ExplodingRegistry())
    response = app.test_client().post(
        "/act",
        json={"bot_model": "Air", "state": make_state(), "actions": shoot_actions()},
    )
    assert response.status_code == 500
    assert response.get_json()["error"] == "boom"
