"""workers.py - Luồng chạy nền (QThread) và khung biểu đồ matplotlib nhúng."""
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFileDialog
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from . import theme  # noqa: F401  (áp dụng kiểu biểu đồ)


class PlotWidget(QWidget):
    def __init__(self, parent=None, height=4, save_button=True):
        super().__init__(parent)
        self.figure = Figure(figsize=(6, height), dpi=100, tight_layout=True)
        self.canvas = FigureCanvasQTAgg(self.figure)
        lay = QVBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(4)
        if save_button:
            top = QHBoxLayout(); top.addStretch()
            b = QPushButton("Lưu ảnh biểu đồ"); b.setStyleSheet("padding:4px 12px; font-size:12px;")
            b.clicked.connect(self.save_png); top.addWidget(b)
            lay.addLayout(top)
        lay.addWidget(self.canvas)

    def save_png(self):
        path, _ = QFileDialog.getSaveFileName(self, "Lưu biểu đồ", "results/bieu_do.png", "PNG (*.png)")
        if path:
            self.figure.savefig(path, dpi=150)

    def draw(self):
        self.canvas.draw_idle()


class AlgoWorker(QThread):
    """Chạy lần lượt các thuật toán; phát tiến độ và lời giải tốt nhất hiện tại để vẽ lịch trực tiếp."""
    progress = Signal(str, int, float, float)       # tên, vòng lặp, cost tốt nhất, cost TB
    solution = Signal(str, int, object)             # tên, vòng lặp, lời giải tốt nhất
    result_ready = Signal(object)
    all_done = Signal()

    def __init__(self, algos, solution_every=10):
        super().__init__()
        self.algos = algos
        self.every = solution_every
        self.current = None
        self._stopped = False

    def run(self):
        for algo in self.algos:
            if self._stopped:
                break
            self.current = algo
            name = algo.NAME

            def cb(it, best, avg, sol, n=name):
                self.progress.emit(n, it, float(best), float(avg))
                if it % self.every == 0:
                    self.solution.emit(n, it, list(sol))
            self.result_ready.emit(algo.run(cb))
        self.all_done.emit()

    def stop(self):
        self._stopped = True
        if self.current:
            self.current.stop()


class TaskWorker(QThread):
    progress = Signal(int, int, str)
    done = Signal(object)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self._stopped = False

    def run(self):
        self.done.emit(self.fn(lambda d, t, m: self.progress.emit(d, t, m), lambda: self._stopped))

    def stop(self):
        self._stopped = True
