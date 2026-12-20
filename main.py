"""Lovedolly: a cute little mod manager + easy cheats for the games I play."""

from __future__ import annotations

import os
import sys
import webbrowser
from pathlib import Path

from PyQt6.QtCore import (QEasingCurve, QFileInfo, QPoint, QPropertyAnimation, QRectF, QSize, Qt, QThread, QTimer,
                          pyqtProperty, pyqtSignal)
from PyQt6.QtGui import (QBrush, QColor, QDesktopServices, QFont, QIcon, QLinearGradient, QPainter, QPainterPath,
                         QPen, QPixmap)
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (QAbstractButton, QApplication, QDialog, QFileDialog, QFileIconProvider, QFrame,
                             QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout,
                             QInputDialog, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPlainTextEdit,
                             QPushButton, QScrollArea, QSizePolicy, QSlider, QStackedWidget, QVBoxLayout, QWidget)

import core
import updater

# ----------------------------------------------------------------- look

BG = "#17111c"
SURFACE = "#201726"
CARD = "#2a1f33"
CARD_HOVER = "#34273f"
BORDER = "#3c2c47"
PINK = "#ff79b0"
PINK_DARK = "#e0609a"
LILAC = "#b993ff"
TEXT = "#f7eaf3"
MUTED = "#a892a6"
AMBER = "#ffc46b"
GREEN = "#7ee0a8"

STYLE = f"""
* {{ font-family: 'Segoe UI'; color: {TEXT}; }}
QMainWindow, #root {{ background: {BG}; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; padding: 6px; border-radius: 6px; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #594466; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}

#topbar {{ background: {SURFACE}; border-bottom: 1px solid {BORDER}; }}
#brand {{ font-size: 19px; font-weight: 700; color: {TEXT}; }}
#crumb {{ font-size: 14px; color: {MUTED}; }}
#updateBar {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3b2140, stop:1 #2a2244);
              border-bottom: 1px solid {BORDER}; }}
#h1 {{ font-size: 28px; font-weight: 700; }}
#h2 {{ font-size: 17px; font-weight: 650; }}
#muted {{ color: {MUTED}; font-size: 13px; }}
#small {{ color: {MUTED}; font-size: 12px; }}
#warn {{ color: {AMBER}; font-size: 12px; }}
#ok {{ color: {GREEN}; font-size: 12px; }}

#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 16px; }}
#card:hover {{ background: {CARD_HOVER}; border-color: #5a4268; }}
#panel {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 16px; }}
#row {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px; }}
#row[off="true"] {{ background: #231a2a; }}
#missingBox {{ background: #2e2420; border: 1px solid #6b5332; border-radius: 14px; }}
#ghostCard {{ background: transparent; border: 2px dashed {BORDER}; border-radius: 16px; }}
#ghostCard:hover {{ border-color: {PINK}; }}
#hero {{ border-radius: 18px; border: 1px solid {BORDER};
         background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #3b2140, stop:1 #2a2244); }}

QPushButton {{ background: {CARD_HOVER}; border: 1px solid {BORDER}; border-radius: 10px;
              padding: 8px 16px; font-size: 13px; font-weight: 600; }}
QPushButton:hover {{ background: #3e2f4b; border-color: #5a4268; }}
QPushButton:pressed {{ background: #2b2033; }}
QPushButton:disabled {{ color: #6f5f72; background: #241b2b; }}
QPushButton#primary {{ border: none; color: #2a0f1d;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {PINK}, stop:1 {LILAC}); }}
QPushButton#primary:hover {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff92c0, stop:1 #c9a8ff); }}
QPushButton#primary:disabled {{ background: #4a3a55; color: #8e7d93; }}
QPushButton#flat {{ background: transparent; border: none; color: {MUTED}; padding: 6px 10px; }}
QPushButton#flat:hover {{ color: {TEXT}; background: {CARD_HOVER}; }}
QPushButton#tab {{ background: transparent; border: none; border-radius: 10px; padding: 8px 18px;
                   color: {MUTED}; font-size: 14px; }}
QPushButton#tab:checked {{ background: {CARD_HOVER}; color: {TEXT}; }}
QPushButton#posterBtn {{ background: rgba(23,17,28,150); border: 1px solid rgba(255,255,255,40);
                         border-radius: 10px; padding: 4px 9px; font-size: 14px; }}
QPushButton#posterBtn:hover {{ background: rgba(23,17,28,220); border-color: {PINK}; }}
QPushButton#link {{ background: transparent; border: none; color: {PINK}; padding: 2px 4px; font-size: 12px; }}
QPushButton#link:hover {{ color: #ffa6cb; text-decoration: underline; }}

QLineEdit, QPlainTextEdit {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 10px;
                             padding: 8px 12px; font-size: 13px; selection-background-color: {PINK_DARK}; }}
QLineEdit:focus, QPlainTextEdit:focus {{ border-color: {PINK}; }}
QMenu {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; padding: 6px; }}
QMenu::item {{ padding: 7px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {CARD_HOVER}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 4px 8px; }}
QDialog, QMessageBox, QInputDialog {{ background: {SURFACE}; }}
QSlider::groove:horizontal {{ height: 6px; background: #4a3a55; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {PINK}, stop:1 {LILAC});
                                border-radius: 3px; }}
QSlider::handle:horizontal {{ background: white; width: 18px; height: 18px; margin: -6px 0; border-radius: 9px; }}
"""


def make_icon() -> QIcon:
    """Pink-to-lilac rounded square with a white heart."""
    size = 256
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0, QColor(PINK))
    g.setColorAt(1, QColor(LILAC))
    p.setBrush(QBrush(g))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(8, 8, size - 16, size - 16), 60, 60)
    heart = QPainterPath()
    cx, top = size / 2, size * 0.36
    heart.moveTo(cx, size * 0.78)
    heart.cubicTo(size * 0.12, size * 0.52, size * 0.18, size * 0.2, cx, top)
    heart.cubicTo(size * 0.82, size * 0.2, size * 0.88, size * 0.52, cx, size * 0.78)
    p.setBrush(QColor("white"))
    p.drawPath(heart)
    p.setBrush(QColor(255, 255, 255, 200))
    p.drawEllipse(QRectF(size * 0.70, size * 0.17, 22, 22))
    p.drawEllipse(QRectF(size * 0.80, size * 0.30, 12, 12))
    p.end()
    return QIcon(pm)


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    w = QLabel(text)
    if name:
        w.setObjectName(name)
    w.setWordWrap(wrap)
    return w


def button(text: str, name: str = "", on_click=None, tip: str = "") -> QPushButton:
    b = QPushButton(text)
    if name:
        b.setObjectName(name)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if on_click:
        b.clicked.connect(on_click)
    if tip:
        b.setToolTip(tip)
    return b


def shadow(w: QWidget, blur: int = 30, alpha: int = 90) -> None:
    eff = QGraphicsDropShadowEffect(w)
    eff.setBlurRadius(blur)
    eff.setOffset(0, 6)
    eff.setColor(QColor(0, 0, 0, alpha))
    w.setGraphicsEffect(eff)


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            clear_layout(item.layout())


# ----------------------------------------------------------------- widgets

class Toggle(QAbstractButton):
    """An animated on/off switch."""

    def __init__(self, checked: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(46, 26)
        self._offset = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"offset", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate)

    def _animate(self, on: bool) -> None:
        self._anim.stop()
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def set_quiet(self, on: bool) -> None:
        self.blockSignals(True)
        self.setChecked(on)
        self.blockSignals(False)
        self._offset = 1.0 if on else 0.0
        self.update()

    @pyqtProperty(float)
    def offset(self) -> float:
        return self._offset

    @offset.setter
    def offset(self, v: float) -> None:
        self._offset = v
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(46, 26)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        off, on = QColor("#4a3a55"), QColor(PINK)
        t = self._offset
        track = QColor(int(off.red() + (on.red() - off.red()) * t), int(off.green() + (on.green() - off.green()) * t),
                       int(off.blue() + (on.blue() - off.blue()) * t))
        if not self.isEnabled():
            track.setAlpha(110)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(QRectF(0, 0, 46, 26), 13, 13)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(3 + 20 * t, 3, 20, 20))


class Toast(QLabel):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setStyleSheet(f"background: {CARD_HOVER}; border: 1px solid #5a4268; border-radius: 12px;"
                           f"padding: 10px 18px; font-size: 13px; font-weight: 600;")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._fx = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._fx)
        self._anim = QPropertyAnimation(self._fx, b"opacity", self)
        self._timer = QTimer(self, singleShot=True, timeout=self._fade)
        self.hide()

    def show_text(self, text: str, ms: int = 2600) -> None:
        self.setText(text)
        self.adjustSize()
        par = self.parentWidget()
        self.move((par.width() - self.width()) // 2, par.height() - self.height() - 28)
        self._anim.stop()
        self._fx.setOpacity(1.0)
        self.show()
        self.raise_()
        self._timer.start(ms)

    def _fade(self) -> None:
        self._anim.setDuration(400)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.finished.connect(self.hide)
        self._anim.start()


class ClickCard(QFrame):
    clicked = pyqtSignal()

    def __init__(self, name: str = "card") -> None:
        super().__init__()
        self.setObjectName(name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(e)


POSTER_W, POSTER_H = 260, 390


class PosterCard(ClickCard):
    """A game card that is the game's poster, with its info on a dark fade at the bottom."""

    def __init__(self, poster: Path) -> None:
        super().__init__("poster")
        self.pixmap = QPixmap(str(poster)) if poster.exists() else QPixmap()
        self.hover = False
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def enterEvent(self, e) -> None:
        self.hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:
        self.hover = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        clip = QPainterPath()
        clip.addRoundedRect(r, 18, 18)
        p.setClipPath(clip)
        if not self.pixmap.isNull():
            dpr = self.devicePixelRatioF()
            scaled = self.pixmap.scaled(int(r.width() * dpr), int(r.height() * dpr),
                                        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                        Qt.TransformationMode.SmoothTransformation)
            scaled.setDevicePixelRatio(dpr)
            sx = (scaled.width() / dpr - r.width()) / 2
            p.drawPixmap(r.topLeft(), scaled, QRectF(sx * dpr, 0, r.width() * dpr, r.height() * dpr))
        else:
            p.fillRect(r, QColor(CARD))
        fade = QLinearGradient(0, r.height() * 0.55, 0, r.height())
        fade.setColorAt(0, QColor(23, 17, 28, 0))
        fade.setColorAt(0.45, QColor(23, 17, 28, 200))
        fade.setColorAt(1, QColor(23, 17, 28, 245))
        p.fillRect(r, QBrush(fade))
        if self.hover:
            p.fillRect(r, QColor(255, 255, 255, 14))
        p.setClipping(False)
        p.setPen(QPen(QColor(PINK if self.hover else BORDER), 2 if self.hover else 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(r, 18, 18)


class Worker(QThread):
    done = pyqtSignal(object)

    def __init__(self, fn, parent=None) -> None:
        super().__init__(parent)
        self.fn = fn

    def run(self) -> None:
        try:
            self.done.emit(self.fn())
        except Exception as e:  # shown to the user, never crashes the app
            self.done.emit(e)


def scroller(inner: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(inner)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    return area


# ----------------------------------------------------------------- pages

class GamesPage(QWidget):
    def __init__(self, win: "MainWindow") -> None:
        super().__init__()
        self.win = win
        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 34, 40, 30)
        outer.setSpacing(6)
        outer.addWidget(label("Pick a game", "h1"))
        outer.addWidget(label("Choose what you're playing, then make as many profiles as you like.", "muted"))
        outer.addSpacing(18)
        self.grid = QGridLayout()
        self.grid.setSpacing(18)
        outer.addLayout(self.grid)
        outer.addStretch(1)

    def refresh(self) -> None:
        clear_layout(self.grid)
        col = 0
        for game in core.GAMES.values():
            self.grid.addWidget(self._game_card(game), 0, col)
            col += 1
        ghost = QFrame()
        ghost.setObjectName("ghostCard")
        ghost.setFixedSize(POSTER_W, POSTER_H)
        gl = QVBoxLayout(ghost)
        gl.addStretch(1)
        t = label("More games later", "muted")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gl.addWidget(t)
        gl.addStretch(1)
        self.grid.addWidget(ghost, 0, col)
        self.grid.setColumnStretch(col + 1, 1)

    def _game_card(self, game: core.GameDef) -> QWidget:
        card = PosterCard(core.resource_dir() / game.poster)
        card.setFixedSize(POSTER_W, POSTER_H)
        shadow(card, 40, 130)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 14, 14, 18)
        lay.setSpacing(2)
        path = self.win.settings.game_path(game)
        top = QHBoxLayout()
        top.addStretch(1)
        gear = button("Folder", "posterBtn", lambda: self.win.choose_game_folder(game), "Change the game folder")
        top.addWidget(gear)
        lay.addLayout(top)
        lay.addStretch(1)
        lay.addWidget(label(game.name, "h2"))
        n = len(self.win.profiles(game).all())
        lay.addWidget(label(f"{n} profile{'s' if n != 1 else ''}", "muted"))
        lay.addSpacing(6)
        if not path:
            lay.addWidget(label("Game not found. Click Folder to pick it.", "warn", wrap=True))
        else:
            ver = self.win.loader_versions.get(game.id, "…")
            if ver is None:
                row = QHBoxLayout()
                row.addWidget(label(f"{game.loader_name} isn't installed", "warn"))
                row.addWidget(button(f"Install {game.loader_name}", "link", lambda: self.win.install_loader(game)))
                row.addStretch(1)
                lay.addLayout(row)
            else:
                lay.addWidget(label(f"{game.loader_name} {ver} ready", "ok"))
        card.clicked.connect(lambda: self.win.open_game(game))
        return card


class ProfilesPage(QWidget):
    def __init__(self, win: "MainWindow") -> None:
        super().__init__()
        self.win = win
        self.game: core.GameDef | None = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 34, 40, 20)
        head = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(4)
        self.title = label("", "h1")
        col.addWidget(self.title)
        col.addWidget(label("Each profile has its own mods and cheats. Make as many as you want.", "muted"))
        head.addLayout(col)
        head.addStretch(1)
        head.addWidget(button("Import link", "", lambda: self.win.import_dialog(),
                              "Paste a profile link someone shared with you"))
        head.addWidget(button("New profile", "primary", self.new_profile))
        outer.addLayout(head)
        outer.addSpacing(18)
        inner = QWidget()
        self.grid = QGridLayout(inner)
        self.grid.setSpacing(18)
        self.grid.setContentsMargins(0, 0, 8, 20)
        outer.addWidget(scroller(inner), 1)

    def show_game(self, game: core.GameDef) -> None:
        self.game = game
        self.title.setText(game.name)
        self.refresh()

    def new_profile(self) -> None:
        name, ok = QInputDialog.getText(self, "New profile", "Name your profile:", text="My profile")
        if ok and name.strip():
            p = self.win.profiles(self.game).create(name)
            self.win.open_profile(p)

    def refresh(self) -> None:
        clear_layout(self.grid)
        profiles = self.win.profiles(self.game).all()
        cols = max(1, (self.width() - 80) // 300)
        lib = self.win.library(self.game)
        for i, p in enumerate(profiles):
            self.grid.addWidget(self._card(p, lib), i // cols, i % cols)
        new = ClickCard("ghostCard")
        new.setFixedSize(280, 170)
        nl = QVBoxLayout(new)
        t = label("New profile", "muted")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t.setStyleSheet("font-size: 15px;")
        nl.addWidget(t)
        new.clicked.connect(self.new_profile)
        i = len(profiles)
        self.grid.addWidget(new, i // cols, i % cols)
        self.grid.setRowStretch(i // cols + 1, 1)
        self.grid.setColumnStretch(cols, 1)

    def _card(self, p: core.Profile, lib: core.Library) -> QWidget:
        card = ClickCard()
        card.setFixedSize(280, 170)
        shadow(card)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 18, 20, 16)
        name = label(p.name, "h2")
        lay.addWidget(name)
        mods = len(p.enabled_ids(lib))
        cheats = p.cheats_on_count()
        lay.addWidget(label(f"{mods} mod{'s' if mods != 1 else ''} on  ·  {cheats} cheat{'s' if cheats != 1 else ''} on",
                            "muted"))
        if p.data["wanted"]:
            lay.addWidget(label(f"{len(p.data['wanted'])} mod(s) still to download", "warn"))
        lay.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        play = button("Play", "primary", lambda: self.win.play(p))
        play.setEnabled(self.win.can_play(self.game))
        row.addWidget(play)
        lay.addLayout(row)
        card.clicked.connect(lambda: self.win.open_profile(p))
        return card

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        if self.game:
            QTimer.singleShot(0, self.refresh)


class ModRow(QFrame):
    def __init__(self, page: "ProfilePage", mod: core.Mod, on: bool, gaps: list[str]) -> None:
        super().__init__()
        self.setObjectName("row")
        self.setProperty("off", not on)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 12, 12, 12)
        lay.setSpacing(14)
        tog = Toggle(on)
        tog.toggled.connect(lambda v: page.set_mod(mod.id, v))
        lay.addWidget(tog)
        text = QVBoxLayout()
        text.setSpacing(2)
        title = label(mod.name)
        title.setStyleSheet("font-size: 14px; font-weight: 600;" + ("" if on else f"color: {MUTED};"))
        text.addWidget(title)
        text.addWidget(label(f"v{mod.version}  ·  by {mod.author}", "small"))
        if on and gaps:
            lib = page.win.library(page.profile.game)
            names = [(lib.get(g).name if lib.get(g) else g) for g in gaps]
            warn_row = QHBoxLayout()
            warn_row.setSpacing(6)
            warn_row.addWidget(label("Needs " + ", ".join(names), "warn"))
            if any(lib.get(g) for g in gaps):
                warn_row.addWidget(button("Turn on", "link", lambda: page.fix_deps(gaps)))
            missing = [g for g in gaps if not lib.get(g)]
            if missing:
                warn_row.addWidget(button("Find", "link", lambda: webbrowser.open(core.search_url(missing[0]))))
            warn_row.addStretch(1)
            text.addLayout(warn_row)
        self.setToolTip(mod.description[:400] if mod.description else "")
        lay.addLayout(text, 1)
        more = button("•••", "flat")
        more.setFixedWidth(40)
        menu = QMenu(more)
        menu.addAction("Open mod folder", lambda: os.startfile(mod.folder))
        url = core.share_url(mod.link_key) if mod.link_key else ""
        if url:
            menu.addAction("Open download page", lambda: webbrowser.open(url))
        menu.addSeparator()
        menu.addAction("Remove from Lovedolly…", lambda: page.remove_mod(mod))
        more.clicked.connect(lambda: menu.exec(more.mapToGlobal(QPoint(0, more.height()))))
        lay.addWidget(more)


class ProfilePage(QWidget):
    def __init__(self, win: "MainWindow") -> None:
        super().__init__()
        self.win = win
        self.profile: core.Profile | None = None
        self.worker: Worker | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 28, 40, 16)
        outer.setSpacing(16)

        # hero header
        hero = QFrame()
        hero.setObjectName("hero")
        shadow(hero, 40, 110)
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(26, 22, 22, 22)
        col = QVBoxLayout()
        col.setSpacing(4)
        self.name = label("", "h1")
        col.addWidget(self.name)
        self.stats = label("", "muted")
        col.addWidget(self.stats)
        hl.addLayout(col, 1)
        more = button("•••", "", tip="Rename, duplicate or delete")
        more.setFixedWidth(46)
        menu = QMenu(more)
        menu.addAction("Rename…", self.rename)
        menu.addAction("Duplicate", self.duplicate)
        menu.addAction("Open profile folder", lambda: os.startfile(self.profile.folder))
        menu.addSeparator()
        menu.addAction("Delete profile…", self.delete)
        more.clicked.connect(lambda: menu.exec(more.mapToGlobal(QPoint(0, more.height()))))
        hl.addWidget(more)
        hl.addWidget(button("Copy share link", "", self.copy_link,
                            "Copy a link others can paste into Lovedolly to get this exact setup"))
        self.play_btn = button("Play", "primary", self._play_clicked)
        self.play_btn.setMinimumWidth(130)
        hl.addWidget(self.play_btn)
        outer.addWidget(hero)

        # tabs
        tabs = QHBoxLayout()
        tabs.setSpacing(6)
        self.tab_mods = button("Mods", "tab", lambda: self.show_tab(0))
        self.tab_cheats = button("Cheats", "tab", lambda: self.show_tab(1))
        self.tab_partner = button("NSFW", "tab", lambda: self.show_tab(2))
        for t in (self.tab_mods, self.tab_cheats, self.tab_partner):
            t.setCheckable(True)
            tabs.addWidget(t)
        tabs.addStretch(1)
        outer.addLayout(tabs)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_mods())
        self.stack.addWidget(self._build_cheats())
        self.stack.addWidget(self._build_partner())
        outer.addWidget(self.stack, 1)
        self.show_tab(0)

    # ------------------------------------------------ mods tab
    def _build_mods(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        self.add_btn = button("Add mod files", "primary")
        add_menu = QMenu(self.add_btn)
        add_menu.addAction("Zip files…", self.pick_zips)
        add_menu.addAction("A mod folder…", self.pick_folder)
        self.add_btn.clicked.connect(lambda: add_menu.exec(self.add_btn.mapToGlobal(QPoint(0, self.add_btn.height()))))
        bar.addWidget(self.add_btn)
        bar.addWidget(label("  or drag zips / folders onto this window", "small"))
        bar.addStretch(1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search mods")
        self.search.setFixedWidth(240)
        self.search.textChanged.connect(lambda _: self.refresh_mods())
        bar.addWidget(self.search)
        lay.addLayout(bar)
        lay.addSpacing(6)
        inner = QWidget()
        self.mods_list = QVBoxLayout(inner)
        self.mods_list.setSpacing(8)
        self.mods_list.setContentsMargins(0, 0, 8, 12)
        lay.addWidget(scroller(inner), 1)
        return w

    def refresh_mods(self) -> None:
        clear_layout(self.mods_list)
        p, lib = self.profile, self.win.library(self.profile.game)
        query = self.search.text().strip().lower()

        if p.data["wanted"]:
            box = QFrame()
            box.setObjectName("missingBox")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(18, 14, 18, 14)
            bl.addWidget(label(f"{len(p.data['wanted'])} mod(s) from the shared link still need downloading", "h2"))
            bl.addWidget(label("Click Get it, download the file, then drag the zip onto this window. "
                               "It switches on by itself.", "muted", wrap=True))
            for want in p.data["wanted"]:
                r = QHBoxLayout()
                r.addWidget(label(f"•  {want.get('name')}  ", ""))
                if want.get("version"):
                    r.addWidget(label(f"v{want['version']}", "small"))
                r.addStretch(1)
                url = core.share_url(want.get("key", "")) or core.search_url(want.get("name") or want.get("id"))
                r.addWidget(button("Get it", "link", lambda _=False, u=url: webbrowser.open(u)))
                r.addWidget(button("Skip", "link", lambda _=False, i=want.get("id"): self.skip_wanted(i)))
                bl.addLayout(r)
            self.mods_list.addWidget(box)

        mods = sorted(lib.mods.values(), key=lambda m: (not p.is_on(m.id), m.name.lower()))
        if query:
            mods = [m for m in mods if query in m.name.lower() or query in m.author.lower() or query in m.id.lower()]
        gaps = p.missing_dependencies(lib)
        if not lib.mods:
            empty = QFrame()
            empty.setObjectName("ghostCard")
            el = QVBoxLayout(empty)
            el.setContentsMargins(30, 40, 30, 40)
            t = label("No mods yet.\nDownload a mod (e.g. from Nexus Mods) and drop its zip here.", "muted")
            t.setAlignment(Qt.AlignmentFlag.AlignCenter)
            el.addWidget(t)
            self.mods_list.addWidget(empty)
        elif not mods:
            self.mods_list.addWidget(label("Nothing matches that search.", "muted"))
        else:
            on_count = len(p.enabled_ids(lib))
            self.mods_list.addWidget(label(f"{on_count} of {len(lib.mods)} mods on in this profile. "
                                           f"Mods you add are shared by all profiles; each profile picks which are on.",
                                           "small", wrap=True))
            for m in mods:
                self.mods_list.addWidget(ModRow(self, m, p.is_on(m.id), gaps.get(m.id.lower(), [])))
        self.mods_list.addStretch(1)
        self.update_header()

    def set_mod(self, uid: str, on: bool) -> None:
        self.profile.set_mod(uid, on)
        self.save_and_sync()
        QTimer.singleShot(170, self.refresh_mods)  # let the switch animate first
        if self.win.is_running(self.profile.game):
            self.win.toast("Mod changes apply next time you press Play")

    def fix_deps(self, gaps: list[str]) -> None:
        lib = self.win.library(self.profile.game)
        for g in gaps:
            if lib.get(g):
                self.profile.set_mod(lib.get(g).id, True)
        self.save_and_sync()
        self.refresh_mods()

    def skip_wanted(self, uid: str) -> None:
        self.profile.data["wanted"] = [w for w in self.profile.data["wanted"] if w.get("id") != uid]
        self.profile.save()
        self.refresh_mods()

    def remove_mod(self, mod: core.Mod) -> None:
        if QMessageBox.question(self, "Remove mod",
                                f"Remove “{mod.name}” from Lovedolly?\n\nIt's turned off in every profile and its "
                                f"files (including its settings) are deleted from Lovedolly's library. "
                                f"Your game's own Mods folder isn't touched.") != QMessageBox.StandardButton.Yes:
            return
        game = self.profile.game
        lib = self.win.library(game)
        for p in self.win.profiles(game).all():
            if p.data["mods"].pop(mod.id.lower(), None) is not None:
                p.save()
            if p.mods_dir.exists():
                p.sync(lib)  # drop the junction before the library copy goes
        try:
            lib.remove(mod.id)
        except OSError as e:
            QMessageBox.warning(self, "Couldn't remove", f"Close the game and try again.\n\n{e}")
        self.profile = self._reload(self.profile)
        self.refresh_mods()

    def _reload(self, p: core.Profile) -> core.Profile:
        for q in self.win.profiles(p.game).all():
            if q.id == p.id:
                return q
        return p

    def pick_zips(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Add mod zips", str(Path.home() / "Downloads"), "Mod zips (*.zip)")
        if files:
            self.import_paths([Path(f) for f in files])

    def pick_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Pick a mod folder (or a folder of mods)",
                                                  str(Path.home() / "Downloads"))
        if folder:
            self.import_paths([Path(folder)])

    def import_paths(self, paths: list[Path]) -> None:
        if self.worker and self.worker.isRunning():
            self.win.toast("Still adding the last mods…")
            return
        lib = self.win.library(self.profile.game)
        self.add_btn.setEnabled(False)
        self.add_btn.setText("Adding…")
        self.worker = Worker(lambda: lib.import_paths(paths), self)
        self.worker.done.connect(self._imported)
        self.worker.start()

    def _imported(self, result) -> None:
        self.add_btn.setEnabled(True)
        self.add_btn.setText("Add mod files")
        if isinstance(result, Exception):
            QMessageBox.warning(self, "Couldn't add mods", str(result))
            return
        mods, problems = result
        for m in mods:
            self.profile.set_mod(m.id, True)
        self.profile.resolve_wanted(self.win.library(self.profile.game))
        self.save_and_sync()
        self.refresh_mods()
        if mods:
            names = ", ".join(m.name for m in mods[:3]) + (f" +{len(mods) - 3} more" if len(mods) > 3 else "")
            self.win.toast(f"Added {names}")
        if problems:
            QMessageBox.information(self, "Some files were skipped", "\n".join(problems))

    # ------------------------------------------------ cheats tab
    def _build_cheats(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        inner = QWidget()
        self.cheats_box = QVBoxLayout(inner)
        self.cheats_box.setContentsMargins(0, 0, 8, 12)
        self.cheats_box.setSpacing(10)
        lay.addWidget(scroller(inner), 1)
        return w

    def refresh_cheats(self) -> None:
        clear_layout(self.cheats_box)
        p = self.profile
        game = p.game

        master = QFrame()
        master.setObjectName("panel")
        ml = QHBoxLayout(master)
        ml.setContentsMargins(20, 16, 20, 16)
        col = QVBoxLayout()
        col.addWidget(label("Easy Cheats", "h2"))
        col.addWidget(label("Changes apply live while you play (within a second). In multiplayer, the host's "
                            "cheats apply to everyone in the lobby, and change for everyone when the host changes "
                            "them. Everyone needs to play through Lovedolly.", "muted", wrap=True))
        ml.addLayout(col, 1)
        self.master = Toggle(p.data["cheats_enabled"])
        self.master.toggled.connect(self._master_changed)
        ml.addWidget(self.master)
        self.cheats_box.addWidget(master)

        self.cheat_widgets: list[QWidget] = []
        for c in game.cheats:
            row = QFrame()
            row.setObjectName("row")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(22, 14, 18, 14)
            rl.setSpacing(14)
            text = QVBoxLayout()
            text.setSpacing(2)
            title = label(c.label)
            title.setStyleSheet("font-size: 14px; font-weight: 600;")
            text.addWidget(title)
            text.addWidget(label(c.desc, "small", wrap=True))
            rl.addLayout(text, 1)
            value = p.cheats.get(c.key, c.default)
            if c.kind == "toggle":
                t = Toggle(bool(value))
                t.toggled.connect(lambda v, k=c.key: self.set_cheat(k, v))
                rl.addWidget(t)
            else:
                rl.addWidget(self._minutes_control(c, value))
            self.cheat_widgets.append(row)
            self.cheats_box.addWidget(row)
        self.cheats_box.addStretch(1)
        self._dim_cheats()

    def _minutes_control(self, c: core.CheatDef, value) -> QWidget:
        box = QWidget()
        bl = QHBoxLayout(box)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(10)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(c.minimum, c.maximum)
        slider.setValue(int(round(float(value))))
        slider.setFixedWidth(220)
        slider.setCursor(Qt.CursorShape.PointingHandCursor)
        shown = label("")
        shown.setMinimumWidth(130)
        shown.setStyleSheet("font-size: 13px; font-weight: 600;")
        reset = button("Reset", "link")

        def show(v: int) -> None:
            is_default = v == int(c.default)
            shown.setText(f"{v} min" + ("  (default)" if is_default else ""))
            reset.setVisible(not is_default)

        def changed(v: int) -> None:
            show(v)
            self.set_cheat(c.key, v)

        slider.valueChanged.connect(changed)
        reset.clicked.connect(lambda: slider.setValue(int(c.default)))
        show(slider.value())
        bl.addWidget(slider)
        bl.addWidget(shown)
        bl.addWidget(reset)
        return box

    def _master_changed(self, on: bool) -> None:
        self.profile.data["cheats_enabled"] = on
        self._save_cheats()
        self._dim_cheats()

    def _dim_cheats(self) -> None:
        for w in self.cheat_widgets:
            w.setEnabled(self.profile.data["cheats_enabled"])

    def set_cheat(self, key: str, value) -> None:
        self.profile.cheats[key] = value
        self._save_cheats()

    def _save_cheats(self) -> None:
        self.profile.save()
        self.profile.mods_dir.mkdir(parents=True, exist_ok=True)
        self.profile._sync_cheats()
        self.update_header()

    # ------------------------------------------------ header / actions
    def show_profile(self, p: core.Profile) -> None:
        lib = self.win.library(p.game)
        if p.resolve_wanted(lib):
            p.save()
        self.profile = p
        self.search.clear()
        p.sync(lib)
        self.refresh_mods()
        self.refresh_cheats()
        self.refresh_partner()
        self.update_header()

    def update_header(self) -> None:
        p = self.profile
        if not p:
            return
        lib = self.win.library(p.game)
        mods, cheats = len(p.enabled_ids(lib)), p.cheats_on_count()
        self.name.setText(p.name)
        self.stats.setText(f"{p.game.name}  ·  {mods} mod{'s' if mods != 1 else ''} on  ·  "
                           f"{cheats} cheat{'s' if cheats != 1 else ''} on")
        self.update_play()

    def update_play(self) -> None:
        if not self.profile:
            return
        game = self.profile.game
        running = self.win.is_running(game)
        if self.win.installing:
            self.play_btn.setText(f"Installing {game.loader_name}…")
            self.play_btn.setEnabled(False)
        elif not self.win.can_play(game) and self.win.settings.game_path(game):
            self.play_btn.setText(f"Install {game.loader_name}")
            self.play_btn.setEnabled(True)
            self.play_btn.setToolTip(f"{game.loader_name} is needed to play with mods. Lovedolly can install it for you.")
        else:
            self.play_btn.setText("Playing…" if running else "Play")
            self.play_btn.setEnabled(not running and self.win.can_play(game))
            self.play_btn.setToolTip("Start the game with this profile's mods and cheats")

    def _play_clicked(self) -> None:
        if self.win.can_play(self.profile.game):
            self.win.play(self.profile)
        else:
            self.win.install_loader(self.profile.game)

    def show_tab(self, i: int) -> None:
        self.stack.setCurrentIndex(i)
        self.tab_mods.setChecked(i == 0)
        self.tab_cheats.setChecked(i == 1)
        self.tab_partner.setChecked(i == 2)

    # ------------------------------------------------ partner tab
    def _build_partner(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        inner = QWidget()
        self.partner_box = QVBoxLayout(inner)
        self.partner_box.setContentsMargins(0, 0, 8, 12)
        self.partner_box.setSpacing(10)
        lay.addWidget(scroller(inner), 1)
        return w

    def refresh_partner(self) -> None:
        clear_layout(self.partner_box)
        p = self.profile
        game = p.game

        head = QFrame()
        head.setObjectName("panel")
        hl = QVBoxLayout(head)
        hl.setContentsMargins(20, 16, 20, 16)
        hl.addWidget(label("NSFW", "h2"))
        hl.addWidget(label("Only between you and your partner. It never works with villagers or any other player. "
                           "Your partner is the player you're married to in-game. If you're not married in-game, "
                           "you both confirm a one-time pairing, and you can only have one partner. "
                           "You both need these switched on.", "muted", wrap=True))
        self.partner_box.addWidget(head)

        descriptions = {
            "partners": "Lets you and your partner pair up. Kiss Mod and Sex Mod need this on.",
            "kiss": "Press K when you're close to your partner to kiss.",
            "sex": "Press L when you're close to your partner to pick Doggy, Cowgirl or Reverse Cowgirl. "
                   "Your partner gets an Accept / Decline prompt first. Her hair matches her farmer's hair color.",
        }
        self.nsfw_rows: dict[str, QWidget] = {}
        for key, title_text, _ in core.NSFW_SWITCHES:
            row = QFrame()
            row.setObjectName("row")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(22, 14, 18, 14)
            rl.setSpacing(14)
            text = QVBoxLayout()
            text.setSpacing(2)
            title = label(title_text)
            title.setStyleSheet("font-size: 14px; font-weight: 600;")
            text.addWidget(title)
            text.addWidget(label(descriptions[key], "small", wrap=True))
            rl.addLayout(text, 1)
            tog = Toggle(p.nsfw[key])
            tog.toggled.connect(lambda on, k=key: self._nsfw_changed(k, on))
            rl.addWidget(tog)
            self.nsfw_rows[key] = row
            self.partner_box.addWidget(row)
        self._dim_nsfw()

        how = QFrame()
        how.setObjectName("row")
        hw = QVBoxLayout(how)
        hw.setContentsMargins(22, 14, 18, 14)
        hw.setSpacing(4)
        t2 = label("How to use it in game")
        t2.setStyleSheet("font-size: 14px; font-weight: 600;")
        hw.addWidget(t2)
        for line in ("Stand within a few steps of your partner.",
                     "K: kiss.",
                     "L: open the positions menu (Doggy, Cowgirl, Reverse Cowgirl). Press L or Esc again to stop.",
                     "No partner yet? Press K or L next to them and you'll be asked to pair up first.",
                     "If a position looks a little out of place, hold Shift + arrow keys to move her, or Ctrl + arrow "
                     "keys to move both of you. It remembers this per position."):
            hw.addWidget(label("•  " + line, "small", wrap=True))
        self.partner_box.addWidget(how)
        self.partner_box.addStretch(1)

    def _nsfw_changed(self, key: str, on: bool) -> None:
        self.profile.nsfw[key] = on
        self.profile.save()
        self._dim_nsfw()
        self.profile.mods_dir.mkdir(parents=True, exist_ok=True)
        problems = self.profile.sync_partner()
        if problems:
            self.win.toast(problems[0], 4000)
        elif self.win.is_running(self.profile.game):
            self.win.toast("NSFW changes apply next time you press Play")

    def _dim_nsfw(self) -> None:
        """Kiss Mod and Sex Mod only work with Partners Mod on."""
        partners_on = self.profile.nsfw["partners"]
        for key in ("kiss", "sex"):
            self.nsfw_rows[key].setEnabled(partners_on)

    def save_and_sync(self) -> None:
        self.profile.save()
        problems = self.profile.sync(self.win.library(self.profile.game))
        if problems:
            self.win.toast(problems[0], 4000)

    def copy_link(self) -> None:
        link = self.profile.share_link(self.win.library(self.profile.game))
        QApplication.clipboard().setText(link)
        self.win.toast("Link copied. Friends paste it into Lovedolly with Import link")

    def rename(self) -> None:
        name, ok = QInputDialog.getText(self, "Rename profile", "New name:", text=self.profile.name)
        if ok and name.strip():
            self.profile.name = name
            self.profile.save()
            self.update_header()
            self.win.update_crumbs()

    def duplicate(self) -> None:
        p = self.win.profiles(self.profile.game).duplicate(self.profile)
        self.win.open_profile(p)
        self.win.toast(f"Made “{p.name}”")

    def delete(self) -> None:
        if QMessageBox.question(self, "Delete profile",
                                f"Delete the profile “{self.profile.name}”?\n\nThe mods stay in Lovedolly for your "
                                f"other profiles.") != QMessageBox.StandardButton.Yes:
            return
        game = self.profile.game
        try:
            self.win.profiles(game).delete(self.profile)
        except OSError as e:
            QMessageBox.warning(self, "Couldn't delete", f"Close the game and try again.\n\n{e}")
            return
        self.profile = None
        self.win.open_game(game)


# ----------------------------------------------------------------- import dialog

class ImportDialog(QDialog):
    def __init__(self, win: "MainWindow", text: str = "") -> None:
        super().__init__(win)
        self.win = win
        self.parsed: dict | None = None
        self.setWindowTitle("Import a profile link")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(10)
        lay.addWidget(label("Import a profile", "h2"))
        lay.addWidget(label("Paste a Lovedolly link someone shared with you.", "muted"))
        self.box = QPlainTextEdit()
        self.box.setPlaceholderText("lovedolly://p/…")
        self.box.setFixedHeight(90)
        self.box.textChanged.connect(self.parse)
        lay.addWidget(self.box)
        self.preview = label("", "muted", wrap=True)
        self.preview.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(self.preview)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(button("Cancel", "", self.reject))
        self.ok = button("Import profile", "primary", self.accept)
        self.ok.setEnabled(False)
        row.addWidget(self.ok)
        lay.addLayout(row)
        if text:
            self.box.setPlainText(text)
        else:
            clip = QApplication.clipboard().text()
            if core.LINK_PREFIX in clip:
                self.box.setPlainText(clip)

    def parse(self) -> None:
        text = self.box.toPlainText()
        if not text.strip():
            self.preview.setText("")
            self.ok.setEnabled(False)
            return
        try:
            self.parsed = core.decode_link(text)
        except ValueError as e:
            self.parsed = None
            self.preview.setText(f"<span style='color:{AMBER}'>{e}</span>")
            self.ok.setEnabled(False)
            return
        d = self.parsed
        lib = self.win.library(d["game"])
        have = sum(1 for m in d["mods"] if lib.get(m["id"]))
        need = len(d["mods"]) - have
        cheats = [c.label + (f" ({d['cheats'][c.key]} min)" if c.kind == "minutes" else "")
                  for c in d["game"].cheats
                  if (d["cheats"][c.key] != c.default if c.kind == "minutes" else d["cheats"][c.key])]
        from html import escape
        lines = [f"<b style='color:{TEXT}'>{escape(d['name'])}</b> · {d['game'].name}",
                 f"{len(d['mods'])} mods: you already have {have}"
                 + (f", <span style='color:{AMBER}'>{need} to download</span> (Lovedolly lists them for you)" if need else ""),
                 "Cheats: " + (", ".join(cheats) if cheats and d["cheats_enabled"] else "none")]
        self.preview.setText("<br>".join(lines))
        self.ok.setEnabled(True)


# ----------------------------------------------------------------- window

class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Lovedolly Mod Manager")
        self.setWindowIcon(make_icon())
        self.resize(1180, 760)
        self.setMinimumSize(960, 620)
        self.setAcceptDrops(True)
        self.settings = core.Settings()
        self._libraries: dict[str, core.Library] = {}
        self._profiles: dict[str, core.Profiles] = {}
        self.procs: dict[str, object] = {}
        self.loader_versions: dict[str, str | None] = {}
        self.installing = False
        self.current_game: core.GameDef | None = None

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        top = QFrame()
        top.setObjectName("topbar")
        top.setFixedHeight(60)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(20, 0, 20, 0)
        tl.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(make_icon().pixmap(30, 30))
        tl.addWidget(logo)
        tl.addWidget(label("Lovedolly", "brand"))
        tl.addSpacing(16)
        self.back = button("Back", "flat", self.go_back)
        tl.addWidget(self.back)
        self.crumb = label("", "crumb")
        tl.addWidget(self.crumb)
        tl.addStretch(1)
        tl.addWidget(button("Import link", "flat", lambda: self.import_dialog()))
        lay.addWidget(top)

        # shown when a newer Lovedolly has been published
        self.update_bar = QFrame()
        self.update_bar.setObjectName("updateBar")
        ul = QHBoxLayout(self.update_bar)
        ul.setContentsMargins(20, 8, 20, 8)
        ul.setSpacing(10)
        self.update_text = label("", "")
        self.update_text.setWordWrap(True)
        ul.addWidget(self.update_text, 1)
        self.update_later = button("Later", "flat", lambda: self.update_bar.hide())
        ul.addWidget(self.update_later)
        self.update_btn = button("Update", "primary", self.start_update)
        ul.addWidget(self.update_btn)
        self.update_bar.hide()
        self.update_info: dict | None = None
        self.updating = False
        lay.addWidget(self.update_bar)

        self.stack = QStackedWidget()
        self.games_page = GamesPage(self)
        self.profiles_page = ProfilesPage(self)
        self.profile_page = ProfilePage(self)
        for page in (self.games_page, self.profiles_page, self.profile_page):
            self.stack.addWidget(page)
        lay.addWidget(self.stack, 1)
        self._toast = Toast(root)
        self._copyright = QLabel("Copyright 2026 Mingo Games", root)
        self._copyright.setStyleSheet(f"color: {MUTED}; font-size: 10px; background: transparent;")
        self._copyright.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._copyright.adjustSize()

        self.timer = QTimer(self, interval=1500, timeout=self._poll_games)
        self.timer.start()
        self.show_games()
        self._check_loaders()
        updater.cleanup()
        QTimer.singleShot(2500, self.check_update)
        self.update_timer = QTimer(self, interval=3 * 60 * 60 * 1000, timeout=self.check_update)
        self.update_timer.start()

    # updates
    def check_update(self) -> None:
        if self.updating or not updater.feed_url():
            return
        self._update_check = Worker(updater.check, self)
        self._update_check.done.connect(self._update_checked)
        self._update_check.start()

    def _update_checked(self, info) -> None:
        if not isinstance(info, dict) or self.updating:
            return  # no update, or offline: stay quiet
        self.update_info = info
        notes = str(info.get("notes") or "").strip()
        self.update_text.setText(f"Lovedolly {info['version']} is ready (you have {updater.VERSION})."
                                 + (f"   {notes}" if notes else ""))
        self.update_btn.setEnabled(True)
        self.update_btn.setText("Update")
        self.update_later.show()
        self.update_bar.show()

    def start_update(self) -> None:
        if not self.update_info or self.updating:
            return
        running = [g.name for g in core.GAMES.values() if self.is_running(g)]
        if running and QMessageBox.question(
                self, "Update Lovedolly",
                f"{', '.join(running)} is still running. It keeps running, but Lovedolly closes for a "
                f"moment while it updates. Update now?") != QMessageBox.StandardButton.Yes:
            return
        self.updating = True
        self.update_btn.setEnabled(False)
        self.update_btn.setText("Downloading...")
        self.update_later.hide()
        info = self.update_info
        self._update_dl = Worker(lambda: updater.download(info), self)
        self._update_dl.done.connect(self._update_downloaded)
        self._update_dl.start()

    def _update_downloaded(self, result) -> None:
        if isinstance(result, Exception):
            self.updating = False
            self.update_btn.setEnabled(True)
            self.update_btn.setText("Try again")
            self.update_later.show()
            self.toast(str(result) if isinstance(result, RuntimeError) else "Couldn't download the update. "
                       "Check your internet and try again.", 4500)
            return
        try:
            updater.apply(result)
        except OSError as e:
            self.updating = False
            self.update_btn.setEnabled(True)
            self.update_btn.setText("Try again")
            QMessageBox.warning(self, "Couldn't start the update", str(e))
            return
        self.update_btn.setText("Restarting...")
        QTimer.singleShot(300, QApplication.instance().quit)

    # data
    def library(self, game: core.GameDef) -> core.Library:
        if game.id not in self._libraries:
            self._libraries[game.id] = core.Library(game)
        return self._libraries[game.id]

    def profiles(self, game: core.GameDef) -> core.Profiles:
        if game.id not in self._profiles:
            self._profiles[game.id] = core.Profiles(game)
        return self._profiles[game.id]

    def _check_loaders(self) -> None:
        games = list(core.GAMES.values())

        def work():
            return {g.id: core.loader_version(g, self.settings.game_path(g)) for g in games}

        self._loader_worker = Worker(work, self)
        self._loader_worker.done.connect(self._loaders_checked)
        self._loader_worker.start()

    def _loaders_checked(self, result) -> None:
        if isinstance(result, dict):
            self.loader_versions = result
        if self.stack.currentWidget() is self.games_page:
            self.games_page.refresh()
        elif self.stack.currentWidget() is self.profile_page:
            self.profile_page.update_play()
        elif self.stack.currentWidget() is self.profiles_page:
            self.profiles_page.refresh()

    def install_loader(self, game: core.GameDef) -> None:
        """Download the official SMAPI from GitHub and run its own installer on the game folder."""
        path = self.settings.game_path(game)
        if not path or self.installing:
            return
        if QMessageBox.question(
                self, f"Install {game.loader_name}",
                f"Lovedolly will download the latest {game.loader_name} from its official GitHub page "
                f"(Pathoschild/SMAPI) and install it into:\n\n{path}\n\n"
                f"{game.loader_name}'s own installer window opens for a moment while it works. "
                f"Close {game.name} first if it's running.") != QMessageBox.StandardButton.Yes:
            return
        self.installing = True
        self.toast(f"Installing {game.loader_name}…", 4000)
        self.profile_page.update_play()
        self._install_worker = Worker(lambda: core.install_smapi(game, path), self)
        self._install_worker.done.connect(lambda result: self._loader_installed(game, result))
        self._install_worker.start()

    def _loader_installed(self, game: core.GameDef, result) -> None:
        self.installing = False
        if isinstance(result, Exception):
            QMessageBox.warning(self, f"Couldn't install {game.loader_name}",
                                f"{result}\n\nYou can also install it yourself from {game.loader_url}")
        else:
            self.toast(f"{game.loader_name} {result} installed. You're ready to play")
        self._check_loaders()
        self.profile_page.update_play()
        if self.stack.currentWidget() is self.profiles_page:
            self.profiles_page.refresh()

    def can_play(self, game: core.GameDef) -> bool:
        path = self.settings.game_path(game)
        return bool(path and (path / game.loader_exe).exists())

    def is_running(self, game: core.GameDef) -> bool:
        proc = self.procs.get(game.id)
        return bool(proc and proc.poll() is None)

    # navigation
    def show_games(self) -> None:
        self.current_game = None
        self.games_page.refresh()
        self.stack.setCurrentWidget(self.games_page)
        self.update_crumbs()

    def open_game(self, game: core.GameDef) -> None:
        if not self.settings.game_path(game):
            self.choose_game_folder(game)
            if not self.settings.game_path(game):
                return
        self.current_game = game
        self.profiles_page.show_game(game)
        self.stack.setCurrentWidget(self.profiles_page)
        self.update_crumbs()

    def open_profile(self, p: core.Profile) -> None:
        self.current_game = p.game
        self.profile_page.show_profile(p)
        self.stack.setCurrentWidget(self.profile_page)
        self.update_crumbs()

    def go_back(self) -> None:
        page = self.stack.currentWidget()
        if page is self.profile_page and self.current_game:
            self.open_game(self.current_game)
        else:
            self.show_games()

    def update_crumbs(self) -> None:
        page = self.stack.currentWidget()
        self.back.setVisible(page is not self.games_page)
        if page is self.games_page:
            self.crumb.setText("")
        elif page is self.profiles_page:
            self.crumb.setText(self.current_game.name)
        else:
            self.crumb.setText(f"{self.current_game.name}   ›   {self.profile_page.profile.name}")

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        root = self.centralWidget()
        self._copyright.move(root.width() - self._copyright.width() - 12, root.height() - self._copyright.height() - 6)
        self._copyright.raise_()

    def toast(self, text: str, ms: int = 2600) -> None:
        self._toast.show_text(text, ms)

    def choose_game_folder(self, game: core.GameDef) -> None:
        folder = QFileDialog.getExistingDirectory(self, f"Pick your {game.name} folder")
        if not folder:
            return
        if not (Path(folder) / game.game_exe).exists():
            QMessageBox.warning(self, "Wrong folder", f"That folder doesn't have {game.game_exe} in it.")
            return
        self.settings.set_game_path(game, Path(folder))
        self._check_loaders()
        self.games_page.refresh()

    # play
    def play(self, p: core.Profile) -> None:
        game = p.game
        if self.is_running(game):
            self.toast(f"{game.name} is already running")
            return
        try:
            self.procs[game.id] = core.launch(game, self.settings.game_path(game), p, self.library(game))
        except (RuntimeError, OSError) as e:
            QMessageBox.warning(self, "Couldn't start the game", str(e))
            return
        self.toast(f"Starting {game.name} with “{p.name}”")
        self.profile_page.update_play()

    def _poll_games(self) -> None:
        if self.stack.currentWidget() is self.profile_page:
            self.profile_page.update_play()

    # links
    def import_dialog(self, text: str = "") -> None:
        dlg = ImportDialog(self, text)
        if dlg.exec() and dlg.parsed:
            d = dlg.parsed
            p = self.profiles(d["game"]).import_link(d, self.library(d["game"]))
            self.open_profile(p)
            if p.data["wanted"]:
                self.toast(f"Imported “{p.name}”. {len(p.data['wanted'])} mod(s) to download", 4000)
            else:
                self.toast(f"Imported “{p.name}”. Everything's ready")

    def handle_link(self, text: str) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.import_dialog(text)

    # drag and drop
    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasUrls() and self.stack.currentWidget() is self.profile_page:
            e.acceptProposedAction()

    def dropEvent(self, e) -> None:
        paths = [Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.profile_page.show_tab(0)
            self.profile_page.import_paths(paths)


# ----------------------------------------------------------------- startup

SERVER_NAME = "Lovedolly-" + os.environ.get("USERNAME", "user")


def main() -> int:
    link = next((a for a in sys.argv[1:] if a.lower().startswith("lovedolly:")), "")
    app = QApplication(sys.argv)
    app.setApplicationName("Lovedolly")
    app.setStyleSheet(STYLE)
    app.setFont(QFont("Segoe UI", 10))

    # one window only: a second start (e.g. clicking a link) hands the link to the open window
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        sock.write((link or "show").encode("utf-8"))
        sock.flush()
        sock.waitForBytesWritten(1000)
        sock.disconnectFromServer()
        return 0

    QLocalServer.removeServer(SERVER_NAME)
    server = QLocalServer()
    server.listen(SERVER_NAME)

    if getattr(sys, "frozen", False):
        try:
            core.register_protocol(Path(sys.executable))
        except OSError:
            pass

    win = MainWindow()
    win.show()

    def incoming() -> None:
        conn = server.nextPendingConnection()
        if not conn:
            return

        def read() -> None:
            msg = bytes(conn.readAll()).decode("utf-8", errors="ignore").strip()
            if msg and msg != "show":
                win.handle_link(msg)
            else:
                win.showNormal()
                win.raise_()
                win.activateWindow()

        conn.readyRead.connect(read)

    server.newConnection.connect(incoming)
    if link:
        QTimer.singleShot(300, lambda: win.handle_link(link))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
