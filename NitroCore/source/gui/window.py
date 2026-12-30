"""
Core Window manager script featuring native Windows high-DPI scaling presets.
Guarantees fluid window lifecycle handling and stutter-free spatial alignment.
"""

import os
import tkinter as tk
from typing import Callable

from source.gui import scale, theme
from source.utils.paths import resource_path


class Window:
    """
    High-performance root window lifecycle manager built for NitroCore.
    Enforces sharp high-DPI text scaling and smooth visual initialization pipelines.
    """

    def __init__(
        self,
        title: str = "NitroCore System Optimizer",
        width: int = 950,  # at 100% Windows scaling
        height: int = 650,  # at 100% Windows scaling
        resizable: bool = True,
        bg_color: str = theme.BG,  # Deep charcoal app backdrop (see theme.py)
    ):
        """Initialize high-DPI window structures and register hardware interface parameters."""
        scale.enable_dpi_awareness()
        self.root = tk.Tk()
        scale.init(self.root)
        self.root.title(title)
        self.root.config(bg=bg_color)
        self._apply_icon()

        # Hide the root frame instantly during geometry calculation to prevent corner flashing
        self.root.withdraw()

        # Configure sizing parameters
        self.width = width
        self.height = height
        self.root.resizable(resizable, resizable)

        # Application state tracking
        self.is_open = True
        self.on_close_callbacks = []

        # Bind the platform OS window dismissal event cleanly
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Center the canvas and transition to active rendering states flawlessly
        self._calculate_centered_geometry()

    def _apply_icon(self) -> None:
        icon_path = resource_path(os.path.join("assets", "icon.ico"))
        if os.path.isfile(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception:
                pass

    @property
    def canvas(self) -> tk.Tk:
        """Exposes the underlying root window handle for root component bindings."""
        return self.root

    def _calculate_centered_geometry(self) -> None:
        """Computes coordinate matrices silently off-screen to eliminate frame flashing."""
        self.root.update_idletasks()

        # Grow with the Windows scale setting, but never past the screen.
        # What no longer fits is reached by scrolling (see scroll.py).
        area = scale.work_area(self.root)
        frame = scale.px((16, 40))
        self.width, self.height, x, y = scale.fit(
            *scale.px((self.width, self.height)), area, frame
        )
        min_w, min_h, _, _ = scale.fit(*scale.px((900, 420)), area, frame)
        self.root.minsize(min(min_w, self.width), min(min_h, self.height))
        self.root.geometry(f"{self.width}x{self.height}+{x}+{y}")

        # Restore window tracking states now that alignment variables are safely updated
        self.root.deiconify()

    def _on_close(self) -> None:
        """Executes active cleanups before destroying C-level engine targets."""
        self.is_open = False
        for callback in self.on_close_callbacks:
            try:
                callback()
            except Exception as e:
                print(
                    f"[UI Lifecycle Warning] Window dismissal routine tracking failed: {e}"
                )
        self.root.destroy()

    def add_close_callback(self, callback: Callable[[], None]) -> None:
        """Registers a background cleanup task (like saving user config profiles) to run on app exit."""
        if callback not in self.on_close_callbacks:
            self.on_close_callbacks.append(callback)

    def show(self) -> None:
        """Hands thread execution focus over to the main single-threaded Tkinter loop engine."""
        if self.is_open:
            self.root.mainloop()

    def hide(self) -> None:
        """Hides the graphical context stack without dropping internal tracking states."""
        self.root.withdraw()

    def focus(self) -> None:
        """Lifts the primary context frame straight to the absolute foreground layout tier."""
        self.root.lift()
        self.root.focus_force()
