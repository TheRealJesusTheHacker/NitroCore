"""The interface has to stay usable at every Windows scale setting.

Field report 2026-12-30: at 300% on a 4K screen the text was three times
bigger inside a window locked at 980x780 real pixels, so every tab and
the Run All button were cut off with no way to reach them.

The layout tests build the real window and are skipped where there is no
display (the Ubuntu CI job); the Windows CI job runs them.
"""

import re
import sys
import tkinter as tk
from pathlib import Path

import main
import pytest
from source.gui import dialogs, scale
from source.gui.fonts import FontEngine
from source.utils.config import Config

GUI = Path(__file__).resolve().parent.parent / "source" / "gui"

# (scale %, usable screen): common setups, plus 4K at 300% from the report.
SETUPS = [
    (100, (1920, 1040)),
    (100, (1366, 728)),
    (125, (1920, 1032)),
    (150, (1920, 1020)),
    (150, (2560, 1380)),
    (200, (1920, 1120)),
    (200, (3840, 2064)),
    (300, (3840, 2016)),
]


# ------------------------------------------------------------ plain numbers ---
def test_px_scales_numbers_and_tuples(monkeypatch):
    monkeypatch.setattr(scale, "_factor", 1.5)
    assert scale.px(10) == 15
    assert scale.px((0, 8)) == (0, 12)


def test_fit_centres_a_window_that_fits():
    assert scale.fit(800, 600, (0, 0, 1920, 1080)) == (800, 600, 560, 240)


def test_fit_never_exceeds_the_screen_and_counts_the_window_frame():
    # Taskbar on the left: the area does not start at 0.
    w, h, x, y = scale.fit(2940, 2340, (100, 0, 1920, 1080), frame=(16, 40))
    assert (w, h, x, y) == (1804, 1040, 100, 0)


def test_no_unscaled_pixels_in_the_gui():
    """A bare number handed to Tk stays small on a scaled screen."""
    bare = re.compile(
        r"\b(?:padx|pady|ipadx|ipady|wraplength|highlightthickness|thickness)"
        r"=\(?(?:[1-9]|0, *[1-9]|(?:0, *)?theme\.PAD)"
    )
    # These classes scale the sizes they are given themselves.
    scales_itself = re.compile(r"(?:theme\.Card|CustomButton|ScrollFrame)\($")
    found = []
    for path in [*sorted(GUI.glob("*.py")), Path(main.__file__)]:
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines):
            if not bare.search(line):
                continue
            indent = len(line) - len(line.lstrip())
            opener = next(
                above
                for above in reversed(lines[: number + 1])
                if len(above) - len(above.lstrip()) < indent
            )
            if not scales_itself.search(opener.rstrip()):
                found.append(f"{path.name}:{number + 1}: {line.strip()}")
    assert not found, "wrap these in px():\n" + "\n".join(found)


# -------------------------------------------------------------- real window ---
@pytest.fixture(scope="module")
def real_screen():
    scale.enable_dpi_awareness()
    try:
        root = tk.Tk()
    except tk.TclError:
        if sys.platform == "win32":
            raise  # Windows always has one: a failure here is a real failure
        pytest.skip("no display")
    size = root.winfo_screenwidth(), root.winfo_screenheight()
    root.destroy()
    return size


@pytest.fixture
def open_app(monkeypatch, real_screen):
    """open_app(percent, (width, height)) -> the real app on such a screen."""
    apps = []

    def build(percent, screen):
        real = real_screen
        if screen[0] > real[0] or screen[1] > real[1]:
            pytest.skip(f"needs a {screen[0]}x{screen[1]} screen, this one is {real}")

        real_init = tk.Tk.__init__

        def init(self, *args, **kwargs):
            for attempt in range(5):
                try:
                    real_init(self, *args, **kwargs)
                    break
                except tk.TclError as error:
                    # Tcl on Windows sometimes cannot read its own startup
                    # files when one process opens many windows in a row.
                    startup = "init.tcl" in str(error) or "tcl_find" in str(error)
                    if attempt == 4 or not startup:
                        raise
            self.tk.call("tk", "scaling", percent / 100 * 96 / 72)

        monkeypatch.setattr(tk.Tk, "__init__", init)
        monkeypatch.setattr(scale, "work_area", lambda root: (0, 0, *screen))
        monkeypatch.setattr(dialogs, "work_area", lambda root: (0, 0, *screen))
        monkeypatch.setattr(scale, "_factor", 1.0)
        # Fonts belong to one Tk root; the app only ever has one.
        monkeypatch.setattr(FontEngine, "_registry", {})
        monkeypatch.setattr(FontEngine, "_family", None)
        Config.DRY_RUN = True
        main._import_gui()
        app = main.NitroCoreApplication()
        app.build_window()
        app.app_window.canvas.update()
        apps.append(app)
        return app

    yield build
    for app in apps:
        app._on_shutdown()
        app.app_window.canvas.destroy()


def _widgets(widget):
    for child in widget.winfo_children():
        if child.winfo_ismapped() and not isinstance(child, tk.Toplevel):
            yield child
            yield from _widgets(child)


def _squeezed(top, right):
    """Labels and buttons that got less room than their text needs."""
    out = []
    for w in _widgets(top):
        text = w.cget("text") if isinstance(w, tk.Label) else ""
        if not text and not isinstance(w, tk.Canvas):
            continue
        too_small = (
            w.winfo_width() < w.winfo_reqwidth()
            or w.winfo_height() < w.winfo_reqheight()
        )
        if too_small or w.winfo_rootx() + w.winfo_width() > right:
            out.append(f"{w} {text!r}")
    return out


@pytest.mark.parametrize("percent, screen", SETUPS)
def test_everything_fits_or_scrolls(open_app, percent, screen):
    app = open_app(percent, screen)
    root, panel = app.app_window.canvas, app.main_panel
    assert root.winfo_width() <= screen[0]
    assert root.winfo_height() <= screen[1]

    for tab_id in app.tabbed_ui._tab_panels:
        app.tabbed_ui._show_tab(tab_id)
        root.update()
        content = panel.canvas
        right = content.winfo_rootx() + content.winfo_width()
        assert not _squeezed(content, right), tab_id
        assert content.winfo_height() >= content.winfo_reqheight(), tab_id
        assert panel.scrolls == (content.winfo_height() > panel._view.winfo_height())
        assert bool(panel._bar.winfo_ismapped()) == panel.scrolls, tab_id
        if panel.scrolls:
            panel._view.yview_moveto(1)
            root.update()
            assert panel._view.yview()[1] == 1.0
            bottom = content.winfo_rooty() + content.winfo_height()
            view = panel._view
            assert bottom <= view.winfo_rooty() + view.winfo_height() + 1


def test_window_can_be_resized_and_still_fits(open_app):
    app = open_app(100, (1366, 728))
    root = app.app_window.canvas
    assert root.resizable() == (True, True)
    root.geometry("{}x{}".format(*root.minsize()))
    root.update()
    content = app.main_panel.canvas
    assert app.main_panel.scrolls
    assert not _squeezed(content, content.winfo_rootx() + content.winfo_width())


def test_all_four_stat_cards_share_the_row(open_app):
    app = open_app(100, (1366, 728))
    labels = app.tabbed_ui.stats_header._value_labels.values()
    widths = [lbl.label.master.master.winfo_width() for lbl in labels]
    assert len(widths) == 4 and max(widths) - min(widths) <= 1


@pytest.mark.parametrize("percent, screen", SETUPS)
def test_dialogs_show_all_their_text_and_buttons(open_app, percent, screen):
    app = open_app(percent, screen)
    root = app.app_window.canvas
    problems = []

    def check():
        top = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
        top.update()
        right = top.winfo_rootx() + top.winfo_width()
        problems.extend(_squeezed(top, right))
        if top.winfo_height() > screen[1] or top.winfo_width() > screen[0]:
            problems.append("bigger than the screen")
        top.grab_release()
        top.destroy()

    for show in (
        lambda: dialogs.RestorePointDialog.ask(root),
        lambda: dialogs.ConfirmDialog.ask(root, message="Move these files? " * 12),
        lambda: dialogs.RestoreFailedDialog.ask(root, "System Restore is off. " * 6),
        lambda: dialogs.PreviewReportDialog.show(root, ["Would change this"] * 60),
    ):
        root.after(50, check)
        show()
    assert not problems
