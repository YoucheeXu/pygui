import tkinter as tk
import xml.etree.ElementTree as et
from typing import Any, cast, override

from pygui_simple.tkwin.tkcontrol import tkControl
from pygui_simple.winbasic import (
    Widget,
    WidgetRegistry,
    WinBasic,
)


@WidgetRegistry.register("Listbox")
class ListboxCtrl(tkControl):
    def __init__(self, parent: Widget, ctrl_cfg: et.Element, owner: WinBasic):
        master = cast(tk.Misc, parent.control)
        attr_dict = ctrl_cfg.attrib
        options: dict[str, Any] = {}
        if "options" in attr_dict:
            options = eval(attr_dict["options"])

        ctrl = tk.Listbox(master, **options)
        tooltip = attr_dict.get("tooltip", "")
        super().__init__(ctrl, tooltip)

    @property
    @override
    def control(self):
        return cast(tk.Listbox, self._control)

    def insert(self, index: str | int, *elements: str | float):
        self.control.insert(index, *elements)
        # self.scroll_to_bottom_if_needed()

    def scroll_to_bottom_if_needed(self):
        ctrl  = self.control
        # 获取滚动条位置
        scrollbar_position = ctrl.yview()[1]
        # 检查滚动条是否在最底部
        if scrollbar_position != 1.0:
            # 在最底部时，执行自动滚动
            ctrl.see(tk.END)
