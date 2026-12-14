# -*- encoding: utf-8 -*-
"""独立桥接服务，使用 Flask 分发 /act 请求。"""

from __future__ import annotations

import argparse
import configparser
import os
import sys

from bots.registry import AgentRegistry
from flask import Flask, jsonify, request
from protocol import ACT_PATH, ERROR_KEY, HEALTH_PATH, INDEX_KEY

app = Flask(__name__)


def app_base_dir() -> str:
    """返回 exe/脚本所在目录；PyInstaller onefile 下不能用 __file__。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resolve_config_path(base_dir: str, configured_path: str) -> str:
    """相对路径按 OlivaDice 根目录语义解析，不依赖进程工作目录。"""
    configured_path = os.path.expanduser(configured_path)
    if os.path.isabs(configured_path):
        return os.path.normpath(configured_path)
    current = os.path.abspath(base_dir)
    while True:
        candidate = os.path.normpath(os.path.join(current, configured_path))
        if os.path.exists(candidate):
            return candidate
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    # 默认部署结构为 <OlivaDice>/plugin/data/MammonRoulette/MammonRouletteServer.exe。
    normalized = configured_path.replace("\\", "/")
    if normalized.startswith("plugin/"):
        current = os.path.abspath(base_dir)
        while os.path.basename(current).lower() != "plugin" and os.path.dirname(current) != current:
            current = os.path.dirname(current)
        if os.path.basename(current).lower() == "plugin":
            return os.path.normpath(os.path.join(os.path.dirname(current), configured_path))
    return os.path.normpath(os.path.join(base_dir, configured_path))


def read_config(base_dir: str) -> dict:
    """从 exe/脚本所在目录读取必需的桥接配置。"""
    config_path = os.path.join(base_dir, "config.ini")
    if not os.path.isfile(config_path):
        raise FileNotFoundError(f"required config file not found: {config_path}")

    parser = configparser.ConfigParser()
    try:
        parser.read(config_path, encoding="utf-8-sig")
        host = parser.get("bridge", "host")
        port = parser.getint("bridge", "port")
        timeout = parser.getint("bridge", "timeout")
        configured_model_dir = parser.get("dir", "botModelDir")
    except (configparser.Error, KeyError, ValueError) as exc:
        raise ValueError(f"invalid or incomplete config file: {config_path}: {exc}") from exc

    if not host.strip():
        raise ValueError(f"invalid config file: {config_path}: bridge.host must not be empty")
    if not 1 <= port <= 65535:
        raise ValueError(f"invalid config file: {config_path}: bridge.port must be between 1 and 65535")
    if timeout <= 0:
        raise ValueError(f"invalid config file: {config_path}: bridge.timeout must be greater than 0")
    if not configured_model_dir.strip():
        raise ValueError(f"invalid config file: {config_path}: dir.botModelDir must not be empty")

    return {
        "host": host,
        "port": port,
        "timeout": timeout,
        "model_dir": resolve_config_path(base_dir, configured_model_dir),
    }


def _registry() -> AgentRegistry:
    return app.config["REGISTRY"]


@app.get(HEALTH_PATH)
def health():
    registry = _registry()
    return jsonify(ok=True, bot_models=registry.bot_models(), model_dir=registry.model_dir)


@app.post(ACT_PATH)
def act():
    registry = _registry()
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = {}
    actions = payload.get("actions")
    if not isinstance(actions, list) or not actions:
        return jsonify(**{ERROR_KEY: "actions must be a non-empty list"}), 400
    try:
        index = registry.act(payload)
        if not 0 <= index < len(actions):
            return jsonify(**{ERROR_KEY: "agent returned an out-of-range action index"}), 500
    except Exception as exc:
        return jsonify(**{ERROR_KEY: str(exc)}), 500
    return jsonify(**{INDEX_KEY: index})


def main() -> None:
    data_dir = app_base_dir()
    config = read_config(data_dir)

    parser = argparse.ArgumentParser(description="MammonRoulette RL bridge service")
    parser.add_argument("--host", default=config["host"])
    parser.add_argument("--port", type=int, default=config["port"])
    parser.add_argument("--model-dir", default=config["model_dir"])
    args = parser.parse_args()
    args.model_dir = resolve_config_path(data_dir, args.model_dir)

    registry = AgentRegistry(model_dir=args.model_dir)
    app.config["REGISTRY"] = registry
    print(f"[bridge] listening on http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, threaded=True, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
