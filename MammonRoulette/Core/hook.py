# -*- encoding: utf-8 -*-
"""
@File      :    MammonRoulette/Core/hook.py
@Author    :    lianqingyuYuri恋倾雨
@Contact   :    xinghu2408@foxmail.com
@License   :    AGPLv3
@Copyright :    (C) 2026 MammonRoulette
@Desc      :    None
"""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class ActionHook:
    execute: Callable
    enumerate: Callable
    to_action: Callable | None = None


actionsHook: dict[str, ActionHook] = {}


def register_action_hook(kind: str, execute, enumerate, to_action=None) -> None:
    """注册可由 BOT 枚举并执行的额外行动。"""
    actionsHook[kind] = ActionHook(execute, enumerate, to_action)
