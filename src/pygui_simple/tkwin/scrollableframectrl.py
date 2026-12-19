from __future__ import annotations

import platform
import tkinter as tk
import xml.etree.ElementTree as et
from collections import defaultdict
from collections.abc import Callable
from tkinter import ttk
from typing import Any, cast, override

from pygui_simple.tkwin.tkcontrol import tkControl
from pygui_simple.winbasic import (
    Widget,
    WidgetRegistry,
    WinBasic,
)

WheelHandler = Callable[[tk.Event], None]

# sequence -> list[(owner, region, callback)]
_scroll_registry: dict[str, list[tuple[tk.Frame, tk.Frame, WheelHandler]]] = defaultdict(list)
_scroll_root: tk.Misc | None = None   # 用于 owner 销毁后仍能卸载 dispatcher


def _is_inside(region: tk.Frame, event: tk.Event) -> bool:
    """ 鼠标是否落在 region 或其子孙控件上。"""
    try:
        w = region.winfo_containing(event.x_root, event.y_root)
    except (tk.TclError, KeyError):
        return False
    while w is not None:
        if w is region:
            return True
        try:
            w = w.master
        except AttributeError:
            return False
    return False

def _dispatch(sequence: str, event: tk.Event):
    for owner, region, callback in list(_scroll_registry.get(sequence, ())):
        # 1) owner 已被销毁 -> 跳过（不抛异常）
        try:
            if not owner.winfo_exists():
                continue
        except tk.TclError:
            continue
        # 2) 区域过滤：鼠标不在本控件内 -> 跳过（解决两窗口一起滚）
        if not _is_inside(region, event):
            continue
        try:
            callback(event)
        except tk.TclError as e:
            # 回调执行期间控件被销毁
            print("[DEBUG]   -> callback TclError:", e)

def register_scroll(sequence: str, callback: WheelHandler, owner: tk.Frame, region: tk.Frame | None = None):
    """ 注册一个滚轮回调。owner 用于判活，region 用于区域过滤（默认同 owner）。"""

    global _scroll_root
    if region is None:
        region = owner
    if _scroll_root is None:
        try:
            _scroll_root = cast(tk.Misc, owner.nametowidget("."))
        except tk.TclError:
            _scroll_root = owner

    entries = _scroll_registry[sequence]
    for o, _, cb in entries:
        if o is owner and cb is callback:
            return  # 已注册，去重
    if not entries:
        # 该序列第一次注册，装上唯一 dispatcher
        _ = owner.bind_all(
            sequence,
            lambda e, s=sequence: _dispatch(s, e),
            add=False,
        )
    entries.append((owner, region, callback))

def unregister_scroll(sequence: str, callback: WheelHandler, owner: tk.Frame):
    entries = _scroll_registry.get(sequence)
    if not entries:
        return
    for i, (o, _, cb) in enumerate(entries):
        if o is owner and cb is callback:
            del entries[i]
            break
    else:
        return
    if entries:
        return  # 还有别的实例在用，dispatcher 保留
    _ = _scroll_registry.pop(sequence, None)
    target = _scroll_root if _scroll_root is not None else owner
    try:
        if target.winfo_exists():
            target.unbind_all(sequence)
    except tk.TclError:
        pass


class ScrollableFrameCtrl(tkControl):
    """ 智能滚动容器
    """
    def __init__(self, parent: Widget, **kwargs: Any):
        master = cast(tk.Misc, parent.control)
        width = cast(int, kwargs.get("width", 0))
        height = cast(int, kwargs.get("height", 0))

        self._outter_frame: tk.Frame = tk.Frame(master, **kwargs)

        # 配置网格布局权重，确保框架能扩展
        _ = self._outter_frame.grid_rowconfigure(0, weight=1)
        _ = self._outter_frame.grid_columnconfigure(0, weight=1)

        self._os_type: str = platform.system()
        self._update_after_id: str | None = None

        # 创建画布
        self._canvas: tk.Canvas = tk.Canvas(self._outter_frame, width=width, height=height,
            highlightthickness=0, highlightbackground="#ccc", takefocus=True)
        self._canvas.grid(row=0, column=0, sticky="nsew")

        # 垂直滚动条
        self._vscrollbar: ttk.Scrollbar = ttk.Scrollbar(self._outter_frame, orient="vertical",
            command=self._canvas.yview)
        self._vscrollbar.grid(row=0, column=1, sticky="ns")
        _ = self._canvas.configure(yscrollcommand=self._vscrollbar.set)

        # 水平滚动条
        self._hscrollbar: ttk.Scrollbar = ttk.Scrollbar(self._outter_frame, orient="horizontal",
            command=self._canvas.xview)
        _ = self._hscrollbar.grid(row=1, column=0, sticky="ew")
        _ = self._canvas.configure(xscrollcommand=self._hscrollbar.set)

        # Create a frame inside the canvas which will be scrolled with it
        self._inner_frame: tk.Frame = tk.Frame(self._canvas)
        super().__init__(self._inner_frame)

        # self._outter_frame.bindtags((self._outter_frame, self._canvas, "Frame", "all"))
        # 调整bindtags，确保事件先传给自身，再传给画布
        # self._inner_frame.bindtags((self._inner_frame, self._canvas, "Frame", "all"))

        self._interior_id: int = self._canvas.create_window((0, 0),
            window=self._inner_frame, anchor="nw")

        # 绑定事件处理
        _ = self._inner_frame.bind('<Configure>', self._on_configure_inner)
        _ = self._canvas.bind('<Configure>', self._on_configure_canvas)
        _ = self._inner_frame.bind("<Map>", self._on_map_inner)

        # 鼠标滚轮支持
        self._scroll_bindings: list[tuple[str, WheelHandler]] = []   # [(seq, cb), ...]
        self._bind_scroll_events()

        # 初始更新
        self._outter_frame.update_idletasks()
        self._on_configure_inner(None)

    @property
    @override
    def control(self):
        return cast(tk.Frame, self._control)

    @override
    def watch_event(self, event: str, msg: str | None = None, **kwargs: object):
        event_list = event.split("-")
        ctrl_id = event_list[-1]
        match ctrl_id:
            case "canvas":
                ctrl = self._canvas
            case "inner_frame":
                ctrl = self._inner_frame
            case "outter_frame":
                ctrl =self._outter_frame
            case "vscrollbar":
                ctrl = self._vscrollbar
            case "hscrollbar":
                ctrl = self._hscrollbar
            case _:
                raise KeyError(f"Unkonw {ctrl_id}")

        event = event[: -(len(ctrl_id)+1)]
        idmsg = msg if msg else self._idself
        def handler(event: tk.Event):
            if self._owner:
                _ = self._owner.process_message(idmsg, id=self._idself, event=event, **kwargs)
        _ = ctrl.bind(event, handler)

    def _register_scroll(self, sequence: str, callback: WheelHandler):
        # 防止 _bind_scroll_events 被调用多次时重复注册
        if (sequence, callback) in self._scroll_bindings:
            return
        self._scroll_bindings.append((sequence, callback))
        register_scroll(
            sequence,
            callback,
            owner=self._outter_frame,   # 判活用
            region=self._inner_frame,               # 区域过滤：鼠标在本控件内才响应
        )

    def _bind_scroll_events(self):
        """ 为控件绑定所有必要的滚动事件"""
        if self._os_type == "Linux":
            vevents = ["<Button-4>",            # 上滚
                "<Button-5>"]                              # 下滚
            hevents = ["<Shift-Button-4>",      # 左滚
                "<Shift-Button-5>"]                        # 右滚
        else:
            vevents = ["<MouseWheel>"]          # 垂直滚动
            hevents = ["<Shift-MouseWheel>"]    # 水平滚动
            if self._os_type == "Darwin":
                hevents.append("<Command-MouseWheel>")

        # 为控件绑定滚动事件处理函数
        for event in vevents:
            # _ = self._inner_frame.bind_all(event, self._on_vmousewheel, add=True)
            self._register_scroll(event, self._on_vmousewheel)
        for event in hevents:
            # _ = self._inner_frame.bind_all(event, self._on_hmousewheel, add=True)
            self._register_scroll(event, self._on_hmousewheel)

    def update_layout(self) -> None:
        """ 公共方法：更新布局和滚动区域"""
        self._on_configure_inner(None)

    def _on_map_inner(self, event: tk.Event[tk.Frame]) -> None:
        """ 当内部控件被映射时强制更新布局"""
        self._outter_frame.update_idletasks()
        self._on_configure_inner(event)

    def _on_configure_inner(self, _0: tk.Event[tk.Frame] | None):
        """ 内容变化时更新滚动区域"""

        self._outter_frame.update_idletasks()

        # Update the scrollbars to match the size of the inner frame
        width = self._inner_frame.winfo_reqwidth()
        height = self._inner_frame.winfo_reqheight()
        _ = self._canvas.config(scrollregion=(0, 0, width, height))

        # 垂直滚动条显示逻辑
        canvas_height = self._canvas.winfo_height()
        if height > canvas_height + 5:
            _ = self._vscrollbar.grid()
        else:
            self._vscrollbar.grid_remove()

        # 水平滚动条显示逻辑
        canvas_width = self._canvas.winfo_width()
        if width > canvas_width + 5:
            _ = self._hscrollbar.grid()
        else:
            self._hscrollbar.grid_remove()

    def _on_configure_canvas(self, _0: tk.Event[tk.Canvas]):
        """ 画布大小变化时调整"""
        if self._inner_frame.winfo_reqwidth() != self._canvas.winfo_width():
            # Update the inner frame's width to fill the canvas
            _ = self._canvas.itemconfigure(self._interior_id, width=self._canvas.winfo_width())
        if self._update_after_id is not None:
            self._outter_frame.after_cancel(self._update_after_id)

        self._update_after_id = self._outter_frame.after(30, self._on_configure_inner, None)

    def _on_vmousewheel(self, event: tk.Event[tk.Misc]):
        """ 垂直滚动处理"""
        # if not self._vscrollbar.winfo_exists():
        #     return

        if not self._vscrollbar.winfo_viewable():
            return

        delta = event.delta if hasattr(event, 'delta') else -1 if event.num == 4 else 1
        scroll_units = -int(delta / 120)
        self._canvas.focus_set()
        self._canvas.yview_scroll(scroll_units, "units")

    def _on_hmousewheel(self, event: tk.Event[tk.Misc]):
        """ 水平滚动处理"""
        # if not self._hscrollbar.winfo_exists():
        #     return

        if not self._hscrollbar.winfo_viewable():
            return

        _ = event.widget.focus_set()

        delta = event.delta if hasattr(event, 'delta') else -1 if event.num == 4 else 1
        scroll_units = -int(delta / 120)
        _ = self._canvas.xview_scroll(scroll_units, "units")

    @override
    def assemble(self, attr_dict: dict[str, str], prefix: str = ""):
        ctrl = self._control
        self._control = self._outter_frame  # pyright: ignore[reportUnannotatedClassAttribute]
        super().assemble(attr_dict, prefix)
        self._control = ctrl

    @override
    def destroy(self):
        # po(f"ScrollableFrame {self._idself} destroy")

        # for event in self._events:
        #     self._inner_frame.unbind_all(event)
        for sequence, callback in self._scroll_bindings:
            unregister_scroll(sequence, callback, owner=self._inner_frame)

        self._inner_frame.destroy()
        self._vscrollbar.destroy()
        self._hscrollbar.destroy()
        self._canvas.destroy()
        super().destroy()


@WidgetRegistry.register("ScrollableFrame")
class tkScrollableFrameCtrl(ScrollableFrameCtrl):
    def __init__(self, parent: Widget, ctrl_cfg: et.Element, owner: WinBasic):
        attr_dict = ctrl_cfg.attrib
        width = int(attr_dict["Width"])
        height = int(attr_dict["Height"])
        options: dict[str, Any] = {}
        if "options" in attr_dict:
            options = eval(attr_dict["options"])

        super().__init__(parent, width=width, height=height, **options)
