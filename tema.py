"""Tema claro / oscuro según la configuración de Windows (y cambio en vivo si el usuario lo cambia)."""
from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette

DARK = dict(
    dark=True,
    win="#1b1b1d", panel="#232326", welcome="#111113", text="#d8d8d8", text2="#9a9aa2", strong="#ffffff",
    border="#3a3a40", hover="#2e2e32", menu_bg="#26262a", menu_border="#3a3a3e",
    btn_bg="#34343a", btn_hover="#404048", btn_border="#4a4a52", btn_text="#f0f0f4",
    dlg_text="#ececf0", link="#b9a8ff", link_hover="#ffffff", group="#b9a8ff", sel_text="#ffc43d",
    checked_bg="#e6e6e6", checked_fg="#111111", tool_text="#dcdce2", tool_disabled="#66666c",
    progress_bg="#18181a", tip_bg="#2a2a2e", tip_text="#eeeeee", tip_border="#55555c",
    thumb_bg="#0d0d0f", thumb_border="#55555c",
    icon="#e9e9ee",
    track=(255, 255, 255, 60), done=(110, 168, 255, 235), playhead=(255, 255, 255, 255), playhead_edge=(0, 0, 0, 200),
    joins=(255, 255, 255, 230),
)

LIGHT = dict(
    dark=False,
    win="#f3f3f5", panel="#fbfbfc", welcome="#e9e9ee", text="#26262b", text2="#6b6b74", strong="#111114",
    border="#d4d4da", hover="#e4e4ea", menu_bg="#ffffff", menu_border="#d0d0d6",
    btn_bg="#ffffff", btn_hover="#ececf1", btn_border="#c4c4cc", btn_text="#1f1f23",
    dlg_text="#1f1f23", link="#5b3fe0", link_hover="#2d1a99", group="#5b3fe0", sel_text="#a86f00",
    checked_bg="#2a2a2e", checked_fg="#ffffff", tool_text="#2a2a30", tool_disabled="#a8a8b0",
    progress_bg="#ffffff", tip_bg="#ffffff", tip_text="#222226", tip_border="#bdbdc4",
    thumb_bg="#ffffff", thumb_border="#bdbdc4",
    icon="#2a2a30",
    track=(0, 0, 0, 40), done=(30, 110, 230, 235), playhead=(20, 20, 26, 255), playhead_edge=(255, 255, 255, 230),
    joins=(0, 0, 0, 200),
)

ACCENT, ACCENT_HOVER = "#7b5cff", "#8d72ff"
T: dict = DARK          # tema actual


def system_is_dark(app) -> bool:
    try:
        cs = app.styleHints().colorScheme()
        if cs == Qt.ColorScheme.Dark:
            return True
        if cs == Qt.ColorScheme.Light:
            return False
    except AttributeError:
        pass
    if sys.platform == "win32":
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                               r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        except OSError:
            return False
    return True


def palette(t: dict) -> QPalette:
    p = QPalette()
    c = QColor
    p.setColor(QPalette.Window, c(t["win"]))
    p.setColor(QPalette.WindowText, c(t["text"]))
    p.setColor(QPalette.Base, c(t["menu_bg"]))
    p.setColor(QPalette.AlternateBase, c(t["panel"]))
    p.setColor(QPalette.Text, c(t["dlg_text"]))
    p.setColor(QPalette.Button, c(t["btn_bg"]))
    p.setColor(QPalette.ButtonText, c(t["btn_text"]))
    p.setColor(QPalette.Highlight, c(ACCENT))
    p.setColor(QPalette.HighlightedText, c("#ffffff"))
    p.setColor(QPalette.ToolTipBase, c(t["tip_bg"]))
    p.setColor(QPalette.ToolTipText, c(t["tip_text"]))
    p.setColor(QPalette.PlaceholderText, c(t["text2"]))
    p.setColor(QPalette.Link, c(t["link"]))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, c(t["tool_disabled"]))
    return p


STYLE = """
QMainWindow, QWidget#bar { background: %(win)s; }
QWidget#welcome { background: %(welcome)s; }
QLabel { color: %(text)s; font-size: 12px; }
QLabel#tc { font-family: Consolas, 'DejaVu Sans Mono', monospace; }
QLabel#selInfo { color: %(sel_text)s; font-family: Consolas, 'DejaVu Sans Mono', monospace; }
QWidget#thumb { background: %(thumb_bg)s; border: 1px solid %(thumb_border)s; border-radius: 6px; }
QLabel#thumbImg { background: #000; border-radius: 4px; }
QLabel#welcomeTitle { font-size: 22px; color: %(strong)s; font-weight: 600; }
QLabel#welcomeSub { color: %(text2)s; font-size: 12px; }
QPushButton#bigButton { background: %(accent)s; color: white; border: none; border-radius: 8px; padding: 9px 22px;
                        font-size: 14px; font-weight: 600; }
QPushButton#bigButton:hover { background: %(accent_hover)s; }
QPushButton#linkButton { background: transparent; color: %(link)s; border: none; font-size: 12px; padding: 2px;
                         min-width: 0; }
QPushButton#linkButton:hover { color: %(link_hover)s; text-decoration: underline; }
QToolButton { color: %(tool_text)s; background: transparent; border: 1px solid transparent; border-radius: 5px;
              padding: 3px 7px; font-size: 12px; }
QToolButton:hover { background: %(hover)s; }
QToolButton:checked { background: %(checked_bg)s; color: %(checked_fg)s; }
QToolButton#play { min-width: 26px; }
QToolButton#overlay { background: rgba(20,20,20,190); color: white; border-radius: 22px;
                      min-width: 44px; min-height: 44px; padding: 0; }
QToolButton#overlaySmall { background: rgba(20,20,20,190); color: white; font-size: 12px; border-radius: 12px;
                           padding: 4px 10px; }
QToolButton::menu-indicator { image: none; }
QDialog, QMessageBox, QProgressDialog { background: %(panel)s; }
QMessageBox QLabel, QDialog QLabel, QProgressDialog QLabel { color: %(dlg_text)s; font-size: 13px; }
QLabel#dlgTitle { font-size: 16px; font-weight: 600; color: %(strong)s; }
QLabel#tileName { font-size: 13px; font-weight: 600; color: %(strong)s; }
QFrame#dragTile { background: %(win)s; border: 1px dashed %(btn_border)s; border-radius: 8px; }
QFrame#dragTile:hover { border-color: %(accent)s; }
QLabel#hint { color: %(text2)s; font-size: 12px; }
QGroupBox { color: %(group)s; border: 1px solid %(border)s; border-radius: 6px; margin-top: 12px;
            padding: 10px 8px 6px 8px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
QCheckBox, QRadioButton { color: %(dlg_text)s; font-size: 13px; spacing: 7px; }
QComboBox { background: %(btn_bg)s; color: %(btn_text)s; border: 1px solid %(btn_border)s; border-radius: 5px;
            padding: 4px 8px; font-size: 13px; min-width: 240px; }
QComboBox QAbstractItemView { background: %(menu_bg)s; color: %(text)s; selection-background-color: %(accent)s;
                              selection-color: white; }
QFormLayout QLabel { font-size: 13px; }
QPushButton { background: %(btn_bg)s; color: %(btn_text)s; border: 1px solid %(btn_border)s; border-radius: 6px;
              padding: 6px 16px; font-size: 13px; min-width: 70px; }
QPushButton:hover { background: %(btn_hover)s; }
QPushButton:default { background: %(accent)s; border-color: %(accent)s; color: white; }
QPushButton:default:hover { background: %(accent_hover)s; }
QProgressBar { background: %(progress_bg)s; border: 1px solid %(border)s; border-radius: 5px; color: %(dlg_text)s;
               text-align: center; min-height: 16px; }
QProgressBar::chunk { background: %(accent)s; border-radius: 4px; }
QToolTip { background: %(tip_bg)s; color: %(tip_text)s; border: 1px solid %(tip_border)s; padding: 4px; }
QTextBrowser { background: %(win)s; color: %(text)s; border: none; font-size: 13px; }
QMenuBar { background: %(panel)s; color: %(text)s; }
QMenuBar::item:selected { background: %(hover)s; }
QToolBar#tools { background: %(panel)s; border: none; border-bottom: 1px solid %(border)s; padding: 2px 4px;
                 spacing: 1px; }
QToolBar#tools QToolButton { font-size: 11px; padding: 3px 6px; min-width: 40px; color: %(tool_text)s; }
QToolBar#tools QToolButton:hover { background: %(hover)s; }
QToolBar#tools QToolButton:checked { background: #ffc43d; color: #141416; }
QToolBar#tools QToolButton:disabled { color: %(tool_disabled)s; }
QToolBar#tools::separator { background: %(border)s; width: 1px; margin: 6px 6px; }
QWidget#top { background: %(panel)s; }
QWidget#top QLabel#winTitle { color: %(text2)s; font-size: 12px; }
QToolButton#winbtn { border: none; border-radius: 0; padding: 0; min-width: 40px; min-height: 28px; }
QToolButton#winclose { border: none; border-radius: 0; padding: 0; min-width: 40px; min-height: 28px; }
QToolButton#winclose:hover { background: #c42b1c; }
QToolButton#tc { font-family: Consolas, 'DejaVu Sans Mono', monospace; padding: 2px 6px; }
QFrame#volPop { background: rgba(16,16,18,225); border: 1px solid rgba(255,255,255,40); border-radius: 8px; }
QSlider#vol::groove:vertical { width: 4px; background: rgba(255,255,255,60); border-radius: 2px; }
QSlider#vol::add-page:vertical { background: #f0f0f4; border-radius: 2px; }
QSlider#vol::sub-page:vertical { background: rgba(255,255,255,60); border-radius: 2px; }
QSlider#vol::handle:vertical { background: #f0f0f4; height: 10px; margin: 0 -4px; border-radius: 5px; }
/* modo flotante: barras oscuras semitransparentes encima del video (igual en tema claro u oscuro) */
QWidget#top[dark="true"] { background: rgba(16,16,18,205); }
QWidget#bar[dark="true"] { background: rgba(16,16,18,210); border-radius: 10px; }
QWidget#top[dark="true"] QMenuBar { background: transparent; color: #f0f0f4; }
QWidget#top[dark="true"] QMenuBar::item { background: transparent; }
QWidget#top[dark="true"] QMenuBar::item:selected { background: rgba(255,255,255,40); }
QWidget#top[dark="true"] QLabel#winTitle, QWidget#bar[dark="true"] QLabel { color: #e6e6ea; }
QWidget#top[dark="true"] QToolButton, QWidget#bar[dark="true"] QToolButton { color: #f0f0f4; }
QWidget#top[dark="true"] QToolButton:hover, QWidget#bar[dark="true"] QToolButton:hover {
    background: rgba(255,255,255,36); }
QWidget#bar[dark="true"] QToolButton:checked { background: #e6e6e6; color: #111111; }
QWidget#top[dark="true"] QToolBar#tools { background: transparent; border-bottom: none; }
QWidget#top[dark="true"] QToolBar#tools QToolButton { color: #f0f0f4; }
QWidget#top[dark="true"] QToolBar#tools QToolButton:disabled { color: #77777d; }
QWidget#top[dark="true"] QToolBar#tools::separator { background: rgba(255,255,255,50); }
/* barras fijas en gris oscuro (de fábrica): como flotando, pero opacas y sin esquinas redondeadas */
QWidget#top[dark="true"][floating="false"] { background: #202023; }
QWidget#bar[dark="true"][floating="false"] { background: #202023; border-radius: 0; }
QTableWidget { background: %(menu_bg)s; color: %(dlg_text)s; gridline-color: %(border)s; border: 1px solid %(border)s;
               font-size: 13px; }
QHeaderView::section { background: %(panel)s; color: %(text2)s; border: none; padding: 4px 6px; }
QTabWidget::pane { border: 1px solid %(border)s; border-radius: 6px; top: -1px; }
QTabBar::tab { background: transparent; color: %(text2)s; padding: 6px 14px; font-size: 13px; }
QTabBar::tab:selected { color: %(strong)s; border-bottom: 2px solid %(accent)s; }
QMenu { background: %(menu_bg)s; color: %(text)s; border: 1px solid %(menu_border)s; }
QMenu::item { padding: 5px 26px 5px 22px; }
QMenu::item:selected { background: %(accent)s; color: white; }
QMenu::item:disabled { color: %(tool_disabled)s; }
QMenu::separator { height: 1px; background: %(menu_border)s; margin: 4px 8px; }
/* 2.0: paleta del modo dibujo y panel de notas (oscuros, como las barras) */
QFrame#palette { background: #202023; border: none; }
/* 3.4: la paleta va en una franja a la izquierda; flechitas de los bordes */
QScrollArea#palStrip { background: #202023; border: none; border-right: 1px solid #3a3a40; }
QScrollArea#palStrip QScrollBar:vertical { background: #202023; width: 10px; }
QScrollArea#palStrip QScrollBar::handle:vertical { background: #4a4a52; border-radius: 4px; min-height: 30px; }
QToolButton#edgeTab { color: #ffffff; background: rgba(16,16,18,190); border: 1px solid rgba(255,255,255,70);
                      border-radius: 6px; font-size: 20px; font-weight: 700; padding: 0; }
QToolButton#edgeTab:hover { background: rgba(123,92,255,220); border-color: rgba(255,255,255,140); }
QFrame#palette QLabel { color: #e6e6ea; font-size: 11px; }
QFrame#palette QLabel#palTitle, QFrame#notes QLabel#palTitle { color: #ffffff; font-size: 13px; font-weight: 600; }
QFrame#palette QLabel#palHint, QFrame#notes QLabel#palHint { color: #9a9aa2; font-size: 11px; }
QFrame#palette QToolButton#palTool { color: #f0f0f4; background: rgba(255,255,255,18); border-radius: 5px;
                                     padding: 4px 6px; }
QFrame#palette QToolButton#palTool:checked { background: #ffc43d; color: #141416; }
QFrame#palette QCheckBox { color: #f0f0f4; font-size: 12px; }
QFrame#palette QComboBox { min-width: 0; background: #2a2a2e; color: #f0f0f4; border-color: #4a4a52; }
QFrame#palette QComboBox QAbstractItemView { background: #2a2a2e; color: #f0f0f4; border: 1px solid #4a4a52;
                                             selection-background-color: #7b5cff; selection-color: #ffffff;
                                             outline: 0; }
QFrame#palette QComboBox QAbstractItemView::item { color: #f0f0f4; min-height: 22px; padding: 2px 6px; }
QFrame#palette QComboBox QAbstractItemView::item:selected { background: #7b5cff; color: #ffffff; }
QFrame#notes { background: #202023; border-left: 1px solid #3a3a40; }
QFrame#notes QListWidget { background: #18181a; color: #e6e6ea; border: 1px solid #3a3a40; font-size: 12px; }
QFrame#notes QListWidget::item { padding: 4px; border-bottom: 1px solid #2a2a2e; }
QFrame#notes QListWidget::item:selected { background: #7b5cff; color: white; }
QFrame#notes QPlainTextEdit { background: #18181a; color: #f0f0f4; border: 1px solid #3a3a40; font-size: 13px; }
QFrame#notes QPushButton { background: #34343a; color: #f0f0f4; border-color: #4a4a52; }
"""


def stylesheet(t: dict) -> str:
    return STYLE % dict(t, accent=ACCENT, accent_hover=ACCENT_HOVER)


def help_colors(t: dict) -> dict:
    return {"h": t["group"], "k": t["strong"]}


def set_theme(dark: bool):
    global T
    T = DARK if dark else LIGHT
    return T
