import tkinter as tk
from typing import TypeVar, cast, override

from pygui_simple.winbasic import Widget

T = TypeVar("T", bound=tk.Tk | tk.Toplevel)
class tkWM[T](Widget):
    def __init__(self, wm: T):
        super().__init__()
        self._tkwm: T = wm
        self._control = self._tkwm  # pyright: ignore[reportUnannotatedClassAttribute]

    @property
    @override
    def control(self):
        return cast(T, self._control)
