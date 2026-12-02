# -*- encoding: utf-8 -*-
"""GUI 层功能性测试：验证数据读写逻辑，不依赖真实显示。"""

import copy
import json
import os

import pytest

import MammonRoulette as MR
import MammonRoulette.GUI as G


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def gui(tmp_path, monkeypatch):
    monkeypatch.setattr(MR.config, "dataDirRoot", str(tmp_path))
    os.makedirs(os.path.join(str(tmp_path), "unity"), exist_ok=True)
    MR.custom.dictStrCustom.setdefault("unity", {})
    MR.custom.dictStrCustomUpdate.setdefault("unity", {})
    MR.custom.dictHelpDoc.setdefault("unity", {})
    ui = G.ConfigUI("test")
    ui.UIData["hash_now"] = "unity"
    ui.UIObject["root"] = object()
    return ui


def test_get_helpdoc_key():
    ui = G.ConfigUI("test")
    assert ui.get_helpdoc_key("恶赌道具", "手铐") == "恶赌道具 手铐"


def test_helpdoc_set_get_reset(gui):
    gui.set_helpdoc_text("恶赌道具", "手铐", "新简介")
    assert gui.get_helpdoc_text("恶赌道具", "手铐") == "新简介"
    gui.reset_helpdoc_text("恶赌道具", "手铐")
    assert gui.get_helpdoc_text("恶赌道具", "手铐") == MR.custom.dictHelpDocTemplate["default"].get("恶赌道具 手铐", "")


def test_save_str_detail(gui):
    gui.save_str_detail("strMrLink", ";;;")
    assert MR.custom.dictStrCustomUpdate["unity"]["strMrLink"] == ";;;"
    assert MR.custom.dictStrCustom["unity"]["strMrLink"] == ";;;"
    path = os.path.join(MR.config.dataDirRoot, "unity", "customReply.json")
    assert read_json(path)["strMrLink"] == ";;;"


def test_save_prop_detail(gui):
    gui.save_prop_detail("手铐", "allowed", 0)
    gui.save_prop_detail("手铐", "customKey", "customVal")
    assert MR.custom.dictPropCustom["unity"]["手铐"] == {"allowed": 0, "customKey": "customVal"}
    path = os.path.join(MR.config.dataDirRoot, "unity", "customProp.json")
    assert read_json(path)["手铐"]["customKey"] == "customVal"


def test_save_bot_detail(gui):
    gui.save_bot_detail("达尔文", "allowed", 0)
    gui.save_bot_detail("达尔文", "customKey", "customVal")
    assert MR.custom.dictBotCustom["unity"]["达尔文"] == {"allowed": 0, "customKey": "customVal"}
    path = os.path.join(MR.config.dataDirRoot, "unity", "customBot.json")
    assert read_json(path)["达尔文"]["customKey"] == "customVal"


def test_save_mode_detail_bots_allowed(gui):
    gui.UIData["hash_now"] = "bot1"
    os.makedirs(os.path.join(MR.config.dataDirRoot, "bot1"), exist_ok=True)
    MR.custom.dictModeCustom["bot1"] = copy.deepcopy(MR.custom.dictModeCustom["default"])
    gui.save_mode_detail("经典", "bots_allowed", "手铐, 锯子")
    assert MR.custom.dictModeCustom["bot1"]["经典"]["bots_allowed"] == ["手铐", "锯子"]


def test_gui_builds_frames_headless():
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
        root.withdraw()
    except tk.TclError:
        pytest.skip("无可用显示环境")

    import OlivaDiceNativeGUI

    OlivaDiceNativeGUI.load.dictBotInfo = {}
    OlivaDiceNativeGUI.load.onlineAPICount = "test"

    ui = G.ConfigUI("test")
    ui.UIObject["root"] = tk.Toplevel(root)
    ui.UIData["hash_now"] = "unity"
    ui.init_hash_Combobox()
    ui.init_notebook()
    ui.init_frame_main()
    ui.init_frame_str()
    ui.init_frame_console()
    ui.init_frame_mode()
    ui.init_frame_prop()
    ui.init_frame_effect()
    ui.init_frame_bot()
    for name, text in (
        ("frame_main_root", "首页"),
        ("frame_str_root", "回复词"),
        ("frame_console_root", "配置项"),
        ("frame_mode_root", "模式"),
        ("frame_prop_root", "道具"),
        ("frame_effect_root", "效果"),
        ("frame_bot_root", "机器人"),
    ):
        ui.UIObject["Notebook_root"].add(ui.UIObject[name], text=text)
    ui.init_data_total()
    root.update_idletasks()
    assert len(ui.UIObject["tree_mode"].get_children()) > 0
    assert len(ui.UIObject["tree_prop"].get_children()) > 0
    assert len(ui.UIObject["tree_effect"].get_children()) > 0
    assert len(ui.UIObject["tree_bot"].get_children()) > 0

    for tree, detail, select_fn in (
        ("tree_mode", "tree_mode_detail", ui.tree_mode_select),
        ("tree_prop", "tree_prop_detail", ui.tree_prop_select),
        ("tree_effect", "tree_effect_detail", ui.tree_effect_select),
        ("tree_bot", "tree_bot_detail", ui.tree_bot_select),
    ):
        first = ui.UIObject[tree].get_children()[0]
        ui.UIObject[tree].selection_set(first)
        ui.UIObject[tree].focus(first)
        select_fn()
        assert len(ui.UIObject[detail].get_children()) > 0

    root.destroy()
