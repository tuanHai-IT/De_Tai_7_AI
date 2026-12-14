"""schedule_page.py - Trang chính "Lịch": thời khóa biểu làm trung tâm, bảng tham số bên phải,
thanh điều khiển nổi ở đáy. Khi chạy, lịch được vẽ lại liên tục từ lời giải tốt nhất hiện tại
nên người xem thấy thuật toán "lấp dần" thời khóa biểu."""
import csv
import datetime
import random

from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QWidget, QFrame, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel, QComboBox,
                               QPushButton, QSpinBox, QDoubleSpinBox, QStackedWidget, QDialog, QFileDialog,
                               QGraphicsOpacityEffect, QSizePolicy, QScrollArea)

from core.ga import GeneticAlgorithm
from core.csa import CrowSearchAlgorithm
from core.problem import DAY_NAMES, PERIOD_NAMES
from . import theme as T
from .workers import AlgoWorker, PlotWidget

DAY_SHORT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
PERIOD_TIME = ["07:00", "09:00", "13:00", "15:00", "17:00", "19:00"]
H_LABEL = {"H1": "Trùng phòng", "H2": "Trùng giảng viên", "H3": "Trùng lớp", "H4": "Phòng nhỏ",
           "H5": "Sai loại phòng", "H6": "GV bận"}


# =============================================================================
# Thẻ một buổi học và lưới thời khóa biểu
# =============================================================================
class SessionCard(QFrame):
    def __init__(self, p, i, sol, problem_label, conflict=None, compact=False):
        super().__init__()
        bg, fg, bar = T.CARD_COLORS[p.s_course[i] % len(T.CARD_COLORS)]
        c = p.courses[p.s_course[i]]
        slot, room = sol[i]
        self.setObjectName("card")
        border = f"border:2px solid {T.RED}; border-left:5px solid {T.RED};" if conflict else f"border:none; border-left:4px solid {bar};"
        self.setStyleSheet(f"QFrame#card{{background:{bg}; border-radius:12px; {border}}}")
        v = QVBoxLayout(self); v.setContentsMargins(10, 8, 10, 8); v.setSpacing(3)
        per = slot % p.n_periods
        meta = QLabel(f"{PERIOD_TIME[per]}, {p.rooms[room].id}")
        meta.setStyleSheet(f"color:{fg}; font-size:11px; font-weight:600; background:rgba(255,255,255,0.6);"
                           "border-radius:6px; padding:1px 6px;")
        top = QHBoxLayout(); top.setSpacing(4); top.addWidget(meta); top.addStretch()
        if conflict:
            badge = QLabel(conflict)
            badge.setStyleSheet(f"background:{T.RED}; color:white; border-radius:9px; padding:1px 7px;"
                                "font-size:10px; font-weight:700;")
            top.addWidget(badge)
        v.addLayout(top)
        name = QLabel(c.name if not compact else p.session_label(i)); name.setWordWrap(True)
        name.setStyleSheet(f"color:{fg}; font-size:{12 if compact else 13}px; font-weight:700;")
        v.addWidget(name)
        sub = QLabel(problem_label); sub.setStyleSheet(f"color:{fg}; font-size:11px;"); sub.setWordWrap(True)
        v.addWidget(sub)
        self.setToolTip(f"{p.session_label(i)}: {c.name}\nGV {p.teacher_name(c.teacher)}, lớp {c.group}, "
                        f"phòng {p.rooms[room].id}\n{p.slot_name(slot)}")


class TimetableGrid(QWidget):
    def __init__(self):
        super().__init__()
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(8); self.grid.setVerticalSpacing(8)
        self._prev = set()
        self._anims = []

    def _clear(self):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w:
                w.deleteLater()

    def show_schedule(self, p, sol, selected, view, animate=True):
        """selected: tập chỉ số buổi học cần hiện; view: 0 lớp, 1 GV, 2 phòng, 3 toàn bộ."""
        self._clear()
        self._anims = []
        today = datetime.date.today().weekday()
        self.grid.setColumnMinimumWidth(0, 52)
        self.grid.addWidget(QWidget(), 0, 0)
        for d in range(p.n_days):
            hb = QWidget(); h = QHBoxLayout(hb); h.setContentsMargins(2, 0, 2, 0)
            is_today = d == today
            a = QLabel(DAY_NAMES[d]); a.setAlignment(Qt.AlignCenter)
            a.setFixedHeight(28)
            a.setStyleSheet("border-radius:14px; padding:0 14px; font-weight:700; font-size:13px;"
                            + (f"background:{T.CORAL}; color:white;" if is_today else f"color:{T.INK};"))
            h.addWidget(a); h.addStretch()
            self.grid.addWidget(hb, 0, d + 1)
            self.grid.setColumnStretch(d + 1, 1)
        conflicts = {}
        if sol is not None:
            for code, _, idx in p.violations(sol):
                if code.startswith("H"):
                    for i in idx:
                        conflicts.setdefault(i, H_LABEL[code])
        cells = {}
        if sol is not None:
            for i in selected:
                cells.setdefault(sol[i][0], []).append(i)
        new_keys = set()
        for per in range(p.n_periods):
            t = QLabel(PERIOD_TIME[per]); t.setAlignment(Qt.AlignRight | Qt.AlignTop)
            t.setStyleSheet(f"color:{T.FAINT}; font-size:11px; font-weight:500; padding-right:6px;")
            self.grid.addWidget(t, per + 1, 0)
            self.grid.setRowStretch(per + 1, 1)
            for d in range(p.n_days):
                slot = d * p.n_periods + per
                idxs = cells.get(slot, [])
                box = QFrame(); box.setObjectName("cell")
                bl = QVBoxLayout(box); bl.setContentsMargins(0, 0, 0, 0); bl.setSpacing(4)
                if not idxs:
                    box.setStyleSheet(f"QFrame#cell{{border:1px dashed {T.LINE}; border-radius:12px; background:#FCFCFD;}}")
                else:
                    box.setStyleSheet("QFrame#cell{background:transparent; border:none;}")
                    compact = len(idxs) > 1
                    for i in idxs[:3]:
                        c = p.courses[p.s_course[i]]
                        lab = {0: p.teacher_name(c.teacher), 1: f"Lớp {c.group}",
                               2: f"Lớp {c.group}", 3: f"{c.group}, {p.teacher_name(c.teacher)}"}[view]
                        card = SessionCard(p, i, sol, lab, conflicts.get(i), compact)
                        bl.addWidget(card, 1)
                        key = (i, slot, sol[i][1])
                        new_keys.add(key)
                        if animate and key not in self._prev:
                            eff = QGraphicsOpacityEffect(card); card.setGraphicsEffect(eff)
                            an = QPropertyAnimation(eff, b"opacity", card)
                            an.setDuration(420); an.setStartValue(0.0); an.setEndValue(1.0)
                            an.setEasingCurve(QEasingCurve.OutCubic)
                            an.finished.connect(lambda c=card: c.setGraphicsEffect(None))
                            an.start(); self._anims.append(an)
                    if len(idxs) > 3:
                        more = QLabel(f"+{len(idxs) - 3} buổi khác"); more.setStyleSheet(f"color:{T.MUTED}; font-size:11px;")
                        bl.addWidget(more)
                box.setMinimumHeight(96)
                self.grid.addWidget(box, per + 1, d + 1)
        self._prev = new_keys


# =============================================================================
# Bảng tham số bên phải
# =============================================================================
class Inspector(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("panel")
        self.setFixedWidth(312)
        v = QVBoxLayout(self); v.setContentsMargins(20, 20, 20, 20); v.setSpacing(16)
        top = QHBoxLayout()
        top.addWidget(T.label("Tham số", "h2")); top.addStretch()
        top.addWidget(QLabel("Seed"))
        self.seed = QSpinBox(); self.seed.setRange(0, 999999); self.seed.setValue(42); self.seed.setFixedWidth(84)
        self.seed.setToolTip("0 = ngẫu nhiên mỗi lần chạy")
        top.addWidget(self.seed)
        v.addLayout(top)

        self.seg = T.Segmented(["Di truyền", "Bầy quạ"], light=True)
        v.addWidget(self.seg)
        self.stack = QStackedWidget()
        v.addWidget(self.stack)

        # ---- GA
        ga = QWidget(); g = QVBoxLayout(ga); g.setContentsMargins(0, 4, 0, 0); g.setSpacing(16)
        self.ga_n = T.ParamSlider("Quần thể n", 10, 200, 10, 50)
        self.ga_gen = T.ParamSlider("Số thế hệ", 50, 2000, 50, 300)
        self.ga_rco = T.ParamSlider("Lai ghép rco", 0, 1, 0.05, 0.8, 2)
        self.ga_rmu = T.ParamSlider("Đột biến rmu", 0, 1, 0.05, 0.3, 2)
        for w in (self.ga_n, self.ga_gen, self.ga_rco, self.ga_rmu):
            g.addWidget(w)
        row = QHBoxLayout()
        self.ga_sel = QComboBox(); self.ga_sel.addItems(["roulette", "tournament"])
        self.ga_cx = QComboBox(); self.ga_cx.addItems(["1 điểm", "2 điểm", "đồng nhất"]); self.ga_cx.setCurrentText("2 điểm")
        for lab, w in (("Chọn lọc", self.ga_sel), ("Lai ghép", self.ga_cx)):
            col = QVBoxLayout(); col.setSpacing(4); col.addWidget(T.label(lab, "muted")); col.addWidget(w); row.addLayout(col)
        g.addLayout(row)
        sw = QFrame(); sw.setObjectName("soft"); sw.setStyleSheet("QFrame#soft{background:#EEF2FF; border-radius:12px;}")
        sl = QHBoxLayout(sw); sl.setContentsMargins(14, 10, 14, 10)
        t = QLabel("Giữ cá thể tốt nhất"); t.setStyleSheet("color:#1C2E99; font-weight:500;")
        self.ga_elit = T.Toggle(checked=True)
        sl.addWidget(t); sl.addStretch(); sl.addWidget(self.ga_elit)
        g.addWidget(sw)
        self.ga_theta = QDoubleSpinBox(); self.ga_theta.setRange(0, 1); self.ga_theta.setDecimals(4); self.ga_theta.setValue(1.0)
        rt = QHBoxLayout(); rt.addWidget(T.label("Ngưỡng fitness θ", "muted")); rt.addStretch(); rt.addWidget(self.ga_theta)
        g.addLayout(rt)
        g.addStretch()
        self.stack.addWidget(ga)

        # ---- CSA
        cs = QWidget(); c = QVBoxLayout(cs); c.setContentsMargins(0, 4, 0, 0); c.setSpacing(16)
        kw = dict(color=T.GRAPE, tint="#F1EBFF", object_name="csa")
        self.csa_N = T.ParamSlider("Số con quạ N", 10, 200, 10, 50, **kw)
        self.csa_iter = T.ParamSlider("Số vòng lặp", 50, 2000, 50, 300, **kw)
        self.csa_AP = T.ParamSlider("Xác suất nhận biết AP", 0, 1, 0.05, 0.1, 2, **kw)
        self.csa_fl = T.ParamSlider("Độ dài bước bay fl", 0, 4, 0.1, 2.0, 1, **kw)
        self.csa_ratio = T.ParamSlider("Tỷ lệ gen bay ngẫu nhiên", 0.05, 1, 0.05, 0.2, 2, **kw)
        for w in (self.csa_N, self.csa_iter, self.csa_AP, self.csa_fl, self.csa_ratio):
            c.addWidget(w)
        rm = QHBoxLayout(); rm.addWidget(T.label("Kiểu bay ngẫu nhiên", "muted")); rm.addStretch()
        self.csa_mode = QComboBox(); self.csa_mode.addItems(["một phần", "toàn phần"]); rm.addWidget(self.csa_mode)
        c.addLayout(rm)
        c.addStretch()
        self.stack.addWidget(cs)
        self.seg.changed.connect(self.stack.setCurrentIndex)

        fair = QFrame(); fair.setStyleSheet("QFrame{background:#FFF6E0; border-radius:12px;}")
        fl = QHBoxLayout(fair); fl.setContentsMargins(14, 10, 14, 10)
        ft = QLabel("Cùng ngân sách cho\nGA và CSA"); ft.setStyleSheet("color:#7A4300; font-size:12px; font-weight:500;")
        self.fair = T.Toggle(checked=True, color=T.SUN)
        fl.addWidget(ft); fl.addStretch(); fl.addWidget(self.fair)
        v.addWidget(fair)
        self.b_chart = QPushButton("Xem biểu đồ hội tụ")
        v.addWidget(self.b_chart)

        self.fair.toggled.connect(self._sync)
        self.ga_n.valueChanged.connect(self._sync)
        self.ga_gen.valueChanged.connect(self._sync)
        self._sync()

    def _sync(self, *_):
        on = self.fair.isChecked()
        for w in (self.csa_N, self.csa_iter):
            w.setEnabled(not on)
        if on:
            self.csa_N.setValue(self.ga_n.value())
            self.csa_iter.setValue(self.ga_gen.value())

    def ga_params(self):
        return dict(n=self.ga_n.value(), rco=self.ga_rco.value(), rmu=self.ga_rmu.value(),
                    theta=self.ga_theta.value(), max_gen=self.ga_gen.value(),
                    selection=self.ga_sel.currentText(), crossover=self.ga_cx.currentText(),
                    elitism=self.ga_elit.isChecked())

    def csa_params(self):
        return dict(N=self.csa_N.value(), AP=self.csa_AP.value(), fl=self.csa_fl.value(),
                    max_iter=self.csa_iter.value(), flight_mode=self.csa_mode.currentText(),
                    random_ratio=self.csa_ratio.value())


# =============================================================================
# Thanh điều khiển nổi
# =============================================================================
class Dock(T.GradientFrame):
    play = Signal()
    stop = Signal()

    def __init__(self):
        super().__init__([(0, "#2B3FD6"), (0.45, T.BLUE), (1, T.GRAPE)])
        self.setFixedHeight(64)
        h = QHBoxLayout(self); h.setContentsMargins(10, 10, 12, 10); h.setSpacing(16)
        self.b_main = QPushButton("▶"); self.b_main.setFixedSize(44, 44); self.b_main.setCursor(Qt.PointingHandCursor)
        self.b_main.setStyleSheet(f"QPushButton{{background:white; color:{T.BLUE}; border:none; border-radius:22px;"
                                  "font-size:16px; font-weight:800; padding:0;} QPushButton:hover{background:#EEF2FF;}")
        self.b_main.setToolTip("Chạy cả hai thuật toán")
        self.b_main.clicked.connect(self._main)
        h.addWidget(self.b_main)
        self.gen = self._stat("Vòng lặp", "0")
        h.addLayout(self.gen[0])
        sep = QFrame(); sep.setFixedSize(1, 32); sep.setStyleSheet("background:rgba(255,255,255,0.3);")
        h.addWidget(sep)
        self.ga = self._algo("GA", "#7CF0CC"); h.addLayout(self.ga[0])
        self.csa = self._algo("CSA", "#FFD27A"); h.addLayout(self.csa[0])
        self.b_again = QPushButton("Xếp lịch"); self.b_again.setCursor(Qt.PointingHandCursor)
        self.b_again.setStyleSheet(f"QPushButton{{background:white; color:{T.BLUE}; border:none; border-radius:20px;"
                                   "padding:9px 18px; font-weight:700;} QPushButton:hover{background:#EEF2FF;}"
                                   "QPushButton:disabled{background:rgba(255,255,255,0.5);}")
        self.b_again.clicked.connect(self.play.emit)
        h.addWidget(self.b_again)
        self.running = False
        T.shadow(self, 34, 90, 12, T.BLUE)

    def _stat(self, title, value):
        v = QVBoxLayout(); v.setSpacing(0)
        a = QLabel(title); a.setStyleSheet("color:#DCE4FF; font-size:11px;")
        b = QLabel(value); b.setStyleSheet("color:white; font-size:15px; font-weight:700;")
        b.setMinimumWidth(90)
        v.addWidget(a); v.addWidget(b)
        return v, b

    def _algo(self, name, color):
        h = QHBoxLayout(); h.setSpacing(10)
        dot = QLabel(); dot.setFixedSize(9, 9); dot.setStyleSheet(f"background:{color}; border-radius:4px;")
        v = QVBoxLayout(); v.setSpacing(0)
        a = QLabel(name); a.setStyleSheet("color:#DCE4FF; font-size:11px;")
        b = QLabel("–"); b.setStyleSheet("color:white; font-size:15px; font-weight:700;"); b.setMinimumWidth(78)
        v.addWidget(a); v.addWidget(b)
        sp = T.Sparkline(color)
        h.addWidget(dot); h.addLayout(v); h.addWidget(sp)
        return h, b, sp

    def _main(self):
        (self.stop if self.running else self.play).emit()

    def set_running(self, on):
        self.running = on
        self.b_main.setText("■" if on else "▶")
        self.b_main.setToolTip("Dừng" if on else "Chạy cả hai thuật toán")
        self.b_again.setEnabled(not on)


# =============================================================================
# Trang Lịch
# =============================================================================
class SchedulePage(QWidget):
    result_ready = Signal(object)
    status_changed = Signal(str)

    def __init__(self):
        super().__init__()
        self.problem = None
        self.results = {}
        self.live = {}          # lời giải đang chạy theo thuật toán
        self.curves = {}
        self.worker = None
        self.shown_algo = "GA"

        root = QHBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(12)
        self.main = T.panel()
        mv = QVBoxLayout(self.main); mv.setContentsMargins(22, 20, 22, 100); mv.setSpacing(14)

        head = QHBoxLayout(); head.setSpacing(12)
        self.title = T.label("Lịch", "h1")
        self.status = T.chip("Sẵn sàng", "#F2F4F7", T.TEXT2)
        head.addWidget(self.title); head.addWidget(self.status); head.addStretch()
        self.view = T.Segmented(["Lớp", "Giảng viên", "Phòng", "Toàn bộ"])
        head.addWidget(self.view)
        self.entity = QComboBox(); self.entity.setMinimumWidth(190)
        head.addWidget(self.entity)
        mv.addLayout(head)

        sub = QHBoxLayout(); sub.setSpacing(10)
        self.algo = T.Segmented(["Lịch của GA", "Lịch của CSA"], light=True)
        sub.addWidget(self.algo)
        self.stats = QHBoxLayout(); self.stats.setSpacing(8)
        sub.addLayout(self.stats)
        sub.addStretch()
        self.b_export = QPushButton("Xuất lịch")
        sub.addWidget(self.b_export)
        mv.addLayout(sub)

        self.grid = TimetableGrid()
        sc = QScrollArea(); sc.setWidget(self.grid); sc.setWidgetResizable(True)
        mv.addWidget(sc, 1)
        root.addWidget(self.main, 1)

        self.inspector = Inspector()
        root.addWidget(self.inspector)

        self.dock = Dock()
        self.dock.setParent(self)
        self.dock.play.connect(lambda: self.start(["GA", "CSA"]))
        self.dock.stop.connect(self.stop)

        self.view.changed.connect(self._fill_entities)
        self.entity.currentIndexChanged.connect(lambda *_: self.refresh(False))
        self.algo.changed.connect(self._algo_changed)
        self.b_export.clicked.connect(self.export_csv)
        self.inspector.b_chart.clicked.connect(self.show_chart)

    # ---------------------------------------------------------------- bố cục
    def resizeEvent(self, e):
        super().resizeEvent(e)
        w = min(self.dock.sizeHint().width() + 20, self.main.width() - 40)
        self.dock.setFixedWidth(max(w, 300))
        x = self.main.x() + (self.main.width() - self.dock.width()) // 2
        self.dock.move(x, self.height() - self.dock.height() - 22)
        self.dock.raise_()

    # ---------------------------------------------------------------- dữ liệu
    def ga_params(self):
        return self.inspector.ga_params()

    def csa_params(self):
        return self.inspector.csa_params()

    def set_problem(self, p):
        self.problem = p
        self.results.clear(); self.live.clear(); self.curves.clear()
        self.dock.gen[1].setText("0")
        for d in (self.dock.ga, self.dock.csa):
            d[1].setText("–"); d[2].set_values([])
        self._set_status("idle")
        self._fill_entities()

    def _fill_entities(self, *_):
        p = self.problem
        self.entity.blockSignals(True)
        self.entity.clear()
        if p:
            v = self.view.index()
            if v == 0:
                self.entity.addItems([f"Lớp {g}" for g in p.groups])
            elif v == 1:
                for t in sorted({c.teacher for c in p.courses}):
                    self.entity.addItem(p.teacher_name(t), t)
            elif v == 2:
                for r in p.rooms:
                    self.entity.addItem(f"Phòng {r.id} ({r.type}, {r.capacity} chỗ)")
        self.entity.setVisible(self.view.index() != 3)
        self.entity.blockSignals(False)
        self.refresh(False)

    def _algo_changed(self, i):
        self.shown_algo = ["GA", "CSA"][i]
        self.refresh(False)

    def _current_solution(self):
        name = self.shown_algo
        if name in self.live:
            return self.live[name]
        r = self.results.get(name)
        return r.best_solution if r else None

    def _selected(self, sol):
        p, v, k = self.problem, self.view.index(), self.entity.currentIndex()
        if v == 3 or k < 0:
            return list(range(p.n_genes))
        if v == 0:
            g = p.groups[k]
            return [i for i in range(p.n_genes) if p.groups[p.s_group[i]] == g]
        if v == 1:
            t = self.entity.currentData()
            return [i for i in range(p.n_genes) if p.courses[p.s_course[i]].teacher == t]
        return [i for i in range(p.n_genes) if sol and sol[i][1] == k]

    def refresh(self, animate=True):
        p = self.problem
        if not p:
            return
        sol = self._current_solution()
        sel = self._selected(sol) if sol else []
        self.title.setText(self.entity.currentText() if self.view.index() != 3 else "Toàn bộ lịch")
        self.grid.show_schedule(p, sol, sel, self.view.index(), animate)
        self._update_stats(sol, sel)

    def _update_stats(self, sol, sel):
        while self.stats.count():
            w = self.stats.takeAt(0).widget()
            if w:
                w.deleteLater()
        if sol is None:
            self.stats.addWidget(T.chip("Chưa có lịch, bấm ▶ ở thanh dưới để xếp", "#F2F4F7", T.MUTED, False))
            return
        p = self.problem
        sset = set(sel)
        count = {"H1": 0, "H2": 0, "H3": 0, "other": 0, "S": 0}
        for code, _, idx in p.violations(sol):
            if idx and not sset.intersection(idx):
                continue
            if code in count:
                count[code] += 1
            elif code.startswith("H"):
                count["other"] += 1
            else:
                count["S"] += 1
        items = [(f"{len(sel)} buổi", "#EEF2FF", T.BLUE),
                 (f"{count['H1']} trùng phòng", "#FFF0ED" if count["H1"] else "#E8FAF3", T.RED if count["H1"] else T.MINT),
                 (f"{count['H2']} trùng GV", "#FFF0ED" if count["H2"] else "#E8FAF3", T.RED if count["H2"] else T.MINT),
                 (f"{count['H3']} trùng lớp", "#FFF0ED" if count["H3"] else "#E8FAF3", T.RED if count["H3"] else T.MINT),
                 (f"{count['S']} vi phạm mềm", "#FFF6E0", "#B86E00")]
        for text, bg, fg in items:
            self.stats.addWidget(T.chip(text, bg, fg))

    # ---------------------------------------------------------------- chạy
    def _set_status(self, key):
        txt, bg, fg = {"idle": ("Sẵn sàng", "#F2F4F7", T.TEXT2),
                       "busy": ("● Đang xếp lịch", "#D1FADF", "#05603A"),
                       "done": ("Hoàn tất", "#EEF2FF", T.BLUE)}[key]
        self.status.setText(txt)
        self.status.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:11px; padding:3px 10px;"
                                  "font-size:12px; font-weight:700;")
        self.status_changed.emit(key)

    def start(self, names):
        if not self.problem or (self.worker and self.worker.isRunning()):
            return
        seed = self.inspector.seed.value() or random.randrange(1, 10 ** 6)
        algos = []
        for n in names:
            if n == "GA":
                algos.append(GeneticAlgorithm(self.problem, seed=seed, **self.ga_params()))
            else:
                algos.append(CrowSearchAlgorithm(self.problem, seed=seed, **self.csa_params()))
            self.curves[n] = []
            self.results.pop(n, None)
            d = self.dock.ga if n == "GA" else self.dock.csa
            d[1].setText("–"); d[2].set_values([])
        self.worker = AlgoWorker(algos, solution_every=5)
        self.worker.progress.connect(self._on_progress)
        self.worker.solution.connect(self._on_solution)
        self.worker.result_ready.connect(self._on_result)
        self.worker.all_done.connect(self._on_done)
        self.dock.set_running(True)
        self._set_status("busy")
        self.worker.start()

    def stop(self):
        if self.worker:
            self.worker.stop()

    def _on_progress(self, name, it, best, avg):
        self.curves.setdefault(name, []).append((it, best, avg))
        d = self.dock.ga if name == "GA" else self.dock.csa
        d[1].setText(f"cost {best:g}")
        if it % 3 == 0:
            d[2].set_values([b for _, b, _ in self.curves[name]])
        self.dock.gen[1].setText(f"{it}")

    def _on_solution(self, name, it, sol):
        self.live[name] = sol
        if self.shown_algo != name:
            self.algo.set_index(0 if name == "GA" else 1)
            self.shown_algo = name
        self.refresh(True)

    def _on_result(self, res):
        self.results[res.algorithm] = res
        self.live.pop(res.algorithm, None)
        d = self.dock.ga if res.algorithm == "GA" else self.dock.csa
        d[1].setText(f"cost {res.best_cost:g}")
        d[2].set_values(res.history_best)
        self.refresh(True)
        self.result_ready.emit(res)

    def _on_done(self):
        self.dock.set_running(False)
        self._set_status("done")
        if "GA" in self.results:
            self.algo.set_index(0); self.shown_algo = "GA"; self.refresh(False)

    # ---------------------------------------------------------------- tiện ích
    def show_chart(self):
        dlg = QDialog(self); dlg.setWindowTitle("Đường cong hội tụ"); dlg.resize(820, 480)
        v = QVBoxLayout(dlg)
        pw = PlotWidget(height=4); v.addWidget(pw)
        ax = pw.figure.add_subplot(111)
        for name, pts in self.curves.items():
            if pts:
                xs = [a for a, _, _ in pts]
                ax.plot(xs, [b for _, b, _ in pts], color=T.ALGO_COLORS[name], label=f"{name} - tốt nhất")
                ax.plot(xs, [c for _, _, c in pts], color=T.ALGO_COLORS[name], ls="--", lw=1.2, alpha=.45,
                        label=f"{name} - trung bình")
        ax.set_yscale("symlog", linthresh=10)
        ax.set_xlabel("Thế hệ (GA) / Vòng lặp (CSA)"); ax.set_ylabel("Cost")
        if self.curves:
            ax.legend(loc="upper right", fontsize=8)
        pw.draw()
        dlg.exec()

    def export_csv(self):
        res = self.results.get(self.shown_algo)
        if not res:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Xuất thời khóa biểu", f"results/tkb_{res.algorithm}.csv", "CSV (*.csv)")
        if not path:
            return
        p = self.problem
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["Buổi", "Học phần", "Lớp SV", "Giảng viên", "Ngày", "Ca", "Phòng"])
            for i, (slot, room) in sorted(enumerate(res.best_solution), key=lambda x: x[1][0]):
                c = p.courses[p.s_course[i]]
                d, per = divmod(slot, p.n_periods)
                w.writerow([p.session_label(i), c.name, c.group, p.teacher_name(c.teacher),
                            DAY_NAMES[d], PERIOD_NAMES[per], p.rooms[room].id])
