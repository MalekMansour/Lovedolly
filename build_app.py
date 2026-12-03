"""
Builds Lovedolly into a normal Windows app and installs it.

    python build_app.py                build the cheats mod + app, then install
    python build_app.py --no-install   only build (result in dist/)
    python build_app.py --setup        also make dist/Lovedolly-Setup.exe, one file to send to anyone
    python build_app.py --publish --notes "what changed"
                                       bump the version, build, install here, and put the update in the
                                       shared OneDrive folder; installed copies offer an Update button

Installed app:   %LOCALAPPDATA%\\Programs\\Lovedolly   (Start Menu + Desktop shortcuts)
Profiles + mods: %LOCALAPPDATA%\\Lovedolly
lovedolly:// links get registered the first time the installed app starts.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_NAME = "Lovedolly"
BUILD = HERE / "build"
DIST = HERE / "dist"
ICON = BUILD / "app.ico"
CHEATS_PROJECT = HERE.parent / "StardewCheatsMod"

LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home()))
INSTALL_DIR = LOCAL / "Programs" / APP_NAME


def build_cheats_mod() -> None:
    """Builds Lovedolly's own SMAPI mods (cheats + partner); each deploys into resources/."""
    for project in (CHEATS_PROJECT, HERE.parent / "StardewPartnerMod"):
        subprocess.run(["dotnet", "build", "-c", "Release", "--nologo", "-v", "q"], check=True, cwd=project)


def make_ico() -> None:
    from PyQt6.QtWidgets import QApplication
    sys.path.insert(0, str(HERE))
    app = QApplication.instance() or QApplication([])
    import main  # noqa: E402  (draws the same icon the window uses)
    BUILD.mkdir(exist_ok=True)
    png = BUILD / "app.png"
    main.make_icon().pixmap(256, 256).save(str(png))
    from PIL import Image
    Image.open(png).convert("RGBA").save(ICON, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                                                      (128, 128), (256, 256)])
    del app


def build() -> Path:
    build_cheats_mod()
    make_ico()
    cmd = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
        "--name", APP_NAME, "--icon", str(ICON),
        "--distpath", str(DIST), "--workpath", str(BUILD / "pyi"), "--specpath", str(BUILD),
        "--exclude-module", "tkinter",
        "--add-data", f"{HERE / 'resources'}{os.pathsep}resources",
        str(HERE / "main.py"),
    ]
    subprocess.run(cmd, check=True, cwd=HERE)
    return DIST / APP_NAME


def build_setup(app: Path) -> Path:
    """Packs the built app into one shareable file: dist/Lovedolly-Setup.exe."""
    cmd = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--onefile",
        "--name", f"{APP_NAME}-Setup", "--icon", str(ICON),
        "--distpath", str(DIST), "--workpath", str(BUILD / "pyi-setup"), "--specpath", str(BUILD),
        "--add-data", f"{app}{os.pathsep}app",
        "--add-data", f"{ICON}{os.pathsep}.",
        "--exclude-module", "PyQt6", "--exclude-module", "PIL",
        str(HERE / "setup_main.py"),
    ]
    subprocess.run(cmd, check=True, cwd=HERE)
    return DIST / f"{APP_NAME}-Setup.exe"


PUBLISH_CONFIG = HERE.parent / "publish.json"
DEFAULT_UPDATES_FOLDER = Path(os.environ.get("OneDrive", Path.home() / "OneDrive")) / "Lovedolly Updates"


def publish_config() -> dict:
    try:
        cfg = json.loads(PUBLISH_CONFIG.read_text("utf-8"))
    except (OSError, ValueError):
        cfg = {}
    cfg.setdefault("folder", str(DEFAULT_UPDATES_FOLDER))
    cfg.setdefault("feed_link", "")
    cfg.setdefault("setup_link", "")
    PUBLISH_CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return cfg


def write_update_feed() -> None:
    """Bakes the version.json share link into the app, so installed copies know where to look."""
    (HERE / "resources" / "update.json").write_text(
        json.dumps({"feed": publish_config()["feed_link"]}, indent=2), encoding="utf-8")


def bump_version(new: str | None = None) -> str:
    src = HERE / "setup_core.py"
    text = src.read_text("utf-8")
    old = re.search(r'^VERSION = "([^"]+)"', text, re.M).group(1)
    if not new:
        parts = [int(p) for p in old.split(".")]
        parts[-1] += 1
        new = ".".join(map(str, parts))
    src.write_text(text.replace(f'VERSION = "{old}"', f'VERSION = "{new}"', 1), encoding="utf-8")
    return new


def publish(setup_exe: Path, version: str, notes: str) -> None:
    """Puts the new setup + version.json in the shared OneDrive folder; installed copies pick it up."""
    cfg = publish_config()
    folder = Path(cfg["folder"])
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "Lovedolly-Setup.exe"
    # overwrite in place so OneDrive keeps the same file and the same share link
    with open(setup_exe, "rb") as src, open(target, "r+b" if target.exists() else "wb") as dst:
        shutil.copyfileobj(src, dst, 1 << 20)
        dst.truncate()
    data = setup_exe.read_bytes()
    info = {"version": version, "url": cfg["setup_link"], "sha256": hashlib.sha256(data).hexdigest(),
            "size": len(data), "notes": notes}
    if not cfg["setup_link"]:
        print(f"\nCopied to {target}, but publish.json has no setup_link yet, so nobody gets it.\n"
              "Share that file in OneDrive (Anyone with the link), paste the link into publish.json, run again.")
        return
    feed = folder / "version.json"
    with open(feed, "r+" if feed.exists() else "w", encoding="utf-8") as f:
        f.write(json.dumps(info, indent=2))
        f.truncate()
    print(f"\nPublished Lovedolly {version} to {folder}\nInstalled copies will offer it once OneDrive finishes uploading.")


if __name__ == "__main__":
    publishing = "--publish" in sys.argv
    if publishing:
        notes = sys.argv[sys.argv.index("--notes") + 1] if "--notes" in sys.argv else ""
        version = bump_version(sys.argv[sys.argv.index("--version") + 1] if "--version" in sys.argv else None)
        print(f"Building Lovedolly {version}")
    write_update_feed()
    out = build()
    print(f"\nBuilt: {out}")
    setup_exe = build_setup(out) if ("--setup" in sys.argv or publishing) else None
    if setup_exe:
        print(f"Shareable installer: {setup_exe}")
        shutil.copy2(setup_exe, HERE.parent / setup_exe.name)
    if "--no-install" not in sys.argv:
        import setup_core
        exe = setup_core.install(out)
        print(f"Installed: {exe}\nShortcuts added to the Start Menu and Desktop.")
    if publishing:
        publish(setup_exe, version, notes)
