# PyInstaller recipe for The Hollow Shrine (P6-02).
#
# Build with:  python tools/package.py build
# (or directly: pyinstaller --noconfirm packaging/hollow-shrine.spec)
#
# One-folder mode on purpose: assets load from a plain folder instead of being
# unpacked to a temp dir on every launch, antivirus tools flag it far less than a
# self-extracting one-file exe, and the LGPL libraries stay replaceable files.
#
# Optional macOS signing: set MACOS_CODESIGN_IDENTITY to a "Developer ID
# Application: ..." identity in the keychain (see docs/release.md, P6-07).

import os
import re
import sys
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent  # noqa: F821  (SPECPATH is set by PyInstaller)
PACKAGING = ROOT / "packaging"
VERSION = re.search(
    r'__version__\s*=\s*"([^"]+)"', (ROOT / "src" / "game" / "__init__.py").read_text()
).group(1)
APP_NAME = "hollow-shrine"
DISPLAY_NAME = "The Hollow Shrine"
BUNDLE_ID = "io.github.novrusshehaj.hollowshrine"

# Everything the game reads through game.paths.BASE_DIR. In a frozen build
# BASE_DIR is sys._MEIPASS, so these keep the same relative layout as the repo.
datas = [
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "data"), "data"),
    (str(ROOT / "CREDITS.md"), "."),
    (str(ROOT / "LICENSE"), "."),
]

a = Analysis(  # noqa: F821
    [str(PACKAGING / "launcher.py")],
    pathex=[str(ROOT / "src")],
    datas=datas,
    hiddenimports=[],
    # The game never uses the network, OpenSSL hashing, bz2/lzma/zstd archives or
    # C decimals; the stdlib falls back cleanly without them, and leaving them out
    # keeps OpenSSL, libbz2, liblzma, libzstd and libmpdec out of the bundle.
    excludes=[
        "tkinter",
        "pygame.examples",
        "pygame.tests",
        "pygame.docs",
        "ssl",
        "_ssl",
        "_hashlib",
        "_bz2",
        "_lzma",
        "_decimal",
        "_zstd",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821

version_file = None
if sys.platform == "win32":
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo,
        StringFileInfo,
        StringStruct,
        StringTable,
        VarFileInfo,
        VarStruct,
        VSVersionInfo,
    )

    numbers = tuple(int(part) for part in VERSION.split(".")) + (0,)
    version_file = VSVersionInfo(
        ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
        kids=[
            StringFileInfo(
                [
                    StringTable(
                        "040904B0",
                        [
                            StringStruct("CompanyName", "Novrus Shehaj"),
                            StringStruct("FileDescription", DISPLAY_NAME),
                            StringStruct("FileVersion", VERSION),
                            StringStruct("InternalName", APP_NAME),
                            StringStruct("LegalCopyright", "Copyright (c) 2026 Novrus Shehaj. MIT License."),
                            StringStruct("OriginalFilename", f"{APP_NAME}.exe"),
                            StringStruct("ProductName", DISPLAY_NAME),
                            StringStruct("ProductVersion", VERSION),
                        ],
                    )
                ]
            ),
            VarFileInfo([VarStruct("Translation", [1033, 1200])]),
        ],
    )

codesign_identity = (
    os.environ.get("MACOS_CODESIGN_IDENTITY") or None if sys.platform == "darwin" else None
)

exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(PACKAGING / "icons" / ("hollow-shrine.icns" if sys.platform == "darwin" else "hollow-shrine.ico")),
    version=version_file,
    codesign_identity=codesign_identity,
    entitlements_file=str(PACKAGING / "entitlements.plist") if codesign_identity else None,
)

coll = COLLECT(  # noqa: F821
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name=APP_NAME,
)

if sys.platform == "darwin":
    app = BUNDLE(  # noqa: F821
        coll,
        name=f"{DISPLAY_NAME}.app",
        icon=str(PACKAGING / "icons" / "hollow-shrine.icns"),
        bundle_identifier=BUNDLE_ID,
        version=VERSION,
        codesign_identity=codesign_identity,
        entitlements_file=str(PACKAGING / "entitlements.plist") if codesign_identity else None,
        info_plist={
            "CFBundleName": DISPLAY_NAME,
            "CFBundleDisplayName": DISPLAY_NAME,
            "CFBundleShortVersionString": VERSION,
            "CFBundleVersion": VERSION,
            "LSApplicationCategoryType": "public.app-category.adventure-games",
            "NSHighResolutionCapable": True,
            "NSHumanReadableCopyright": "Copyright (c) 2026 Novrus Shehaj. MIT License.",
        },
    )
