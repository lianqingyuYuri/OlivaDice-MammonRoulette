# -*- encoding: utf-8 -*-
"""直接引用各 BOT 的 agent 模块完成注册，不经过 importlib 动态加载。"""

from __future__ import annotations

from typing import Protocol, cast

from .air import agent as agent_air
from .jade import agent as agent_jade

AGENT_MODULES = (agent_air, agent_jade)


class Agent(Protocol):
    """BOT agent 的结构化接口，运行时由各 agent.py 模块提供。"""

    def act(self, payload: dict) -> int: ...

    def configure(self, model_dir: str) -> None: ...

    def load(self) -> None: ...


class AgentRegistry:
    """只负责注册/配置/分发 agent，不包含任何 BOT 算法。"""

    def __init__(self, model_dir: str = "botModel"):
        self.model_dir = model_dir
        self.agents: dict[str, Agent] = {}
        for module in AGENT_MODULES:
            agent = cast(Agent, module)
            bot_model = getattr(agent, "BOT_MODEL", module.__name__.rsplit(".", 1)[-1])
            agent.configure(self.model_dir)
            agent.load()
            self.agents[bot_model] = agent

    def act(self, payload: dict) -> int:
        bot_model = payload.get("bot_model")
        if bot_model not in self.agents:
            raise KeyError(f"unknown bot_model: {bot_model!r}")
        agent = self.agents[bot_model]
        return int(agent.act(payload))

    def bot_models(self) -> list[str]:
        return sorted(self.agents)
