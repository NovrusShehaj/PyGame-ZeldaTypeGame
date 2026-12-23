"""The command-line entry point: flags, crash handling and the frozen app seam."""

import sys

import pytest

from game import __main__ as entry


class _FakeApp:
    """Stands in for ``App`` so the tests never open a window or run a loop."""

    instances: list["_FakeApp"] = []

    def __init__(self, debug: bool = False, seed: int | None = None) -> None:
        self.debug = debug
        self.seed = seed
        self.ran = False
        _FakeApp.instances.append(self)

    def run(self) -> None:
        self.ran = True


@pytest.fixture
def fake_app(monkeypatch):
    _FakeApp.instances = []
    monkeypatch.setattr(entry, "App", _FakeApp)
    monkeypatch.setattr(entry, "setup_logging", lambda *a, **k: None)
    monkeypatch.setattr(entry, "install_crash_hook", lambda *a, **k: None)
    return _FakeApp


def test_main_runs_the_app_and_returns_zero(fake_app):
    assert entry.main([]) == 0
    assert fake_app.instances[0].ran is True
    assert fake_app.instances[0].debug is False
    assert fake_app.instances[0].seed is None


def test_debug_flag_is_passed_through(fake_app):
    entry.main(["--debug", "--seed", "42"])
    app = fake_app.instances[0]
    assert app.debug is True
    assert app.seed == 42


def test_an_unknown_flag_is_a_usage_error(fake_app):
    with pytest.raises(SystemExit) as caught:
        entry.main(["--nonsense"])
    assert caught.value.code == 2
    assert fake_app.instances == []


def test_a_missing_asset_in_a_frozen_build_shows_a_message(monkeypatch, fake_app):
    """A packaged build must not die with a bare traceback."""
    from game.assets import AssetError

    shown: list[str] = []
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(entry, "show_message", lambda note: shown.append(note))

    def broken(**kwargs):
        raise AssetError("/nowhere/ground.png")

    monkeypatch.setattr(entry, "App", broken)
    assert entry.main([]) == 1
    assert shown and "/nowhere/ground.png" in shown[0]


def test_a_missing_asset_in_development_raises(monkeypatch, fake_app):
    """From a source checkout, the traceback is the useful output."""
    from game.assets import AssetError

    monkeypatch.delattr(sys, "frozen", raising=False)

    def broken(**kwargs):
        raise AssetError("/nowhere/ground.png")

    monkeypatch.setattr(entry, "App", broken)
    with pytest.raises(AssetError):
        entry.main([])
