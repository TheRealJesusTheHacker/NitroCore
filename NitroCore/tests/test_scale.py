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
from source.gui import dialogs, scale, theme
from source.gui.fonts import FontEngine
from source.utils.config import Config

GUI = Path(__file__).resolve().parent.parent / "source" / "gui"

# (scale %, usable screen): common setups, plus 4K at 300% from the report.
# The first one fits GitHub's Windows runners.
SETUPS = [
    (100, (1024, 720)),
    (100, (1920, 1040)),
    (100, (1366, 728)),
    (125, (1920, 1032)),
    (150, (1920, 1020)),
    (150, (2560, 1380)),
    (200, (1920, 1120)),
    (150, (1080, 1840)),  # portrait
    (200, (1366, 700)),
    (200, (3840, 2064)),
    (250, (1920, 980)),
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
                    startup = "usable" in str(error) or "tcl_find" in str(error)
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


def _packed(widget):
    """Everything placed in a visible parent, whether or not it got any room."""
    # Through tk.Misc: ScrolledText answers with its outer frame's children.
    for child in [*tk.Misc.pack_slaves(widget), *tk.Misc.grid_slaves(widget)]:
        yield child
        if child.winfo_ismapped():
            yield from _packed(child)


def _squeezed(top, right):
    """Labels and buttons that got less room than their text needs, or none."""
    out = [
        f"{w} got no room"
        for w in _packed(top)
        if not w.winfo_ismapped() or w.winfo_height() <= 1
    ]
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
    app = open_app(100, (1024, 720))
    root = app.app_window.canvas
    assert root.resizable() == (True, True)
    app.tabbed_ui._on_profile_changed("cybersecurity")  # the longest Run All
    for label in app.tabbed_ui.stats_header._value_labels.values():
        label.configure(text="Ultimate Performance")
    low, high = root.minsize()[0], root.winfo_width()
    for width in [*range(high, low, -20), low, high]:
        root.geometry(f"{width}x{root.minsize()[1]}")
        root.update()
        content = app.main_panel.canvas
        right = content.winfo_rootx() + content.winfo_width()
        assert not _squeezed(content, right), width


def test_all_four_stat_cards_share_the_row(open_app):
    app = open_app(100, (1024, 720))
    cards = app.tabbed_ui.stats_header._cards
    widths = [card.winfo_width() for card in cards]
    assert len(widths) == 4 and max(widths) - min(widths) <= 1
    assert len({card.winfo_rooty() for card in cards}) == 1


def test_wheel_scrolls_the_page_and_adds_up_small_touchpad_steps(open_app):
    app = open_app(100, (1024, 720))
    app.app_window.canvas.geometry("900x420")
    app.app_window.canvas.update()
    view = app.main_panel._view
    target = app.tabbed_ui.run_all_btn.canvas
    target.event_generate("<MouseWheel>", delta=-120)
    after_notch = view.yview()[0]
    assert after_notch > 0
    for _ in range(6):
        target.event_generate("<MouseWheel>", delta=20)
    assert view.yview()[0] == 0


def test_pipboy_mode_opens_and_closes(open_app):
    app = open_app(100, (1024, 720))
    Config.PI_BOY_MODE = True
    app.draw_dashboard()
    app.app_window.canvas.update()
    content = app.main_panel.canvas
    assert content.cget("bg") == "#030803"
    assert not _squeezed(content, content.winfo_rootx() + content.winfo_width())
    app._exit_pipboy()
    app.app_window.canvas.update()
    assert app.main_panel.canvas.cget("bg") == theme.BG


def _inspect_dialogs(root, check):
    """Open each dialog, run check(dialog) on it, close it."""
    errors = []
    log = "New-Something : Access is denied. At line:1 char:1 " * 40
    calls = [
        lambda: dialogs.RestorePointDialog.ask(root),
        lambda: dialogs.ConfirmDialog.ask(root, message="Move these files? " * 12),
        lambda: dialogs.RestoreFailedDialog.ask(root, "System Restore is off. " * 6),
        lambda: dialogs.RestoreFailedDialog.ask(root, log),
        lambda: dialogs.PreviewReportDialog.show(root, ["Would change this"] * 60),
    ]
    for call in calls:

        def inspect():
            top = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
            try:
                top.update()
                check(top)
            except AssertionError as error:
                errors.append(str(error))
            finally:
                top.grab_release()
                top.destroy()

        root.after(50, inspect)
        call()
    assert not errors


@pytest.mark.parametrize("percent, screen", SETUPS)
def test_dialogs_show_their_buttons_and_stay_on_screen(open_app, percent, screen):
    app = open_app(percent, screen)
    root = app.app_window.canvas

    def check(top):
        assert top.grab_current() is top, "not modal"
        right = top.winfo_rootx() + top.winfo_width()
        cut = [
            item
            for item in _squeezed(top, right)
            # A very long message may be cut; its buttons may not.
            if "Access is denied" not in item
        ]
        assert not cut, cut
        assert 0 <= top.winfo_x() and right <= screen[0] + 1
        assert 0 <= top.winfo_y()
        assert top.winfo_rooty() + top.winfo_height() <= screen[1] + 1

    _inspect_dialogs(root, check)
    # Hanging over the bottom right corner of the screen.
    root.geometry(f"+{screen[0] - 200}+{screen[1] - 200}")
    root.update()
    _inspect_dialogs(root, check)


def test_dialog_from_a_minimized_window_lands_on_screen(open_app):
    screen = (1024, 720)
    app = open_app(100, screen)
    root = app.app_window.canvas

    def check(top):
        root.deiconify()
        root.update()
        assert 0 <= top.winfo_rootx() < screen[0], top.geometry()
        assert 0 <= top.winfo_rooty() < screen[1], top.geometry()

    root.iconify()
    root.update()
    assert root.state() == "iconic"
    _inspect_dialogs(root, check)
