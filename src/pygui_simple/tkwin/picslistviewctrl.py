import os
import tkinter as tk
import xml.etree.ElementTree as et
from tkinter import ttk
from typing import Any, cast, override

from pygui_simple.tkwin.imagepanelctrl import ImagePanelCtrl
from pygui_simple.tkwin.labelframectrl import LabelFrameCtrl
from pygui_simple.tkwin.tkcontrol import tkControl
from pygui_simple.winbasic import (
    Widget,
    WidgetRegistry,
    WinBasic,
)


# TODO: Tip
class PicsListviewCtrl(tkControl):
    def __init__(self, parent: Widget,
            *, num_column: int, pic_size: int, app_path: str = "", **kwargs: Any):
        master = cast(tk.Misc, parent.control)
        ctrl = ttk.Frame(master, **kwargs)
        super().__init__(ctrl)

        self._app_path: str = app_path
        self._image_group: list[LabelFrameCtrl] = []
        self._image_panel_llist: list[list[ImagePanelCtrl]] = []
        self._num_column: int = num_column
        self._pic_size: int = pic_size
        self._grp_seld: int = 0
        self._idx_seld: int = 0
        self._idx_lstseld: list[int] = [0, 0]
        self._spacing: int = int(self._pic_size/10)
        self._groupidx: int = 0

        self._watch_select: bool = False
        self._kwargs: dict[str, object] = {}
        self._idmsg: str = ""

    @property
    @override
    def control(self):
        return cast(ttk.Frame, self._control)

    def add_imagegroup(self, title: str, image_file_list: list[str]):
        frame = LabelFrameCtrl(self, title)
        frame.level = self.level+1
        image_panel_list: list[ImagePanelCtrl] = []
        for i, image_file in enumerate(image_file_list):
            image_file = os.path.join(self._app_path, image_file)
            image_panel = ImagePanelCtrl(frame,
                image_file, "", width=self._pic_size, height=self._pic_size)
            image_panel.level = self.level + 2
            image_panel_ctrl = image_panel.control
            image_panel_ctrl.grid(row=i // self._num_column, column=i % self._num_column,
                padx=self._spacing, pady=self._spacing)
            _= image_panel_ctrl.bind("<Button-1>",
                lambda e, grp=self._groupidx, idx=i: self.select(grp, idx))
            image_panel_list.append(image_panel)
        self._image_panel_llist.append(image_panel_list)
        frame.control.pack()
        self._image_group.append(frame)
        self._groupidx += 1

    def select(self, grp:int, idx: int):
        self._idx_lstseld = [self._grp_seld, self._idx_seld]
        self._grp_seld = grp
        self._idx_seld = idx

        old_image_panle = self._image_panel_llist[self._idx_lstseld[0]][self._idx_lstseld[1]]
        _ = old_image_panle.configure(highlightthickness=0)
        image_panel = self._image_panel_llist[self._grp_seld][self._idx_seld]
        _ = image_panel.configure(highlightbackground="blue", highlightthickness=2)

        if self._watch_select:
            _ = self.owner.process_message(self._idmsg,
                id=self._idself, iid=(self._grp_seld, self._idx_seld), source=None, deliverer=None, **self._kwargs)

    def get_selected(self) -> tuple[int, int]:
        return self._grp_seld, self._idx_seld

    @override
    def watch_event(self, event: str, msg: str | None = None, **kwargs: object):
        if event == "Select":
            self._watch_select = True
            self._idmsg = msg if msg else self._idself
            self._kwargs = kwargs

    @override
    def destroy(self):
        # po(f"PicsListviewCtrl {self._idself} destroy")
        for group in self._image_panel_llist:
            for image in group:
                image.destroy()
        self._image_panel_llist.clear()
        for frm in self._image_group:
            frm.destroy()
        self._image_group.clear()
        self._tkctrl.destroy()
        self._grp_seld = 0
        self._idx_seld = 0
        super().destroy()


@WidgetRegistry.register("PicsListview")
class tkPicsListviewCtrl(PicsListviewCtrl):
    def __init__(self, parent: Widget, ctrl_cfg: et.Element, owner: WinBasic):
        attr_dict = ctrl_cfg.attrib
        options: dict[str, Any] = {}
        if "options" in attr_dict:
            options = eval(attr_dict["options"])

        super().__init__(parent, num_column=int(attr_dict["num_column"]),
            pic_size=int(attr_dict["pic_size"]), app_path=owner.path, **options)
