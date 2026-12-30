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


def gutter(column: int, columns: int, gap: int) -> Tuple[int, int]:
    """padx that puts gap between equal columns and keeps them equal.

    Padding only one side would make the first or last column wider.
    """
    return px((gap * column / columns, gap * (columns - 1 - column) / columns))


def frame_size() -> Tuple[int, int]:
    """What the title bar and borders add to a window's width and height."""
    try:
        metric = ctypes.windll.user32.GetSystemMetrics
        border = metric(92)  # padding; 32, 33 = resize border; 4 = title bar
        return 2 * (metric(32) + border), 2 * (metric(33) + border) + metric(4)
    except (AttributeError, OSError):
        return px((16, 40))  # not Windows


def work_area(window: tk.Misc) -> Area:
    """The screen the window is on, without the taskbar.

    For a minimized window that is the screen it will come back to.
    """
    try:
        from ctypes import wintypes

        class MonitorInfo(ctypes.Structure):
            _fields_ = [
                ("size", wintypes.DWORD),
                ("monitor", wintypes.RECT),
                ("work", wintypes.RECT),
                ("flags", wintypes.DWORD),
            ]

        user32 = ctypes.windll.user32
        user32.MonitorFromWindow.restype = ctypes.c_void_p
        info = MonitorInfo(size=ctypes.sizeof(MonitorInfo))
        # The outer frame: Tk's inner window is on no screen while minimized.
        frame = int(window.winfo_toplevel().wm_frame(), 16)
        monitor = user32.MonitorFromWindow(ctypes.c_void_p(frame), 2)
        if user32.GetMonitorInfoW(ctypes.c_void_p(monitor), ctypes.byref(info)):
            work = info.work
            return work.left, work.top, work.right, work.bottom
    except (AttributeError, ImportError, OSError, ValueError):
        pass  # not Windows
    return 0, 0, window.winfo_screenwidth(), window.winfo_screenheight()


def fit(
    width: int, height: int, area: Area, frame: Tuple[int, int] = (0, 0)
) -> Tuple[int, int, int, int]:
    """Shrink a window to fit the area and centre it: (width, height, x, y).

    frame is what the title bar and borders add (see frame_size).
    """
    left, top, right, bottom = area
    room_w, room_h = right - left - frame[0], bottom - top - frame[1]
    width, height = min(width, room_w), min(height, room_h)
    return width, height, left + (room_w - width) // 2, top + (room_h - height) // 2
