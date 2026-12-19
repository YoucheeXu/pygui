# !/usr/bin/python3
# -*- coding: UTF-8 -*-
import tkinter as tk
from ast import literal_eval
from idlelib.tooltip import Hovertip
from typing import cast, override

from pygui_simple.winbasic import Control


class tkControl(Control):
    def __init__(self, tkctrl: tk.Widget, tooltip: str = ""):
        super().__init__()
        self._tkctrl: tk.Widget = tkctrl
        self._control = tkctrl  # pyright: ignore[reportUnannotatedClassAttribute]
        self._assemble_type: str = ""
        self._layout_info: tk._PackInfo | tk._PlaceInfo | None = None

        if tooltip:
            _ = Hovertip(tkctrl, tooltip, hover_delay=500)

    @property
    def visible(self):
        return self._tkctrl.winfo_viewable()

    @override
    def configure(self, **kwargs: object):
        self._tkctrl.configure(**kwargs)

    @override
    def __getitem__(self, item: str):
        # return getattr(self._tkctrl, item)
        return cast(object, self._tkctrl[item])

    @override
    def __setitem__(self, item: str, value: object):
        self._tkctrl.__setitem__(item, value)

    @override
    def disable(self, is_disbl: bool = True):
        if is_disbl:
            self._tkctrl.configure(state="disabled")
        else:
            self._tkctrl.configure(state="normal")

    def _get_layout_method(self, widget: tk.Widget):
        """ Determine the layout manager used by the widget (pack/grid/place)"""
        try:
            # Check if place layout is used
            if widget.tk.call("place", "info", widget):
                return "place"
        except tk.TclError as _:
            # print(f"{self._idself}._get_layout_method.place: {e}")
            pass
        try:
            # Check if pack layout is used
            if widget.tk.call("pack", "info", widget):
                return "pack"
        except tk.TclError as _:
            # print(f"{self._idself}._get_layout_method.pack: {e}")
            pass
        try:
            # Check if grid layout is used
            if widget.tk.call("grid", "info", widget):
                return "grid"
        except tk.TclError as _:
            # print(f"{self._idself}._get_layout_method.grid: {e}")
            pass

        raise ValueError("No layout manager is used")

    @override
    def hide(self, is_hide: bool = True):
        if not self._assemble_type:
            self._assemble_type = self._get_layout_method(self._tkctrl)
        match self._assemble_type:
            case "grid":
                if is_hide:
                    self._tkctrl.grid_remove()
                else:
                    self._tkctrl.grid()
            case "pack":
                if is_hide:
                    try:
                        self._layout_info = self._tkctrl.pack_info()
                        self._tkctrl.pack_forget()
                    except tk.TclError as _:
                        # print(f"{self.idself}.hide.pack: {e}")
                        pass
                else:
                    assert self._layout_info is not None
                    # assert isinstance(self._layout_info, tk._PackInfo)
                    self._tkctrl.pack(**self._layout_info)
            case "place":
                if is_hide:
                    try:
                        self._layout_info = self._tkctrl.place_info()
                        self._tkctrl.place_forget()
                    except tk.TclError as _:
                        # print(f"{self.idself}.hide.place: {e}")
                        pass
                else:
                    assert self._layout_info is not None
                    # assert isinstance(self._layout_info, tk._PlaceInfo)
                    self._tkctrl.place(**self._layout_info)
            case _:
                raise ValueError(f"unkown layout: {self._assemble_type}")
        # self._hidden = is_hide

    @override
    def assemble(self, attr_dict: dict[str, str], prefix: str = ""):
        widget = cast(tk.Widget, self.control)

        if "layout" in attr_dict:
            if attr_dict["layout"] == "pack":
                widget.pack(**(literal_eval(attr_dict["pack"])))
            elif attr_dict["layout"] == "grid":
                widget.grid(**(literal_eval(attr_dict["grid"])))
            elif attr_dict["layout"] == "place":
                widget.place(**(literal_eval(attr_dict["place"])))
            else:
                # self.debug_print(f"{prefix}, unknown layout of {attr_dict['layout']}")
                return
        else:
            # self._debug_print(f"{attr_dict['text']}: no assemble")
            return

        if "childOpt" in attr_dict:
            for child in widget.winfo_children():
                cast(tk.Widget, child).grid_configure(**(literal_eval(attr_dict["childOpt"])))

        # self.debug_print(f"{prefix}, layout: {attr_dict['layout']}")

    @override
    def watch_event(self, event: str, msg: str | None = None, **kwargs: object):
        idmsg = msg if msg else self._idself
        def handler(event: tk.Event):
            if self._owner:
                _ = self._owner.process_message(idmsg,
                        id=self._idself, event=event, **kwargs)
        _ = self._tkctrl.bind(event, handler)

    @override
    def destroy(self):
        self._tkctrl.destroy()
