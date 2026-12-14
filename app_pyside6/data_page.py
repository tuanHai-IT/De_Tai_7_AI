"""data_tab.py - Tab 1: Quản lý dữ liệu đầu vào (bộ mẫu, sinh ngẫu nhiên, mở/lưu JSON)."""
from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QGroupBox, QFormLayout, QComboBox,
                             QPushButton, QSpinBox, QDoubleSpinBox, QLabel, QTabWidget, QTableWidget,
                             QTableWidgetItem, QFileDialog, QMessageBox, QCheckBox, QHeaderView, QScrollArea)

from core.problem import PRESETS, make_preset, generate_problem, SchedulingProblem


class DataPage(QWidget):
    problem_changed = Signal(object)

    def __init__(self):
        super().__init__()
        self.problem = None
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(20)

        # ---------------- Cột trái: điều khiển ----------------
        left = QVBoxLayout()
        g1 = QGroupBox("Bộ dữ liệu mẫu")
        f1 = QVBoxLayout(g1)
        self.cb_preset = QComboBox()
        self.cb_preset.addItems(PRESETS.keys())
        self.cb_preset.setCurrentText("Vừa")
        b_load = QPushButton("Tải bộ dữ liệu mẫu")
        b_load.clicked.connect(self.load_preset)
        f1.addWidget(self.cb_preset)
        f1.addWidget(b_load)
        left.addWidget(g1)

        g2 = QGroupBox("Sinh dữ liệu ngẫu nhiên")
        f2 = QFormLayout(g2)
        self.sp = {}
        for key, label, lo, hi, val in [
            ("n_groups", "Số lớp sinh viên", 1, 40, 5),
            ("courses_per_group", "Số học phần / lớp", 1, 10, 5),
            ("n_teachers", "Số giảng viên", 1, 80, 10),
            ("n_lt_rooms", "Số phòng lý thuyết", 1, 30, 4),
            ("n_th_rooms", "Số phòng thực hành", 0, 10, 1),
            ("n_days", "Số ngày / tuần", 1, 7, 5),
            ("n_periods", "Số ca / ngày", 1, 6, 4),
            ("busy_slots_per_teacher", "Số khung giờ GV bận", 0, 10, 2),
            ("seed", "Seed ngẫu nhiên", 0, 99999, 7)]:
            s = QSpinBox()
            s.setRange(lo, hi)
            s.setValue(val)
            self.sp[key] = s
            f2.addRow(label, s)
        self.sp_lab = QDoubleSpinBox(); self.sp_lab.setRange(0, 1); self.sp_lab.setSingleStep(0.05); self.sp_lab.setValue(0.2)
        self.sp_two = QDoubleSpinBox(); self.sp_two.setRange(0, 1); self.sp_two.setSingleStep(0.05); self.sp_two.setValue(0.4)
        f2.addRow("Tỷ lệ HP thực hành", self.sp_lab)
        f2.addRow("Tỷ lệ HP 2 buổi/tuần", self.sp_two)
        b_gen = QPushButton("Sinh dữ liệu"); b_gen.setObjectName("primary")
        b_gen.clicked.connect(self.generate)
        f2.addRow(b_gen)
        left.addWidget(g2)

        g3 = QGroupBox("Tệp dữ liệu")
        f3 = QVBoxLayout(g3)
        b_open = QPushButton("Mở tệp JSON...")
        b_open.clicked.connect(self.open_json)
        b_save = QPushButton("Lưu tệp JSON...")
        b_save.clicked.connect(self.save_json)
        f3.addWidget(b_open)
        f3.addWidget(b_save)
        left.addWidget(g3)

        self.chk_filter = QCheckBox("Lọc miền giá trị bằng ràng buộc đơn\n(H4 sức chứa, H5 loại phòng,\n H6 giảng viên bận)")
        self.chk_filter.setChecked(True)
        self.chk_filter.toggled.connect(self._toggle_filter)
        left.addWidget(self.chk_filter)
        left.addStretch()
        left.setSpacing(14)
        lw = QWidget(); lw.setLayout(left)
        sc = QScrollArea(); sc.setWidget(lw); sc.setWidgetResizable(True); sc.setFixedWidth(330)
        root.addWidget(sc)

        # ---------------- Cột phải: hiển thị ----------------
        right = QVBoxLayout()
        self.lb_summary = QLabel("Chưa có dữ liệu")
        self.lb_summary.setWordWrap(True)
        self.lb_summary.setStyleSheet("font-weight:500; font-size:13px; padding:9px 12px;"
                                      "background:#EEF2FF; color:#1C2E99; border-radius:12px;")
        right.addWidget(self.lb_summary)
        info = QLabel(
            "<b>Phát biểu bài toán (CSP):</b> Biến X = các buổi học; Miền D = (khung giờ, phòng); "
            "Ràng buộc cứng: H1 trùng phòng, H2 trùng giảng viên, H3 trùng lớp SV, H4 sức chứa, "
            "H5 loại phòng, H6 GV bận. Ràng buộc mềm: S1 các buổi của 1 học phần khác ngày, "
            "S2 không có ca trống xen giữa trong ngày.<br>"
            "<b>cost = 100 × (vi phạm cứng) + 1 × (vi phạm mềm); Fitness = 1 / (1 + cost)</b>")
        info.setWordWrap(True)
        info.setStyleSheet("background:white; color:#344054; border:1px solid #E4E7EC; border-radius:14px; padding:14px 16px;")
        right.addWidget(info)
        self.tabs = QTabWidget()
        self.tb_courses, self.tb_rooms, self.tb_teachers = QTableWidget(), QTableWidget(), QTableWidget()
        for tb, name in [(self.tb_courses, "Học phần"), (self.tb_rooms, "Phòng học"),
                         (self.tb_teachers, "Giảng viên")]:
            tb.setEditTriggers(QTableWidget.NoEditTriggers)
            tb.setAlternatingRowColors(True)
            tb.verticalHeader().setVisible(False)
            self.tabs.addTab(tb, name)
        right.addWidget(self.tabs)
        root.addLayout(right)

    # ------------------------------------------------------------------
    def set_problem(self, p):
        p.set_domain_filter(self.chk_filter.isChecked())
        self.problem = p
        self.lb_summary.setText(p.summary())
        self._fill(self.tb_courses, ["Mã HP", "Tên học phần", "Giảng viên", "Lớp SV", "Sĩ số", "Số buổi", "Loại phòng"],
                   [[c.id, c.name, f"{c.teacher} - {p.teacher_name(c.teacher)}", c.group, c.students,
                     c.sessions, c.room_type] for c in p.courses])
        self._fill(self.tb_rooms, ["Phòng", "Sức chứa", "Loại"],
                   [[r.id, r.capacity, r.type] for r in p.rooms])
        self._fill(self.tb_teachers, ["Mã GV", "Họ tên", "Khung giờ bận"],
                   [[t.id, t.name, "; ".join(p.slot_name(s) for s in t.unavailable)] for t in p.teachers])
        self.problem_changed.emit(p)

    @staticmethod
    def _fill(tb, headers, rows):
        tb.clear()
        tb.setColumnCount(len(headers))
        tb.setHorizontalHeaderLabels(headers)
        tb.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                it = QTableWidgetItem(str(v))
                if isinstance(v, int):
                    it.setTextAlignment(Qt.AlignCenter)
                tb.setItem(i, j, it)
        tb.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        tb.horizontalHeader().setStretchLastSection(True)

    def load_preset(self):
        self.set_problem(make_preset(self.cb_preset.currentText()))

    def generate(self):
        kw = {k: s.value() for k, s in self.sp.items()}
        p = generate_problem(lab_ratio=self.sp_lab.value(), two_session_ratio=self.sp_two.value(),
                             name=f"Ngẫu nhiên (seed {kw['seed']})", **kw)
        self.set_problem(p)

    def open_json(self):
        path, _ = QFileDialog.getOpenFileName(self, "Mở dữ liệu", "data", "JSON (*.json)")
        if path:
            try:
                self.set_problem(SchedulingProblem.load(path))
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không đọc được tệp:\n{e}")

    def save_json(self):
        if not self.problem:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Lưu dữ liệu", "data/du_lieu.json", "JSON (*.json)")
        if path:
            self.problem.save(path)

    def _toggle_filter(self, on):
        if self.problem:
            self.set_problem(self.problem)
