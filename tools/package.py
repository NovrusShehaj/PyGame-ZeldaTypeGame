"""Build, smoke-test and archive the packaged game (P6-02, P6-04).

Usage:
    python tools/package.py build      PyInstaller one-folder build, staged with the
                                       player README, licenses and notices
    python tools/package.py smoke      run the staged build's --smoke-test
    python tools/package.py archive    zip the staged build into dist/
    python tools/package.py all        build, smoke and archive (what CI runs)
    python tools/package.py web        the optional pygbag browser build, zipped
    python tools/package.py notices FILE   write THIRD-PARTY-NOTICES.txt to FILE
    python tools/package.py sources DIR   write the LGPL source offer to DIR (P6-05)

Outputs:
    build/stage/<root>/                the folder a player unzips
    dist/hollow-shrine-<version>-<platform>.zip
    dist/hollow-shrine-<version>-web.zip
    dist/LGPL-SOURCE-OFFER.txt            the exact-version source offer for the release

Install the tools first: ``pip install -e ".[release]"`` (and ``".[web]"`` for the
browser build, which also needs ``ffmpeg`` on the PATH).
"""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import sysconfig
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging"
SPEC = PACKAGING / "hollow-shrine.spec"
BUILD = ROOT / "build"
STAGE = BUILD / "stage"
DIST = ROOT / "dist"
APP_NAME = "hollow-shrine"
DISPLAY_NAME = "The Hollow Shrine"
VERSION_LINE = re.compile(r'^__version__\s*=\s*"([^"]+)"', re.MULTILINE)
PYPI_JSON = "https://pypi.org/pypi/{name}/{version}/json"


class PackageError(Exception):
    """A build step failed in a way the caller should report."""


# --- naming -----------------------------------------------------------------


def read_version() -> str:
    """``game.__version__`` without importing the package."""
    text = (ROOT / "src" / "game" / "__init__.py").read_text(encoding="utf-8")
    match = VERSION_LINE.search(text)
    if match is None:
        raise PackageError("No __version__ in src/game/__init__.py")
    return match.group(1)


def os_name(system: str | None = None) -> str:
    """``windows``, ``macos`` or ``linux``."""
    system = (system or platform.system()).lower()
    if system.startswith("win"):
        return "windows"
    if system == "darwin":
        return "macos"
    if system == "linux":
        return "linux"
    raise PackageError(f"Unsupported operating system: {system}")


def arch_name(machine: str | None = None) -> str:
    """``x64`` or ``arm64``."""
    machine = (machine or platform.machine()).lower()
    if machine in ("x86_64", "amd64"):
        return "x64"
    if machine in ("arm64", "aarch64"):
        return "arm64"
    raise PackageError(f"Unsupported CPU architecture: {machine}")


def platform_tag(system: str | None = None, machine: str | None = None) -> str:
    """For example ``windows-x64``, ``macos-arm64`` or ``linux-x64``."""
    return f"{os_name(system)}-{arch_name(machine)}"


def stage_root(system: str | None = None) -> Path:
    """The folder a player sees after unzipping."""
    return STAGE / (DISPLAY_NAME if os_name(system) == "macos" else APP_NAME)


def executable(system: str | None = None) -> Path:
    """The staged game executable for ``system``."""
    name = os_name(system)
    root = stage_root(system)
    if name == "windows":
        return root / f"{APP_NAME}.exe"
    if name == "macos":
        return root / f"{DISPLAY_NAME}.app" / "Contents" / "MacOS" / APP_NAME
    return root / APP_NAME


def archive_path(version: str, tag: str) -> Path:
    return DIST / f"{APP_NAME}-{version}-{tag}.zip"


# --- notices and player files -----------------------------------------------


def python_license_text() -> str:
    """The PSF license of the interpreter being bundled, read from its install."""
    candidates = [
        Path(sysconfig.get_paths()["stdlib"]) / "LICENSE.txt",
        Path(sys.base_prefix) / "LICENSE.txt",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8", errors="replace").strip()
    return (
        "The Python license text was not found in this interpreter's install.\n"
        "It is published at https://docs.python.org/3/license.html"
    )


def write_notices(destination: Path) -> Path:
    """``packaging/THIRD-PARTY-NOTICES.txt`` plus the bundled Python's PSF license."""
    rule = "=" * 78
    python = f"Python {platform.python_version()}"
    text = (PACKAGING / "THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8").rstrip()
    text += f"\n\n{rule}\nPSF LICENSE ({python}, the bundled runtime)\n{rule}\n\n"
    text += python_license_text() + "\n"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")
    return destination


def player_readme(version: str) -> str:
    return (PACKAGING / "README.txt").read_text(encoding="utf-8").replace("{version}", version)


def add_player_files(root: Path, version: str, system: str | None = None) -> None:
    """Put the README, licenses and notices where a player will see them."""
    (root / "README.txt").write_text(player_readme(version), encoding="utf-8")
    shutil.copy2(ROOT / "LICENSE", root / "LICENSE.txt")
    shutil.copy2(ROOT / "CREDITS.md", root / "CREDITS.md")
    write_notices(root / "THIRD-PARTY-NOTICES.txt")
    if os_name(system) == "linux":
        script = root / "install-desktop-entry.sh"
        shutil.copy2(PACKAGING / "linux" / "install-desktop-entry.sh", script)
        script.chmod(0o755)
        shutil.copy2(ROOT / "assets" / "graphics" / "ui" / "icon-256.png", root / f"{APP_NAME}.png")


# --- build ------------------------------------------------------------------


def build() -> Path:
    """Run PyInstaller and stage the result. Returns the staged root folder."""
    version = read_version()
    work = BUILD / "pyinstaller-work"
    out = BUILD / "pyinstaller-dist"
    for path in (work, out, STAGE):
        shutil.rmtree(path, ignore_errors=True)
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--log-level",
        "WARN",
        "--distpath",
        str(out),
        "--workpath",
        str(work),
        str(SPEC),
    ]
    print("$", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)

    root = stage_root()
    root.parent.mkdir(parents=True, exist_ok=True)
    if os_name() == "macos":
        root.mkdir()
        shutil.move(str(out / f"{DISPLAY_NAME}.app"), str(root / f"{DISPLAY_NAME}.app"))
    else:
        shutil.move(str(out / APP_NAME), str(root))
    add_player_files(root, version)
    if not executable().is_file():
        raise PackageError(f"PyInstaller did not produce {executable()}")
    print(f"Staged {DISPLAY_NAME} {version} in {root}")
    return root


def smoke(app: Path | None = None, frames: int = 240) -> int:
    """Run the packaged game's self-test and print its log. Returns its exit code."""
    target = app or executable()
    if not target.is_file():
        raise PackageError(f"No packaged executable at {target}; run 'build' first")
    with tempfile.TemporaryDirectory(prefix="hollow-shrine-smoke-log-") as logs:
        env = dict(os.environ)
        env["HOLLOW_SHRINE_LOG_DIR"] = logs
        env.setdefault("SDL_VIDEODRIVER", "dummy")
        env.setdefault("SDL_AUDIODRIVER", "dummy")
        print(f"$ {target} --smoke-test {frames}", flush=True)
        result = subprocess.run([str(target), "--smoke-test", str(frames)], env=env, timeout=300)
        log = Path(logs) / "hollow-shrine.log"
        if log.is_file():
            print(log.read_text(encoding="utf-8", errors="replace"), end="")
        else:
            print("(the build wrote no log file)")
    print(f"Smoke test exit code: {result.returncode}")
    return result.returncode


# --- archives ---------------------------------------------------------------


def zip_tree(source: Path, destination: Path) -> Path:
    """Zip ``source`` (as the top folder) keeping Unix modes and symlinks.

    Executable bits must survive or ``./hollow-shrine`` will not start after
    unzipping on Linux, and links inside a bundle must stay links.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.unlink(missing_ok=True)
    base = source.parent
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        paths = [source, *sorted(source.rglob("*"))]
        for path in paths:
            name = path.relative_to(base).as_posix()
            if path.is_symlink():
                info = zipfile.ZipInfo(name)
                info.create_system = 3  # Unix, so the mode below is honoured
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(info, os.readlink(path))
            elif path.is_dir():
                info = zipfile.ZipInfo(name + "/")
                info.create_system = 3
                info.external_attr = (stat.S_IFDIR | 0o755) << 16 | 0x10
                archive.writestr(info, b"")
            else:
                archive.write(path, name)
    return destination


def archive() -> Path:
    """Zip the staged build into ``dist/``. macOS uses ``ditto`` to keep the bundle intact."""
    version = read_version()
    root = stage_root()
    if not root.is_dir():
        raise PackageError(f"Nothing staged at {root}; run 'build' first")
    destination = archive_path(version, platform_tag())
    if os_name() == "macos":
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.unlink(missing_ok=True)
        subprocess.run(
            ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(root), str(destination)],
            check=True,
        )
    else:
        zip_tree(root, destination)
    report(destination)
    return destination


def report(path: Path) -> None:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    print(f"{path.name}  {path.stat().st_size / 1_048_576:.1f} MiB  sha256 {digest}")


# --- LGPL source attachment (P6-05) ----------------------------------------------


# The components whose source is redistributed with the game, and where to get it.
# pygame-ce is the only LGPL library whose exact source is published as a downloadable
# source distribution; the native libraries it bundles (SDL2, FreeType, ...) keep their
# upstream source pointers in THIRD-PARTY-NOTICES.txt, which each build also ships.
SOURCE_COMPONENTS = (
    {
        "name": "pygame-ce",
        "license": "LGPL-2.1-or-later",
        "source": "https://github.com/pygame-community/pygame-ce",
        "pypi": "pygame-ce",
    },
)


def pypi_sdist_url(name: str, version: str) -> str:
    """The PyPI JSON URL for one exact ``name==version`` release."""
    return PYPI_JSON.format(name=name, version=version)


def pygame_ce_version() -> str:
    """The pygame-ce version this build would ship, read from its install metadata."""
    try:
        from importlib.metadata import version as dist_version

        return dist_version("pygame-ce")
    except Exception:
        return ""


def fetch_pypi_sdist(name: str, version: str, destination_dir: Path) -> Path:
    """Download the ``name==version`` source distribution into ``destination_dir``."""
    url = pypi_sdist_url(name, version)
    with urllib.request.urlopen(url, timeout=60) as response:
        payload = json.load(response)
    sdists = [item for item in payload.get("urls", []) if item.get("packagetype") == "sdist"]
    if not sdists:
        raise PackageError(f"PyPI lists no source distribution for {name} {version}")
    sdist = sdists[0]
    destination_dir.mkdir(parents=True, exist_ok=True)
    target = destination_dir / sdist["filename"]
    if not target.is_file():
        print(f"Downloading {sdist['filename']} ...", flush=True)
        with urllib.request.urlopen(sdist["url"], timeout=120) as response:
            target.write_bytes(response.read())
    return target


def source_offer(version: str, destination: Path) -> Path:
    """Write the LGPL source-availability offer that ships with a release (P6-05).

    The builds link pygame-ce and the other LGPL libraries dynamically, as separate,
    replaceable files, which LGPL 2.1 permits. This offer makes the written-offer part
    of that compliance explicit: it names the exact pygame-ce version in the build and
    points at its source, and lists the upstream source of every bundled native library.
    """
    pygame_version = pygame_ce_version()
    lines = [
        "The Hollow Shrine - LGPL source availability",
        "=" * 60,
        "",
        f"Game version: {version}",
        "",
        "The game links the LGPL-2.1 libraries below dynamically: they ship as",
        "separate, replaceable files inside the game folder (a PyInstaller one-folder",
        "build, not a single static executable), which LGPL 2.1 section 6 permits. You",
        "may replace any of them with your own modified version.",
        "",
        "Written offer - complete corresponding source for the exact component",
        "versions in this build is available from the locations below. The pygame-ce",
        "source distribution for the exact version is attached to this release, or is",
        "available on request from the maintainer for at least three years:",
        "",
    ]
    for component in SOURCE_COMPONENTS:
        suffix = f" (version {pygame_version})" if pygame_version else ""
        lines.append(f"  {component['name']}{suffix} - {component['license']}")
        lines.append(f"    source: {component['source']}")
        if pygame_version:
            lines.append(
                f"    exact-version source distribution: "
                f"https://pypi.org/project/{component['pypi']}/{pygame_version}/#files"
            )
        else:
            lines.append(f"    source: https://pypi.org/project/{component['pypi']}/#files")
        lines.append("")
    lines += [
        "The native libraries bundled inside the pygame-ce wheel keep their own",
        "upstream source, listed with their licenses in THIRD-PARTY-NOTICES.txt",
        "(which each build ships next to the executable):",
        "",
        "  SDL2         https://github.com/libsdl-org/SDL",
        "  FreeType     https://gitlab.freedesktop.org/freetype/freetype",
        "  libpng       https://github.com/pnggroup/libpng",
        "  libjpeg-turbo https://github.com/libjpeg-turbo/libjpeg-turbo",
        "  libtiff      https://gitlab.com/libtiff/libtiff",
        "  libwebp      https://github.com/webmproject/libwebp",
        "  Ogg/Vorbis   https://github.com/xiph/vorbis",
        "  Opus         https://github.com/xiph/opus",
        "  FLAC         https://github.com/xiph/flac",
        "  WavPack      https://github.com/WavPack/wavpack",
        "  mpg123       https://www.mpg123.de/",
        "  libsndfile   https://github.com/libsndfile/libsndfile",
        "  FluidSynth   https://github.com/FluidSynth/fluidsynth",
        "  alsa-lib     https://github.com/alsa-project/alsa-lib",
        "",
        "Full license texts are in THIRD-PARTY-NOTICES.txt, shipped with every build.",
        "",
    ]
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines), encoding="utf-8")
    return destination


def sources(destination: Path) -> Path:
    """Write the LGPL source offer and attach the exact-version pygame-ce source."""
    version = read_version()
    offer = source_offer(version, destination / "LGPL-SOURCE-OFFER.txt")
    print(f"Wrote {offer}")
    pygame_version = pygame_ce_version()
    if pygame_version:
        try:
            sdist = fetch_pypi_sdist("pygame-ce", pygame_version, destination)
            report(sdist)
        except (PackageError, OSError) as error:
            print(f"warning: could not attach the pygame-ce source: {error}")
    else:
        print("warning: pygame-ce is not installed; the offer names its source instead")
    return offer


# --- web (P6-04) --------------------------------------------------------------

WEB_MAIN = '''"""Browser entry point for pygbag (P6-04). Generated by tools/package.py web."""

import asyncio
import sys
from pathlib import Path

# pygbag decides which WebAssembly packages to load by reading this file's
# imports, so pygame must be imported here even though game.web imports it too.
import pygame  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from game.web import main  # noqa: E402

asyncio.run(main())
'''


def stage_web(destination: Path, convert: bool = True) -> Path:
    """Lay out the pygbag app folder: main.py, src/, assets/, data/, licenses.

    platformdirs is pure Python and not in pygbag's package index, so it is
    copied in. Sound effects become OGG (browsers do not all decode WAV through
    SDL_mixer's web build) and ``data/audio.toml`` is rewritten to match.
    """
    import platformdirs

    shutil.rmtree(destination, ignore_errors=True)
    destination.mkdir(parents=True)
    (destination / "main.py").write_text(WEB_MAIN, encoding="utf-8")
    shutil.copytree(
        ROOT / "src" / "game",
        destination / "src" / "game",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    shutil.copytree(
        Path(platformdirs.__file__).parent,
        destination / "src" / "platformdirs",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    for folder in ("assets", "data"):
        shutil.copytree(ROOT / folder, destination / folder)
    for name in ("CREDITS.md", "LICENSE"):
        shutil.copy2(ROOT / name, destination / name)
    if convert:
        convert_audio_to_ogg(destination)
    return destination


def convert_audio_to_ogg(app_dir: Path) -> list[Path]:
    """Re-encode every staged WAV as OGG Vorbis and point audio.toml at the copies."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise PackageError("The web build needs ffmpeg on the PATH to convert WAV to OGG")
    converted = []
    for wav in sorted((app_dir / "assets" / "audio").rglob("*.wav")):
        ogg = wav.with_suffix(".ogg")
        subprocess.run(
            [
                ffmpeg,
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(wav),
                "-c:a",
                "libvorbis",
                "-q:a",
                "5",
                str(ogg),
            ],
            check=True,
        )
        wav.unlink()
        converted.append(ogg)
    rewrite_audio_table(app_dir / "data" / "audio.toml")
    return converted


def rewrite_audio_table(path: Path) -> None:
    """Point every ``*.wav`` entry in ``audio.toml`` at the ``.ogg`` copy."""
    text = path.read_text(encoding="utf-8")
    path.write_text(re.sub(r'\.wav"', '.ogg"', text), encoding="utf-8")


def web() -> Path:
    """Build the browser version with pygbag and zip it for itch.io or a static host."""
    version = read_version()
    app_dir = BUILD / "web" / APP_NAME
    stage_web(app_dir)
    command = [
        sys.executable,
        "-m",
        "pygbag",
        "--build",
        "--app_name",
        APP_NAME,
        "--title",
        DISPLAY_NAME,
        str(app_dir),
    ]
    print("$", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)
    output = app_dir / "build" / "web"
    if not (output / "index.html").is_file():
        raise PackageError(f"pygbag produced no index.html in {output}")
    destination = DIST / f"{APP_NAME}-{version}-web.zip"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.unlink(missing_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(output.rglob("*")):
            if path.is_file():
                bundle.write(path, path.relative_to(output).as_posix())
    for path in sorted(output.iterdir()):
        print(f"  {path.name}  {path.stat().st_size / 1_048_576:.1f} MiB")
    report(destination)
    return destination


# --- command line -----------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="PyInstaller build, staged for players")
    smoke_parser = commands.add_parser("smoke", help="run the staged build's self-test")
    smoke_parser.add_argument("--app", type=Path, default=None, help="executable to test")
    commands.add_parser("archive", help="zip the staged build into dist/")
    commands.add_parser("all", help="build, smoke-test and archive")
    commands.add_parser("web", help="pygbag browser build, zipped")
    notices_parser = commands.add_parser("notices", help="write THIRD-PARTY-NOTICES.txt")
    notices_parser.add_argument("destination", type=Path)
    sources_parser = commands.add_parser(
        "sources", help="write the LGPL source offer and attach the pygame-ce source"
    )
    sources_parser.add_argument("destination", type=Path)
    args = parser.parse_args(argv)

    try:
        if args.command == "build":
            build()
        elif args.command == "smoke":
            return smoke(args.app)
        elif args.command == "archive":
            archive()
        elif args.command == "all":
            build()
            code = smoke()
            if code != 0:
                return code
            archive()
        elif args.command == "web":
            web()
        elif args.command == "sources":
            sources(args.destination)
        else:
            print(write_notices(args.destination))
    except (PackageError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
