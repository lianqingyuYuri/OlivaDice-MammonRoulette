# -*- encoding: utf-8 -*-
"""GUI 各选项卡数据动作的单元测试，覆盖保存/恢复/导入导出/刷新等纯逻辑路径。"""

import copy
import json
import os

import pytest

import MammonRoulette as MR
import MammonRoulette.GUI as G


class FakeTree:
    """模拟 Treeview 的选中与条目读取。"""

    def __init__(self, values=(), tags=()):
        self.values = list(values)
        self.tags = list(tags)
        self._selection = []

    def selection(self):
        return list(self._selection)

    def select(self, iid):
        self._selection = [iid]

    def focus(self, _iid=None):
        return self._selection[0] if self._selection else "iid"

    def clear_selection(self):
        self._selection = []

    def item(self, _iid):
        return {"values": list(self.values), "tags": list(self.tags)}


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class FakeTextDialog:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def start(self):
        self.kwargs["on_save"](self.kwargs.get("value", ""))


class FakeValueDialog:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def start(self):
        self.kwargs["on_save"](int(self.kwargs.get("value", 0)))


@pytest.fixture(autouse=True)
def silent_dialogs(monkeypatch):
    monkeypatch.setattr(G.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(G.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(G.messagebox, "showinfo", lambda *a, **k: None)
    monkeypatch.setattr(G.messagebox, "showerror", lambda *a, **k: None)


@pytest.fixture
def gui(tmp_path, monkeypatch):
    monkeypatch.setattr(MR.config, "dataDirRoot", str(tmp_path))
    for sub in ("unity", "bot1"):
        os.makedirs(os.path.join(str(tmp_path), sub), exist_ok=True)
    MR.custom.dictStrCustom["unity"] = copy.deepcopy(MR.custom.dictStrCustomTemplate["default"])
    MR.custom.dictStrCustomUpdate["unity"] = {}
    MR.custom.dictHelpDoc["unity"] = copy.deepcopy(MR.custom.dictHelpDocTemplate["default"])
    MR.custom.dictConsoleSwitch["unity"] = copy.deepcopy(MR.custom.dictConsoleSwitchTemplate["default"])
    MR.custom.dictModeCustom["unity"] = copy.deepcopy(MR.custom.dictModeCustom["default"])
    MR.custom.dictPropCustom["unity"] = copy.deepcopy(MR.custom.dictPropCustom["default"])
    MR.custom.dictEffectCustom["unity"] = copy.deepcopy(MR.custom.dictEffectCustom["default"])
    MR.custom.dictBotCustom["unity"] = copy.deepcopy(MR.custom.dictBotCustom["default"])
    ui = G.ConfigUI("test")
    ui.UIData["hash_now"] = "unity"
    ui.UIObject["root"] = object()
    ui.init_data_total = lambda: None
    for tree_name in (
        "tree_str",
        "tree_console",
        "tree_mode",
        "tree_mode_detail",
        "tree_prop",
        "tree_prop_detail",
        "tree_effect",
        "tree_effect_detail",
        "tree_bot",
        "tree_bot_detail",
    ):
        ui.UIObject[tree_name] = FakeTree()
    return ui


def _set_left_and_detail(ui, kind, value, tags):
    """给 ui 挂上左树与详情树的假对象并选中。"""
    ui.UIObject[f"tree_{kind}"] = FakeTree(values=(value,))
    ui.UIObject[f"tree_{kind}"].select("iid")
    ui.UIObject[f"tree_{kind}_detail"] = FakeTree(values=(value,), tags=tags)
    ui.UIObject[f"tree_{kind}_detail"].select("detail")


@pytest.fixture
def mode_dialog_recorder(monkeypatch):
    """把 G.TextEditDialog 替换为记录器：记录构造参数，并立即回写「当前值」以模拟保存。"""
    dialogs = []

    class Recorder(FakeTextDialog):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            dialogs.append(self)

    monkeypatch.setattr(G, "TextEditDialog", Recorder)
    return dialogs


# region 配置项
def test_console_save_and_reset_selected(gui):
    gui.save_console_detail("MrMainEnabled", 0)
    assert MR.custom.dictConsoleSwitch["unity"]["MrMainEnabled"] == 0

    G.get_tree_force = lambda _tree: {"text": "MrMainEnabled"}
    gui.reset_selected_console()
    assert MR.custom.dictConsoleSwitch["unity"]["MrMainEnabled"] == 1


def test_console_reset_default(gui):
    MR.custom.dictConsoleSwitch["unity"]["MrMainEnabled"] = 0
    gui.reset_console_default()
    assert MR.custom.dictConsoleSwitch["unity"]["MrMainEnabled"] == 1


def test_console_import_export_refresh(gui, monkeypatch, tmp_path):
    src = tmp_path / "switch.json"
    src.write_text(json.dumps({"MrMainEnabled": 0}), encoding="utf-8")
    monkeypatch.setattr(G.filedialog, "askopenfilename", lambda **k: str(src))
    gui.import_console_config()
    assert MR.custom.dictConsoleSwitch["unity"]["MrMainEnabled"] == 0

    dst = tmp_path / "out.json"
    monkeypatch.setattr(G.filedialog, "asksaveasfilename", lambda **k: str(dst))
    gui.export_console_config()
    assert read_json(str(dst))["MrMainEnabled"] == 0

    # 刷新：写回数据目录后重载
    with open(MR.config.dataDirRoot + "/unity/switch.json", "w", encoding="utf-8") as f:
        json.dump({"MrMainEnabled": 1, "MrPokeEnabled": 0}, f)
    gui.refresh_console_config()
    assert MR.custom.dictConsoleSwitch["unity"]["MrPokeEnabled"] == 0


# endregion
# region 回复词
def test_str_reset_selected_restore_and_delete(gui):
    gui.save_str_detail("strMrLink", ";;;")
    G.get_tree_force = lambda _tree: {"text": "strMrLink"}
    gui.reset_selected_str()
    assert MR.custom.dictStrCustom["unity"]["strMrLink"] == MR.custom.dictStrCustomTemplate["default"]["strMrLink"]

    gui.save_str_detail("strMrCustomX", "hello")
    G.get_tree_force = lambda _tree: {"text": "strMrCustomX"}
    gui.reset_selected_str()
    assert "strMrCustomX" not in MR.custom.dictStrCustom["unity"]


def test_str_reset_default(gui):
    gui.save_str_detail("strMrLink", ";;;")
    gui.reset_str_default()
    assert MR.custom.dictStrCustom["unity"]["strMrLink"] == MR.custom.dictStrCustomTemplate["default"]["strMrLink"]


def test_str_import_export_refresh(gui, monkeypatch, tmp_path):
    src = tmp_path / "reply.json"
    src.write_text(json.dumps({"strMrLink": "::"}), encoding="utf-8")
    monkeypatch.setattr(G.filedialog, "askopenfilename", lambda **k: str(src))
    gui.import_str_config()
    assert MR.custom.dictStrCustom["unity"]["strMrLink"] == "::"

    dst = tmp_path / "reply_out.json"
    monkeypatch.setattr(G.filedialog, "asksaveasfilename", lambda **k: str(dst))
    gui.export_str_config()
    assert read_json(str(dst))["strMrLink"] == "::"

    with open(MR.config.dataDirRoot + "/unity/customReply.json", "w", encoding="utf-8") as f:
        json.dump({"strMrLink": "!!"}, f)
    gui.refresh_str_config()
    assert MR.custom.dictStrCustom["unity"]["strMrLink"] == "!!"


# endregion
# region 模式
def test_mode_save_detail_fields(gui):
    gui.save_mode_detail("经典", "points", "999")
    gui.save_mode_detail("经典", "bots_allowed", "手铐, 锯子")
    gui.save_mode_detail("经典", "seats_default", "3")
    gui.save_mode_detail("经典", "props_pool", "手铐, 锯子")
    gui.save_mode_detail("经典", "modify_dmg", "2")
    cfg = MR.custom.dictModeCustom["unity"]["经典"]
    assert cfg["points"] == 999
    assert cfg["bots_allowed"] == ["手铐", "锯子"]
    assert cfg["seats"]["default"] == 3
    assert cfg["props"]["pool"] == ["手铐", "锯子"]
    assert cfg["modify"]["dmg"] == 2


@pytest.mark.parametrize(
    "field_key,modify,expect",
    [
        ("points", "99", "99"),
        ("bots_allowed", "手铐, 锯子", "手铐, 锯子"),
        ("seats_default", "3", "3"),
        ("seats_min", "2", "2"),
        ("seats_max", "8", "8"),
        ("props_pool", "手铐, 锯子", "手铐, 锯子"),
        ("props_allowed", "手铐", "手铐"),
        ("props_banned", "锯子", "锯子"),
        ("props_limit", "4", "4"),
        ("modify_dmg", "2", "2"),
        ("modify_ammo_visible", "0", False),
        ("modify_bullet_visible", "1", True),
    ],
)
def test_tree_mode_edit_dispatch(gui, mode_dialog_recorder, field_key, modify, expect):
    """模式字段编辑统一复用公共 TextEditDialog：按字段提取当前值为对话框初值并支持回写保存。"""
    gui.save_mode_detail("经典", field_key, modify)
    before = copy.deepcopy(MR.custom.dictModeCustom["unity"]["经典"])
    _set_left_and_detail(gui, "mode", "经典", (field_key,))
    gui.tree_mode_edit()
    assert mode_dialog_recorder, "tree_mode_edit 未创建 TextEditDialog"
    dialog = mode_dialog_recorder[-1]
    assert dialog.kwargs["title"] == "修改设置 - 经典"
    assert dialog.kwargs["root_class"] is gui
    assert dialog.kwargs["value"] == expect
    # 对话框把当前值回写保存，配置应保持原样
    assert MR.custom.dictModeCustom["unity"]["经典"] == before


def test_tree_mode_edit_dispatch_helpdoc(gui, mode_dialog_recorder):
    """helpdoc 字段同样复用 TextEditDialog，初值为当前账号的帮助文档文本。"""
    _set_left_and_detail(gui, "mode", "经典", ("helpdoc",))
    gui.tree_mode_edit()
    assert mode_dialog_recorder
    dialog = mode_dialog_recorder[-1]
    assert dialog.kwargs["value"] == MR.custom.dictHelpDoc["unity"]["恶赌模式 经典"]


def test_tree_prop_edit_dispatch(gui, monkeypatch):
    monkeypatch.setattr(G, "TextEditDialog", FakeTextDialog)
    monkeypatch.setattr(G, "ValueEditDialog", FakeValueDialog)

    _set_left_and_detail(gui, "prop", "手铐", ("helpdoc",))
    gui.tree_prop_edit()
    assert MR.custom.dictHelpDoc["unity"]["恶赌道具 手铐"]

    _set_left_and_detail(gui, "prop", "手铐", ("allowed",))
    gui.tree_prop_edit()
    assert MR.custom.dictPropCustom["unity"]["手铐"]["allowed"] == 1

    gui.save_prop_detail("手铐", "customKey", "x")
    _set_left_and_detail(gui, "prop", "手铐", ("custom", "customKey"))
    gui.tree_prop_edit()
    assert MR.custom.dictPropCustom["unity"]["手铐"]["customKey"] == "x"


def test_tree_effect_edit_dispatch(gui, monkeypatch):
    monkeypatch.setattr(G, "TextEditDialog", FakeTextDialog)
    _set_left_and_detail(gui, "effect", "束缚", ("helpdoc",))
    gui.tree_effect_edit()
    assert MR.custom.dictHelpDoc["unity"]["恶赌效果 束缚"]


def test_tree_bot_edit_dispatch(gui, monkeypatch):
    monkeypatch.setattr(G, "ValueEditDialog", FakeValueDialog)
    _set_left_and_detail(gui, "bot", "达尔文", ("allowed",))
    gui.tree_bot_edit()
    assert MR.custom.dictBotCustom["unity"]["达尔文"]["allowed"] == 1


def test_mode_reset_detail_and_config(gui):
    gui.save_mode_detail("经典", "points", "999")
    _set_left_and_detail(gui, "mode", "经典", ("points",))
    gui.reset_selected_mode()
    assert MR.custom.dictModeCustom["unity"]["经典"]["points"] == MR.custom.dictModeCustom["default"]["经典"]["points"]

    gui.save_mode_detail("经典", "points", "999")
    gui.UIObject["tree_mode_detail"].clear_selection()
    gui.reset_selected_mode()
    assert MR.custom.dictModeCustom["unity"]["经典"]["points"] == MR.custom.dictModeCustom["default"]["经典"]["points"]


def test_mode_reset_default(gui):
    gui.save_mode_detail("经典", "points", "999")
    gui.reset_mode_default()
    assert MR.custom.dictModeCustom["unity"]["经典"]["points"] == MR.custom.dictModeCustom["default"]["经典"]["points"]


def test_mode_import_export_refresh(gui, monkeypatch, tmp_path):
    src = tmp_path / "mode.json"
    src.write_text(json.dumps({"经典": {"points": 123}}), encoding="utf-8")
    monkeypatch.setattr(G.filedialog, "askopenfilename", lambda **k: str(src))
    gui.import_mode_config()
    assert MR.custom.dictModeCustom["unity"]["经典"]["points"] == 123

    dst = tmp_path / "mode_out.json"
    monkeypatch.setattr(G.filedialog, "asksaveasfilename", lambda **k: str(dst))
    gui.export_mode_config()
    assert read_json(str(dst))["经典"]["points"] == 123

    with open(MR.config.dataDirRoot + "/unity/customMode.json", "w", encoding="utf-8") as f:
        json.dump({"经典": {"points": 456}}, f)
    gui.refresh_mode_config()
    assert MR.custom.dictModeCustom["unity"]["经典"]["points"] == 456


# endregion
# region 道具/效果/BOT
@pytest.mark.parametrize("kind", ["prop", "effect", "bot"])
def test_def_reset_detail_and_config(gui, kind):
    name = "手铐" if kind == "prop" else ("束缚" if kind == "effect" else "达尔文")
    if kind == "prop":
        gui.save_prop_detail(name, "allowed", 0)
        _set_left_and_detail(gui, kind, name, ("allowed",))
        gui.reset_selected_prop()
        assert "allowed" not in MR.custom.dictPropCustom["unity"][name]
    elif kind == "effect":
        gui.save_effect_detail(name, "customKey", "x")
        _set_left_and_detail(gui, kind, name, ("custom", "customKey"))
        gui.reset_selected_effect()
        assert "customKey" not in MR.custom.dictEffectCustom["unity"][name]
    else:
        gui.save_bot_detail(name, "allowed", 0)
        _set_left_and_detail(gui, kind, name, ("allowed",))
        gui.reset_selected_bot()
        assert "allowed" not in MR.custom.dictBotCustom["unity"][name]


@pytest.mark.parametrize("kind", ["prop", "effect", "bot"])
def test_def_reset_default(gui, kind):
    name = "手铐" if kind == "prop" else ("束缚" if kind == "effect" else "达尔文")
    if kind == "prop":
        gui.save_prop_detail(name, "allowed", 0)
        gui.reset_prop_default()
        assert MR.custom.dictPropCustom["unity"][name]["allowed"] == 1
    elif kind == "effect":
        gui.save_effect_detail(name, "customKey", "x")
        gui.reset_effect_default()
        assert "customKey" not in MR.custom.dictEffectCustom["unity"][name]
    else:
        gui.save_bot_detail(name, "allowed", 0)
        gui.reset_bot_default()
        assert MR.custom.dictBotCustom["unity"][name]["allowed"] == 1


@pytest.mark.parametrize(
    "kind,filename,attr",
    [
        ("prop", "customProp.json", "dictPropCustom"),
        ("effect", "customEffect.json", "dictEffectCustom"),
        ("bot", "customBot.json", "dictBotCustom"),
    ],
)
def test_def_import_export_refresh(gui, monkeypatch, tmp_path, kind, filename, attr):
    name = "手铐" if kind == "prop" else ("束缚" if kind == "effect" else "达尔文")
    import_fn = getattr(gui, f"import_{kind}_config")
    export_fn = getattr(gui, f"export_{kind}_config")
    refresh_fn = getattr(gui, f"refresh_{kind}_config")
    custom_dict = getattr(MR.custom, attr)

    src = tmp_path / filename
    src.write_text(json.dumps({name: {"allowed": 0, "note": "x"}}), encoding="utf-8")
    monkeypatch.setattr(G.filedialog, "askopenfilename", lambda **k: str(src))
    import_fn()
    assert custom_dict["unity"][name]["allowed"] == 0

    dst = tmp_path / ("out_" + filename)
    monkeypatch.setattr(G.filedialog, "asksaveasfilename", lambda **k: str(dst))
    export_fn()
    assert read_json(str(dst))[name]["allowed"] == 0

    with open(MR.config.dataDirRoot + f"/unity/{filename}", "w", encoding="utf-8") as f:
        json.dump({name: {"allowed": 1}}, f)
    refresh_fn()
    assert custom_dict["unity"][name]["allowed"] == 1


# endregion
