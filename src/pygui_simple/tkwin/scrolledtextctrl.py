import tkinter as tk
import xml.etree.ElementTree as et
from _tkinter import Tcl_Obj
from tkinter import scrolledtext
from typing import cast, override

from pygui_simple.tkwin.tkcontrol import tkControl
from pygui_simple.winbasic import (
    Widget,
    WidgetRegistry,
    WinBasic,
)


class ScrolledTextCtrl(tkControl):
    def __init__(self, parent: Widget, **kwargs: object):
        master = cast(tk.Misc, parent.control)
        tooltip = cast(str, kwargs.pop("tooltip", ""))

        ctrl = scrolledtext.ScrolledText(master, **kwargs)
        super().__init__(ctrl, tooltip)

    @property
    @override
    def control(self):
        return cast(scrolledtext.ScrolledText, self._control)

    def insert(self, index: str| float | Tcl_Obj | tk.Widget, chars: str, *args: str | list[str] | tuple[str,...]):
        self.control.insert(index, chars, *args)


@WidgetRegistry.register("ScrolledText")
class tkScrolledTextCtrl(ScrolledTextCtrl):
    def __init__(self, parent: Widget, ctrl_cfg: et.Element, owner: WinBasic):
        attr_dict = ctrl_cfg.attrib
        options: dict[str, object] = {}
        if "options" in attr_dict:
            options = cast(dict[str, object], eval(attr_dict["options"]))
        tooltip = attr_dict.get("tooltip", "")

        super().__init__(parent, tooltip=tooltip, **options)
