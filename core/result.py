"""result.py - Cấu trúc kết quả chung cho mọi thuật toán (để so sánh công bằng)."""
from dataclasses import dataclass, field


@dataclass
class AlgoResult:
    algorithm: str
    best_solution: list
    best_cost: float
    hard: int
    soft: int
    history_best: list = field(default_factory=list)   # cost tốt nhất qua từng vòng lặp
    history_avg: list = field(default_factory=list)    # cost trung bình quần thể qua từng vòng lặp
    iterations: int = 0
    evaluations: int = 0      # số lần gọi hàm đánh giá (đo chi phí tính toán)
    time_sec: float = 0.0
    params: dict = field(default_factory=dict)
    stopped_reason: str = ""

    @property
    def fitness(self):
        return 1.0 / (1.0 + self.best_cost)

    @property
    def feasible(self):
        return self.hard == 0
