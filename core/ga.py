"""
ga.py - GIẢI THUẬT DI TRUYỀN (Genetic Algorithm) - cài đặt lại từ đầu
=====================================================================
Cài đặt bám sát mã giả trong bài giảng (Chương 4 - Tìm kiếm heuristic):

    GA(Fitness, θ, n, rco, rmu)
      Khởi tạo quần thể: H <- sinh ngẫu nhiên n giả thiết
      Đánh giá: với mỗi h ∈ H tính Fitness(h)
      while (max Fitness(h) < θ) do
          Hnext <- ∅
          Tái sản xuất: chọn theo xác suất (1-rco).n cá thể của H đưa vào Hnext
                        P(hi) = Fitness(hi) / Σ Fitness(hj)
          Lai ghép    : chọn theo xác suất P(hi) (rco.n/2) cặp, mỗi cặp sinh 2 con -> Hnext
          Đột biến    : chọn (rmu.n) cá thể của Hnext với xác suất đều,
                        đổi giá trị 1 gen được chọn ngẫu nhiên
          H <- Hnext ; đánh giá lại
      return argmax Fitness(h)

Mở rộng (có thể bật/tắt trên giao diện để làm thực nghiệm):
  - Điều kiện dừng bổ sung: số thế hệ tối đa (max_gen) để thuật toán luôn dừng
  - Phương pháp chọn lọc: "roulette" (như slide) hoặc "tournament"
  - Kiểu lai ghép: "1 điểm", "2 điểm" (như slide) hoặc "đồng nhất" (crossover mask ngẫu nhiên)
  - Elitism: luôn giữ lại cá thể tốt nhất sang thế hệ sau
"""
import random
import time

from .result import AlgoResult


class GeneticAlgorithm:
    NAME = "GA"

    def __init__(self, problem, n=50, rco=0.8, rmu=0.3, theta=1.0, max_gen=300,
                 selection="roulette", crossover="2 điểm", elitism=True,
                 genes_per_mutation=1, seed=None):
        self.problem = problem
        self.n = int(n)
        self.rco = float(rco)
        self.rmu = float(rmu)
        self.theta = float(theta)
        self.max_gen = int(max_gen)
        self.selection = selection
        self.crossover = crossover
        self.elitism = elitism
        self.genes_per_mutation = int(genes_per_mutation)
        self.seed = seed
        self.rng = random.Random(seed)
        self._stop = False
        self.evaluations = 0

    def params(self):
        return dict(n=self.n, rco=self.rco, rmu=self.rmu, theta=self.theta, max_gen=self.max_gen,
                    selection=self.selection, crossover=self.crossover, elitism=self.elitism,
                    seed=self.seed)

    def stop(self):
        self._stop = True

    # ------------------------------------------------------------------
    # Hàm Fitness
    # ------------------------------------------------------------------
    def _evaluate(self, h):
        self.evaluations += 1
        cost = self.problem.cost(h)
        return cost, 1.0 / (1.0 + cost)

    # ------------------------------------------------------------------
    # Toán tử chọn lọc
    # ------------------------------------------------------------------
    def _select(self, H, fit, k):
        """Chọn k cá thể (có lặp lại) từ quần thể H."""
        if self.selection == "tournament":
            out = []
            for _ in range(k):
                a, b = self.rng.randrange(len(H)), self.rng.randrange(len(H))
                out.append(H[a] if fit[a] >= fit[b] else H[b])
            return out
        # Bánh xe Roulette: P(hi) = Fitness(hi) / Σ Fitness(hj)
        return self.rng.choices(H, weights=fit, k=k)

    # ------------------------------------------------------------------
    # Toán tử lai ghép: sinh 2 con từ 2 cha mẹ
    # ------------------------------------------------------------------
    def _crossover(self, p1, p2):
        L = len(p1)
        if L < 2:
            return p1[:], p2[:]
        if self.crossover == "1 điểm":
            c = self.rng.randrange(1, L)
            mask = [1] * c + [0] * (L - c)
        elif self.crossover == "2 điểm":
            a, b = sorted(self.rng.sample(range(1, L + 1), 2)) if L > 2 else (1, L)
            mask = [1] * a + [0] * (b - a) + [1] * (L - b)
        else:  # đồng nhất
            mask = [self.rng.randint(0, 1) for _ in range(L)]
        c1 = [p1[i] if mask[i] else p2[i] for i in range(L)]
        c2 = [p2[i] if mask[i] else p1[i] for i in range(L)]
        return c1, c2

    # ------------------------------------------------------------------
    # Toán tử đột biến: đổi giá trị gen được chọn ngẫu nhiên
    # (tương ứng "đảo 1 bit" trong biểu diễn nhị phân của slide)
    # ------------------------------------------------------------------
    def _mutate(self, h):
        h = h[:]
        for _ in range(self.genes_per_mutation):
            i = self.rng.randrange(len(h))
            h[i] = self.problem.random_gene(i, self.rng)
        return h

    # ------------------------------------------------------------------
    # Vòng lặp chính
    # ------------------------------------------------------------------
    def run(self, callback=None):
        """callback(gen, best_cost, avg_cost, best_solution) -> gọi sau mỗi thế hệ."""
        t0 = time.perf_counter()
        self._stop = False
        self.evaluations = 0
        P = self.problem

        # Khởi tạo quần thể và đánh giá
        H = [P.random_solution(self.rng) for _ in range(self.n)]
        evals = [self._evaluate(h) for h in H]
        costs = [e[0] for e in evals]
        fit = [e[1] for e in evals]

        b = min(range(self.n), key=costs.__getitem__)
        best, best_cost = H[b][:], costs[b]
        hist_best, hist_avg = [best_cost], [sum(costs) / self.n]
        if callback:
            callback(0, best_cost, hist_avg[-1], best)

        n_pairs = int(round(self.rco * self.n / 2))
        n_rep = self.n - 2 * n_pairs          # (1 - rco).n
        n_mut = int(round(self.rmu * self.n))

        gen = 0
        reason = "Đạt số thế hệ tối đa"
        while max(fit) < self.theta:
            if gen >= self.max_gen:
                break
            if self._stop:
                reason = "Người dùng dừng"
                break
            gen += 1
            Hnext = []

            # 1) Tái sản xuất
            Hnext.extend(h[:] for h in self._select(H, fit, n_rep))
            if self.elitism:
                if Hnext:
                    Hnext[0] = best[:]
                else:
                    Hnext.append(best[:])

            # 2) Lai ghép
            parents = self._select(H, fit, 2 * n_pairs)
            for k in range(n_pairs):
                c1, c2 = self._crossover(parents[2 * k], parents[2 * k + 1])
                Hnext.extend([c1, c2])
            Hnext = Hnext[:self.n]

            # 3) Đột biến (không đột biến cá thể ưu tú ở vị trí 0 nếu bật elitism)
            start = 1 if self.elitism else 0
            pool = list(range(start, len(Hnext)))
            for idx in self.rng.sample(pool, min(n_mut, len(pool))):
                Hnext[idx] = self._mutate(Hnext[idx])

            # 4) Thế hệ mới + đánh giá
            H = Hnext
            evals = [self._evaluate(h) for h in H]
            costs = [e[0] for e in evals]
            fit = [e[1] for e in evals]
            b = min(range(len(H)), key=costs.__getitem__)
            if costs[b] < best_cost:
                best, best_cost = H[b][:], costs[b]
            hist_best.append(best_cost)
            hist_avg.append(sum(costs) / len(costs))
            if callback:
                callback(gen, best_cost, hist_avg[-1], best)
        else:
            reason = f"Đạt ngưỡng fitness θ = {self.theta}"

        _, hard, soft = P.evaluate(best)
        return AlgoResult(self.NAME, best, best_cost, hard, soft, hist_best, hist_avg,
                          gen, self.evaluations, time.perf_counter() - t0, self.params(), reason)
