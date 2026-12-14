"""main_window.py - Cửa sổ chính PySide6: thanh điều hướng bên trái và các trang nội dung."""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPalette, QColor
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
                               QStackedWidget, QTextBrowser, QFrame, QGridLayout, QButtonGroup)

from . import theme as T
from .about_page import ABOUT_HTML, TITLE
from .data_page import DataPage
from .experiment_page import ExperimentPage
from .schedule_page import SchedulePage

NAV = [("Dữ liệu", "nav_data", T.SKY, "#D3EEFF"),
       ("Lịch", "nav_cal", T.BLUE, "#DCE4FF"),
       ("Thực nghiệm", "nav_chart", T.MINT, "#CFF5E7"),
       ("Giới thiệu", "nav_info", "#D98A00", "#FFEBC2")]


class NavButton(QPushButton):
    """Mục menu có ô icon màu riêng."""

    def __init__(self, text, icon, color, tint):
        super().__init__()
        self.setObjectName("nav"); self.setCheckable(True); self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(44)
        self.color, self.tint, self.icon_name = color, tint, icon
        h = QHBoxLayout(self); h.setContentsMargins(8, 6, 8, 6); h.setSpacing(10)
        self.tile = QLabel(); self.tile.setFixedSize(28, 28); self.tile.setAlignment(Qt.AlignCenter)
        self.text_lb = QLabel(text)
        h.addWidget(self.tile); h.addWidget(self.text_lb); h.addStretch()
        self.toggled.connect(self._restyle)
        self._restyle(False)

    def _restyle(self, on):
        self.tile.setStyleSheet(f"background:{self.color if on else self.tint}; border-radius:8px;")
        self.tile.setPixmap(T.svg_icon(f"{self.icon_name}_white.svg" if on else f"{self.icon_name}_{self.color[1:]}.svg", 16))
        self.text_lb.setStyleSheet(f"font-size:14px; font-weight:{700 if on else 500}; color:{T.INK if on else T.TEXT2};")


def _make_icons():
    """Tạo các biến thể màu của icon menu (vẽ từ cùng một nét SVG)."""
    import os
    paths = {
        "nav_data": '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6"/>',
        "nav_cal": '<rect x="3" y="4" width="18" height="17" rx="3"/><path d="M3 9h18M8 2v4M16 2v4"/>',
        "nav_chart": '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/>',
        "nav_info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    }
    for _, icon, color, _ in NAV:
        for suffix, stroke in (("white", "#FFFFFF"), (color[1:], color)):
            fn = os.path.join(T.ASSETS, f"{icon}_{suffix}.svg")
            if not os.path.exists(fn):
                with open(fn, "w") as f:
                    f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
                            f'fill="none" stroke="{stroke}" stroke-width="2.2" stroke-linecap="round" '
                            f'stroke-linejoin="round">{paths[icon]}</svg>')


class Logo(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(34, 34)
        self.setStyleSheet(f"background:{T.INK}; border-radius:10px;")
        g = QGridLayout(self); g.setContentsMargins(6, 6, 6, 6); g.setSpacing(3)
        for k, c in enumerate([T.BLUE, T.CORAL, T.SUN, T.MINT]):
            q = QLabel(); q.setStyleSheet(f"background:{c}; border-radius:3px;")
            g.addWidget(q, k // 2, k % 2)
        self.setAttribute(Qt.WA_StyledBackground, True)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TKB Optimizer – Xếp lịch bằng GA và Crow Search")
        self.resize(1480, 920)
        _make_icons()

        self.data = DataPage()
        self.schedule = SchedulePage()
        self.exp = ExperimentPage(self.schedule)
        about = QTextBrowser(); about.setHtml(ABOUT_HTML)
        about.setStyleSheet("QTextBrowser{background:white; border-radius:20px; padding:28px; font-size:14px;}")

        # ---------- thanh điều hướng
        side = QWidget(); side.setFixedWidth(232)
        sv = QVBoxLayout(side); sv.setContentsMargins(6, 8, 6, 8); sv.setSpacing(4)
        brand = QHBoxLayout(); brand.setSpacing(10)
        bt = QVBoxLayout(); bt.setSpacing(0)
        bt.addWidget(T.label("TKB Optimizer", "brand")); bt.addWidget(T.label("Xếp lịch bằng GA và CSA", "brandSub"))
        brand.addWidget(Logo()); brand.addLayout(bt); brand.addStretch()
        sv.addLayout(brand); sv.addSpacing(16)
        search = QLabel("Tìm lớp, giảng viên…"); search.setObjectName("search")
        sv.addWidget(search); sv.addSpacing(10)
        self.nav_group = QButtonGroup(self); self.nav_group.setExclusive(True)
        self.navs = []
        for i, (text, icon, color, tint) in enumerate(NAV):
            b = NavButton(text, icon, color, tint)
            self.nav_group.addButton(b, i); sv.addWidget(b); self.navs.append(b)
        sv.addStretch()

        self.ds_card = T.GradientFrame([(0, T.BLUE), (1, T.GRAPE)], radius=16)
        dc = QVBoxLayout(self.ds_card); dc.setContentsMargins(16, 14, 16, 14); dc.setSpacing(4)
        self.ds_title = QLabel(); self.ds_title.setStyleSheet("color:white; font-weight:800; font-size:14px;")
        self.ds_text = QLabel(); self.ds_text.setWordWrap(True); self.ds_text.setStyleSheet("color:#E6EAFF; font-size:12px;")
        self.ds_bar_bg = QFrame(); self.ds_bar_bg.setFixedHeight(6)
        self.ds_bar_bg.setStyleSheet("background:rgba(255,255,255,0.3); border-radius:3px;")
        self.ds_bar = QFrame(self.ds_bar_bg); self.ds_bar.setFixedHeight(6)
        self.ds_bar.setStyleSheet("background:white; border-radius:3px;")
        self.ds_bar.setFixedWidth(0)
        self.ds_note = QLabel("Chưa xếp lịch"); self.ds_note.setStyleSheet("color:#E6EAFF; font-size:12px;")
        for w in (self.ds_title, self.ds_text, self.ds_bar_bg, self.ds_note):
            dc.addWidget(w)
        T.shadow(self.ds_card, 24, 70, 8, T.BLUE)
        sv.addWidget(self.ds_card)

        # ---------- nội dung
        self.stack = QStackedWidget()
        for w in (self.data, self.schedule, self.exp, about):
            self.stack.addWidget(w)
        self.nav_group.idClicked.connect(self.stack.setCurrentIndex)

        root = QWidget(); root.setObjectName("root")
        h = QHBoxLayout(root); h.setContentsMargins(12, 12, 12, 12); h.setSpacing(12)
        h.addWidget(side); h.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.statusBar().showMessage(TITLE)

        for page in (self.schedule, self.exp):
            self.data.problem_changed.connect(page.set_problem)
        self.data.problem_changed.connect(self._update_ds)
        self.schedule.result_ready.connect(self._on_result)

        self.data.load_preset()
        self.navs[1].setChecked(True); self.stack.setCurrentIndex(1)

    def _update_ds(self, p):
        self.ds_title.setText(p.name)
        self.ds_text.setText(f"{len(p.courses)} học phần, {p.n_genes} buổi học, {len(p.rooms)} phòng, "
                             f"{p.n_slots} khung giờ")
        self.ds_bar.setFixedWidth(0)
        self.ds_note.setText("Chưa xếp lịch")

    def _on_result(self, res):
        p = self.data.problem
        ok = p.n_genes - len({i for code, _, idx in p.violations(res.best_solution) if code.startswith("H") for i in idx})
        pct = ok / p.n_genes
        self.ds_bar.setFixedWidth(int(self.ds_bar_bg.width() * pct))
        self.ds_note.setText(f"{pct:.0%} buổi không trùng ({res.algorithm})")


def run():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    pal = QPalette()
    for role, c in [(QPalette.Window, T.CANVAS), (QPalette.WindowText, T.INK), (QPalette.Base, "#FFFFFF"),
                    (QPalette.AlternateBase, "#F9FAFB"), (QPalette.Text, T.INK), (QPalette.Button, "#FFFFFF"),
                    (QPalette.ButtonText, T.INK), (QPalette.Highlight, T.BLUE), (QPalette.HighlightedText, "#FFFFFF"),
                    (QPalette.ToolTipBase, T.INK), (QPalette.ToolTipText, "#FFFFFF")]:
        pal.setColor(role, QColor(c))
    app.setPalette(pal)
    fam = T.load_fonts()
    app.setFont(QFont(fam, 10))
    app.setStyleSheet(T.qss())
    w = MainWindow()
    w.show()
    return app.exec()
