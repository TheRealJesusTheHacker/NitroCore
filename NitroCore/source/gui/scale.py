"""Windows display scaling for the GUI.

Tk sizes fonts in points, so text already grows with the Windows scale
setting (125%, 150%, 300%...). Anything given in pixels does not: at 300%
the text was three times bigger inside a window that had not grown, and
most of the interface was cut off.

Layout numbers in this package are written for 100% scaling and go
through px() before they reach Tk. tests/test_scale.py enforces that.
"""

import ctypes
import tkinter as tk
from typing import Tuple

Area = Tuple[int, int, int, int]  # left, top, right, bottom

_factor = 1.0


def enable_dpi_awareness() -> None:
    """Draw at real pixels instead of letting Windows stretch (and blur) us.

    Has to run before the first window exists. System aware, not
    per-monitor: the layout is built once for the main screen's scale, so on
    a screen with a different scale Windows resizes the window instead of
    leaving it too big or too small.
    """
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()  # before Windows 8.1
        except Exception:
            pass  # not Windows


def init(root: tk.Misc) -> float:
    """Read the scale from Tk. Call once, before any widget is built."""
    global _factor
    _factor = max(1.0, root.winfo_fpixels("1i") / 96)
    return _factor


def px(value):
    """A 100%-scale pixel count (or a tuple of them) in real pixels."""
    if isinstance(value, tuple):
        return tuple(px(v) for v in value)
    return round(value * _factor)


def work_area(root: tk.Misc) -> Area:
    """The primary screen without the taskbar."""
    try:
        from ctypes import wintypes

        rect = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0):
            return rect.left, rect.top, rect.right, rect.bottom
    except (AttributeError, ImportError, OSError, ValueError):
        pass  # not Windows
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def fit(
    width: int, height: int, area: Area, frame: Tuple[int, int] = (0, 0)
) -> Tuple[int, int, int, int]:
    """Shrink a window to fit the area and centre it: (width, height, x, y).

    frame is what the title bar and borders add around the window.
    """
    left, top, right, bottom = area
    room_w, room_h = right - left - frame[0], bottom - top - frame[1]
    width, height = min(width, room_w), min(height, room_h)
    return width, height, left + (room_w - width) // 2, top + (room_h - height) // 2
