"""experiment_tab.py - Tab 4: Thực nghiệm & so sánh hiệu năng GA vs CSA."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout, QComboBox,
                             QSpinBox, QLineEdit, QPushButton, QProgressBar, QTableWidget,
                             QTableWidgetItem, QHeaderView, QSplitter, QLabel, QFileDialog, QListWidget,
                             QAbstractItemView)

from core import experiments as ex
from core.problem import PRESETS
from .workers import PlotWidget, TaskWorker
from . import theme as T
from .theme import ALGO_COLORS

SENS_DEFAULTS = {
    ("GA", "rmu"): "0.05, 0.1, 0.2, 0.3, 0.5, 0.8",
    ("GA", "rco"): "0.2, 0.4, 0.6, 0.8, 0.95",
    ("GA", "n"): "10, 20, 50, 100",
    ("GA", "selection"): "roulette, tournament",
    ("GA", "crossover"): "1 điểm, 2 điểm, đồng nhất",
    ("CSA", "AP"): "0.0, 0.05, 0.1, 0.2, 0.4, 0.7",
    ("CSA", "fl"): "0.5, 1.0, 1.5, 2.0, 3.0",
    ("CSA", "N"): "10, 20, 50, 100",
    ("CSA", "flight_mode"): "một phần, toàn phần",
}
LABELS = {"runs": "Số lần chạy", "best": "Cost tốt nhất", "mean": "Cost TB", "std": "Độ lệch chuẩn",
          "worst": "Cost tệ nhất", "feasible_rate": "% khả thi", "mean_hard": "Vi phạm cứng TB",
          "mean_soft": "Vi phạm mềm TB", "mean_iters": "Vòng lặp TB", "mean_evals": "Số đánh giá TB",
          "mean_time": "Thời gian TB (s)", "dataset": "Bộ dữ liệu", "n_genes": "Số buổi học",
          "algorithm": "Thuật toán", "param": "Tham số", "value": "Giá trị"}


class ExperimentPage(QWidget):
    status_changed = Signal(str)

    def __init__(self, run_tab):
        super().__init__()
        self.run_tab = run_tab        # lấy tham số đang thiết lập ở tab Chạy
        self.problem = None
        self.worker = None
        self.rows = []
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(20)

        # ---------------- Cấu hình ----------------
        left = QVBoxLayout()
        g = QGroupBox("Cấu hình thực nghiệm")
        f = QFormLayout(g)
        self.cb_type = QComboBox()
        self.cb_type.addItems(["1. So sánh GA và CSA (dữ liệu hiện tại)",
                               "2. Khả năng mở rộng (nhiều bộ dữ liệu)",
                               "3. Độ nhạy tham số"])
        f.addRow(self.cb_type)
        self.sp_runs = QSpinBox(); self.sp_runs.setRange(1, 50); self.sp_runs.setValue(5)
        f.addRow("Số lần chạy lặp", self.sp_runs)
        self.lst_presets = QListWidget()
        self.lst_presets.addItems(PRESETS.keys())
        self.lst_presets.setSelectionMode(QAbstractItemView.MultiSelection)
        for i in range(self.lst_presets.count()):
            self.lst_presets.item(i).setSelected(True)
        self.lst_presets.setMaximumHeight(90)
        f.addRow("Bộ dữ liệu (TN 2)", self.lst_presets)
        self.cb_algo = QComboBox(); self.cb_algo.addItems(["GA", "CSA"])
        self.cb_param = QComboBox()
        self.ed_values = QLineEdit()
        f.addRow("Thuật toán (TN 3)", self.cb_algo)
        f.addRow("Tham số (TN 3)", self.cb_param)
        f.addRow("Các giá trị (TN 3)", self.ed_values)
        self.cb_algo.currentTextChanged.connect(self._fill_params)
        self.cb_param.currentTextChanged.connect(self._fill_values)
        self._fill_params()
        left.addWidget(g)
        note = QLabel("Tham số GA/CSA được lấy từ bảng Tham số ở trang Lịch. "
                      "Mỗi lần chạy lặp dùng một seed khác nhau; GA và CSA dùng chung seed.")
        note.setWordWrap(True)
        note.setObjectName("muted")
        left.addWidget(note)
        self.b_run = QPushButton("Chạy thực nghiệm"); self.b_run.setObjectName("primary")
        self.b_stop = QPushButton("Dừng"); self.b_stop.setObjectName("danger"); self.b_stop.setEnabled(False)
        self.b_csv = QPushButton("Xuất bảng kết quả CSV")
        self.pbar = QProgressBar()
        self.lb_status = QLabel()
        for w in (self.b_run, self.b_stop, self.pbar, self.lb_status, self.b_csv):
            left.addWidget(w)
        left.addStretch()
        self.b_run.clicked.connect(self.start)
        self.b_stop.clicked.connect(lambda: self.worker and self.worker.stop())
        self.b_csv.clicked.connect(self.export_csv)
        lw = QWidget(); lw.setLayout(left); lw.setFixedWidth(330)
        root.addWidget(lw)

        # ---------------- Kết quả ----------------
        split = QSplitter(Qt.Vertical)
        self.plot = PlotWidget(height=4)
        pc = T.panel(); pl = QVBoxLayout(pc); pl.setContentsMargins(14, 10, 14, 10); pl.addWidget(self.plot)
        split.addWidget(pc)
        self.tb = QTableWidget()
        self.tb.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tb.verticalHeader().setVisible(False)
        split.addWidget(self.tb)
        split.setSizes([450, 250])
        root.addWidget(split)

    # ------------------------------------------------------------------
    def _fill_params(self):
        self.cb_param.clear()
        self.cb_param.addItems([k[1] for k in SENS_DEFAULTS if k[0] == self.cb_algo.currentText()])

    def _fill_values(self):
        self.ed_values.setText(SENS_DEFAULTS.get((self.cb_algo.currentText(), self.cb_param.currentText()), ""))

    def set_problem(self, p):
        self.problem = p

    # ------------------------------------------------------------------
    def start(self):
        if not self.problem or (self.worker and self.worker.isRunning()):
            return
        ga_p, csa_p = self.run_tab.ga_params(), self.run_tab.csa_params()
        runs, kind = self.sp_runs.value(), self.cb_type.currentIndex()
        problem = self.problem
        if kind == 0:
            fn = lambda prog, stop: ("compare", ex.compare(problem, ga_p, csa_p, runs, progress=prog, stop_flag=stop))
        elif kind == 1:
            names = [i.text() for i in self.lst_presets.selectedItems()]
            names.sort(key=list(PRESETS).index)
            fn = lambda prog, stop: ("scale", ex.scalability(names, ga_p, csa_p, runs, progress=prog, stop_flag=stop))
        else:
            algo, param = self.cb_algo.currentText(), self.cb_param.currentText()
            vals = []
            for t in self.ed_values.text().split(","):
                t = t.strip()
                if not t:
                    continue
                try:
                    vals.append(int(t) if param in ("n", "N") else float(t))
                except ValueError:
                    vals.append(t)
            base = ga_p if algo == "GA" else csa_p
            fn = lambda prog, stop: ("sens", ex.sensitivity(problem, algo, base, param, vals, runs,
                                                            progress=prog, stop_flag=stop))
        self.worker = TaskWorker(fn)
        self.worker.progress.connect(self._on_progress)
        self.worker.done.connect(self._on_done)
        self.b_run.setEnabled(False); self.b_stop.setEnabled(True)
        self.pbar.setValue(0)
        self.status_changed.emit("busy")
        self.worker.start()

    def _on_progress(self, d, t, msg):
        self.pbar.setValue(int(100 * d / max(1, t)))
        self.lb_status.setText(msg)

    def _on_done(self, out):
        self.b_run.setEnabled(True); self.b_stop.setEnabled(False)
        self.lb_status.setText("Hoàn thành")
        self.status_changed.emit("done")
        kind, data = out
        if kind == "compare":
            summary, raw = data
            self.rows = [dict(algorithm=k, **v) for k, v in summary.items()]
            self._show_table(self.rows)
            self._plot_compare(summary, raw)
        elif kind == "scale":
            self.rows = data
            self._show_table(self.rows, ["dataset", "n_genes", "algorithm"])
            self._plot_scale(data)
        else:
            self.rows = data
            self._show_table(self.rows, ["algorithm", "param", "value"])
            self._plot_sens(data)

    def _show_table(self, rows, first=("algorithm",)):
        if not rows:
            self.tb.setRowCount(0)
            return
        keys = list(first) + [k for k in rows[0] if k not in first and k != "curve"]
        self.tb.setColumnCount(len(keys))
        self.tb.setHorizontalHeaderLabels([LABELS.get(k, k) for k in keys])
        self.tb.setRowCount(len(rows))
        for i, r in enumerate(rows):
            for j, k in enumerate(keys):
                it = QTableWidgetItem(str(r.get(k, "")))
                it.setTextAlignment(Qt.AlignCenter)
                self.tb.setItem(i, j, it)
        self.tb.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)

    # ------------------------------------------------------------------
    def _plot_compare(self, summary, raw):
        fig = self.plot.figure
        fig.clear()
        ax1, ax2, ax3 = fig.subplots(1, 3)
        names = list(raw.keys())
        ax1.boxplot([[r.best_cost for r in raw[n]] for n in names])
        ax1.set_xticks(range(1, len(names) + 1)); ax1.set_xticklabels(names)
        ax1.set_title("Phân bố cost cuối cùng")
        ax1.set_ylabel("Cost")
        for n in names:
            L = max(len(r.history_best) for r in raw[n])
            curves = [r.history_best + [r.history_best[-1]] * (L - len(r.history_best)) for r in raw[n]]
            mean = [sum(c) / len(c) for c in zip(*curves)]
            ax2.plot(mean, color=ALGO_COLORS[n], label=n)
        ax2.set_yscale("symlog", linthresh=10)
        ax2.set_title("Hội tụ trung bình")
        ax2.set_xlabel("Vòng lặp"); ax2.legend()
        ax3.bar(names, [summary[n]["mean_time"] for n in names], color=[ALGO_COLORS[n] for n in names], width=0.5)
        ax3.set_title("Thời gian chạy TB (s)")
        for a in (ax1, ax2, ax3):
            a.grid(alpha=0.3)
        self.plot.draw()

    def _plot_scale(self, rows):
        fig = self.plot.figure
        fig.clear()
        ax1, ax2, ax3 = fig.subplots(1, 3)
        for algo in ("GA", "CSA"):
            rs = [r for r in rows if r["algorithm"] == algo]
            x = [f"{r['dataset']}\n({r['n_genes']})" for r in rs]
            ax1.plot(x, [r["mean"] for r in rs], "o-", color=ALGO_COLORS[algo], label=algo)
            ax2.plot(x, [r["feasible_rate"] for r in rs], "o-", color=ALGO_COLORS[algo], label=algo)
            ax3.plot(x, [r["mean_time"] for r in rs], "o-", color=ALGO_COLORS[algo], label=algo)
        ax1.set_title("Cost trung bình")
        if max(r["mean"] for r in rows) > 100:
            ax1.set_yscale("symlog", linthresh=10)
        ax2.set_title("% lần chạy khả thi"); ax2.set_ylim(-5, 105)
        ax3.set_title("Thời gian TB (s)")
        for a in (ax1, ax2, ax3):
            a.grid(alpha=0.3); a.legend(); a.tick_params(axis="x", labelsize=7)
        self.plot.draw()

    def _plot_sens(self, rows):
        fig = self.plot.figure
        fig.clear()
        ax1, ax2 = fig.subplots(1, 2)
        if rows:
            algo, param = rows[0]["algorithm"], rows[0]["param"]
            x = [str(r["value"]) for r in rows]
            ax1.errorbar(x, [r["mean"] for r in rows], yerr=[r["std"] for r in rows], fmt="o-",
                         color=ALGO_COLORS[algo], capsize=4)
            ax1.set_title(f"{algo}: cost TB theo {param}")
            ax1.set_xlabel(param); ax1.set_ylabel("Cost")
            for r in rows:
                ax2.plot(r["curve"], label=f"{param} = {r['value']}")
            ax2.set_yscale("symlog", linthresh=10)
            ax2.set_title("Đường cong hội tụ trung bình")
            ax2.set_xlabel("Vòng lặp"); ax2.legend(fontsize=7)
        for a in (ax1, ax2):
            a.grid(alpha=0.3)
        self.plot.draw()

    def export_csv(self):
        if not self.rows:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Xuất kết quả", "results/thuc_nghiem.csv", "CSV (*.csv)")
        if path:
            ex.save_csv(self.rows, path)
