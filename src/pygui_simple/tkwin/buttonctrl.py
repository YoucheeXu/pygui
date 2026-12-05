import tkinter as tk
import xml.etree.ElementTree as et
from tkinter import ttk
from typing import Any, cast, override

from pygui_simple.tkwin.tkcontrol import tkControl
from pygui_simple.winbasic import (
    Widget,
    WidgetRegistry,
    WinBasic,
)


class ButtonCtrl(tkControl):
    def __init__(self, parent: Widget, text: str = "Button", **kwargs: Any):
        master = cast(tk.Misc, parent.control)
        tooltip = cast(str, kwargs.pop("tooltip", ""))

        ctrl = ttk.Button(master, text=text, **kwargs)
        super().__init__(ctrl, tooltip)

    @property
    @override
    def control(self):
        return cast(ttk.Button, self._control)

@WidgetRegistry.register("Button")
class tkButtonCtrl(ButtonCtrl):
    def __init__(self, parent: Widget, ctrl_cfg: et.Element, owner: WinBasic):
        attr_dict = ctrl_cfg.attrib
        options: dict[str, Any] = {}
        if "options" in attr_dict:
            options = eval(attr_dict["options"])
        text = attr_dict.get("text")
        assert text is not None

        tooltip = attr_dict.get("tooltip", "")
        super().__init__(parent, text=text, tooltip=tooltip)
        _ = super().configure(command=self._btn_clicked, **options)

        self._idctrl: str = ""
        if "id" in attr_dict:
            self._idctrl = attr_dict["id"]
        elif text:
            self._idctrl = text.replace(" ", "").replace(".", "_").replace("\n", "_")
        else:
            raise RuntimeError("No id")

    def _btn_clicked(self):
        assert self._owner is not None
        btn = self.control
        _ = self._owner.process_message(self._idctrl,
            mousepos=(btn.winfo_rootx(), btn.winfo_rooty()))
