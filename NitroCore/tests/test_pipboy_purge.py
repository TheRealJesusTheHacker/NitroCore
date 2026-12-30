"""The Pip-Boy purge button must come back to life after a run.

The purge itself is never executed here: AsyncWorker is replaced with a fake
that only reports completion. The button is the real CustomButton on a fake
canvas, so no window (and no display) is needed.
"""

from types import SimpleNamespace

import pytest

pytest.importorskip("tkinter")

import main  # noqa: E402
from source.gui import button as button_module  # noqa: E402
from source.modules.async_worker import AsyncWorker  # noqa: E402


class _FakeCanvas:
    """The few tk.Canvas methods CustomButton and _pipboy_run rely on."""

    def __init__(self, *_args, **_kwargs):
        self.exists = True

    def destroy(self):
        self.exists = False

    def winfo_exists(self):
        return int(self.exists)

    def winfo_width(self):
        return 1  # not laid out yet: CustomButton skips drawing

    winfo_height = winfo_width

    def cget(self, _option):
        return "#000000"

    def bind(self, *_args):
        pass

    def configure(self, **_kwargs):
        if not self.exists:
            raise main.tk.TclError("invalid command name")

    def after(self, _delay_ms, callback):
        callback()


class _FakeFont:
    def __init__(self, **_kwargs):
        pass

    def metrics(self, _name):
        return 10

    def measure(self, _text):
        return 10


@pytest.fixture()
def app(monkeypatch):
    main._import_gui()
    monkeypatch.setattr(button_module, "tk", SimpleNamespace(Canvas=_FakeCanvas))
    monkeypatch.setattr(button_module, "tkfont", SimpleNamespace(Font=_FakeFont))
    root = _FakeCanvas()
    application = main.NitroCoreApplication()
    application.app_window = SimpleNamespace(canvas=root)
    application._purge_btn = main.CustomButton(
        root, text="purge", command=lambda: None, font=("Arial", 10)
    )
    return application


def _fake_worker(monkeypatch, before_complete):
    def run_task(_task, on_complete):
        before_complete()
        on_complete(None)

    monkeypatch.setattr(AsyncWorker, "run_task", staticmethod(run_task))


def test_purge_button_is_enabled_again_after_a_run(app, monkeypatch):
    disabled_during_run = []
    _fake_worker(
        monkeypatch,
        lambda: disabled_during_run.append(app._purge_btn.is_disabled),
    )

    app._pipboy_run()

    assert disabled_during_run == [True]
    assert app._purge_btn.is_disabled is False
    assert app._pipboy_busy is False


def test_run_finishing_after_the_button_is_gone_is_harmless(app, monkeypatch):
    # Leaving Pip-Boy mode mid-run destroys the button.
    _fake_worker(monkeypatch, app._purge_btn.canvas.destroy)

    app._pipboy_run()

    assert app._purge_btn.is_disabled is True
    assert app._pipboy_busy is False
