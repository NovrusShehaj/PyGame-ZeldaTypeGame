"""Phase 6: versioning, the packaged-build self-test, packaging, web, legal and support."""

import asyncio
import dataclasses
import json
import re
import stat
import sys
import wave
import zipfile
from pathlib import Path

import pygame
import pytest
from tools import package, release, verify_sfx

import game
from game import __main__ as entry
from game import logs, selftest, web
from game.paths import BASE_DIR
from game.save import DATA_DIR_ENV, save_dir
from game.scenes.title import TitleScene, version_label
from game.world.camera import YSortCameraGroup, clamp_axis

ROOT = BASE_DIR

# --- P6-01 versioning ---------------------------------------------------------


def test_the_version_has_one_source():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'dynamic = ["version"]' in pyproject
    assert 'version = { attr = "game.__version__" }' in pyproject
    assert not re.search(r'^version\s*=\s*"', pyproject, re.MULTILINE), "no second version"
    assert release.read_version() == game.__version__


def test_the_changelog_has_a_section_for_this_version():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{game.__version__}]" in changelog
    assert release.notes(game.__version__, changelog).strip()


def test_the_title_screen_shows_the_version():
    assert version_label() == f"v{game.__version__}"


def test_version_flag_prints_the_version(capsys):
    with pytest.raises(SystemExit) as caught:
        entry.main(["--version"])
    assert caught.value.code == 0
    assert capsys.readouterr().out.strip() == f"The Hollow Shrine {game.__version__}"


def test_crash_reports_name_the_build_kind(tmp_path, monkeypatch):
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert logs.build_kind() == "source"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert logs.build_kind() == "packaged"
    try:
        raise RuntimeError("boom")
    except RuntimeError:
        kind, value, tb = sys.exc_info()
    assert kind is not None
    report = logs._write_crash_report(kind, value, tb, tmp_path)
    body = report.read_text(encoding="utf-8")
    assert f"game: The Hollow Shrine {game.__version__}" in body
    assert "build: packaged" in body


CHANGELOG = """# Changelog

## [Unreleased]

## [1.2.0] - 2027-01-05

### Fixed

- A thing.

## [1.1.0] - Unreleased

- Draft.

[1.2.0]: https://example.invalid/v1.2.0
"""


def test_release_check_accepts_a_matching_dated_tag():
    release.check("v1.2.0", "1.2.0", CHANGELOG)


@pytest.mark.parametrize(
    ("tag", "version", "message"),
    [
        ("1.2.0", "1.2.0", "not of the form"),
        ("v1.2.0-rc.1", "1.2.0", "not of the form"),
        ("v1.2.1", "1.2.0", "does not match"),
        ("v1.1.0", "1.1.0", "dated 'Unreleased'"),
        ("v1.3.0", "1.3.0", "no section"),
    ],
)
def test_release_check_refuses_bad_tags(tag, version, message):
    with pytest.raises(release.ReleaseError, match=message):
        release.check(tag, version, CHANGELOG)


def test_release_notes_stop_before_the_link_definitions():
    notes = release.notes("1.2.0", CHANGELOG)
    assert notes.startswith("### Fixed")
    assert "example.invalid" not in notes


def test_release_cli_exit_codes(capsys):
    assert release.main(["version"]) == 0
    assert capsys.readouterr().out.strip() == game.__version__
    assert release.main(["check", "v0.0.1"]) == 1
    assert "does not match" in capsys.readouterr().err


# --- P6-02 packaged-build self-test and paths ------------------------------------


def test_data_dir_can_be_redirected(tmp_path, monkeypatch):
    monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path))
    assert save_dir() == tmp_path
    monkeypatch.setenv(logs.LOG_DIR_ENV, str(tmp_path / "logs"))
    assert logs.log_dir() == tmp_path / "logs"


def test_smoke_test_plays_every_area_without_touching_the_real_save(tmp_path, monkeypatch):
    monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path / "real"))
    assert selftest.run_smoke_test(frames=16) == 0
    assert not (tmp_path / "real").exists(), "the self-test must use a throwaway folder"
    assert DATA_DIR_ENV in __import__("os").environ, "the caller's setting is restored"


def test_smoke_test_reports_failure_with_exit_code_one(monkeypatch):
    def broken(app, frames):
        raise selftest.SmokeTestError("scripted failure")

    monkeypatch.setattr(selftest, "play_session", broken)
    assert selftest.run_smoke_test(frames=8) == 1


def test_smoke_test_flag_runs_the_self_test(monkeypatch):
    calls: list[int] = []
    monkeypatch.setattr(entry, "setup_logging", lambda *a, **k: None)
    monkeypatch.setattr(entry, "run_smoke_test", lambda frames: calls.append(frames) or 0)
    assert entry.main(["--smoke-test"]) == 0
    assert entry.main(["--smoke-test", "30"]) == 0
    assert calls == [selftest.DEFAULT_FRAMES, 30]


def test_the_spec_bundles_everything_the_game_reads():
    spec = (ROOT / "packaging" / "hollow-shrine.spec").read_text(encoding="utf-8")
    for source, target in (
        ('ROOT / "assets"', '"assets"'),
        ('ROOT / "data"', '"data"'),
        ('ROOT / "CREDITS.md"', '"."'),
        ('ROOT / "LICENSE"', '"."'),
    ):
        assert f"(str({source}), {target})" in spec
    assert "console=False" in spec
    assert "COLLECT(" in spec, "one-folder build"
    for module in ('"ssl"', '"_hashlib"', '"_bz2"', '"_lzma"', '"_zstd"', '"_decimal"'):
        assert module in spec


def test_platform_icons_are_committed():
    icons = ROOT / "packaging" / "icons"
    assert (icons / "hollow-shrine.ico").read_bytes()[:4] == b"\x00\x00\x01\x00"
    assert (icons / "hollow-shrine.icns").read_bytes()[:4] == b"icns"


@pytest.mark.parametrize(
    ("system", "machine", "tag"),
    [
        ("Windows", "AMD64", "windows-x64"),
        ("Darwin", "arm64", "macos-arm64"),
        ("Darwin", "x86_64", "macos-x64"),
        ("Linux", "x86_64", "linux-x64"),
        ("Linux", "aarch64", "linux-arm64"),
    ],
)
def test_platform_tags(system, machine, tag):
    assert package.platform_tag(system, machine) == tag


def test_platform_tag_rejects_unknown_systems():
    with pytest.raises(package.PackageError):
        package.platform_tag("Plan9", "x86_64")


def test_executable_paths_per_platform():
    assert package.executable("Windows").name == "hollow-shrine.exe"
    assert package.executable("Linux").name == "hollow-shrine"
    mac = package.executable("Darwin")
    assert mac.parts[-4:] == ("The Hollow Shrine.app", "Contents", "MacOS", "hollow-shrine")


@pytest.mark.skipif(sys.platform == "win32", reason="Unix modes and symlinks")
def test_zip_keeps_executable_bits_and_symlinks(tmp_path):
    root = tmp_path / "hollow-shrine"
    (root / "_internal").mkdir(parents=True)
    binary = root / "hollow-shrine"
    binary.write_bytes(b"\x7fELF")
    binary.chmod(0o755)
    (root / "_internal" / "lib.so.1").write_bytes(b"lib")
    (root / "_internal" / "lib.so").symlink_to("lib.so.1")
    archive = package.zip_tree(root, tmp_path / "out.zip")
    with zipfile.ZipFile(archive) as bundle:
        info = {item.filename: item for item in bundle.infolist()}
        assert stat.S_IMODE(info["hollow-shrine/hollow-shrine"].external_attr >> 16) == 0o755
        link = info["hollow-shrine/_internal/lib.so"]
        assert stat.S_ISLNK(link.external_attr >> 16)
        assert bundle.read(link) == b"lib.so.1"


def test_notices_cover_the_bundle_and_append_the_python_license(tmp_path):
    notices = package.write_notices(tmp_path / "THIRD-PARTY-NOTICES.txt").read_text(
        encoding="utf-8"
    )
    for component in ("pygame-ce", "SDL2", "FreeType", "libpng", "platformdirs", "PyInstaller"):
        assert component in notices
    assert "GNU LESSER GENERAL PUBLIC LICENSE" in notices
    assert "PSF LICENSE (Python" in notices
    assert "Â" not in notices, "no mojibake"


def test_player_files_go_next_to_the_executable(tmp_path):
    package.add_player_files(tmp_path, "9.9.9", "Linux")
    readme = (tmp_path / "README.txt").read_text(encoding="utf-8")
    assert readme.startswith("THE HOLLOW SHRINE  9.9.9")
    assert "{version}" not in readme
    for name in ("LICENSE.txt", "CREDITS.md", "THIRD-PARTY-NOTICES.txt", "hollow-shrine.png"):
        assert (tmp_path / name).is_file()
    script = tmp_path / "install-desktop-entry.sh"
    if sys.platform != "win32":
        assert script.stat().st_mode & 0o111


# --- P6-04 browser build ----------------------------------------------------------


class _CountingApp:
    def __init__(self, frames: int) -> None:
        self.running = True
        self.steps = 0
        self.frames = frames

    def step(self) -> None:
        self.steps += 1
        if self.steps >= self.frames:
            self.running = False


def test_web_loop_yields_every_frame_until_the_game_stops():
    app = _CountingApp(5)
    assert asyncio.run(web.run(app)) == 5
    assert app.steps == 5


def test_web_staging_layout(tmp_path):
    staged = package.stage_web(tmp_path / "hollow-shrine", convert=False)
    main_py = (staged / "main.py").read_text(encoding="utf-8")
    assert "import pygame" in main_py, "pygbag loads pygame-ce only when main.py imports it"
    assert "from game.web import main" in main_py
    for path in ("src/game/app.py", "src/platformdirs/__init__.py", "assets", "data", "CREDITS.md"):
        assert (staged / path).exists(), path
    assert not list(staged.rglob("__pycache__"))


def test_web_audio_table_points_at_ogg(tmp_path):
    table = tmp_path / "audio.toml"
    table.write_text('music = "main.ogg"\nsword = "sword.wav"\nclaw = "attack/claw.wav"\n')
    package.rewrite_audio_table(table)
    assert (
        table.read_text() == 'music = "main.ogg"\nsword = "sword.ogg"\nclaw = "attack/claw.ogg"\n'
    )


def test_title_hides_quit_in_the_browser(game, monkeypatch):
    monkeypatch.setattr(sys, "platform", "emscripten")
    assert "Quit" not in TitleScene(game).choices
    monkeypatch.setattr(sys, "platform", "linux")
    assert TitleScene(game).choices[-1] == "Quit"


def test_sound_variants_follow_the_configured_extension(game, tmp_path, monkeypatch):
    audio_dir = tmp_path / "assets" / "audio"
    audio_dir.mkdir(parents=True)
    for name in ("sword.ogg", "sword_2.ogg", "swordfish.ogg", "sword.wav"):
        (audio_dir / name).write_bytes(b"")
    monkeypatch.setattr("game.audio.asset", lambda *parts: str(tmp_path.joinpath(*parts)))
    files = {**game.audio.settings.files, "sword": "sword.ogg"}
    monkeypatch.setattr(
        game.audio, "settings", dataclasses.replace(game.audio.settings, files=files)
    )
    assert game.audio.variants("sword") == ("sword.ogg", "sword_2.ogg")


# --- P6-05 legal: sound-effect verification ------------------------------------


def _write_wav(path: Path, frames: bytes, extra_chunk: bool = False) -> None:
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(22050)
        handle.writeframes(frames)
    if extra_chunk:  # same audio, different bytes: a metadata chunk appended
        data = path.read_bytes() + b"LIST\x04\x00\x00\x00INFO"
        path.write_bytes(data[:4] + (len(data) - 8).to_bytes(4, "little") + data[8:])


def test_verify_sfx_matches_by_bytes_then_by_audio(tmp_path):
    game_dir = tmp_path / "game"
    pack = tmp_path / "pack" / "Audio" / "Sounds"
    game_dir.mkdir()
    pack.mkdir(parents=True)
    _write_wav(game_dir / "sword.wav", b"\x01\x00" * 400)
    _write_wav(game_dir / "hit.wav", b"\x02\x00" * 400)
    _write_wav(game_dir / "lost.wav", b"\x03\x00" * 400)
    _write_wav(pack / "Slash.wav", b"\x01\x00" * 400)
    _write_wav(pack / "Hit2.wav", b"\x02\x00" * 400, extra_chunk=True)
    results = verify_sfx.find_matches(verify_sfx.game_effects(game_dir), tmp_path / "pack")
    how = {result.effect.name: result.how for result in results}
    assert how == {"sword.wav": "bytes", "hit.wav": "audio", "lost.wav": "none"}


def test_verify_sfx_rejects_a_missing_folder(tmp_path, capsys):
    assert verify_sfx.main([str(tmp_path / "nowhere")]) == 2


# --- P6-05 legal: LGPL source availability --------------------------------------


def test_source_offer_names_the_exact_pygame_ce_version(tmp_path, monkeypatch):
    monkeypatch.setattr(package, "pygame_ce_version", lambda: "2.5.8")
    offer = package.source_offer("1.0.0", tmp_path / "LGPL-SOURCE-OFFER.txt").read_text(
        encoding="utf-8"
    )
    assert "pygame-ce (version 2.5.8)" in offer
    assert "https://pypi.org/project/pygame-ce/2.5.8/#files" in offer
    assert "LGPL 2.1" in offer


def test_source_offer_without_pygame_ce_installed_still_points_at_its_source(tmp_path, monkeypatch):
    monkeypatch.setattr(package, "pygame_ce_version", lambda: "")
    offer = package.source_offer("1.0.0", tmp_path / "LGPL-SOURCE-OFFER.txt").read_text(
        encoding="utf-8"
    )
    assert "pygame-ce" in offer
    assert "https://github.com/pygame-community/pygame-ce" in offer
    assert "(version " not in offer


def test_fetch_pypi_sdist_reads_the_json_and_downloads_the_archive(tmp_path, monkeypatch):
    import io

    payload = {
        "urls": [
            {
                "packagetype": "bdist_wheel",
                "filename": "pygame_ce-2.5.8-py3-none-any.whl",
                "url": "https://example.invalid/whl",
            },
            {
                "packagetype": "sdist",
                "filename": "pygame_ce-2.5.8.tar.gz",
                "url": "https://example.invalid/sdist",
            },
        ]
    }

    class _Response:
        def __init__(self, body: bytes | io.BytesIO) -> None:
            self.body = body

        def read(self) -> bytes:
            return self.body if isinstance(self.body, bytes) else self.body.read()

        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *args: object) -> None:
            return None

    def fake_urlopen(url: str, timeout: int = 0) -> _Response:
        if url == package.pypi_sdist_url("pygame-ce", "2.5.8"):
            return _Response(io.BytesIO(json.dumps(payload).encode("utf-8")))
        return _Response(b"fake-sdist-bytes")

    monkeypatch.setattr(package.urllib.request, "urlopen", fake_urlopen)
    target = package.fetch_pypi_sdist("pygame-ce", "2.5.8", tmp_path)
    assert target.name == "pygame_ce-2.5.8.tar.gz"
    assert target.read_bytes() == b"fake-sdist-bytes"


def test_fetch_pypi_sdist_fails_when_no_source_distribution_exists(tmp_path, monkeypatch):
    import io

    class _Response:
        def __init__(self, body: bytes | io.BytesIO) -> None:
            self.body = body

        def read(self) -> bytes:
            return self.body if isinstance(self.body, bytes) else self.body.read()

        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *args: object) -> None:
            return None

    payload = {"urls": [{"packagetype": "bdist_wheel", "filename": "x.whl"}]}
    monkeypatch.setattr(
        package.urllib.request,
        "urlopen",
        lambda url, timeout=0: _Response(io.BytesIO(json.dumps(payload).encode("utf-8"))),
    )
    with pytest.raises(package.PackageError, match="no source distribution"):
        package.fetch_pypi_sdist("pygame-ce", "2.5.8", tmp_path)


def test_the_release_workflow_attaches_the_source_offer():
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "python3 tools/package.py sources dist" in workflow
    assert "dist/LGPL-SOURCE-OFFER.txt" in workflow
    assert "dist/pygame_ce-*.tar.gz" in workflow


def test_the_release_gate_for_source_availability_is_ticked():
    release_doc = (ROOT / "docs" / "release.md").read_text(encoding="utf-8")
    assert "- [x] **LGPL source availability.**" in release_doc


# --- P6-06 media fixes: camera centring and the boss bar ------------------------


def test_small_maps_are_centred_and_large_maps_clamped():
    assert clamp_axis(500, map_size=704, view_size=1280) == -288
    assert clamp_axis(-50, map_size=3648, view_size=1280) == 0
    assert clamp_axis(9999, map_size=3648, view_size=1280) == 3648 - 1280


def test_camera_centres_the_grove():
    class _Player:
        rect = pygame.Rect(300, 300, 64, 64)

    camera = YSortCameraGroup(pygame.Surface((704, 576)))
    camera.follow(_Player(), 0.0)
    assert (camera.base.x, camera.base.y) == (-288, -72)


def test_boss_name_is_drawn_inside_the_screen(game, monkeypatch):
    level = game.level
    bosses = level.living_uniques()
    assert bosses, "the overworld has the two Elders"
    anchors: list[dict] = []
    hud = game.scenes.top.hud
    monkeypatch.setattr(hud, "_text", lambda surface, text, color, **anchor: anchors.append(anchor))
    surface = pygame.Surface((1280, 720))
    hud.draw(surface, level.player, bosses)
    names = [anchor["midbottom"] for anchor in anchors if "midbottom" in anchor]
    assert names, "the boss name was drawn"
    x, bottom = names[0]
    assert 0 < x < 1280 and 40 < bottom < 720


# --- P6-08 post-launch process ---------------------------------------------------


def test_issue_templates_only_use_labels_that_exist():
    labels_file = (ROOT / ".github" / "labels.yml").read_text(encoding="utf-8")
    defined = set(re.findall(r'^- name: "?([^"\n]+)"?$', labels_file, re.MULTILINE))
    assert {"bug", "enhancement", "needs-triage", "crash", "regression"} <= defined
    for template in (ROOT / ".github" / "ISSUE_TEMPLATE").glob("*.md"):
        header = template.read_text(encoding="utf-8").split("---")[1]
        match = re.search(r"^labels: (.+)$", header, re.MULTILINE)
        assert match, template.name
        used = {label.strip().strip('"') for label in match.group(1).split(",") if label.strip()}
        assert used <= defined, f"{template.name} uses undefined labels {used - defined}"


def test_release_workflow_gates_publishing_on_tags():
    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert 'tags: ["v*"]' in workflow
    assert "python tools/release.py check" in workflow
    assert "python tools/package.py smoke" in workflow
    for runner in ("ubuntu-latest", "windows-latest", "macos-latest"):
        assert runner in workflow
    assert "startsWith(github.ref, 'refs/tags/v')" in workflow


def test_label_file_parses_and_rejects_mistakes():
    from tools import sync_labels

    labels = sync_labels.parse_labels((ROOT / ".github" / "labels.yml").read_text(encoding="utf-8"))
    assert len(labels) == len({label.name for label in labels}) >= 20
    command = sync_labels.commands(labels[:1], "owner/repo")[0]
    assert command[:4] == ["gh", "label", "create", labels[0].name]
    assert command[-3:] == ["--force", "--repo", "owner/repo"]
    with pytest.raises(ValueError, match="bad colour"):
        sync_labels.parse_labels('- name: x\n  color: "zz"\n  description: y\n')
    with pytest.raises(ValueError, match="duplicate"):
        entry_text = "- name: a\n  color: aaaaaa\n  description: b\n"
        sync_labels.parse_labels(entry_text * 2)


def test_every_file_the_readme_links_to_exists():
    """P6-06: a broken hero image or gallery link would show on the project page."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    targets = re.findall(r"\]\(((?:docs|packaging|\.github|tools|src)/[^)#\s]+)\)", readme)
    assert any(target.startswith("docs/media/") for target in targets)
    missing = [target for target in targets if not (ROOT / target).exists()]
    assert missing == [], f"README links to missing files: {missing}"
