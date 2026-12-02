# -*- encoding: utf-8 -*-
"""
@File      :    MammonRoulette/GUI.py
@Author    :    lianqingyuYuri恋倾雨
@Contact   :    xinghu2408@foxmail.com
@License   :    AGPLv3
@Copyright :    (C) 2026 MammonRoulette
@Desc      :    恶魔轮盘设置面板
"""

import copy
import json
import os
import tkinter
import webbrowser
from tkinter import filedialog, messagebox, ttk

import OlivaDiceCore
import OlivaDiceNativeGUI

import MammonRoulette as MR
from AmorLib import (
    delConsoleSwitchByBotHash,
    delCustomReplyByBotHash,
    delHelpDocByBotHash,
    getConsoleSwitchByHash,
    readConsoleSwitchByBotHash,
    readCustomReplyByBotHash,
    saveConsoleSwitchByBotHash,
    saveCustomReplyByBotHash,
    setConsoleSwitchByBotHash,
    setCustomReplyByBotHash,
    setHelpDocByBotHash,
)

from . import config
from .Core.registry import botReg, effectReg, propReg
from .custom import (
    dictBotCustom,
    dictConsoleSwitchNote,
    dictConsoleSwitch,
    dictConsoleSwitchTemplate,
    dictDefsNote,
    dictEffectCustom,
    dictHelpDoc,
    dictHelpDocTemplate,
    dictModeCustom,
    dictPropCustom,
    dictStrCustom,
    dictStrCustomNote,
    dictStrCustomTemplate,
    dictStrCustomUpdate,
)

dictColorContext = {
    "color_001": "#00A0EA",
    "color_002": "#BBE9FF",
    "color_003": "#40C3FF",
    "color_004": "#FFFFFF",
    "color_005": "#000000",
    "color_006": "#80D7FF",
}


def get_tree_force(tree_obj):
    """获取当前聚焦的 Treeview 条目信息。"""
    try:
        return tree_obj.item(tree_obj.focus())
    except Exception:
        return {"text": "", "values": ()}


def flatten_text(value):
    """把多行文本压缩为单行显示，保留换行信息。"""
    if not isinstance(value, str):
        return str(value)
    return value.replace("\r\n", r"\r\n").replace("\n", r"\n").replace("\r", r"\r")


def set_window_icon(window):
    """设置窗口图标，图标缺失时静默跳过。"""
    try:
        window.iconbitmap("./resource/tmp_favoricon.ico")
    except Exception:
        pass


class TextEditDialog(object):
    def __init__(self, root_obj, root_class, title, note, value, on_save):
        self.root = root_obj
        self.root_class = root_class
        self.title = title
        self.note = note
        self.value = '' if value is None else str(value)
        self.on_save = on_save
        self.data = None
        self.UIObject = {}
        self.UIData = {}
        self.UIConfig = {}
        self.UIConfig.update(dictColorContext)

    def start(self):
        self.UIObject['root'] = tkinter.Toplevel(self.root)
        self.UIObject['root'].title(self.title)
        self.UIObject['root'].geometry('400x300')
        self.UIObject['root'].minsize(400, 300)
        self.UIObject['root'].resizable(
            width = True,
            height = True
        )
        self.UIObject['root'].grid_rowconfigure(0, weight = 0)
        self.UIObject['root'].grid_rowconfigure(1, weight = 15)
        self.UIObject['root'].grid_columnconfigure(0, weight = 15)
        self.UIObject['root'].configure(bg = self.UIConfig['color_001'])

        tmp_info = self.note or '无说明'
        tmp_data = self.value
        self.data = tmp_data

        self.UIObject['label_note'] = tkinter.Label(
            self.UIObject['root'],
            text = tmp_info,
            font = ('等线', 12, 'bold')
        )
        self.UIObject['label_note'].configure(
            bg = self.UIConfig['color_001'],
            fg = self.UIConfig['color_004'],
            justify = 'left',
            anchor = 'nw'
        )
        self.UIObject['label_note'].grid(
            row = 0,
            column = 0,
            sticky = "nsew",
            rowspan = 1,
            columnspan = 1,
            padx = (15, 15),
            pady = (15, 0),
            ipadx = 0,
            ipady = 0
        )
        self.UIObject['text_edit'] = tkinter.Text(
            self.UIObject['root'],
            wrap = tkinter.WORD
        )
        self.UIObject['text_edit'].configure(
            bg = self.UIConfig['color_004'],
            fg = self.UIConfig['color_005'],
            bd = 0,
            font = ('等线', 10),
            padx = 4,
            pady = 8
        )
        self.UIObject['text_edit'].grid(
            row = 1,
            column = 0,
            sticky = "nsew",
            rowspan = 1,
            columnspan = 1,
            padx = (15, 15),
            pady = (8, 15),
            ipadx = 4,
            ipady = 8
        )
        self.UIObject['text_edit'].insert('1.0', tmp_data)

        self.UIObject['root'].iconbitmap('./resource/tmp_favoricon.ico')

        self.UIObject['root'].protocol("WM_DELETE_WINDOW", self.quit)

        self.UIObject['root'].mainloop()

    def quit(self):
        self.save()
        if self.root_class is not None:
            self.root_class.init_data_total()
        self.UIObject['root'].destroy()

    def save(self):
        tmp_new_str = self.UIObject['text_edit'].get('1.0', tkinter.END)[:-1]
        if tmp_new_str != self.data:
            try:
                self.on_save(tmp_new_str)
            except Exception as exc:
                messagebox.showerror('错误', '保存失败: %s' % exc, parent = self.UIObject['root'])


class ValueEditDialog(object):
    def __init__(self, root_obj, root_class, title, note, value, on_save):
        self.root = root_obj
        self.root_class = root_class
        self.title = title
        self.note = note
        self.value = value
        self.on_save = on_save
        self.data = None
        self.UIObject = {}
        self.UIData = {}
        self.UIConfig = {}
        self.UIConfig.update(dictColorContext)

    def start(self):
        self.UIObject['root'] = tkinter.Toplevel(self.root)
        self.UIObject['root'].title(self.title)
        # self.UIObject['root'].geometry('400x100')
        self.UIObject['root'].minsize(400, 10)
        self.UIObject['root'].resizable(
            width = True,
            height = False
        )
        self.UIObject['root'].grid_rowconfigure(0, weight = 0)
        self.UIObject['root'].grid_rowconfigure(1, weight = 15)
        self.UIObject['root'].grid_columnconfigure(0, weight = 15)
        self.UIObject['root'].configure(bg = self.UIConfig['color_001'])

        tmp_info = self.note or '无说明'
        tmp_data = '' if self.value is None else str(self.value)
        self.data = tmp_data

        self.UIObject['label_note'] = tkinter.Label(
            self.UIObject['root'],
            text = tmp_info,
            font = ('等线', 12, 'bold')
        )
        self.UIObject['label_note'].configure(
            bg = self.UIConfig['color_001'],
            fg = self.UIConfig['color_004'],
            justify = 'left',
            anchor = 'nw'
        )
        self.UIObject['label_note'].grid(
            row = 0,
            column = 0,
            sticky = "nsew",
            rowspan = 1,
            columnspan = 1,
            padx = (15, 15),
            pady = (15, 0),
            ipadx = 0,
            ipady = 0
        )
        self.UIData['entry_edit_StringVar'] = tkinter.StringVar()
        self.UIObject['entry_edit'] = tkinter.Entry(
            self.UIObject['root'],
            textvariable = self.UIData['entry_edit_StringVar']
        )
        self.UIObject['entry_edit'].configure(
            bg = self.UIConfig['color_006'],
            fg = self.UIConfig['color_001'],
            bd = 0,
            font = ('等线', 12, 'bold'),
            justify = 'center'
        )
        self.UIObject['entry_edit'].grid(
            row = 1,
            column = 0,
            sticky = "n",
            rowspan = 1,
            columnspan = 1,
            padx = (15, 15),
            pady = (8, 15),
            ipadx = 0,
            ipady = 8
        )
        self.UIData['entry_edit_StringVar'].set(tmp_data)

        self.UIObject['root'].iconbitmap('./resource/tmp_favoricon.ico')

        self.UIObject['root'].protocol("WM_DELETE_WINDOW", self.quit)

        self.UIObject['root'].mainloop()

    def quit(self):
        if self.save():
            if self.root_class is not None:
                self.root_class.init_data_total()
            self.UIObject['root'].destroy()

    def save(self):
        tmp_new_str = self.UIData['entry_edit_StringVar'].get().strip()
        if tmp_new_str != self.data:
            try:
                new_value = int(tmp_new_str)
                self.on_save(new_value)
            except Exception as exc:
                messagebox.showerror('错误', '保存失败: %s' % exc, parent = self.UIObject['root'])
                return False
        return True


class ConfigUI(object):
    def __init__(self, Model_name, logger_proc=None):
        self.Model_name = Model_name
        self.UIObject = {}  # 存储所有UI控件对象
        self.UIData = {}  # 存储UI运行时数据 (状态、选中项等)
        self.UIConfig = {}  # 存储UI配置 (颜色等)
        self.logger_proc = logger_proc
        self.UIData["flag_open"] = False  # 窗口是否已打开标记
        self.UIData["click_record"] = {}  # 点击记录 (暂未使用)
        self.UIConfig.update(dictColorContext)  # 加载颜色配置

    def start(self):
        # 创建主窗口
        self.UIObject["root"] = tkinter.Toplevel()
        self.UIObject["root"].title("MammonRoulette 设置面板")
        self.UIObject["root"].geometry("800x600")
        self.UIObject["root"].minsize(800, 600)
        self.UIObject["root"].resizable(width=True, height=True)
        self.UIObject["root"].grid_rowconfigure(0, weight=0)
        self.UIObject["root"].grid_rowconfigure(1, weight=15)
        self.UIObject["root"].grid_columnconfigure(0, weight=15)
        self.UIObject["root"].grid_columnconfigure(1, weight=15)
        self.UIObject["root"].configure(bg=self.UIConfig["color_001"])

        self.UIData["hash_now"] = "unity"

        # 初始化各个UI组件
        self.init_hash_Combobox()  # Bot 选择下拉框
        self.init_notebook()  # 主选项卡容器

        self.init_frame_main()  # "首页" 选项卡
        self.UIObject["Notebook_root"].add(self.UIObject["frame_main_root"], text="首页")

        self.init_frame_str()  # "回复词" 选项卡
        self.UIObject["Notebook_root"].add(self.UIObject["frame_str_root"], text="回复词")

        self.init_frame_console()  # "配置项" 选项卡
        self.UIObject["Notebook_root"].add(self.UIObject["frame_console_root"], text="配置项")

        self.init_frame_mode()  # "模式" 选项卡
        self.UIObject["Notebook_root"].add(self.UIObject["frame_mode_root"], text="模式")

        self.init_frame_prop()  # "道具" 选项卡
        self.UIObject["Notebook_root"].add(self.UIObject["frame_prop_root"], text="道具")

        self.init_frame_effect()  # "效果" 选项卡
        self.UIObject["Notebook_root"].add(self.UIObject["frame_effect_root"], text="效果")

        self.init_frame_bot()  # "BOT" 选项卡
        self.UIObject["Notebook_root"].add(self.UIObject["frame_bot_root"], text="BOT")

        # 初始化所有数据 (加载回复词、配置项等)
        self.init_data_total()

        # 设置窗口图标并启动消息循环
        set_window_icon(self.UIObject["root"])
        self.UIObject["root"].mainloop()

    # region Bot 选择下拉框
    def init_hash_Combobox(self):
        """初始化 Bot 选择下拉框"""
        self.UIData["hash_Combobox_root_StringVar"] = tkinter.StringVar()
        self.UIObject["hash_Combobox_root"] = ttk.Combobox(
            self.UIObject["root"],
            textvariable=self.UIData["hash_Combobox_root_StringVar"],
        )
        self.UIObject["hash_Combobox_root"].grid(
            row=0,
            column=0,
            sticky="nsw",
            rowspan=1,
            columnspan=1,
            padx=(15, 0),
            pady=(15, 0),
            ipadx=0,
            ipady=0,
        )
        self.UIObject["hash_Combobox_root"].configure(state="readonly")

        # 构建下拉选项列表
        self.UIData["hash_default"] = "unity"
        self.UIData["hash_default_key"] = "全局 (不推荐)"
        self.UIData["hash_find"] = {self.UIData["hash_default_key"]: self.UIData["hash_default"]}
        self.UIData["hash_list"] = [self.UIData["hash_default_key"]]

        for hash_this in OlivaDiceNativeGUI.load.dictBotInfo:
            key_info = "%s | %s" % (
                OlivaDiceNativeGUI.load.dictBotInfo[hash_this].platform["platform"],
                OlivaDiceNativeGUI.load.dictBotInfo[hash_this].id,
            )
            self.UIData["hash_list"].append(key_info)
            self.UIData["hash_find"][key_info] = hash_this
            if self.UIData["hash_default"] == "unity":
                self.UIData["hash_default_key"] = key_info
                self.UIData["hash_default"] = hash_this

        self.UIData["hash_now"] = self.UIData["hash_default"]
        self.UIObject["hash_Combobox_root"]["value"] = tuple(self.UIData["hash_list"])
        self.UIObject["hash_Combobox_root"].current(self.UIData["hash_list"].index(self.UIData["hash_default_key"]))
        self.UIObject["hash_Combobox_root"].bind(
            "<<ComboboxSelected>>", lambda x: self.Combobox_ComboboxSelected(x, "set", "hash_Combobox_root")
        )

        # 在线状态标签 (显示当前在线Bot数量)
        self.UIData["onlineStatus_Label_root_StringVar"] = tkinter.StringVar()
        self.UIObject["onlineStatus_Label_root"] = tkinter.Label(
            self.UIObject["root"],
            textvariable=self.UIData["onlineStatus_Label_root_StringVar"],
        )
        self.UIObject["onlineStatus_Label_root"].configure(bg=self.UIConfig["color_001"], fg=self.UIConfig["color_004"])
        self.UIObject["onlineStatus_Label_root"].grid(
            row=0,
            column=1,
            sticky="nse",
            rowspan=1,
            columnspan=1,
            padx=(0, 15),
            pady=(15, 0),
            ipadx=0,
            ipady=0,
        )

    def Combobox_ComboboxSelected(self, action, event, target):
        if target == "hash_Combobox_root":
            self.UIData["hash_now"] = self.UIData["hash_find"][self.UIData["hash_Combobox_root_StringVar"].get()]
            self.init_data_total()

    # endregion
    # region 容器
    def init_notebook(self):
        """初始化 Notebook 容器"""
        self.UIData["style"] = ttk.Style(self.UIObject["root"])
        # 创建自定义元素
        try:
            self.UIData["style"].element_create("Plain.Notebook.tab", "from", "default")
        except:
            pass
        # 调整 Tab 内部布局
        self.UIData['style'].layout(
                    "TNotebook.Tab",
                    [('Plain.Notebook.tab', {'children':
                        [('Notebook.padding', {'side': 'top', 'children':
                            [('Notebook.focus', {'side': 'top', 'children':
                                [('Notebook.label', {'side': 'top', 'sticky': ''})],
                            'sticky': 'nswe'})],
                        'sticky': 'nswe'})],
                    'sticky': 'nswe'})])
        # 配置 Notebook 整体样式
        self.UIData["style"].configure(
            "TNotebook",
            background=self.UIConfig["color_001"],  # 背景为主蓝色
            borderwidth=0,  # 无边框
            relief=tkinter.FLAT,  # 扁平风格
            padding=[-1, 1, -3, -3],  # 微调内边距，让内容更贴合
            tabmargins=[5, 5, 0, 0],  # 标签外间距
        )
        # 配置标签（Tab）样式
        self.UIData["style"].configure(
            "TNotebook.Tab",
            background=self.UIConfig["color_006"],  # 默认背景（浅蓝）
            foreground=self.UIConfig["color_001"],  # 默认文字（主蓝）
            padding=4,  # 标签内边距
            borderwidth=0,  # 无边框
            font=("等线", 12, "bold"),  # 字体
        )
        # 标签状态颜色映射（选中 / 未选中）
        self.UIData["style"].map(
            "TNotebook.Tab",
            background=[
                ("selected", self.UIConfig["color_004"]),  # 选中 → 白色
                ("!selected", self.UIConfig["color_003"]),  # 未选中 → 亮蓝
            ],
            foreground=[
                ("selected", self.UIConfig["color_003"]),  # 选中 → 亮蓝文字
                ("!selected", self.UIConfig["color_004"]),  # 未选中 → 白色文字
            ],
        )
        # 创建 Notebook 实例并放置到主窗口
        self.UIObject["Notebook_root"] = ttk.Notebook(self.UIObject["root"], style="TNotebook")
        self.UIObject["Notebook_root"].grid(
            row=1,
            column=0,
            sticky="nsew",
            rowspan=1,
            columnspan=2,
            padx=(15, 15),
            pady=(8, 15),
            ipadx=0,
            ipady=0,
        )
        # 设置内部行列权重
        self.UIObject["Notebook_root"].grid_rowconfigure(0, weight=0)
        self.UIObject["Notebook_root"].grid_rowconfigure(1, weight=15)
        self.UIObject["Notebook_root"].grid_columnconfigure(0, weight=15)

    def show_project_site(self, url):
        """在默认浏览器中打开项目链接"""
        messagebox.showinfo("提示", "将通过浏览器访问 " + url)
        try:
            webbrowser.open(url)
        except webbrowser.Error as error_info:
            messagebox.showerror("webbrowser.Error", str(error_info))

    def button_action(self, name, action):
        """
        按钮悬停/离开事件处理
        改变按钮背景色提供视觉反馈
        """
        if name in self.UIObject:
            if action == "<Enter>":
                self.UIObject[name].configure(bg=self.UIConfig["color_006"])
            if action == "<Leave>":
                self.UIObject[name].configure(bg=self.UIConfig["color_003"])

    def init_data_total(self):
        """初始化数据"""
        tmp_hashSelection = self.UIData["hash_now"]
        is_global_mode = tmp_hashSelection == "unity"
        # 全局模式 (unity) 下的安全限制
        buttons_to_disable_in_global = [
            "button_reset_mode",
            "button_import_mode",
            "button_export_mode",
            "button_refresh_mode",
            "button_edit_mode",
            "button_reset_delete_mode",
            "button_reset_str",
            "button_import_str",
            "button_export_str",
            "button_refresh_str",
            "button_edit_str",
            "button_reset_delete_str",
            # "button_reset_console",
            # "button_import_console",
            # "button_export_console",
            # "button_refresh_console",
            # "button_edit_console",
            # "button_reset_delete_console",
            "button_reset_prop",
            "button_import_prop",
            "button_export_prop",
            "button_refresh_prop",
            "button_edit_prop",
            "button_reset_delete_prop",
            "button_reset_effect",
            "button_import_effect",
            "button_export_effect",
            "button_refresh_effect",
            "button_edit_effect",
            "button_reset_delete_effect",
            "button_reset_bot",
            "button_import_bot",
            "button_export_bot",
            "button_refresh_bot",
            "button_edit_bot",
            "button_reset_delete_bot",
        ]
        for button_name in buttons_to_disable_in_global:
            if button_name in self.UIObject:
                state = tkinter.DISABLED if is_global_mode else tkinter.NORMAL
                self.UIObject[button_name].config(state=state)
        # 更新在线人数
        self.UIData["onlineStatus_Label_root_StringVar"].set("当前在线: %s" % OlivaDiceNativeGUI.load.onlineAPICount)

        # region 回复词数据
        self.reload_str_tree()
        # endregion

        # region 配置项数据
        self.ensure_console_switch(tmp_hashSelection)
        self.reload_console_tree()
        # endregion

        # region 道具数据
        self.reload_prop_tree()
        # endregion

        # region 效果数据
        self.reload_effect_tree()
        # endregion

        # region BOT数据
        self.reload_bot_tree()
        # endregion

        # region 模式数据
        # 保存当前选中的模式，以便刷新后恢复选择
        selected_mode_name = None
        tree_selection = self.UIObject["tree_mode"].selection()
        if tree_selection:
            selected_item = self.UIObject["tree_mode"].item(tree_selection[0])
            selected_mode_name = selected_item["values"][0]

        for item in self.UIObject["tree_mode"].get_children():
            self.UIObject["tree_mode"].delete(item)

        source_data = dictModeCustom["default"] if is_global_mode else dictModeCustom.get(self.UIData["hash_now"], {})
        for mode_name, mode_data in source_data.items():
            helpdoc = mode_data.get("helpdoc", "").replace("\n", " ").strip()
            points = mode_data.get("points", 0)
            seats = mode_data.get("seats", {})
            seat_range = f"{seats.get('min', 2)}-{seats.get('max', 8)}"
            self.UIObject["tree_mode"].insert("", "end", text=mode_name, values=(mode_name, points, seat_range, helpdoc))

        # 恢复之前选中的模式
        if selected_mode_name is not None:
            for child in self.UIObject["tree_mode"].get_children():
                if self.UIObject["tree_mode"].item(child)["values"][0] == selected_mode_name:
                    self.UIObject["tree_mode"].selection_set(child)
                    self.UIObject["tree_mode"].focus(child)
                    self.UIObject["tree_mode"].see(child)
                    break
        self.tree_mode_select()
        # endregion
    def _create_button(self, parent, name, text, command, side, padx=(0, 5)):
        self.UIObject[name] = tkinter.Button(
            parent,
            text=text,
            command=command,
            bd=0,
            activebackground=self.UIConfig["color_002"],
            activeforeground=self.UIConfig["color_001"],
            bg=self.UIConfig["color_003"],
            fg=self.UIConfig["color_004"],
            relief="groove",
            height=2,
            width=12,
        )
        self.UIObject[name].bind("<Enter>", lambda x, n=name: self.button_action(n, "<Enter>"))
        self.UIObject[name].bind("<Leave>", lambda x, n=name: self.button_action(n, "<Leave>"))
        self.UIObject[name].pack(side=side, padx=padx)
        return self.UIObject[name]

    def _selected_tree_value(self, tree):
        selection = tree.selection()
        if not selection:
            return None
        item = tree.item(selection[0])
        values = item.get("values") or ()
        if values:
            return values[0]
        return item.get("text")
    # endregion
    # region 首页
    def init_frame_main(self):
        """初始化首页"""
        self.UIObject["frame_main_root"] = tkinter.Frame(self.UIObject["Notebook_root"])
        self.UIObject["frame_main_root"].configure(relief=tkinter.FLAT)
        self.UIObject["frame_main_root"].grid(row=1, column=0, sticky="nsew", rowspan=1, columnspan=1)
        # 配置网格权重
        for i in range(5):
            self.UIObject["frame_main_root"].grid_rowconfigure(i, weight=0)
        self.UIObject["frame_main_root"].grid_rowconfigure(3, weight=15)
        for i in range(9):
            self.UIObject["frame_main_root"].grid_columnconfigure(i, weight=15)
        self.UIObject["frame_main_root"].configure(bg=self.UIConfig["color_001"], borderwidth=0)

        # ---------- Bot 信息 ----------
        self.UIObject["label_bot_info"] = tkinter.Label(
            self.UIObject["frame_main_root"],
            text="\n".join(
                [
                    OlivaDiceCore.data.bot_info,
                    "",
                    "世界是属于每一个人的。要创造一个充满逻辑并尊重每一个人的世界。",
                    "                                        ——《Новый Элемент Расселения》A.D.1960 Москва",
                ]
            ),
        )
        self.UIObject["label_bot_info"].configure(
            bg=self.UIConfig["color_001"],
            fg=self.UIConfig["color_004"],
            font=("等线", 14, "bold"),
        )
        self.UIObject["label_bot_info"].grid(
            row=3,
            column=0,
            sticky="nwe",
            rowspan=1,
            columnspan=9,
            padx=(0, 0),
            pady=(15, 0),
        )

        # ---------- 社区链接按钮 ----------
        # 论坛地址
        self.UIObject["button_share_1"] = tkinter.Button(
            self.UIObject["frame_main_root"],
            text="论坛地址",
            command=lambda: self.show_project_site("https://forum.olivos.run/"),
            bd=0,
            activebackground=self.UIConfig["color_002"],
            activeforeground=self.UIConfig["color_001"],
            bg=self.UIConfig["color_003"],
            fg=self.UIConfig["color_004"],
            relief="groove",
            height=2,
            width=12,
        )
        self.UIObject["button_share_1"].bind("<Enter>", lambda x: self.button_action("button_share_1", "<Enter>"))
        self.UIObject["button_share_1"].bind("<Leave>", lambda x: self.button_action("button_share_1", "<Leave>"))
        self.UIObject["button_share_1"].grid(
            row=4,
            column=0,
            sticky="nwe",
            rowspan=1,
            columnspan=2,
            padx=(15, 0),
            pady=(15, 0),
        )

        # 使用手册
        self.UIObject["button_share_2"] = tkinter.Button(
            self.UIObject["frame_main_root"],
            text="使用手册",
            command=lambda: self.show_project_site("https://lianqingyuyuri.github.io/AmorDocs/MammonRoulette/"),
            bd=0,
            activebackground=self.UIConfig["color_002"],
            activeforeground=self.UIConfig["color_001"],
            bg=self.UIConfig["color_003"],
            fg=self.UIConfig["color_004"],
            relief="groove",
            height=2,
            width=12,
        )
        self.UIObject["button_share_2"].bind("<Enter>", lambda x: self.button_action("button_share_2", "<Enter>"))
        self.UIObject["button_share_2"].bind("<Leave>", lambda x: self.button_action("button_share_2", "<Leave>"))
        self.UIObject["button_share_2"].grid(
            row=4,
            column=2,
            sticky="nwe",
            rowspan=1,
            columnspan=2,
            padx=(15, 0),
            pady=(15, 0),
        )

        # 项目源码
        self.UIObject["button_share_3"] = tkinter.Button(
            self.UIObject["frame_main_root"],
            text="项目源码",
            command=lambda: self.show_project_site("https://github.com/lianqingyuYuri/OlivaDice-MammonRoulette"),
            bd=0,
            activebackground=self.UIConfig["color_002"],
            activeforeground=self.UIConfig["color_001"],
            bg=self.UIConfig["color_003"],
            fg=self.UIConfig["color_004"],
            relief="groove",
            height=2,
            width=12,
        )
        self.UIObject["button_share_3"].bind("<Enter>", lambda x: self.button_action("button_share_3", "<Enter>"))
        self.UIObject["button_share_3"].bind("<Leave>", lambda x: self.button_action("button_share_3", "<Leave>"))
        self.UIObject["button_share_3"].grid(
            row=4,
            column=5,
            sticky="nwe",
            rowspan=1,
            columnspan=2,
            padx=(15, 0),
            pady=(15, 0),
        )

    # endregion
    # region 回复词
    def init_frame_str(self):
        """初始化回复词选项卡。"""
        self.UIObject['frame_str_root'] = tkinter.Frame(self.UIObject['Notebook_root'])
        self.UIObject['frame_str_root'].configure(relief = tkinter.FLAT)
        self.UIObject['frame_str_root'].grid(
            row = 1,
            column = 0,
            sticky = "nsew",
            rowspan = 1,
            columnspan = 1,
            padx = (0, 0),
            pady = (0, 0),
            ipadx = 0,
            ipady = 0
        )
        self.UIObject['frame_str_root'].grid_rowconfigure(0, weight = 0)
        self.UIObject['frame_str_root'].grid_rowconfigure(1, weight = 15)
        self.UIObject['frame_str_root'].grid_columnconfigure(0, weight = 15)
        self.UIObject['frame_str_root'].grid_columnconfigure(1, weight = 0)
        self.UIObject['frame_str_root'].configure(bg = self.UIConfig['color_001'], borderwidth = 0)

        self.UIObject["tree_str"] = ttk.Treeview(self.UIObject["frame_str_root"])
        self.UIObject["tree_str"]["show"] = "headings"
        self.UIObject["tree_str"]["columns"] = ("KEY", "NOTE", "DATA")
        self.UIObject["tree_str"].column("KEY", width=140, anchor="w")
        self.UIObject["tree_str"].column("NOTE", width=275, anchor="w")
        self.UIObject["tree_str"].column("DATA", width=275, anchor="w")
        self.UIObject["tree_str"].heading("KEY", text="条目")
        self.UIObject["tree_str"].heading("NOTE", text="说明")
        self.UIObject["tree_str"].heading("DATA", text="内容")
        self.UIObject["tree_str"].grid(
            row=1,
            column=0,
            sticky="nsew",
            rowspan=1,
            columnspan=1,
            padx=(0, 0),
            pady=(0, 0),
            ipadx=0,
            ipady=0,
        )

        self.UIObject["tree_str_yscroll"] = ttk.Scrollbar(
            self.UIObject["frame_str_root"],
            orient="vertical",
            command=self.UIObject["tree_str"].yview,
        )
        self.UIObject["tree_str"].configure(yscrollcommand=self.UIObject["tree_str_yscroll"].set)
        self.UIObject["tree_str_yscroll"].grid(
            row=1,
            column=1,
            sticky="nsw",
            rowspan=1,
            columnspan=1,
            padx=(0, 0),
            pady=(0, 0),
            ipadx=0,
            ipady=0,
        )

        self.UIObject["tree_str_menu"] = tkinter.Menu(self.UIObject["root"], tearoff=False)
        self.UIObject["tree_str"].bind("<Button-3>", lambda x: self.tree_str_rightKey(x))

        self.UIObject["button_frame_str"] = tkinter.Frame(self.UIObject["frame_str_root"])
        self.UIObject["button_frame_str"].configure(bg=self.UIConfig["color_001"])
        self.UIObject["button_frame_str"].grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="nsew",
            padx=(15, 15),
            pady=(8, 0),
        )

        self._create_button(self.UIObject["button_frame_str"], "button_reset_str", "恢复默认回复", self.reset_str_default, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_str"], "button_import_str", "导入回复", self.import_str_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_str"], "button_export_str", "导出回复", self.export_str_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_str"], "button_refresh_str", "刷新回复", self.refresh_str_config, tkinter.LEFT)

        self._create_button(self.UIObject["button_frame_str"], "button_edit_str", "编辑", self.tree_str_edit, tkinter.RIGHT)
        self._create_button(self.UIObject["button_frame_str"], "button_reset_delete_str", "恢复/删除", self.reset_selected_str, tkinter.RIGHT)


    def reload_str_tree(self):
        tree = self.UIObject["tree_str"]
        for item in tree.get_children():
            tree.delete(item)
        hash_selection = self.UIData["hash_now"]
        data = dictStrCustom.get(hash_selection, {})
        for key, value in data.items():
            note = dictStrCustomNote.get(key, "")
            tree.insert("", "end", text=key, values=(key, flatten_text(note), flatten_text(value)))

    def tree_str_rightKey(self, event):
        menu = self.UIObject["tree_str_menu"]
        menu.delete(0, tkinter.END)
        menu.add_command(label="编辑", command=self.tree_str_edit)
        menu.add_command(label="恢复/删除", command=self.reset_selected_str)
        menu.post(event.x_root, event.y_root)

    def tree_str_edit(self):
        key = get_tree_force(self.UIObject["tree_str"]).get("text", "")
        if not key:
            messagebox.showwarning("警告", "请先选择要编辑的回复词", parent=self.UIObject["root"])
            return
        hash_selection = self.UIData["hash_now"]
        value = dictStrCustom.get(hash_selection, {}).get(key, "")
        note = dictStrCustomNote.get(key, "无说明")
        TextEditDialog(
            root_obj=self.UIObject["root"],
            root_class=self,
            title=f"修改设置 - {key}",
            note=note,
            value=value,
            on_save=lambda new_value: self.save_str_detail(key, new_value),
        ).start()

    def save_str_detail(self, key, new_value):
        hash_selection = self.UIData["hash_now"]
        setCustomReplyByBotHash(MR, hash_selection, key, new_value)

    def reset_selected_str(self):
        key = get_tree_force(self.UIObject["tree_str"]).get("text", "")
        if not key:
            messagebox.showwarning("警告", "请先选择要操作的回复词", parent=self.UIObject["root"])
            return
        hash_selection = self.UIData["hash_now"]
        template = dictStrCustomTemplate.get("default", {})
        if key in template:
            if not messagebox.askyesno("确认恢复", f"确定要恢复'{key}'的回复词为默认值吗？", parent=self.UIObject["root"]):
                return
            delCustomReplyByBotHash(MR, hash_selection, key)
            dictStrCustom.setdefault(hash_selection, {})[key] = template[key]
        else:
            if not messagebox.askyesno("确认删除", f"确定要删除'{key}'的自定义回复词吗？", parent=self.UIObject["root"]):
                return
            delCustomReplyByBotHash(MR, hash_selection, key)
            dictStrCustom.setdefault(hash_selection, {}).pop(key, None)
        self.init_data_total()

    def reset_str_default(self):
        if not messagebox.askyesno("确认恢复", "确定要将所有回复词恢复为默认值吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        dictStrCustom[hash_selection] = copy.deepcopy(dictStrCustomTemplate.get("default", {}))
        dictStrCustomUpdate[hash_selection] = {}
        saveCustomReplyByBotHash(MR, hash_selection)
        self.init_data_total()
        messagebox.showinfo("完成", "回复词已恢复为默认值", parent=self.UIObject["root"])

    def import_str_config(self):
        file_path = filedialog.askopenfilename(
            title="选择回复词配置文件",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                import_data = json.load(f)
            if not isinstance(import_data, dict):
                raise ValueError("配置文件格式不正确，必须是一个JSON对象")
            if not messagebox.askyesno("确认导入", "确定要导入回复词配置吗？", parent=self.UIObject["root"]):
                return
            hash_selection = self.UIData["hash_now"]
            dictStrCustomUpdate.setdefault(hash_selection, {})
            dictStrCustom.setdefault(hash_selection, {})
            dictStrCustomUpdate[hash_selection].update(import_data)
            dictStrCustom[hash_selection].update(import_data)
            saveCustomReplyByBotHash(MR, hash_selection)
            self.init_data_total()
            messagebox.showinfo("完成", "回复词配置导入成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导入失败: {exc}\n配置未更改", parent=self.UIObject["root"])

    def export_str_config(self):
        file_path = filedialog.asksaveasfilename(
            title="保存回复词配置文件",
            defaultextension=".json",
            initialfile="customReply.json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            hash_selection = self.UIData["hash_now"]
            export_data = dictStrCustomUpdate.get(hash_selection, {})
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("完成", "回复词配置导出成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导出失败: {exc}", parent=self.UIObject["root"])

    def refresh_str_config(self):
        if not messagebox.askyesno("确认刷新", "确定要从文件重新加载回复词配置吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        dictStrCustom.setdefault(hash_selection, {})
        dictStrCustomUpdate.setdefault(hash_selection, {})
        dictStrCustom[hash_selection] = copy.deepcopy(dictStrCustomTemplate.get("default", {}))
        dictStrCustomUpdate[hash_selection] = {}
        try:
            readCustomReplyByBotHash(MR, hash_selection)
            saveCustomReplyByBotHash(MR, hash_selection)
        except Exception as exc:
            messagebox.showerror("错误", f"刷新失败: {exc}", parent=self.UIObject["root"])
            return
        self.init_data_total()
        messagebox.showinfo("完成", "回复词配置刷新成功", parent=self.UIObject["root"])

    # endregion
    # region 配置项
    def ensure_console_switch(self, hash_selection):
        """确保插件配置项在当前账号已初始化（缺失时回填模板默认值）。"""
        template = dictConsoleSwitchTemplate.get("default", {})
        dictConsoleSwitch.setdefault(hash_selection, {})
        for key, value in template.items():
            dictConsoleSwitch[hash_selection].setdefault(key, value)

    def init_frame_console(self):
        """初始化配置项选项卡。"""
        self.UIObject["frame_console_root"] = tkinter.Frame(self.UIObject["Notebook_root"])
        self.UIObject["frame_console_root"].configure(relief=tkinter.FLAT)
        self.UIObject["frame_console_root"].grid(
            row=1,
            column=0,
            sticky="nsew",
            rowspan=1,
            columnspan=1,
            padx=(0, 0),
            pady=(0, 0),
            ipadx=0,
            ipady=0,
        )
        self.UIObject["frame_console_root"].grid_rowconfigure(0, weight=0)
        self.UIObject["frame_console_root"].grid_rowconfigure(1, weight=15)
        self.UIObject["frame_console_root"].grid_rowconfigure(2, weight=0)
        self.UIObject["frame_console_root"].grid_columnconfigure(0, weight=15)
        self.UIObject["frame_console_root"].configure(bg=self.UIConfig["color_001"], borderwidth=0)

        self.UIObject["tree_console"] = ttk.Treeview(self.UIObject["frame_console_root"])
        self.UIObject["tree_console"]["show"] = "headings"
        self.UIObject["tree_console"]["columns"] = ("KEY", "NOTE", "DATA")
        self.UIObject["tree_console"].column("KEY", width=140, anchor="w")
        self.UIObject["tree_console"].column("NOTE", width=500, anchor="w")
        self.UIObject["tree_console"].column("DATA", width=50, anchor="w")
        self.UIObject["tree_console"].heading("KEY", text="条目")
        self.UIObject["tree_console"].heading("NOTE", text="说明")
        self.UIObject["tree_console"].heading("DATA", text="内容")
        self.UIObject["tree_console"].grid(
            row=1,
            column=0,
            sticky="nsew",
            rowspan=1,
            columnspan=1,
            padx=(0, 0),
            pady=(0, 0),
            ipadx=0,
            ipady=0,
        )

        self.UIObject["tree_console_yscroll"] = ttk.Scrollbar(
            self.UIObject["frame_console_root"],
            orient="vertical",
            command=self.UIObject["tree_console"].yview,
        )
        self.UIObject["tree_console"].configure(yscrollcommand=self.UIObject["tree_console_yscroll"].set)
        self.UIObject["tree_console_yscroll"].grid(
            row=1,
            column=1,
            sticky="nsw",
            rowspan=1,
            columnspan=1,
            padx=(0, 0),
            pady=(0, 0),
            ipadx=0,
            ipady=0,
        )

        self.UIObject["tree_console_menu"] = tkinter.Menu(self.UIObject["root"], tearoff=False)
        self.UIObject["tree_console"].bind("<Button-3>", lambda x: self.tree_console_rightKey(x))

        self.UIObject["button_frame_console"] = tkinter.Frame(self.UIObject["frame_console_root"])
        self.UIObject["button_frame_console"].configure(bg=self.UIConfig["color_001"])
        self.UIObject["button_frame_console"].grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="nsew",
            padx=(15, 15),
            pady=(8, 0),
        )

        self._create_button(self.UIObject["button_frame_console"], "button_reset_console", "恢复默认配置", self.reset_console_default, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_console"], "button_import_console", "导入配置", self.import_console_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_console"], "button_export_console", "导出配置", self.export_console_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_console"], "button_refresh_console", "刷新配置", self.refresh_console_config, tkinter.LEFT)

        self._create_button(self.UIObject["button_frame_console"], "button_edit_console", "编辑", self.tree_console_edit, tkinter.RIGHT)
        self._create_button(self.UIObject["button_frame_console"], "button_reset_delete_console", "恢复/删除", self.reset_selected_console, tkinter.RIGHT)

    def reload_console_tree(self):
        tree = self.UIObject["tree_console"]
        for item in tree.get_children():
            tree.delete(item)
        hash_selection = self.UIData["hash_now"]
        data = dictConsoleSwitch.get(hash_selection, {})
        for key, value in data.items():
            if isinstance(value, int):
                note = dictConsoleSwitchNote.get(key, "")
                tree.insert("", "end", text=key, values=(key, flatten_text(note), str(value)))

    def tree_console_rightKey(self, event):
        menu = self.UIObject["tree_console_menu"]
        menu.delete(0, tkinter.END)
        menu.add_command(label="编辑", command=self.tree_console_edit)
        menu.add_command(label="恢复/删除", command=self.reset_selected_console)
        menu.post(event.x_root, event.y_root)

    def tree_console_edit(self):
        key = get_tree_force(self.UIObject["tree_console"]).get("text", "")
        if not key:
            messagebox.showwarning("警告", "请先选择要编辑的配置项", parent=self.UIObject["root"])
            return
        hash_selection = self.UIData["hash_now"]
        value = getConsoleSwitchByHash(MR, key, hash_selection)
        if value is None:
            value = dictConsoleSwitchTemplate.get("default", {}).get(key, 0)
        note = dictConsoleSwitchNote.get(key, "无说明")
        ValueEditDialog(
            root_obj=self.UIObject["root"],
            root_class=self,
            title=f"修改设置 - {key}",
            note=note,
            value=value,
            on_save=lambda new_value: self.save_console_detail(key, new_value),
        ).start()

    def save_console_detail(self, key, new_value):
        hash_selection = self.UIData["hash_now"]
        setConsoleSwitchByBotHash(MR, hash_selection, key, new_value)

    def reset_selected_console(self):
        key = get_tree_force(self.UIObject["tree_console"]).get("text", "")
        if not key:
            messagebox.showwarning("警告", "请先选择要操作的配置项", parent=self.UIObject["root"])
            return
        hash_selection = self.UIData["hash_now"]
        template = dictConsoleSwitchTemplate.get("default", {})
        if key in template:
            if not messagebox.askyesno("确认恢复", f"确定要恢复'{key}'的配置为默认值吗？", parent=self.UIObject["root"]):
                return
            setConsoleSwitchByBotHash(MR, hash_selection, key, template[key])
        else:
            if not messagebox.askyesno("确认删除", f"确定要删除'{key}'的自定义配置吗？", parent=self.UIObject["root"]):
                return
            delConsoleSwitchByBotHash(MR, hash_selection, key)
        self.init_data_total()

    def reset_console_default(self):
        if not messagebox.askyesno("确认恢复", "确定要将所有配置项恢复为默认值吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        template = dictConsoleSwitchTemplate.get("default", {})
        dictConsoleSwitch[hash_selection] = copy.deepcopy(template)
        saveConsoleSwitchByBotHash(MR, hash_selection)
        self.init_data_total()
        messagebox.showinfo("完成", "配置项已恢复为默认值", parent=self.UIObject["root"])

    def import_console_config(self):
        file_path = filedialog.askopenfilename(
            title="选择配置文件",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                import_data = json.load(f)
            if not isinstance(import_data, dict):
                raise ValueError("配置文件格式不正确，必须是一个JSON对象")
            if not messagebox.askyesno("确认导入", "确定要导入配置项吗？", parent=self.UIObject["root"]):
                return
            hash_selection = self.UIData["hash_now"]
            self.ensure_console_switch(hash_selection)
            for key, value in import_data.items():
                if isinstance(value, int):
                    dictConsoleSwitch[hash_selection][key] = value
            saveConsoleSwitchByBotHash(MR, hash_selection)
            self.init_data_total()
            messagebox.showinfo("完成", "配置导入成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导入失败: {exc}\n配置未更改", parent=self.UIObject["root"])

    def export_console_config(self):
        file_path = filedialog.asksaveasfilename(
            title="保存配置文件",
            defaultextension=".json",
            initialfile="switch.json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            hash_selection = self.UIData["hash_now"]
            export_data = dictConsoleSwitch.get(hash_selection, {})
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("完成", "配置导出成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导出失败: {exc}", parent=self.UIObject["root"])

    def refresh_console_config(self):
        if not messagebox.askyesno("确认刷新", "确定要从文件重新加载配置项吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        try:
            dictConsoleSwitch[hash_selection] = copy.deepcopy(dictConsoleSwitchTemplate.get("default", {}))
            readConsoleSwitchByBotHash(MR, hash_selection)
            saveConsoleSwitchByBotHash(MR, hash_selection)
        except Exception as exc:
            messagebox.showerror("错误", f"刷新失败: {exc}", parent=self.UIObject["root"])
            return
        self.init_data_total()
        messagebox.showinfo("完成", "配置刷新成功", parent=self.UIObject["root"])

    # endregion
    # region 模式
    def init_frame_mode(self):
        """初始化模式选项"""
        self.UIObject["frame_mode_root"] = tkinter.Frame(self.UIObject["Notebook_root"])
        self.UIObject["frame_mode_root"].configure(relief=tkinter.FLAT)
        self.UIObject["frame_mode_root"].grid(
            row=1,
            column=0,
            sticky="nsew",
            rowspan=1,
            columnspan=1,
            padx=(0, 0),
            pady=(0, 0),
            ipadx=0,
            ipady=0
        )
        self.UIObject["frame_mode_root"].grid_rowconfigure(0, weight=1)
        self.UIObject["frame_mode_root"].grid_rowconfigure(1, weight=0)
        self.UIObject["frame_mode_root"].grid_columnconfigure(0, weight=1)
        self.UIObject["frame_mode_root"].grid_columnconfigure(1, weight=4)
        self.UIObject["frame_mode_root"].configure(bg=self.UIConfig["color_001"], borderwidth=0)

        # 左侧模式列表
        self.UIObject["tree_mode"] = ttk.Treeview(self.UIObject["frame_mode_root"])
        self.UIObject["tree_mode"]["show"] = "headings"
        self.UIObject["tree_mode"]["columns"] = ("NAME",)
        self.UIObject["tree_mode"].column("NAME", width=150, anchor="w")
        self.UIObject["tree_mode"].heading("NAME", text="模式")
        self.UIObject["tree_mode"].grid(row=0, column=0, sticky="nsew", padx=15, pady=5)
        self.UIObject["tree_mode"].bind("<<TreeviewSelect>>", lambda x: self.tree_mode_select())

        self.UIObject["tree_mode_yscroll"] = ttk.Scrollbar(
            self.UIObject["frame_mode_root"],
            orient="vertical",
            command=self.UIObject["tree_mode"].yview,
        )
        self.UIObject["tree_mode"].configure(yscrollcommand=self.UIObject["tree_mode_yscroll"].set)
        self.UIObject["tree_mode_yscroll"].grid(row=0, column=0, sticky="nse", padx=0, pady=5)

        # 右侧三列列表
        self.UIObject["tree_mode_detail"] = ttk.Treeview(
            self.UIObject["frame_mode_root"],
            columns=("KEY", "NOTE", "VALUE"),
            show="headings",
        )
        self.UIObject["tree_mode_detail"].heading("KEY", text="条目")
        self.UIObject["tree_mode_detail"].heading("NOTE", text="说明")
        self.UIObject["tree_mode_detail"].heading("VALUE", text="内容")
        self.UIObject["tree_mode_detail"].column("KEY", width=160, anchor="w")
        self.UIObject["tree_mode_detail"].column("NOTE", width=180, anchor="w")
        self.UIObject["tree_mode_detail"].column("VALUE", width=280, anchor="w")
        self.UIObject["tree_mode_detail"].grid(row=0, column=1, sticky="nsew", padx=15, pady=5)

        self.UIObject["tree_mode_detail_yscroll"] = ttk.Scrollbar(
            self.UIObject["frame_mode_root"],
            orient="vertical",
            command=self.UIObject["tree_mode_detail"].yview,
        )
        self.UIObject["tree_mode_detail"].configure(yscrollcommand=self.UIObject["tree_mode_detail_yscroll"].set)
        self.UIObject["tree_mode_detail_yscroll"].grid(row=0, column=1, sticky="nse", padx=0, pady=5)

        # 按钮栏
        self.UIObject["button_frame_mode"] = tkinter.Frame(self.UIObject["frame_mode_root"])
        self.UIObject["button_frame_mode"].configure(bg=self.UIConfig["color_001"])
        self.UIObject["button_frame_mode"].grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="nsew",
            padx=(15, 15),
            pady=(8, 0),
        )
        self._create_button(self.UIObject["button_frame_mode"], "button_reset_mode", "恢复默认模式", self.reset_mode_default, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_mode"], "button_import_mode", "导入模式", self.import_mode_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_mode"], "button_export_mode", "导出模式", self.export_mode_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_mode"], "button_refresh_mode", "刷新模式", self.refresh_mode_config, tkinter.LEFT)

        self._create_button(self.UIObject["button_frame_mode"], "button_edit_mode", "编辑", self.tree_mode_edit, tkinter.RIGHT)
        self._create_button(self.UIObject["button_frame_mode"], "button_reset_delete_mode", "恢复/删除", self.reset_selected_mode, tkinter.RIGHT)

    def tree_mode_select(self):
        """模式选择事件"""
        for child in self.UIObject["tree_mode_detail"].get_children():
            self.UIObject["tree_mode_detail"].delete(child)

        selection = self.UIObject["tree_mode"].selection()
        if not selection:
            return
        item = self.UIObject["tree_mode"].item(selection[0])
        mode_name = item["values"][0]
        source_data = dictModeCustom["default"] if self.UIData["hash_now"] == "unity" else dictModeCustom[self.UIData["hash_now"]]
        mode_data = source_data.get(mode_name)
        if not mode_data:
            return

        # 字段配置
        field_configs = [
            ("helpdoc", "defModeHelpdoc"),
            ("points", "defModePoints"),
            ("bots_allowed", "defModeBotsAllowed"),
            ("seats_default", "defModeSeatsDefault"),
            ("seats_min", "defModeSeatsMin"),
            ("seats_max", "defModeSeatsMax"),
            ("props_pool", "defModePropsPool"),
            ("props_limit", "defModePropsLimit"),
            ("props_allowed", "defModePropsAllow"),
            ("props_banned", "defModePropsBanned"),
            ("modify_dmg", "defModeModifyDmg"),
            ("modify_ammo_visible", "defModeModifyAmmoVisible"),
            ("modify_bullet_visible", "defModeModifyBulletVisible"),
        ]

        for field_key, note_key in field_configs:
            value = ""
            note_text = dictDefsNote.get(note_key, "")
            if field_key == "helpdoc":
                value = self.get_mode_helpdoc(mode_name).replace("\n", "\\n")
            elif field_key == "points":
                value = str(mode_data.get("points", 0))
            elif field_key == "bots_allowed":
                lst = mode_data.get("bots_allowed", [])
                value = ", ".join(lst) if lst else "（空）"
            elif field_key.startswith("seats_"):
                seats = mode_data.get("seats", {})
                if field_key == "seats_default":
                    value = str(seats.get("default", 2))
                elif field_key == "seats_min":
                    value = str(seats.get("min", 2))
                elif field_key == "seats_max":
                    value = str(seats.get("max", 8))
            elif field_key.startswith("props_"):
                props = mode_data.get("props", {})
                if field_key == "props_pool":
                    lst = props.get("pool", [])
                    value = ", ".join(lst) if lst else "（空）"
                elif field_key == "props_allowed":
                    lst = props.get("allowed", [])
                    value = ", ".join(lst) if lst else "（空）"
                elif field_key == "props_banned":
                    lst = props.get("banned", [])
                    value = ", ".join(lst) if lst else "（空）"
                elif field_key == "props_limit":
                    value = str(props.get("limit", 0))
            elif field_key.startswith("modify_"):
                modify = mode_data.get("modify", {})
                if field_key == "modify_dmg":
                    value = str(modify.get("dmg", 1))
                elif field_key == "modify_ammo_visible":
                    value = str(int(modify.get("ammo_visible", 1)))
                elif field_key == "modify_bullet_visible":
                    value = str(int(modify.get("bullet_visible", 0)))
            self.UIObject["tree_mode_detail"].insert(
                "",
                "end",
                values=(note_key, note_text, value),
                tags=(field_key,),
            )

    def get_helpdoc_key(self, kind, name):
        """构造帮助文档键，kind 为 恶赌模式/恶赌道具/恶赌效果。"""
        return f"{kind} {name}"

    def get_helpdoc_text(self, kind, name):
        """读取当前账号的帮助文档，缺失时回退到模板默认值。"""
        key = self.get_helpdoc_key(kind, name)
        current_hash = self.UIData["hash_now"]
        custom = dictHelpDoc.get(current_hash, {})
        if key in custom:
            return custom[key]
        return dictHelpDocTemplate.get("default", {}).get(key, "")

    def set_helpdoc_text(self, kind, name, text):
        """写入帮助文档并同步到 OlivaDiceCore，最后保存 helpdoc.json。"""
        key = self.get_helpdoc_key(kind, name)
        current_hash = self.UIData["hash_now"]
        setHelpDocByBotHash(MR, current_hash, key, text)

    def reset_helpdoc_text(self, kind, name):
        """删除当前账号的帮助文档覆盖，恢复模板默认值。"""
        key = self.get_helpdoc_key(kind, name)
        current_hash = self.UIData["hash_now"]
        delHelpDocByBotHash(MR, current_hash, key)

    def get_mode_helpdoc(self, mode_name):
        return self.get_helpdoc_text("恶赌模式", mode_name)

    def set_mode_helpdoc(self, mode_name, text):
        self.set_helpdoc_text("恶赌模式", mode_name, text)

    def reset_mode_helpdoc(self, mode_name):
        self.reset_helpdoc_text("恶赌模式", mode_name)

    def reset_mode_default(self):
        """恢复模式默认值"""
        if not messagebox.askyesno(
            "确认恢复",
            "确定要恢复当前账号的模式配置为默认值吗？这将覆盖所有自定义修改。",
            parent=self.UIObject["root"],
        ):
            return

        current_hash = self.UIData["hash_now"]
        default_modes = copy.deepcopy(dictModeCustom["default"])
        dictModeCustom[current_hash] = default_modes
        # 更新帮助文档
        for mode_name in default_modes:
            self.reset_mode_helpdoc(mode_name)
        # 保存到文件
        file_path = config.dataDirRoot + "/" + current_hash + "/customMode.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(default_modes, f, ensure_ascii=False, indent=4)
        self.init_data_total()
        messagebox.showinfo("完成", "模式配置已恢复为默认值", parent=self.UIObject["root"])

    def import_mode_config(self):
        """导入模式配置"""
        file_path = filedialog.askopenfilename(
            title="选择模式配置文件",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                import_data = json.load(f)
            if not isinstance(import_data, dict):
                raise ValueError("配置文件格式不正确，必须是一个JSON文件")
            if not messagebox.askyesno(
                "确认导入",
                "确定要导入模式配置吗？这将覆盖当前账号的所有模式配置。",
                parent=self.UIObject["root"],
            ):
                return
            current_hash = self.UIData["hash_now"]
            # 备份当前数据（用于失败回滚）
            backup = copy.deepcopy(dictModeCustom.get(current_hash, {}))
            try:
                # 更新全局
                dictModeCustom[current_hash] = import_data
                # 保存文件
                file_path = config.dataDirRoot + "/" + current_hash + "/customMode.json"
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(import_data, f, ensure_ascii=False, indent=4)
                self.init_data_total()
                messagebox.showinfo("完成", "模式配置导入成功", parent=self.UIObject["root"])
            except Exception:
                # 回滚
                dictModeCustom[current_hash] = backup
                raise
        except Exception as e:
            messagebox.showerror("错误", f"导入失败: {str(e)}\n配置未更改", parent=self.UIObject["root"])

    def export_mode_config(self):
        """导出模式配置"""
        file_path = filedialog.asksaveasfilename(
            title="保存模式配置文件",
            defaultextension=".json",
            initialfile="customMode.json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            current_hash = self.UIData["hash_now"]
            export_data = dictModeCustom.get(current_hash, {})
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("完成", "模式配置导出成功", parent=self.UIObject["root"])
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {str(e)}", parent=self.UIObject["root"])

    def refresh_mode_config(self):
        """刷新模式配置"""
        if not messagebox.askyesno(
            "确认刷新",
            "确定要从文件重新加载模式配置吗？这将覆盖当前内存中的修改。",
            parent=self.UIObject["root"],
        ):
            return
        current_hash = self.UIData["hash_now"]
        file_path = config.dataDirRoot + "/" + current_hash + "/customMode.json"
        backup = copy.deepcopy(dictModeCustom.get(current_hash, {}))
        try:
            if os.path.exists(file_path):
                with open(file_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if not isinstance(loaded, dict):
                    raise ValueError("自定义模式配置文件格式不正确")
                dictModeCustom[current_hash] = loaded
            else:
                dictModeCustom[current_hash] = copy.deepcopy(dictModeCustom["default"])
            self.init_data_total()
            messagebox.showinfo("完成", "模式配置刷新成功", parent=self.UIObject["root"])
        except Exception as e:
            # 回滚
            dictModeCustom[current_hash] = backup
            messagebox.showerror("错误", f"刷新失败: {str(e)}\n配置未更改", parent=self.UIObject["root"])

    def reset_selected_mode(self):
        """恢复/删除按钮处理：选中条目恢复条目，仅选中模式恢复整个模式。"""
        root = self.UIObject["root"]
        if self.UIObject["tree_mode_detail"].selection():
            self.reset_mode_detail_config()
            return
        if self.UIObject["tree_mode"].selection():
            self.reset_mode_config()
            return
        messagebox.showwarning("警告", "请先选择要操作的模式或条目", parent=root)

    def reset_mode_config(self):
        """恢复模式配置"""
        current_hash = self.UIData["hash_now"]
        root = self.UIObject["root"]
        mode_selection = self.UIObject["tree_mode"].selection()
        if not mode_selection:
            messagebox.showwarning("警告", "请先选择要操作的模式", parent=root)
            return

        mode_item = self.UIObject["tree_mode"].item(mode_selection[0])
        mode_name = mode_item["values"][0]
        if not messagebox.askyesno(
            "确认恢复",
            f"确定要恢复'{mode_name}'模式为默认值吗？",
            parent=root,
        ):
            return
        dictModeCustom[current_hash][mode_name] = copy.deepcopy(dictModeCustom["default"][mode_name])
        self.reset_mode_helpdoc(mode_name)
        file_path = config.dataDirRoot + "/" + current_hash + "/customMode.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictModeCustom[current_hash], f, ensure_ascii=False, indent=4)
        self.init_data_total()

    def reset_mode_detail_config(self):
        """恢复模式字段配置"""
        current_hash = self.UIData["hash_now"]
        root = self.UIObject["root"]

        mode_selection = self.UIObject["tree_mode"].selection()
        if not mode_selection:
            messagebox.showwarning("警告", "请先选择要操作的模式", parent=root)
            return
        mode_item = self.UIObject["tree_mode"].item(mode_selection[0])
        mode_name = mode_item["values"][0]

        detail_selection = self.UIObject["tree_mode_detail"].selection()
        if not detail_selection:
            messagebox.showwarning("警告", "请先选择要操作的字段", parent=root)
            return

        item = self.UIObject["tree_mode_detail"].item(detail_selection[0])
        field_key = item["tags"][0] if item["tags"] else None

        if not messagebox.askyesno(
            "确认恢复",
            f"确定要将恢复'{mode_name}'的'{field_key}'字段为默认值吗？",
            parent=root,
        ):
            return

        default_modes = copy.deepcopy(dictModeCustom["default"][mode_name])
        current_data = dictModeCustom[current_hash][mode_name]
        # 根据字段类型更新数据
        if field_key == "helpdoc":
            self.reset_mode_helpdoc(mode_name)
        elif field_key == "points":
            current_data[field_key] = default_modes[field_key]
        elif field_key == "bots_allowed":
            current_data["bots_allowed"] = default_modes["bots_allowed"]
        elif field_key in ("seats_default", "seats_min", "seats_max"):
            key_map = {
                "seats_default": "default",
                "seats_min": "min",
                "seats_max": "max",
            }
            field_key = key_map[field_key]
            current_data["seats"][field_key] = default_modes["seats"][field_key]
        elif field_key in ("props_pool", "props_limit", "props_banned"):
            if field_key == "props_pool":
                current_data["props"]["pool"] = default_modes["props"]["pool"]
            elif field_key == "props_limit":
                current_data["props"]["limit"] = default_modes["props"]["limit"]
            elif field_key == "props_banned":
                current_data["props"]["banned"] = default_modes["props"]["banned"]
        elif field_key == "props_allowed":
            current_data["props"]["allowed"] = default_modes["props"]["allowed"]
        elif field_key in ("modify_dmg", "modify_ammo_visible", "modify_bullet_visible"):
            key_map = {
                "modify_dmg": "dmg",
                "modify_ammo_visible": "ammo_visible",
                "modify_bullet_visible": "bullet_visible",
            }
            field_key = key_map[field_key]
            current_data["modify"][field_key] = default_modes["modify"][field_key]
        # 保存并刷新
        file_path = config.dataDirRoot + "/" + current_hash + "/customMode.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictModeCustom[current_hash], f, ensure_ascii=False, indent=4)
        self.init_data_total()

    def tree_mode_edit(self):
        """模式字段编辑事件"""
        selection = self.UIObject["tree_mode_detail"].selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要编辑的字段", parent=self.UIObject["root"])
            return
        item = self.UIObject["tree_mode_detail"].item(selection[0])
        tags = item["tags"]
        if not tags:
            messagebox.showwarning("警告", "无法识别选中的字段", parent=self.UIObject["root"])
            return
        field_key = tags[0]
        display_name = item["values"][0] if item["values"] else ""
        note_text = item["values"][1] if len(item["values"]) > 1 else ""

        mode_selection = self.UIObject["tree_mode"].selection()
        if not mode_selection:
            return
        mode_item = self.UIObject["tree_mode"].item(mode_selection[0])
        mode_name = mode_item["values"][0]
        mode_data = dictModeCustom[self.UIData["hash_now"]].get(mode_name)
        if not mode_data:
            return

        if field_key == "helpdoc":
            current_value = self.get_mode_helpdoc(mode_name)
        elif field_key == "points":
            current_value = str(mode_data.get("points", 0))
        elif field_key == "bots_allowed":
            lst = mode_data.get("bots_allowed", [])
            current_value = ", ".join(lst) if lst else ""
        elif field_key.startswith("seats_"):
            seats = mode_data.get("seats", {})
            if field_key == "seats_default":
                current_value = str(seats.get("default", 2))
            elif field_key == "seats_min":
                current_value = str(seats.get("min", 2))
            elif field_key == "seats_max":
                current_value = str(seats.get("max", 8))
        elif field_key.startswith("props_"):
            props = mode_data.get("props", {})
            if field_key == "props_pool":
                lst = props.get("pool", [])
                current_value = ", ".join(lst) if lst else ""
            elif field_key == "props_allowed":
                lst = props.get("allowed", [])
                current_value = ", ".join(lst) if lst else ""
            elif field_key == "props_banned":
                lst = props.get("banned", [])
                current_value = ", ".join(lst) if lst else ""
            elif field_key == "props_limit":
                current_value = str(props.get("limit", 0))
        elif field_key.startswith("modify_"):
            modify = mode_data.get("modify", {})
            if field_key == "modify_dmg":
                current_value = str(modify.get("dmg", 1))
            elif field_key == "modify_ammo_visible":
                current_value = bool(modify.get("ammo_visible", 1))
            elif field_key == "modify_bullet_visible":
                current_value = bool(modify.get("bullet_visible", 0))

        self.edit_mode_UI(
            root_class=self,
            mode_name=mode_name,
            field_key=field_key,
            display_name=display_name,
            note_text=note_text,
            current_value=current_value,
            mode_data=mode_data,
        ).start()

    class edit_mode_UI(object):
        def __init__(
            self,
            root_class,
            mode_name,
            field_key,
            display_name,
            note_text,
            current_value,
            mode_data,
        ):
            self.root_class = root_class
            self.mode_name = mode_name
            self.field_key = field_key
            self.display_name = display_name
            self.note_text = note_text
            self.current_value = current_value
            self.mode_data = mode_data
            self.UIObject = {}
            self.UIConfig = {}
            self.UIConfig.update(dictColorContext)

        def start(self):
            self.UIObject["root"] = tkinter.Toplevel(self.root_class.UIObject["root"])
            self.UIObject["root"].title("修改设置 - %s" % self.display_name)
            self.UIObject["root"].geometry("400x300")
            self.UIObject["root"].minsize(400, 300)
            self.UIObject["root"].resizable(True, True)
            self.UIObject["root"].grid_rowconfigure(0, weight=0)
            self.UIObject["root"].grid_rowconfigure(1, weight=15)
            self.UIObject["root"].grid_columnconfigure(0, weight=15)
            self.UIObject["root"].configure(bg=self.UIConfig["color_001"])

            # 编辑窗口标签显示说明（note_text），即对应的中文解释
            label_text = self.note_text if self.note_text else self.display_name
            label_note = tkinter.Label(
                self.UIObject["root"],
                text=label_text,
                font=("等线", 12, "bold"),
                bg=self.UIConfig["color_001"],
                fg=self.UIConfig["color_004"],
                justify="left",
                anchor="nw",
            )
            label_note.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

            self.UIObject["text_edit"] = tkinter.Text(
                self.UIObject["root"],
                wrap=tkinter.WORD,
                bg=self.UIConfig["color_004"],
                fg=self.UIConfig["color_005"],
                bd=0,
                font=(None, 10),  # type: ignore
                padx=4,
                pady=8,
            )
            self.UIObject["text_edit"].grid(row=1, column=0, sticky="nsew", padx=15, pady=(0, 15))
            self.UIObject["text_edit"].insert("1.0", self.current_value)

            set_window_icon(self.UIObject["root"])
            self.UIObject["root"].protocol("WM_DELETE_WINDOW", self.quit)
            self.UIObject["root"].mainloop()

        def quit(self):
            self.save()
            self.UIObject["root"].destroy()

        def save(self):
            new_value = self.UIObject["text_edit"].get("1.0", tkinter.END)
            new_value = new_value.removesuffix("\n")
            self.root_class.save_mode_detail(self.mode_name, self.field_key, new_value)
            self.root_class.init_data_total()

    def save_mode_detail(self, mode_name, field_key, new_value):
        """保存模式字段配置"""
        current_hash = self.UIData["hash_now"]
        mode_dict = dictModeCustom.get(current_hash, {})
        if mode_name not in mode_dict:
            return
        mode_data = mode_dict[mode_name]

        if field_key == "helpdoc":
            self.set_mode_helpdoc(mode_name, new_value)
            return

        try:
            if field_key == "points":
                mode_data["points"] = int(new_value)
            elif field_key == "bots_allowed":
                lst = [item.strip() for item in new_value.split(",") if item.strip()]
                mode_data["bots_allowed"] = lst
            elif field_key.startswith("seats_"):
                seats = mode_data.setdefault("seats", {})
                if field_key == "seats_default":
                    seats["default"] = int(new_value)
                elif field_key == "seats_min":
                    seats["min"] = int(new_value)
                elif field_key == "seats_max":
                    seats["max"] = int(new_value)
            elif field_key.startswith("props_"):
                props = mode_data.setdefault("props", {})
                if field_key == "props_limit":
                    props["limit"] = int(new_value)
                elif field_key == "props_pool":
                    lst = [item.strip() for item in new_value.split(",") if item.strip()]
                    props["pool"] = lst
                elif field_key == "props_allowed":
                    lst = [item.strip() for item in new_value.split(",") if item.strip()]
                    props["allowed"] = lst
                elif field_key == "props_banned":
                    lst = [item.strip() for item in new_value.split(",") if item.strip()]
                    props["banned"] = lst
            elif field_key.startswith("modify_"):
                modify = mode_data.setdefault("modify", {})
                if field_key == "modify_dmg":
                    modify["dmg"] = int(new_value)
                elif field_key == "modify_ammo_visible":
                    modify["ammo_visible"] = bool(int(new_value))
                elif field_key == "modify_bullet_visible":
                    modify["bullet_visible"] = bool(int(new_value))
        except ValueError:
            messagebox.showerror("错误", "请输入正确的数值", parent=self.UIObject["root"])
            return
        file_path = config.dataDirRoot + "/" + current_hash + "/customMode.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictModeCustom[current_hash], f, ensure_ascii=False, indent=4)

    # endregion


    # region 道具
    # 界面
    def init_frame_prop(self):
        """初始化道具选项卡。"""
        self.UIObject["frame_prop_root"] = tkinter.Frame(self.UIObject["Notebook_root"])
        self.UIObject["frame_prop_root"].configure(relief=tkinter.FLAT)
        self.UIObject["frame_prop_root"].grid(
            row=1,
            column=0,
            sticky="nsew",
            rowspan=1,
            columnspan=1,
            padx=(0, 0),
            pady=(0, 0),
            ipadx=0,
            ipady=0,
        )
        self.UIObject["frame_prop_root"].grid_rowconfigure(0, weight=0)
        self.UIObject["frame_prop_root"].grid_rowconfigure(1, weight=1)
        self.UIObject["frame_prop_root"].grid_rowconfigure(2, weight=0)
        self.UIObject["frame_prop_root"].grid_columnconfigure(0, weight=1)
        self.UIObject["frame_prop_root"].grid_columnconfigure(1, weight=4)
        self.UIObject["frame_prop_root"].configure(bg=self.UIConfig["color_001"], borderwidth=0)

        self.UIObject["label_prop_note"] = tkinter.Label(
            self.UIObject["frame_prop_root"],
            text="道具列表：点击道具查看简介，简介将用于帮助文档显示。",
            bg=self.UIConfig["color_001"],
            fg=self.UIConfig["color_004"],
            font=("等线", 12),
        )
        self.UIObject["label_prop_note"].grid(row=0, column=0, columnspan=2, sticky="nw", padx=15, pady=(10, 5))

        self.UIObject["tree_prop"] = ttk.Treeview(self.UIObject["frame_prop_root"])
        self.UIObject["tree_prop"]["show"] = "headings"
        self.UIObject["tree_prop"]["columns"] = ("NAME",)
        self.UIObject["tree_prop"].column("NAME", width=150, anchor="w")
        self.UIObject["tree_prop"].heading("NAME", text="道具")
        self.UIObject["tree_prop"].grid(row=1, column=0, sticky="nsew", padx=15, pady=5)
        self.UIObject["tree_prop"].bind("<<TreeviewSelect>>", lambda x: self.tree_prop_select())

        self.UIObject["tree_prop_detail"] = ttk.Treeview(
            self.UIObject["frame_prop_root"],
            columns=("KEY", "NOTE", "VALUE"),
            show="headings",
        )
        self.UIObject["tree_prop_detail"].heading("KEY", text="条目")
        self.UIObject["tree_prop_detail"].heading("NOTE", text="说明")
        self.UIObject["tree_prop_detail"].heading("VALUE", text="内容")
        self.UIObject["tree_prop_detail"].column("KEY", width=160, anchor="w")
        self.UIObject["tree_prop_detail"].column("NOTE", width=180, anchor="w")
        self.UIObject["tree_prop_detail"].column("VALUE", width=280, anchor="w")
        self.UIObject["tree_prop_detail"].grid(row=1, column=1, sticky="nsew", padx=15, pady=5)

        self.UIObject["button_frame_prop"] = tkinter.Frame(self.UIObject["frame_prop_root"])
        self.UIObject["button_frame_prop"].configure(bg=self.UIConfig["color_001"])
        self.UIObject["button_frame_prop"].grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="nsew",
            padx=(15, 15),
            pady=(8, 0),
        )

        self._create_button(self.UIObject["button_frame_prop"], "button_reset_prop", "恢复默认道具", self.reset_prop_default, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_prop"], "button_import_prop", "导入道具配置", self.import_prop_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_prop"], "button_export_prop", "导出道具配置", self.export_prop_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_prop"], "button_refresh_prop", "刷新道具配置", self.refresh_prop_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_prop"], "button_edit_prop", "编辑", self.tree_prop_edit, tkinter.RIGHT)
        self._create_button(self.UIObject["button_frame_prop"], "button_reset_delete_prop", "恢复/删除", self.reset_selected_prop, tkinter.RIGHT)

    # 数据
    def reload_prop_tree(self):
        tree = self.UIObject["tree_prop"]
        selected = self._selected_tree_value(tree)
        for item in tree.get_children():
            tree.delete(item)
        for name in propReg.list():
            tree.insert("", "end", text=name, values=(name,))
        if selected is not None:
            for child in tree.get_children():
                if tree.item(child)["values"][0] == selected:
                    tree.selection_set(child)
                    tree.focus(child)
                    break
        self.tree_prop_select()

    def tree_prop_select(self):
        for child in self.UIObject["tree_prop_detail"].get_children():
            self.UIObject["tree_prop_detail"].delete(child)
        name = self._selected_tree_value(self.UIObject["tree_prop"])
        if not name:
            return
        prop_cls = propReg.get(name)
        custom = dictPropCustom.get(self.UIData["hash_now"], {}).get(name, {})
        field_configs = [
            ("helpdoc", "defPropHelpdoc"),
            ("allowed", "defPropAllowed"),
        ]
        for field_key, note_key in field_configs:
            note_text = dictDefsNote.get(note_key, "")
            if field_key == "helpdoc":
                value = self.get_prop_helpdoc(name)
            elif field_key == "allowed":
                value = str(int(custom.get("allowed", int(getattr(prop_cls, "allowed", True)))))
            self.UIObject["tree_prop_detail"].insert(
                "",
                "end",
                values=(note_key, note_text, flatten_text(value)),
                tags=(field_key,),
            )
        for key, value in custom.items():
            if key == "allowed":
                continue
            self.UIObject["tree_prop_detail"].insert(
                "",
                "end",
                values=(str(key), str(key), flatten_text(value)),
                tags=("custom", key),
            )

    # 编辑
    def tree_prop_edit(self):
        """编辑道具详情条目。"""
        selection = self.UIObject["tree_prop_detail"].selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要编辑的条目", parent=self.UIObject["root"])
            return
        item = self.UIObject["tree_prop_detail"].item(selection[0])
        tags = item["tags"]
        if not tags:
            messagebox.showwarning("警告", "无法识别选中的条目", parent=self.UIObject["root"])
            return
        name = self._selected_tree_value(self.UIObject["tree_prop"])
        if not name:
            return
        prop_cls = propReg.get(name)
        custom = dictPropCustom.get(self.UIData["hash_now"], {}).get(name, {})

        if tags[0] == "helpdoc":
            TextEditDialog(
                root_obj=self.UIObject["root"],
                root_class=self,
                title=f"修改简介 - {name}",
                note="道具简介",
                value=self.get_prop_helpdoc(name),
                on_save=lambda new_value: self.save_prop_detail(name, "helpdoc", new_value),
            ).start()
        elif tags[0] == "allowed":
            ValueEditDialog(
                root_obj=self.UIObject["root"],
                root_class=self,
                title=f"修改是否允许 - {name}",
                note="是否允许",
                value=str(int(custom.get("allowed", int(getattr(prop_cls, "allowed", True))))),
                on_save=lambda new_value: self.save_prop_detail(name, "allowed", new_value),
            ).start()
        elif tags[0] == "custom":
            field_key = tags[1]
            TextEditDialog(
                root_obj=self.UIObject["root"],
                root_class=self,
                title=f"修改条目 - {field_key}",
                note=field_key,
                value=custom.get(field_key, ""),
                on_save=lambda new_value, key=field_key: self.save_prop_detail(name, key, new_value),
            ).start()

    def save_prop_detail(self, prop_name, field_key, new_value):
        """保存道具详情条目。"""
        hash_selection = self.UIData["hash_now"]
        if field_key == "helpdoc":
            self.set_prop_helpdoc(prop_name, new_value)
            return
        custom = dictPropCustom.setdefault(hash_selection, {}).setdefault(prop_name, {})
        if field_key == "allowed":
            if new_value not in (0, 1):
                messagebox.showerror("错误", "是否允许只能为0或1", parent=self.UIObject["root"])
                return
            custom["allowed"] = int(new_value)
        else:
            custom[field_key] = new_value
        file_path = config.dataDirRoot + "/" + hash_selection + "/customProp.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictPropCustom[hash_selection], f, ensure_ascii=False, indent=4)

    # 恢复/删除
    def reset_selected_prop(self):
        """恢复/删除按钮：选中条目恢复条目，仅选中道具恢复整个道具。"""
        root = self.UIObject["root"]
        if self.UIObject["tree_prop_detail"].selection():
            self.reset_prop_detail_config()
            return
        if self.UIObject["tree_prop"].selection():
            self.reset_prop_config()
            return
        messagebox.showwarning("警告", "请先选择要操作的道具或条目", parent=root)

    def reset_prop_config(self):
        """恢复整个道具为默认值。"""
        name = self._selected_tree_value(self.UIObject["tree_prop"])
        if not name:
            messagebox.showwarning("警告", "请先选择要操作的道具", parent=self.UIObject["root"])
            return
        if not messagebox.askyesno("确认恢复", f"确定要恢复'{name}'道具为默认值吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        dictPropCustom.setdefault(hash_selection, {}).pop(name, None)
        self.reset_prop_helpdoc(name)
        file_path = config.dataDirRoot + "/" + hash_selection + "/customProp.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictPropCustom[hash_selection], f, ensure_ascii=False, indent=4)
        self.init_data_total()

    def reset_prop_detail_config(self):
        """恢复道具详情条目。"""
        name = self._selected_tree_value(self.UIObject["tree_prop"])
        if not name:
            messagebox.showwarning("警告", "请先选择要操作的道具", parent=self.UIObject["root"])
            return
        detail_selection = self.UIObject["tree_prop_detail"].selection()
        if not detail_selection:
            messagebox.showwarning("警告", "请先选择要操作的条目", parent=self.UIObject["root"])
            return
        item = self.UIObject["tree_prop_detail"].item(detail_selection[0])
        tags = item["tags"]
        if not tags:
            return
        hash_selection = self.UIData["hash_now"]
        custom = dictPropCustom.setdefault(hash_selection, {}).setdefault(name, {})
        if tags[0] == "helpdoc":
            if not messagebox.askyesno("确认恢复", f"确定要恢复'{name}'的简介为默认值吗？", parent=self.UIObject["root"]):
                return
            self.reset_prop_helpdoc(name)
            self.init_data_total()
            return
        if tags[0] == "allowed":
            key = "allowed"
        else:
            key = tags[1]
        if not messagebox.askyesno("确认恢复", f"确定要恢复'{key}'条目为默认值吗？", parent=self.UIObject["root"]):
            return
        custom.pop(key, None)
        file_path = config.dataDirRoot + "/" + hash_selection + "/customProp.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictPropCustom[hash_selection], f, ensure_ascii=False, indent=4)
        self.init_data_total()

    # 帮助文档
    def get_prop_helpdoc(self, name):
        return self.get_helpdoc_text("恶赌道具", name)

    def set_prop_helpdoc(self, name, text):
        self.set_helpdoc_text("恶赌道具", name, text)

    def reset_prop_helpdoc(self, name):
        self.reset_helpdoc_text("恶赌道具", name)

    # 全部恢复 / 导入 / 导出 / 刷新
    def reset_prop_default(self):
        if not messagebox.askyesno("确认恢复", "确定要恢复当前账号的全部道具配置吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        dictPropCustom[hash_selection] = copy.deepcopy(dictPropCustom.get("default", {}))
        for prop_name in propReg.list():
            self.reset_prop_helpdoc(prop_name)
        file_path = config.dataDirRoot + "/" + hash_selection + "/customProp.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictPropCustom[hash_selection], f, ensure_ascii=False, indent=4)
        self.init_data_total()
        messagebox.showinfo("完成", "道具配置已恢复为默认值", parent=self.UIObject["root"])

    def import_prop_config(self):
        file_path = filedialog.askopenfilename(
            title="选择道具配置文件",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                import_data = json.load(f)
            if not isinstance(import_data, dict):
                raise ValueError("配置文件格式不正确，必须是一个JSON对象")
            if not messagebox.askyesno("确认导入", "确定要导入道具配置吗？", parent=self.UIObject["root"]):
                return
            hash_selection = self.UIData["hash_now"]
            dictPropCustom[hash_selection] = import_data
            file_path = config.dataDirRoot + "/" + hash_selection + "/customProp.json"
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(import_data, f, ensure_ascii=False, indent=4)
            self.init_data_total()
            messagebox.showinfo("完成", "道具配置导入成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导入失败: {exc}\n配置未更改", parent=self.UIObject["root"])

    def export_prop_config(self):
        file_path = filedialog.asksaveasfilename(
            title="保存道具配置文件",
            defaultextension=".json",
            initialfile="customProp.json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            hash_selection = self.UIData["hash_now"]
            export_data = dictPropCustom.get(hash_selection, {})
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("完成", "道具配置导出成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导出失败: {exc}", parent=self.UIObject["root"])

    def refresh_prop_config(self):
        if not messagebox.askyesno("确认刷新", "确定要从文件重新加载道具配置吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        file_path = config.dataDirRoot + "/" + hash_selection + "/customProp.json"
        try:
            if os.path.exists(file_path):
                with open(file_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if not isinstance(loaded, dict):
                    raise ValueError("道具配置文件格式不正确")
                dictPropCustom[hash_selection] = loaded
            else:
                dictPropCustom[hash_selection] = copy.deepcopy(dictPropCustom.get("default", {}))
            self.init_data_total()
            messagebox.showinfo("完成", "道具配置刷新成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"刷新失败: {exc}\n配置未更改", parent=self.UIObject["root"])

    # endregion
    # region 效果
    # 界面
    def init_frame_effect(self):
        """初始化效果选项卡。"""
        self.UIObject["frame_effect_root"] = tkinter.Frame(self.UIObject["Notebook_root"])
        self.UIObject["frame_effect_root"].configure(relief=tkinter.FLAT)
        self.UIObject["frame_effect_root"].grid(
            row=1,
            column=0,
            sticky="nsew",
            rowspan=1,
            columnspan=1,
            padx=(0, 0),
            pady=(0, 0),
            ipadx=0,
            ipady=0,
        )
        self.UIObject["frame_effect_root"].grid_rowconfigure(0, weight=0)
        self.UIObject["frame_effect_root"].grid_rowconfigure(1, weight=1)
        self.UIObject["frame_effect_root"].grid_rowconfigure(2, weight=0)
        self.UIObject["frame_effect_root"].grid_columnconfigure(0, weight=1)
        self.UIObject["frame_effect_root"].grid_columnconfigure(1, weight=4)
        self.UIObject["frame_effect_root"].configure(bg=self.UIConfig["color_001"], borderwidth=0)

        self.UIObject["label_effect_note"] = tkinter.Label(
            self.UIObject["frame_effect_root"],
            text="效果列表：点击效果查看简介，简介将用于帮助文档显示。",
            bg=self.UIConfig["color_001"],
            fg=self.UIConfig["color_004"],
            font=("等线", 12),
        )
        self.UIObject["label_effect_note"].grid(row=0, column=0, columnspan=2, sticky="nw", padx=15, pady=(10, 5))

        self.UIObject["tree_effect"] = ttk.Treeview(self.UIObject["frame_effect_root"])
        self.UIObject["tree_effect"]["show"] = "headings"
        self.UIObject["tree_effect"]["columns"] = ("NAME",)
        self.UIObject["tree_effect"].column("NAME", width=150, anchor="w")
        self.UIObject["tree_effect"].heading("NAME", text="效果")
        self.UIObject["tree_effect"].grid(row=1, column=0, sticky="nsew", padx=15, pady=5)
        self.UIObject["tree_effect"].bind("<<TreeviewSelect>>", lambda x: self.tree_effect_select())

        self.UIObject["tree_effect_detail"] = ttk.Treeview(
            self.UIObject["frame_effect_root"],
            columns=("KEY", "NOTE", "VALUE"),
            show="headings",
        )
        self.UIObject["tree_effect_detail"].heading("KEY", text="条目")
        self.UIObject["tree_effect_detail"].heading("NOTE", text="说明")
        self.UIObject["tree_effect_detail"].heading("VALUE", text="内容")
        self.UIObject["tree_effect_detail"].column("KEY", width=160, anchor="w")
        self.UIObject["tree_effect_detail"].column("NOTE", width=180, anchor="w")
        self.UIObject["tree_effect_detail"].column("VALUE", width=280, anchor="w")
        self.UIObject["tree_effect_detail"].grid(row=1, column=1, sticky="nsew", padx=15, pady=5)

        self.UIObject["button_frame_effect"] = tkinter.Frame(self.UIObject["frame_effect_root"])
        self.UIObject["button_frame_effect"].configure(bg=self.UIConfig["color_001"])
        self.UIObject["button_frame_effect"].grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="nsew",
            padx=(15, 15),
            pady=(8, 0),
        )

        self._create_button(self.UIObject["button_frame_effect"], "button_reset_effect", "恢复默认效果", self.reset_effect_default, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_effect"], "button_import_effect", "导入效果配置", self.import_effect_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_effect"], "button_export_effect", "导出效果配置", self.export_effect_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_effect"], "button_refresh_effect", "刷新效果配置", self.refresh_effect_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_effect"], "button_edit_effect", "编辑", self.tree_effect_edit, tkinter.RIGHT)
        self._create_button(self.UIObject["button_frame_effect"], "button_reset_delete_effect", "恢复/删除", self.reset_selected_effect, tkinter.RIGHT)

    # 数据
    def reload_effect_tree(self):
        tree = self.UIObject["tree_effect"]
        selected = self._selected_tree_value(tree)
        for item in tree.get_children():
            tree.delete(item)
        for name in effectReg.list():
            tree.insert("", "end", text=name, values=(name,))
        if selected is not None:
            for child in tree.get_children():
                if tree.item(child)["values"][0] == selected:
                    tree.selection_set(child)
                    tree.focus(child)
                    break
        self.tree_effect_select()

    def tree_effect_select(self):
        for child in self.UIObject["tree_effect_detail"].get_children():
            self.UIObject["tree_effect_detail"].delete(child)
        name = self._selected_tree_value(self.UIObject["tree_effect"])
        if not name:
            return
        note_key = "defEffectHelpdoc"
        note_text = dictDefsNote.get(note_key, "")
        helpdoc = self.get_effect_helpdoc(name)
        self.UIObject["tree_effect_detail"].insert(
            "",
            "end",
            values=(note_key, note_text, flatten_text(helpdoc)),
            tags=("helpdoc",),
        )
        custom = dictEffectCustom.get(self.UIData["hash_now"], {}).get(name, {})
        for key, value in custom.items():
            self.UIObject["tree_effect_detail"].insert(
                "",
                "end",
                values=(str(key), str(key), flatten_text(value)),
                tags=("custom", key),
            )

    # 编辑
    def tree_effect_edit(self):
        """编辑效果详情条目。"""
        selection = self.UIObject["tree_effect_detail"].selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要编辑的条目", parent=self.UIObject["root"])
            return
        item = self.UIObject["tree_effect_detail"].item(selection[0])
        tags = item["tags"]
        if not tags:
            messagebox.showwarning("警告", "无法识别选中的条目", parent=self.UIObject["root"])
            return
        name = self._selected_tree_value(self.UIObject["tree_effect"])
        if not name:
            return
        custom = dictEffectCustom.get(self.UIData["hash_now"], {}).get(name, {})

        if tags[0] == "helpdoc":
            TextEditDialog(
                root_obj=self.UIObject["root"],
                root_class=self,
                title=f"修改简介 - {name}",
                note="效果简介",
                value=self.get_effect_helpdoc(name),
                on_save=lambda new_value: self.save_effect_detail(name, "helpdoc", new_value),
            ).start()
        elif tags[0] == "custom":
            field_key = tags[1]
            TextEditDialog(
                root_obj=self.UIObject["root"],
                root_class=self,
                title=f"修改条目 - {field_key}",
                note=field_key,
                value=custom.get(field_key, ""),
                on_save=lambda new_value, key=field_key: self.save_effect_detail(name, key, new_value),
            ).start()

    def save_effect_detail(self, effect_name, field_key, new_value):
        """保存效果详情条目。"""
        hash_selection = self.UIData["hash_now"]
        if field_key == "helpdoc":
            self.set_effect_helpdoc(effect_name, new_value)
            return
        custom = dictEffectCustom.setdefault(hash_selection, {}).setdefault(effect_name, {})
        custom[field_key] = new_value
        file_path = config.dataDirRoot + "/" + hash_selection + "/customEffect.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictEffectCustom[hash_selection], f, ensure_ascii=False, indent=4)

    # 恢复/删除
    def reset_selected_effect(self):
        """恢复/删除按钮：选中条目恢复条目，仅选中效果恢复整个效果。"""
        root = self.UIObject["root"]
        if self.UIObject["tree_effect_detail"].selection():
            self.reset_effect_detail_config()
            return
        if self.UIObject["tree_effect"].selection():
            self.reset_effect_config()
            return
        messagebox.showwarning("警告", "请先选择要操作的效果或条目", parent=root)

    def reset_effect_config(self):
        """恢复整个效果为默认值。"""
        name = self._selected_tree_value(self.UIObject["tree_effect"])
        if not name:
            messagebox.showwarning("警告", "请先选择要操作的效果", parent=self.UIObject["root"])
            return
        if not messagebox.askyesno("确认恢复", f"确定要恢复'{name}'效果为默认值吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        dictEffectCustom.setdefault(hash_selection, {}).pop(name, None)
        self.reset_effect_helpdoc(name)
        file_path = config.dataDirRoot + "/" + hash_selection + "/customEffect.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictEffectCustom[hash_selection], f, ensure_ascii=False, indent=4)
        self.init_data_total()

    def reset_effect_detail_config(self):
        """恢复效果详情条目。"""
        name = self._selected_tree_value(self.UIObject["tree_effect"])
        if not name:
            messagebox.showwarning("警告", "请先选择要操作的效果", parent=self.UIObject["root"])
            return
        detail_selection = self.UIObject["tree_effect_detail"].selection()
        if not detail_selection:
            messagebox.showwarning("警告", "请先选择要操作的条目", parent=self.UIObject["root"])
            return
        item = self.UIObject["tree_effect_detail"].item(detail_selection[0])
        tags = item["tags"]
        if not tags:
            return
        hash_selection = self.UIData["hash_now"]
        custom = dictEffectCustom.setdefault(hash_selection, {}).setdefault(name, {})
        if tags[0] == "helpdoc":
            if not messagebox.askyesno("确认恢复", f"确定要恢复'{name}'的简介为默认值吗？", parent=self.UIObject["root"]):
                return
            self.reset_effect_helpdoc(name)
            self.init_data_total()
            return
        key = tags[1]
        if not messagebox.askyesno("确认恢复", f"确定要恢复'{key}'条目为默认值吗？", parent=self.UIObject["root"]):
            return
        custom.pop(key, None)
        file_path = config.dataDirRoot + "/" + hash_selection + "/customEffect.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictEffectCustom[hash_selection], f, ensure_ascii=False, indent=4)
        self.init_data_total()

    # 帮助文档
    def get_effect_helpdoc(self, name):
        return self.get_helpdoc_text("恶赌效果", name)

    def set_effect_helpdoc(self, name, text):
        self.set_helpdoc_text("恶赌效果", name, text)

    def reset_effect_helpdoc(self, name):
        self.reset_helpdoc_text("恶赌效果", name)

    # 全部恢复 / 导入 / 导出 / 刷新
    def reset_effect_default(self):
        if not messagebox.askyesno("确认恢复", "确定要恢复当前账号的全部效果配置吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        dictEffectCustom[hash_selection] = copy.deepcopy(dictEffectCustom.get("default", {}))
        for effect_name in effectReg.list():
            self.reset_effect_helpdoc(effect_name)
        file_path = config.dataDirRoot + "/" + hash_selection + "/customEffect.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictEffectCustom[hash_selection], f, ensure_ascii=False, indent=4)
        self.init_data_total()
        messagebox.showinfo("完成", "效果配置已恢复为默认值", parent=self.UIObject["root"])

    def import_effect_config(self):
        file_path = filedialog.askopenfilename(
            title="选择效果配置文件",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                import_data = json.load(f)
            if not isinstance(import_data, dict):
                raise ValueError("配置文件格式不正确，必须是一个JSON对象")
            if not messagebox.askyesno("确认导入", "确定要导入效果配置吗？", parent=self.UIObject["root"]):
                return
            hash_selection = self.UIData["hash_now"]
            dictEffectCustom[hash_selection] = import_data
            file_path = config.dataDirRoot + "/" + hash_selection + "/customEffect.json"
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(import_data, f, ensure_ascii=False, indent=4)
            self.init_data_total()
            messagebox.showinfo("完成", "效果配置导入成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导入失败: {exc}\n配置未更改", parent=self.UIObject["root"])

    def export_effect_config(self):
        file_path = filedialog.asksaveasfilename(
            title="保存效果配置文件",
            defaultextension=".json",
            initialfile="customEffect.json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            hash_selection = self.UIData["hash_now"]
            export_data = dictEffectCustom.get(hash_selection, {})
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("完成", "效果配置导出成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导出失败: {exc}", parent=self.UIObject["root"])

    def refresh_effect_config(self):
        if not messagebox.askyesno("确认刷新", "确定要从文件重新加载效果配置吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        file_path = config.dataDirRoot + "/" + hash_selection + "/customEffect.json"
        try:
            if os.path.exists(file_path):
                with open(file_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if not isinstance(loaded, dict):
                    raise ValueError("效果配置文件格式不正确")
                dictEffectCustom[hash_selection] = loaded
            else:
                dictEffectCustom[hash_selection] = copy.deepcopy(dictEffectCustom.get("default", {}))
            self.init_data_total()
            messagebox.showinfo("完成", "效果配置刷新成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"刷新失败: {exc}\n配置未更改", parent=self.UIObject["root"])

    # endregion

    # region BOT
    # 界面
    def init_frame_bot(self):
        """初始化BOT选项卡。"""
        self.UIObject["frame_bot_root"] = tkinter.Frame(self.UIObject["Notebook_root"])
        self.UIObject["frame_bot_root"].configure(relief=tkinter.FLAT)
        self.UIObject["frame_bot_root"].grid(
            row=1,
            column=0,
            sticky="nsew",
            rowspan=1,
            columnspan=1,
            padx=(0, 0),
            pady=(0, 0),
            ipadx=0,
            ipady=0,
        )
        self.UIObject["frame_bot_root"].grid_rowconfigure(0, weight=0)
        self.UIObject["frame_bot_root"].grid_rowconfigure(1, weight=1)
        self.UIObject["frame_bot_root"].grid_rowconfigure(2, weight=0)
        self.UIObject["frame_bot_root"].grid_columnconfigure(0, weight=1)
        self.UIObject["frame_bot_root"].grid_columnconfigure(1, weight=4)
        self.UIObject["frame_bot_root"].configure(bg=self.UIConfig["color_001"], borderwidth=0)

        self.UIObject["label_bot_note"] = tkinter.Label(
            self.UIObject["frame_bot_root"],
            text="BOT列表：点击BOT查看配置。",
            bg=self.UIConfig["color_001"],
            fg=self.UIConfig["color_004"],
            font=("等线", 12),
        )
        self.UIObject["label_bot_note"].grid(row=0, column=0, columnspan=2, sticky="nw", padx=15, pady=(10, 5))

        self.UIObject["tree_bot"] = ttk.Treeview(self.UIObject["frame_bot_root"])
        self.UIObject["tree_bot"]["show"] = "headings"
        self.UIObject["tree_bot"]["columns"] = ("NAME",)
        self.UIObject["tree_bot"].column("NAME", width=150, anchor="w")
        self.UIObject["tree_bot"].heading("NAME", text="BOT")
        self.UIObject["tree_bot"].grid(row=1, column=0, sticky="nsew", padx=15, pady=5)
        self.UIObject["tree_bot"].bind("<<TreeviewSelect>>", lambda x: self.tree_bot_select())

        self.UIObject["tree_bot_detail"] = ttk.Treeview(
            self.UIObject["frame_bot_root"],
            columns=("KEY", "NOTE", "VALUE"),
            show="headings",
        )
        self.UIObject["tree_bot_detail"].heading("KEY", text="条目")
        self.UIObject["tree_bot_detail"].heading("NOTE", text="说明")
        self.UIObject["tree_bot_detail"].heading("VALUE", text="内容")
        self.UIObject["tree_bot_detail"].column("KEY", width=160, anchor="w")
        self.UIObject["tree_bot_detail"].column("NOTE", width=180, anchor="w")
        self.UIObject["tree_bot_detail"].column("VALUE", width=280, anchor="w")
        self.UIObject["tree_bot_detail"].grid(row=1, column=1, sticky="nsew", padx=15, pady=5)

        self.UIObject["button_frame_bot"] = tkinter.Frame(self.UIObject["frame_bot_root"])
        self.UIObject["button_frame_bot"].configure(bg=self.UIConfig["color_001"])
        self.UIObject["button_frame_bot"].grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="nsew",
            padx=(15, 15),
            pady=(8, 0),
        )

        self._create_button(self.UIObject["button_frame_bot"], "button_reset_bot", "恢复默认BOT", self.reset_bot_default, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_bot"], "button_import_bot", "导入BOT配置", self.import_bot_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_bot"], "button_export_bot", "导出BOT配置", self.export_bot_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_bot"], "button_refresh_bot", "刷新BOT配置", self.refresh_bot_config, tkinter.LEFT)
        self._create_button(self.UIObject["button_frame_bot"], "button_edit_bot", "编辑", self.tree_bot_edit, tkinter.RIGHT)
        self._create_button(self.UIObject["button_frame_bot"], "button_reset_delete_bot", "恢复/删除", self.reset_selected_bot, tkinter.RIGHT)

    # 数据
    def reload_bot_tree(self):
        tree = self.UIObject["tree_bot"]
        selected = self._selected_tree_value(tree)
        for item in tree.get_children():
            tree.delete(item)
        for name in botReg.list():
            tree.insert("", "end", text=name, values=(name,))
        if selected is not None:
            for child in tree.get_children():
                if tree.item(child)["values"][0] == selected:
                    tree.selection_set(child)
                    tree.focus(child)
                    break
        self.tree_bot_select()

    def tree_bot_select(self):
        for child in self.UIObject["tree_bot_detail"].get_children():
            self.UIObject["tree_bot_detail"].delete(child)
        name = self._selected_tree_value(self.UIObject["tree_bot"])
        if not name:
            return
        bot_cls = botReg.get(name)
        custom = dictBotCustom.get(self.UIData["hash_now"], {}).get(name, {})
        field_configs = [
            ("allowed", "defBotAllowed"),
        ]
        for field_key, note_key in field_configs:
            note_text = dictDefsNote.get(note_key, "")
            if field_key == "allowed":
                value = str(int(custom.get("allowed", int(getattr(bot_cls, "allowed", True)))))
            self.UIObject["tree_bot_detail"].insert(
                "",
                "end",
                values=(note_key, note_text, flatten_text(value)),
                tags=(field_key,),
            )
        for key, value in custom.items():
            if key == "allowed":
                continue
            self.UIObject["tree_bot_detail"].insert(
                "",
                "end",
                values=(str(key), str(key), flatten_text(value)),
                tags=("custom", key),
            )

    # 编辑
    def tree_bot_edit(self):
        """编辑BOT详情条目。"""
        selection = self.UIObject["tree_bot_detail"].selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要编辑的条目", parent=self.UIObject["root"])
            return
        item = self.UIObject["tree_bot_detail"].item(selection[0])
        tags = item["tags"]
        if not tags:
            messagebox.showwarning("警告", "无法识别选中的条目", parent=self.UIObject["root"])
            return
        name = self._selected_tree_value(self.UIObject["tree_bot"])
        if not name:
            return
        bot_cls = botReg.get(name)
        custom = dictBotCustom.get(self.UIData["hash_now"], {}).get(name, {})

        if tags[0] == "allowed":
            ValueEditDialog(
                root_obj=self.UIObject["root"],
                root_class=self,
                title=f"修改是否允许 - {name}",
                note="是否允许",
                value=str(int(custom.get("allowed", int(getattr(bot_cls, "allowed", True))))),
                on_save=lambda new_value: self.save_bot_detail(name, "allowed", new_value),
            ).start()
        elif tags[0] == "custom":
            field_key = tags[1]
            TextEditDialog(
                root_obj=self.UIObject["root"],
                root_class=self,
                title=f"修改条目 - {field_key}",
                note=field_key,
                value=custom.get(field_key, ""),
                on_save=lambda new_value, key=field_key: self.save_bot_detail(name, key, new_value),
            ).start()

    def save_bot_detail(self, bot_name, field_key, new_value):
        """保存BOT详情条目。"""
        hash_selection = self.UIData["hash_now"]
        custom = dictBotCustom.setdefault(hash_selection, {}).setdefault(bot_name, {})
        if field_key == "allowed":
            if new_value not in (0, 1):
                messagebox.showerror("错误", "是否允许只能为0或1", parent=self.UIObject["root"])
                return
            custom["allowed"] = int(new_value)
        else:
            custom[field_key] = new_value
        file_path = config.dataDirRoot + "/" + hash_selection + "/customBot.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictBotCustom[hash_selection], f, ensure_ascii=False, indent=4)

    # 恢复/删除
    def reset_selected_bot(self):
        """恢复/删除按钮：选中条目恢复条目，仅选中BOT恢复整个BOT。"""
        root = self.UIObject["root"]
        if self.UIObject["tree_bot_detail"].selection():
            self.reset_bot_detail_config()
            return
        if self.UIObject["tree_bot"].selection():
            self.reset_bot_config()
            return
        messagebox.showwarning("警告", "请先选择要操作的BOT或条目", parent=root)

    def reset_bot_config(self):
        """恢复整个BOT为默认值。"""
        name = self._selected_tree_value(self.UIObject["tree_bot"])
        if not name:
            messagebox.showwarning("警告", "请先选择要操作的BOT", parent=self.UIObject["root"])
            return
        if not messagebox.askyesno("确认恢复", f"确定要恢复'{name}'BOT为默认值吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        dictBotCustom.setdefault(hash_selection, {}).pop(name, None)
        file_path = config.dataDirRoot + "/" + hash_selection + "/customBot.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictBotCustom[hash_selection], f, ensure_ascii=False, indent=4)
        self.init_data_total()

    def reset_bot_detail_config(self):
        """恢复BOT详情条目。"""
        name = self._selected_tree_value(self.UIObject["tree_bot"])
        if not name:
            messagebox.showwarning("警告", "请先选择要操作的BOT", parent=self.UIObject["root"])
            return
        detail_selection = self.UIObject["tree_bot_detail"].selection()
        if not detail_selection:
            messagebox.showwarning("警告", "请先选择要操作的条目", parent=self.UIObject["root"])
            return
        item = self.UIObject["tree_bot_detail"].item(detail_selection[0])
        tags = item["tags"]
        if not tags:
            return
        hash_selection = self.UIData["hash_now"]
        custom = dictBotCustom.setdefault(hash_selection, {}).setdefault(name, {})
        key = "allowed" if tags[0] == "allowed" else tags[1]
        if not messagebox.askyesno("确认恢复", f"确定要恢复'{key}'条目为默认值吗？", parent=self.UIObject["root"]):
            return
        custom.pop(key, None)
        file_path = config.dataDirRoot + "/" + hash_selection + "/customBot.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictBotCustom[hash_selection], f, ensure_ascii=False, indent=4)
        self.init_data_total()

    # 全部恢复 / 导入 / 导出 / 刷新
    def reset_bot_default(self):
        if not messagebox.askyesno("确认恢复", "确定要恢复当前账号的全部BOT配置吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        dictBotCustom[hash_selection] = copy.deepcopy(dictBotCustom.get("default", {}))
        file_path = config.dataDirRoot + "/" + hash_selection + "/customBot.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(dictBotCustom[hash_selection], f, ensure_ascii=False, indent=4)
        self.init_data_total()
        messagebox.showinfo("完成", "BOT配置已恢复为默认值", parent=self.UIObject["root"])

    def import_bot_config(self):
        file_path = filedialog.askopenfilename(
            title="选择BOT配置文件",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                import_data = json.load(f)
            if not isinstance(import_data, dict):
                raise ValueError("配置文件格式不正确，必须是一个JSON对象")
            if not messagebox.askyesno("确认导入", "确定要导入BOT配置吗？", parent=self.UIObject["root"]):
                return
            hash_selection = self.UIData["hash_now"]
            dictBotCustom[hash_selection] = import_data
            file_path = config.dataDirRoot + "/" + hash_selection + "/customBot.json"
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(import_data, f, ensure_ascii=False, indent=4)
            self.init_data_total()
            messagebox.showinfo("完成", "BOT配置导入成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导入失败: {exc}\n配置未更改", parent=self.UIObject["root"])

    def export_bot_config(self):
        file_path = filedialog.asksaveasfilename(
            title="保存BOT配置文件",
            defaultextension=".json",
            initialfile="customBot.json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")],
            parent=self.UIObject["root"],
        )
        if not file_path:
            return
        try:
            hash_selection = self.UIData["hash_now"]
            export_data = dictBotCustom.get(hash_selection, {})
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("完成", "BOT配置导出成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"导出失败: {exc}", parent=self.UIObject["root"])

    def refresh_bot_config(self):
        if not messagebox.askyesno("确认刷新", "确定要从文件重新加载BOT配置吗？", parent=self.UIObject["root"]):
            return
        hash_selection = self.UIData["hash_now"]
        file_path = config.dataDirRoot + "/" + hash_selection + "/customBot.json"
        try:
            if os.path.exists(file_path):
                with open(file_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if not isinstance(loaded, dict):
                    raise ValueError("BOT配置文件格式不正确")
                dictBotCustom[hash_selection] = loaded
            else:
                dictBotCustom[hash_selection] = copy.deepcopy(dictBotCustom.get("default", {}))
            self.init_data_total()
            messagebox.showinfo("完成", "BOT配置刷新成功", parent=self.UIObject["root"])
        except Exception as exc:
            messagebox.showerror("错误", f"刷新失败: {exc}\n配置未更改", parent=self.UIObject["root"])

    # endregion
