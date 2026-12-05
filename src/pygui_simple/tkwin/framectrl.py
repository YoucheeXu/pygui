import tkinter as tk
import xml.etree.ElementTree as et
from typing import Any, cast, override

from pygui_simple.tkwin.tkcontrol import tkControl
from pygui_simple.winbasic import (
    Widget,
    WidgetRegistry,
    WinBasic,
)


class FrameCtrl(tkControl):
    def __init__(self, parent: Widget, **kwargs: Any):
        master = cast(tk.Misc, parent.control)
        rowconfigure = cast(str, kwargs.pop("rowconfigure", ""))
        columnconfigure = cast(str, kwargs.pop("columnconfigure", ""))

        ctrl = tk.Frame(master, **kwargs)
        super().__init__(ctrl)

        if rowconfigure:
            lst = rowconfigure.strip('()').split(',')
            rowcfgs = tuple(int(x) for x in lst)
            for i, wgh in enumerate(rowcfgs):
                _ = ctrl.rowconfigure(i, weight=wgh)

        if columnconfigure:
            lst = columnconfigure.strip('()').split(',')
            colcfgs = tuple(int(x) for x in lst)
            for i, wgh in enumerate(colcfgs):
                _ = ctrl.columnconfigure(i, weight=wgh)

    @property
    @override
    def control(self):
        return cast(tk.Frame, self._control)

    @override
    def destroy(self):
        # po(f"FrameCtrl {self._idself} destroy")
        super().destroy()

# TODO: not finished
@WidgetRegistry.register("Frame")
@WidgetRegistry.register("Tab")
class tkFrameCtrl(FrameCtrl):
    def __init__(self, parent: Widget, ctrl_cfg: et.Element, owner: WinBasic):
        attr_dict = ctrl_cfg.attrib
        options: dict[str, Any] = {}
        if "options" in attr_dict:
            options = eval(attr_dict["options"])

        super().__init__( parent, **options)

    @override
    def destroy(self):
        # po(f"FrameCtrl {self._idself} destroy")
        super().destroy()
