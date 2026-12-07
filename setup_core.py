"""
Installs a built Lovedolly app folder for the current Windows user (no admin needed).
Used by build_app.py (installing on this PC) and by the shareable Lovedolly-Setup.exe.

    %LOCALAPPDATA%\\Programs\\Lovedolly      the app
    Start Menu + Desktop shortcuts
    Settings > Apps entry with an uninstaller (profiles + mods in %LOCALAPPDATA%\\Lovedolly are kept)
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

APP_NAME = "Lovedolly"
DISPLAY_NAME = "Lovedolly Mod Manager"
VERSION = "1.0.4"
PUBLISHER = "Mingo Games"

LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home()))
INSTALL_DIR = LOCAL / "Programs" / APP_NAME
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _ps(command: str, env: dict | None = None) -> str:
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                          capture_output=True, text=True, check=True, env=env,
                          creationflags=NO_WINDOW).stdout.strip()


def shortcut(lnk: Path, target: Path) -> None:
    lnk.parent.mkdir(parents=True, exist_ok=True)
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK);"
          "$s.TargetPath=$env:TGT;$s.WorkingDirectory=$env:WD;$s.IconLocation=$env:TGT+',0';$s.Save()")
    _ps(ps, env=dict(os.environ, LNK=str(lnk), TGT=str(target), WD=str(target.parent)))


def stop_running_app() -> None:
    subprocess.run(["taskkill", "/IM", f"{APP_NAME}.exe", "/F"], capture_output=True, creationflags=NO_WINDOW)


def install(src: Path, progress=None) -> Path:
    """Copies the app folder `src` into place and adds shortcuts + the Settings > Apps entry.
    progress(fraction, text) is called along the way if given."""
    say = progress or (lambda f, t: None)
    say(0.02, "Closing Lovedolly if it's open...")
    stop_running_app()
    # Windows keeps the app's DLLs locked for a moment after it's killed, so retry for a few seconds
    for attempt in range(20):
        try:
            if INSTALL_DIR.exists():
                shutil.rmtree(INSTALL_DIR)
            break
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.5)

    files = [f for f in src.rglob("*") if f.is_file()]
    for i, f in enumerate(files):
        dest = INSTALL_DIR / f.relative_to(src)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest)
        if i % 25 == 0:
            say(0.05 + 0.8 * i / max(len(files), 1), "Copying files...")

    say(0.88, "Adding shortcuts...")
    exe = INSTALL_DIR / f"{APP_NAME}.exe"
    start_menu = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs"
    desktop = Path(_ps("[Environment]::GetFolderPath('Desktop')"))
    links = [start_menu / f"{APP_NAME}.lnk", desktop / f"{APP_NAME}.lnk"]
    for lnk in links:
        shortcut(lnk, exe)
    say(0.96, "Registering the app...")
    register_app(exe, links)
    say(1.0, "Done")
    return exe


def register_app(exe: Path, shortcuts: list[Path]) -> None:
    """List Lovedolly in Windows Settings > Apps, with an uninstaller (profiles + mods are kept)."""
    import winreg
    key = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_NAME}"
    uninstaller = INSTALL_DIR / "uninstall.cmd"
    lines = ["@echo off", f'taskkill /IM "{APP_NAME}.exe" /F >nul 2>&1']
    lines += [f'del "{s}" >nul 2>&1' for s in shortcuts]
    lines += [r'reg delete "HKCU\Software\Classes\lovedolly" /f >nul 2>&1',
              rf'reg delete "HKCU\{key}" /f >nul 2>&1',
              "cd /d %TEMP%",
              f'start "" /min cmd /c "timeout /t 2 >nul & rmdir /s /q "{INSTALL_DIR}""']
    uninstaller.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    size_kb = sum(f.stat().st_size for f in INSTALL_DIR.rglob("*") if f.is_file()) // 1024
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as k:
        for name, value in {"DisplayName": DISPLAY_NAME, "DisplayIcon": f'"{exe}",0', "DisplayVersion": VERSION,
                            "Publisher": PUBLISHER, "InstallLocation": str(INSTALL_DIR),
                            "UninstallString": f'"{uninstaller}"'}.items():
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, size_kb)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
