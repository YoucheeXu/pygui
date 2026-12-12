import os
import tkinter as tk
import xml.etree.ElementTree as et
from typing import Any, cast, override

from PIL import Image, ImageTk

from pygui_simple.tkwin.tkcontrol import tkControl
from pygui_simple.winbasic import (
    Widget,
    WidgetRegistry,
    WinBasic,
)


class ImagePanelCtrl(tkControl):
    def __init__(self, parent: Widget, imagefile: str = "", tooltip: str = "", **kwargs: Any):
        master = cast(tk.Misc, parent.control)

        ctrl = tk.Label(master)
        super().__init__(ctrl, tooltip)

        self._image: ImageTk.PhotoImage | None = None
        if imagefile:
            width = cast(int, kwargs.get("width", 0))
            height = cast(int, kwargs.get("height", 0))
            image = self._read_image(imagefile, width, height)
            _ = ctrl.configure(text="", image=image, anchor=tk.CENTER, **kwargs)
            self._image = image
        else:
            _ = ctrl.configure(text="", anchor=tk.CENTER, **kwargs)

    @property
    @override
    def control(self):
        return cast(tk.Label, self._control)

    def _read_image(self, imagepath: str, w: int, h: int):
        img_raw  = Image.open(imagepath).convert("RGBA")
        if w:
            img_raw = img_raw.resize((w, h))
        return ImageTk.PhotoImage(img_raw)

    def display_image(self, image: ImageTk.PhotoImage):
        _ = self.control.configure(image=image)
        self._image = image


@WidgetRegistry.register("ImagePanel")
class tkImagePanelCtrl(ImagePanelCtrl):
    def __init__(self, parent: Widget, ctrl_cfg: et.Element, owner: WinBasic):

        attr_dict = ctrl_cfg.attrib
        options: dict[str, Any] = {}
        if "options" in attr_dict:
            options = eval(attr_dict["options"])

        tooltip = attr_dict.pop("tooltip", "")
        imagefile = ""
        if image := attr_dict.get("image"):
            imagefile = os.path.join(owner.path, image)

        super().__init__(parent, imagefile, tooltip, **options)
