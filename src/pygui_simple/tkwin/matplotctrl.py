# !/usr/bin/python3
# -*- coding: UTF-8 -*-
import tkinter as tk
import xml.etree.ElementTree as et
from ast import literal_eval
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, cast, override

import matplotlib.pyplot as plt
import numpy as np
import numpy.typing as npt
from matplotlib import backend_bases
from matplotlib.axes._axes import Axes
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.container import Container
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from pygui_simple.tkwin.tkcontrol import tkControl
from pygui_simple.winbasic import Widget, WidgetRegistry, WinBasic

font = {'family' : 'SimHei',
        'weight' : 'bold',
        'size'   : '16'}
plt.rc('font', **font)               # 步骤一（设置字体的更多属性）
plt.rc('axes', unicode_minus=False)  # 步骤二（解决坐标轴负数的负号显示问题）

@dataclass
class LineData:
    style_dict: dict[str, object] = field(default_factory=dict)
    typ: str = "line"
    visible: bool = True
    line: Line2D | Container | None = None
    _ydata: npt.NDArray[np.float64] = field(init=False, repr=False)

    def __init__(
        self,
        ydata: npt.ArrayLike,                             # 外部传 ArrayLike
        style_dict: dict[str, object] | None = None,
        typ: str = "line",
        visible: bool = True,
        line: Line2D | Container | None = None,
    ) -> None:
        self._ydata = np.asarray(ydata, dtype=np.float64)   # 内部归一化
        self.style_dict = {} if style_dict is None else style_dict
        self.typ = typ
        self.visible = visible
        self.line = line

    @property
    def ydata(self) -> npt.NDArray[np.float64]:
        return self._ydata

    @ydata.setter
    def ydata(self, value: npt.ArrayLike) -> None:  # pyright: ignore[reportPropertyTypeMismatch]
        self._ydata = np.asarray(value, dtype=np.float64)   # 任何赋值都归一化

Event_Callback = Callable[[backend_bases.Event], object]

class MatPlotCtrl(tkControl):
    def __init__(
        self,
        parent: Widget,
        title: str = "",
        xlabel: str = "",
        ylabel: str = "",
        size: tuple[float, float] = (640, 480),
    ):
        master = cast(tk.Misc, parent.control)
        self._dpi: float = 80
        self._xdata: npt.NDArray[np.float64] = np.array([], dtype=float)
        self._linedata_list: list[LineData] = []

        self._xmin: float = float("inf")
        self._xmax: float = float("-inf")
        self._ymin: float = float("inf")
        self._ymax: float = float("-inf")

        self._size: tuple[float, float] = cast(tuple[float, float], tuple(item / self._dpi for item in size))
        # print(f"size = {self._size}")

        self._title: str = title
        self._xlabel: str = xlabel
        self._ylabel: str = ylabel

        self._fig: Figure = Figure(figsize=self._size, dpi=self._dpi)
        self._canvas: FigureCanvasTkAgg = FigureCanvasTkAgg(self._fig, master)
        super().__init__(self._canvas.get_tk_widget())
        self._ax: Axes = self._fig.add_subplot()
        self._fig.subplots_adjust(bottom=0.25)
        self._create()

    @property
    @override
    def control(self):
        return cast(tk.Canvas, self._control)

    def _create(self):
        _ = self._ax.set_title(self._title)
        _ = self._ax.set_xlabel(self._xlabel)
        _ = self._ax.set_ylabel(self._ylabel)
        self._ax.grid()
        # self._ax.legend(loc='upper right')
        self._ax.autoscale()

    @property
    def xdata(self):
        return self._xdata

    @xdata.setter
    def xdata(self, xdata: npt.ArrayLike):  # pyright: ignore[reportPropertyTypeMismatch]
        self._xdata = np.asarray(xdata, dtype=np.float64)

    @property
    def ax(self):
        return self._ax

    @property
    def canvas(self):
        return self._canvas

    def add_tooltip(self, x: float,
                        y: float,
                        s: str,
                        fontdict: dict[str, Any] | None = None,
                        **kwargs: Any):
        return self._ax.text(x, y, s, fontdict, **kwargs)

    def event_callback(self, s: str, func: Event_Callback):
        _ = self._fig.canvas.mpl_connect(s, func)

    def _bar(self, xdata: npt.ArrayLike, ydata: npt.ArrayLike, **style_dict: Any):
        bar = self._ax.bar(xdata, ydata, **style_dict)
        # if isinstance(bar, list):
        #     return bar[0]
        # else:
        #     return bar

        return bar

    def _plot(self, xdata: npt.ArrayLike, ydata: npt.ArrayLike, **style_dict: Any):
        line = self._ax.plot(xdata, ydata, **style_dict)
        if isinstance(line, list):
            return line[0]
        else:
            return line

    def _draw(self, xdata: npt.ArrayLike, ydata: npt.ArrayLike, typ: str, **style_dict: Any):
        match typ:
            case "line":
                line = self._plot(self._xdata, ydata, **style_dict)
            case "bar":
                line = self._bar(self._xdata, ydata, **style_dict)
            case _:
                raise ValueError(f"don't support type: {typ}")
        return line

    def add_line(self, line_data: LineData):
        ydata = line_data.ydata
        if line_data.visible:
            line_data.line = self._draw(self._xdata, ydata, line_data.typ,
                **line_data.style_dict)

        self._linedata_list.append(line_data)

        return len(self._linedata_list) - 1

    def update_ydata(self, idx: int, ydata: npt.ArrayLike):
        self._linedata_list[idx].ydata = ydata
        if self._linedata_list[idx].visible:
            cast(Line2D, self._linedata_list[idx].line).set_ydata(ydata)

    def show_line(self, idx: int, is_show: bool):
        line_data = self._linedata_list[idx]
        line_data.visible = is_show
        line = line_data.line
        # pv(line)
        if is_show:
            if not line:
                line_data.line = self._draw(
                    self._xdata, line_data.ydata, line_data.typ,
                    **line_data.style_dict
                )
        else:
            if line_data.line is not None:
                line_data.line.remove()
                del line_data.line
                line_data.line = None

    def _recalculate_axes_scale(self):
        self._ymin = float("inf")
        self._ymax = float("-inf")

        for line in self._linedata_list:
            if line.visible:
                ydata = line.ydata
                ymin = float(np.min(ydata))
                ymax = float(np.max(ydata))

                self._ymin = min(self._ymin, ymin)
                self._ymax = max(self._ymax, ymax)

        self._ymin = min(0, self._ymin)
        _ = self._ax.set_ylim(self._ymin * 1.05, self._ymax * 1.1)

        self._xmin = float("inf")
        self._xmax = float("-inf")

        xmin = float(np.min(self._xdata))
        xmax = float(np.max(self._xdata))

        self._xmin = min(self._xmin, xmin)
        self._xmax = max(self._xmax, xmax)

        self._xmin = -0.15 if self._xmin == 0 else self._xmin
        _ = self._ax.set_xlim(self._xmin * 1.05, self._xmax * 1.05)

    def clear_canvas(self):
        """_summary_
            it will remove grid line, do we need to preserve it?
        """
        self._ax.cla()  # plt.cla()
        # fig.clf()   # plt.clf()
        self._create()
        self._linedata_list.clear()

    def draw(self):
        self._recalculate_axes_scale()
        _, labels = self._ax.get_legend_handles_labels()
        if len(labels) >= 1:
            _ = self._ax.legend(loc="upper right")
        self._canvas.draw()


class Plot:
    def __init__(self, title: str = "", num_row: int = 1, num_col: int = 1, **plot_dict: Any):
        self._title: str = title
        fig, axs = plt.subplots(num_row, num_col, **plot_dict)
        self._fig: Figure = fig
        self._axes: list[Axes] = []

        if isinstance(axs, np.ndarray):
            self._axes: list[Axes] = list(axs.flat)
        else:
            self._axes = [axs]
        self._i: int = -1

    def add_subplot(self, title: str, xlabel: str = "",
            ylabel: str = "", plot_num: int | None = None):
        if plot_num is not None:
            self._i = plot_num
        else:
            self._i += 1
        ax = self._axes[self._i]

        _ = ax.set_xlabel(xlabel)
        _ = ax.set_ylabel(ylabel)
        _ = ax.set_title(title)

        return ax

    def set_axes(self, plot_num: int = 0, **axes_dict: object):
        ax = self._axes[plot_num]
        _ = ax.set(**axes_dict)
        return ax

    def add_line(self, ax: Axes, xdata: npt.ArrayLike, ydata: npt.ArrayLike, typ: str = "line",
            **style_dict: Any):
        match typ:
            case "line":
                _, = ax.plot(xdata, ydata, **style_dict)
            case "bar":
                _, = ax.bar(xdata, ydata, **style_dict)
            case _:
                raise ValueError(f"don't support type: {typ}")

    def draw(self):
        # plt.suptitle(self._title)
        plt.subplots_adjust(hspace=0.5, wspace=0.5)

        for ax in self._axes:
            # pv(ax.get_legend())
            _, labels = ax.get_legend_handles_labels()
            if len(labels) >= 1:
                _ = ax.legend(loc="upper right")
        plt.show()

@WidgetRegistry.register("MatPlot")
class tkMatPlotCtrl(MatPlotCtrl):
    def __init__(self, parent: Widget, ctrl_cfg: et.Element, owner: WinBasic):
        attr_dict = ctrl_cfg.attrib
        # options: dict[str, Any] = {}
        # if "options" in attr_dict:
        #     options = eval(attr_dict["options"])
        text: str | None = attr_dict.get("text")
        assert text is not None

        if "size" in attr_dict:
            size = cast(tuple[float, float], literal_eval(attr_dict["size"]))
        else:
            size = (640, 480)

        super().__init__(parent, text, attr_dict["xLabel"],
                attr_dict["yLabel"], size)
