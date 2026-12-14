"""theme.py - Hệ thống thiết kế của giao diện PySide6 (Hướng A trên Claude Design).

Bảng màu tươi trên nền sáng, font Be Vietnam Pro (đóng gói kèm trong assets/fonts),
các khung bo góc lớn nổi trên nền xám nhạt, một thanh điều khiển nổi ở đáy màn hình.
"""
import os

import matplotlib
from PySide6.QtCore import Qt, QRectF, Signal, QPropertyAnimation, QEasingCurve, Property
from PySide6.QtGui import QColor, QFontDatabase, QPainter, QPainterPath, QPen, QLinearGradient, QIcon
from PySide6.QtWidgets import (QFrame, QLabel, QHBoxLayout, QVBoxLayout, QWidget, QSlider, QCheckBox,
                               QGraphicsDropShadowEffect, QPushButton, QButtonGroup)

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets").replace("\\", "/")


def asset(name):
    return f"{ASSETS}/{name}"


# ---------------------------------------------------------------- màu
BLUE = "#3B5BFF"      # màu chính, GA
BLUE_D = "#2B3FD6"
CORAL = "#FF6B57"
MINT = "#12B886"
SUN = "#FFB020"
GRAPE = "#8B5CF6"     # CSA
SKY = "#1EA7FF"
RED = "#E5341D"

INK = "#101828"
TEXT2 = "#344054"
MUTED = "#667085"
FAINT = "#98A2B3"
LINE = "#E4E7EC"
CANVAS = "#EEF1F8"
WHITE = "#FFFFFF"

GA_COLOR, CSA_COLOR = BLUE, GRAPE
ALGO_COLORS = {"GA": BLUE, "CSA": GRAPE}

# (nền, chữ, màu vạch) cho thẻ môn học
CARD_COLORS = [("#DCE4FF", "#1C2E99", BLUE), ("#CFF5E7", "#0B5B42", MINT), ("#FFEBC2", "#7A4300", SUN),
               ("#EADFFF", "#4C1D95", GRAPE), ("#D3EEFF", "#074A75", SKY), ("#FFE0DB", "#9A1B0B", CORAL)]

FONT_FAMILY = "Be Vietnam Pro"


def load_fonts():
    """Nạp font Be Vietnam Pro đi kèm để máy nào cũng hiển thị giống nhau."""
    global FONT_FAMILY
    folder = os.path.join(ASSETS, "fonts")
    fams = set()
    for f in sorted(os.listdir(folder)):
        if f.endswith(".ttf"):
            fid = QFontDatabase.addApplicationFont(os.path.join(folder, f))
            fams.update(QFontDatabase.applicationFontFamilies(fid))
    if fams:
        FONT_FAMILY = sorted(fams)[0]
    return FONT_FAMILY


def qss():
    F = f"'{FONT_FAMILY}', 'Segoe UI', 'Helvetica Neue', Arial"
    return f"""
* {{ font-family: {F}; font-size: 13px; color: {INK}; }}
QMainWindow, QWidget#root {{ background: {CANVAS}; }}
QLabel {{ background: transparent; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}

QFrame#panel {{ background: {WHITE}; border-radius: 20px; border: 1px solid {LINE}; }}
QFrame#soft {{ background: #F9FAFB; border-radius: 12px; border: none; }}

/* thanh điều hướng */
QLabel#brand {{ font-size: 14px; font-weight: 800; }}
QLabel#brandSub {{ font-size: 12px; color: {MUTED}; }}
QPushButton#nav {{ text-align: left; padding: 6px 8px; border: none; border-radius: 12px; background: transparent;
    font-size: 14px; font-weight: 500; color: {TEXT2}; min-height: 30px; }}
QPushButton#nav:hover {{ background: rgba(255,255,255,0.6); }}
QPushButton#nav:checked {{ background: {WHITE}; color: {INK}; font-weight: 700; border: 1px solid {LINE}; }}
QLabel#search {{ background: {WHITE}; border: 1px solid {LINE}; border-radius: 12px; color: {FAINT}; padding: 9px 10px; }}

/* tiêu đề */
QLabel#h1 {{ font-size: 24px; font-weight: 800; }}
QLabel#h2 {{ font-size: 16px; font-weight: 800; }}
QLabel#sub {{ color: {MUTED}; font-size: 13px; }}
QLabel#muted {{ color: {MUTED}; font-size: 12px; }}

/* nút */
QPushButton {{ background: {WHITE}; border: 1px solid #D0D5DD; border-radius: 12px; padding: 8px 16px;
    font-weight: 600; color: {TEXT2}; min-height: 20px; }}
QPushButton:hover {{ background: #F9FAFB; }}
QPushButton:disabled {{ color: {FAINT}; background: #F2F4F7; border-color: {LINE}; }}
QPushButton#primary {{ background: {BLUE}; color: white; border: none; }}
QPushButton#primary:hover {{ background: {BLUE_D}; }}
QPushButton#primary:disabled {{ background: #A9B8FF; }}
QPushButton#seg {{ border: none; border-radius: 10px; padding: 7px 14px; background: transparent; font-weight: 500;
    color: #475467; }}
QPushButton#seg:checked {{ background: {BLUE}; color: white; font-weight: 700; }}
QPushButton#segLight {{ border: none; border-radius: 10px; padding: 7px 14px; background: transparent;
    font-weight: 500; color: #475467; }}
QPushButton#segLight:checked {{ background: {WHITE}; color: {BLUE}; font-weight: 700; }}
QFrame#segBox {{ background: #F2F4F7; border-radius: 12px; }}

/* ô nhập */
QSpinBox, QDoubleSpinBox, QComboBox, QLineEdit {{ background: {WHITE}; border: 1px solid #D0D5DD; border-radius: 10px;
    padding: 6px 10px; min-height: 20px; selection-background-color: {BLUE}; selection-color: white; }}
QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QLineEdit:focus {{ border: 2px solid {BLUE}; }}
QSpinBox::up-button, QDoubleSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::down-button {{
    width: 16px; border: none; background: transparent; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url({ASSETS}/chevron_up.svg); width: 9px; height: 9px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url({ASSETS}/chevron_down.svg); width: 9px; height: 9px; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ image: url({ASSETS}/chevron_down.svg); width: 11px; height: 11px; }}
QComboBox QAbstractItemView {{ background: white; border: 1px solid {LINE}; selection-background-color: #EEF2FF;
    selection-color: {INK}; outline: 0; padding: 4px; }}
QCheckBox {{ spacing: 8px; background: transparent; color: {TEXT2}; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid #98A2B3; border-radius: 5px; background: white; }}
QCheckBox::indicator:checked {{ background: {BLUE}; border-color: {BLUE}; image: url({ASSETS}/check.svg); }}

/* thanh kéo */
QSlider::groove:horizontal {{ height: 6px; border-radius: 3px; background: {LINE}; }}
QSlider::sub-page:horizontal {{ height: 6px; border-radius: 3px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {SKY}, stop:1 {BLUE}); }}
QSlider::handle:horizontal {{ width: 12px; height: 12px; margin: -6px 0; border-radius: 9px; background: white;
    border: 3px solid {BLUE}; }}
QSlider#csa::sub-page:horizontal {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #C4A6FF, stop:1 {GRAPE}); }}
QSlider#csa::handle:horizontal {{ border-color: {GRAPE}; }}

/* bảng, danh sách */
QTableWidget {{ background: white; border: 1px solid {LINE}; border-radius: 14px; gridline-color: #F2F4F7;
    selection-background-color: #EEF2FF; selection-color: {INK}; alternate-background-color: #F9FAFB; }}
QHeaderView::section {{ background: #F5F7FF; color: #1C2E99; font-weight: 700; font-size: 12px; border: none;
    border-bottom: 1px solid {LINE}; padding: 8px 10px; }}
QTableCornerButton::section {{ background: #F5F7FF; border: none; }}
QListWidget {{ background: white; border: 1px solid {LINE}; border-radius: 12px; padding: 4px; outline: 0; }}
QListWidget::item {{ padding: 5px 8px; border-radius: 8px; }}
QListWidget::item:selected {{ background: #EEF2FF; color: {BLUE}; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ background: transparent; padding: 8px 14px; color: {MUTED}; font-weight: 600;
    border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {BLUE}; border-bottom: 2px solid {BLUE}; }}
QGroupBox {{ background: white; border: 1px solid {LINE}; border-radius: 16px; margin-top: 0; padding: 40px 14px 14px 14px;
    font-weight: 700; font-size: 14px; }}
QGroupBox::title {{ subcontrol-origin: padding; subcontrol-position: top left; left: 16px; top: 14px; }}
QProgressBar {{ background: {LINE}; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; color: transparent; }}
QProgressBar::chunk {{ border-radius: 3px; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {SKY}, stop:1 {GRAPE}); }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #D0D5DD; border-radius: 4px; min-height: 30px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #D0D5DD; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ width: 0; height: 0; background: none; }}
QPlainTextEdit, QTextBrowser {{ background: white; border: 1px solid {LINE}; border-radius: 14px; padding: 12px; }}
QToolTip {{ background: {INK}; color: white; border: none; padding: 6px; border-radius: 6px; }}
QSplitter::handle {{ background: transparent; }}
QStatusBar {{ background: {CANVAS}; color: {FAINT}; font-size: 11px; }}
"""


matplotlib.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.edgecolor": "#D0D5DD", "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": "#EEF1F5", "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
    "lines.linewidth": 2.2, "axes.prop_cycle": matplotlib.cycler(color=[BLUE, GRAPE, MINT, CORAL, SUN, SKY]),
})


# ---------------------------------------------------------------- thành phần
def shadow(w, blur=24, alpha=26, dy=4, color="#101828"):
    c = QColor(color); c.setAlpha(alpha)
    e = QGraphicsDropShadowEffect(w); e.setBlurRadius(blur); e.setOffset(0, dy); e.setColor(c)
    w.setGraphicsEffect(e)


def panel():
    f = QFrame(); f.setObjectName("panel")
    return f


def label(text, name=None, wrap=False):
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


def chip(text, bg, fg, bold=True):
    lb = QLabel(text)
    lb.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:11px; padding:3px 10px; "
                     f"font-size:12px; font-weight:{700 if bold else 500};")
    return lb


class Segmented(QFrame):
    """Nhóm nút chọn một trong nhiều (kiểu segmented control)."""
    changed = Signal(int)

    def __init__(self, items, light=False):
        super().__init__()
        self.setObjectName("segBox")
        lay = QHBoxLayout(self); lay.setContentsMargins(3, 3, 3, 3); lay.setSpacing(2)
        self.group = QButtonGroup(self); self.group.setExclusive(True)
        self.buttons = []
        for i, t in enumerate(items):
            b = QPushButton(t); b.setCheckable(True); b.setObjectName("segLight" if light else "seg")
            b.setCursor(Qt.PointingHandCursor)
            self.group.addButton(b, i); lay.addWidget(b); self.buttons.append(b)
        self.buttons[0].setChecked(True)
        self.group.idClicked.connect(self.changed.emit)

    def index(self):
        return self.group.checkedId()

    def set_index(self, i):
        self.buttons[i].setChecked(True)


class Toggle(QCheckBox):
    """Công tắc bật/tắt vẽ tay."""

    def __init__(self, text="", checked=True, color=BLUE):
        super().__init__(text)
        self.setChecked(checked)
        self._color = QColor(color)
        self._pos = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"pos", self)
        self._anim.setDuration(160); self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._start)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(40, 24)

    def _start(self, on):
        self._anim.stop(); self._anim.setEndValue(1.0 if on else 0.0); self._anim.start()

    def get_pos(self):
        return self._pos

    def set_pos(self, v):
        self._pos = v; self.update()

    pos = Property(float, get_pos, set_pos)

    def hitButton(self, p):
        return self.rect().contains(p)

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        off = QColor("#D0D5DD")
        c = QColor(off.red() + (self._color.red() - off.red()) * self._pos,
                   off.green() + (self._color.green() - off.green()) * self._pos,
                   off.blue() + (self._color.blue() - off.blue()) * self._pos)
        p.setPen(Qt.NoPen); p.setBrush(c)
        p.drawRoundedRect(QRectF(0, 2, 40, 22), 11, 11)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(3 + 16 * self._pos, 5, 16, 16))


class ParamSlider(QWidget):
    """Thanh kéo tham số: nhãn, giá trị dạng chip màu, thanh kéo bên dưới."""
    valueChanged = Signal(float)

    def __init__(self, text, lo, hi, step, value, decimals=0, color=BLUE, tint="#EEF2FF", object_name=None):
        super().__init__()
        self.lo, self.step, self.dec = lo, step, decimals
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(8)
        top = QHBoxLayout()
        self.name = QLabel(text); self.name.setStyleSheet(f"color:{TEXT2}; font-weight:500;")
        self.val = QLabel(); self.val.setStyleSheet(
            f"color:{color}; background:{tint}; border-radius:6px; padding:1px 8px; font-weight:700;")
        top.addWidget(self.name); top.addStretch(); top.addWidget(self.val)
        v.addLayout(top)
        self.slider = QSlider(Qt.Horizontal)
        if object_name:
            self.slider.setObjectName(object_name)
        self.slider.setRange(0, int(round((hi - lo) / step)))
        self.slider.setCursor(Qt.PointingHandCursor)
        self.slider.valueChanged.connect(self._changed)
        v.addWidget(self.slider)
        self.setValue(value)

    def _changed(self, _):
        self.val.setText(f"{self.value():.{self.dec}f}")
        self.valueChanged.emit(self.value())

    def value(self):
        x = self.lo + self.slider.value() * self.step
        return round(x, self.dec) if self.dec else int(round(x))

    def setValue(self, x):
        self.slider.setValue(int(round((x - self.lo) / self.step)))
        self._changed(0)


class Sparkline(QWidget):
    """Đường biểu đồ nhỏ trên thanh điều khiển nổi."""

    def __init__(self, color, w=84, h=28):
        super().__init__()
        self.color = QColor(color)
        self.values = []
        self.setFixedSize(w, h)

    def set_values(self, vals):
        self.values = list(vals)[-120:]
        self.update()

    def paintEvent(self, e):
        if len(self.values) < 2:
            return
        import math
        vs = [math.log10(v + 1) for v in self.values]
        lo, hi = min(vs), max(vs)
        rng = (hi - lo) or 1
        w, h = self.width(), self.height()
        path = QPainterPath()
        for i, v in enumerate(vs):
            x = 2 + (w - 4) * i / (len(vs) - 1)
            y = 3 + (h - 6) * (1 - (v - lo) / rng)
            path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(self.color, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(path)


class GradientFrame(QFrame):
    """Khung nền chuyển màu bo tròn (dùng cho thanh điều khiển nổi và thẻ bộ dữ liệu)."""

    def __init__(self, stops, radius=999):
        super().__init__()
        self.stops, self.radius = stops, radius
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        g = QLinearGradient(0, 0, self.width(), self.height())
        for pos, col in self.stops:
            g.setColorAt(pos, QColor(col))
        r = min(self.radius, self.height() / 2)
        p.setPen(Qt.NoPen); p.setBrush(g)
        p.drawRoundedRect(QRectF(self.rect()), r, r)


def svg_icon(name, size=16):
    return QIcon(asset(name)).pixmap(size, size)
