"""A panel that scrolls when its content is taller than the window."""

import tkinter as tk
import tkinter.ttk as ttk

from source.gui import theme
from source.gui.scale import px


class ScrollFrame:
    """Drop-in for CustomFrame: children go in ``.canvas``.

    The content is stretched to the visible height when it is shorter, so
    expand=True children still fill the window, and scrolls when taller.
    """

    def __init__(
        self, parent: tk.Widget, bg_color: str = theme.BG, padx: int = 0, pady: int = 0
    ):
        self.widget = tk.Frame(parent, bg=bg_color)
        self.widget.grid_rowconfigure(0, weight=1)
        self.widget.grid_columnconfigure(0, weight=1)
        # The bar's column is always reserved. If the content got wider when
        # the bar hid, its text would re-wrap and the bar could flicker.
        bar_width = px(14)
        self.widget.grid_columnconfigure(1, minsize=bar_width)

        self._view = tk.Canvas(
            self.widget, bg=bg_color, highlightthickness=0, bd=0, width=1, height=1
        )
        self._view.configure(yscrollincrement=px(20))
        self._view.grid(row=0, column=0, sticky="nsew")

        style = ttk.Style(self.widget)
        style.theme_use("clam")
        style.configure(
            "Nitro.Vertical.TScrollbar",
            background=theme.DISABLED_FG,
            troughcolor=theme.BG_SUNKEN,
            bordercolor=theme.BG_SUNKEN,
            darkcolor=theme.DISABLED_FG,
            lightcolor=theme.DISABLED_FG,
            arrowcolor=theme.BG,
            arrowsize=bar_width,
            gripcount=0,
        )
        style.map("Nitro.Vertical.TScrollbar", background=[("active", theme.MUTED)])
        self._bar = ttk.Scrollbar(
            self.widget,
            orient="vertical",
            style="Nitro.Vertical.TScrollbar",
            command=self._view.yview,
        )
        self._view.configure(yscrollcommand=self._bar.set)

        self._holder = tk.Frame(self._view, bg=bg_color)
        self._holder.grid_rowconfigure(0, weight=1)
        self._holder.grid_columnconfigure(0, weight=1)
        self._item = self._view.create_window(0, 0, anchor="nw", window=self._holder)
        self._inner = tk.Frame(self._holder, bg=bg_color, padx=px(padx), pady=px(pady))
        self._inner.grid(row=0, column=0, sticky="nsew")

        self._wheel = 0
        self._view.bind("<Configure>", self._on_view_resized)
        self._holder.bind("<Configure>", self._on_content_resized)
        self.widget.winfo_toplevel().bind("<MouseWheel>", self._on_wheel, add="+")

    @property
    def canvas(self) -> tk.Frame:
        return self._inner

    @property
    def scrolls(self) -> bool:
        """True when part of the content is out of view."""
        return self._holder.winfo_reqheight() > self._view.winfo_height() > 1

    def pack(self, **kwargs) -> None:
        self.widget.pack(**kwargs)

    def set_background(self, color: str) -> None:
        for part in (self.widget, self._view, self._holder, self._inner):
            part.configure(bg=color)

    def _on_view_resized(self, event: tk.Event) -> None:
        self._view.itemconfigure(self._item, width=event.width)
        self._holder.grid_rowconfigure(0, minsize=event.height)
        self._on_content_resized()

    def _on_content_resized(self, _event=None) -> None:
        self._view.configure(
            scrollregion=(0, 0, 1, max(1, self._holder.winfo_reqheight()))
        )
        if self.scrolls:
            self._bar.grid(row=0, column=1, sticky="ns")
        else:
            self._bar.grid_remove()
            self._view.yview_moveto(0)

    def _on_wheel(self, event: tk.Event) -> None:
        over = event.widget
        # Scrollbars, and a log with more lines than it shows, scroll themselves.
        if isinstance(over, tk.Scrollbar) or (
            isinstance(over, tk.Text) and over.yview() != (0.0, 1.0)
        ):
            return
        if self.scrolls:
            # Touchpads send many small steps: save them up until they count.
            self._wheel += event.delta
            steps = int(self._wheel / 40)
            self._wheel -= steps * 40
            self._view.yview_scroll(-steps, "units")
