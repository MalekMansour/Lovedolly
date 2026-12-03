"""
Lovedolly-Setup.exe: a one-file installer you can send to anyone.
The whole built app folder is packed inside it (see build_app.py --setup); it installs for the
current user only, so no admin prompt.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import setup_core

BG, CARD, BORDER = "#17111c", "#2a1f33", "#3c2c47"
PINK, PINK_DARK, TEXT, MUTED = "#ff79b0", "#e0609a", "#f7eaf3", "#a892a6"


def payload() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent / "dist"))
    return base / "app"


class Setup(tk.Tk):
    def __init__(self, update_mode: bool = False) -> None:
        self.update_mode = update_mode
        try:  # sharp text on scaled displays instead of Windows' blurry stretching
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        super().__init__()
        self.title("Lovedolly Mod Manager Setup")
        self.configure(bg=BG)
        self.resizable(False, False)
        scale = self.winfo_fpixels("1i") / 96
        w, h = int(460 * scale), int(300 * scale)
        self.geometry(f"{w}x{h}+{(self.winfo_screenwidth() - w) // 2}+{(self.winfo_screenheight() - h) // 3}")
        try:
            self.iconbitmap(default=str(Path(getattr(sys, "_MEIPASS", ".")) / "app.ico"))
        except Exception:
            pass
        self.exe: Path | None = None

        tk.Label(self, text="Lovedolly", bg=BG, fg=PINK, font=("Segoe UI", 26, "bold")).pack(pady=(26, 0))
        tk.Label(self, text="Mod Manager", bg=BG, fg=TEXT, font=("Segoe UI", 12)).pack()
        self.status = tk.Label(self, text=f"Installs to {setup_core.INSTALL_DIR}\n"
                                          "with Start Menu and Desktop shortcuts. No admin needed.",
                               bg=BG, fg=MUTED, font=("Segoe UI", 9), justify="center")
        self.status.pack(pady=(14, 10))

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("L.Horizontal.TProgressbar", troughcolor=CARD, background=PINK,
                        bordercolor=BORDER, lightcolor=PINK, darkcolor=PINK)
        self.bar = ttk.Progressbar(self, style="L.Horizontal.TProgressbar", length=360, maximum=1.0)

        self.button = tk.Button(self, text="Install", command=self.start, bg=PINK, fg="#1a0f17",
                                activebackground=PINK_DARK, activeforeground="#1a0f17", relief="flat",
                                font=("Segoe UI", 11, "bold"), padx=28, pady=6, cursor="hand2", bd=0)
        self.button.pack(pady=(4, 0))
        tk.Label(self, text="Copyright 2026 Mingo Games", bg=BG, fg=MUTED,
                 font=("Segoe UI", 7)).place(relx=1.0, rely=1.0, x=-8, y=-6, anchor="se")
        if update_mode:  # started by Lovedolly's Update button: no clicks needed
            self.title(f"Updating Lovedolly to {setup_core.VERSION}")
            self.status.configure(text=f"Updating Lovedolly to {setup_core.VERSION}...")
            self.after(1200, self.start)  # give the old Lovedolly a moment to close

    def start(self) -> None:
        self.status.configure(fg=MUTED)
        self.button.pack_forget()
        self.bar.pack(pady=(4, 0))
        threading.Thread(target=self.work, daemon=True).start()

    def progress(self, fraction: float, text: str) -> None:
        self.after(0, lambda: (self.bar.configure(value=fraction), self.status.configure(text=text)))

    def work(self) -> None:
        try:
            self.exe = setup_core.install(payload(), self.progress)
        except Exception as e:  # show it instead of dying silently
            self.after(0, lambda: self.failed(e))
            return
        self.after(0, self.finished)

    def failed(self, e: Exception) -> None:
        self.bar.pack_forget()
        self.status.configure(text=f"Install failed:\n{e}", fg=PINK)
        self.button.configure(text="Try again", command=self.start)
        self.button.pack(pady=(4, 0))

    def finished(self) -> None:
        if self.update_mode:
            self.status.configure(text="Updated. Opening Lovedolly...")
            self.after(600, self.launch)
            return
        self.bar.pack_forget()
        self.status.configure(text="Lovedolly is installed.\nYou'll find it on your Desktop and in the Start Menu.")
        self.button.configure(text="Open Lovedolly", command=self.launch)
        self.button.pack(pady=(4, 0))

    def launch(self) -> None:
        if self.exe:
            subprocess.Popen([str(self.exe)], cwd=str(self.exe.parent), close_fds=True)
        self.destroy()


if __name__ == "__main__":
    if "--silent" in sys.argv:  # install with no window
        setup_core.install(payload())
    else:
        Setup(update_mode="--update" in sys.argv).mainloop()
