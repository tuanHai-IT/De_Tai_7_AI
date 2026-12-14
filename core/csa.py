"""
csa.py - THUẬT TOÁN TÌM KIẾM BẦY QUẠ (Crow Search Algorithm) - cài đặt lại từ đầu
================================================================================
Thuật toán gốc: A. Askarzadeh (2016), "A novel metaheuristic method for solving
constrained engineering optimization problems: Crow search algorithm",
Computers & Structures, 169, 1-12.

Ý tưởng: quạ giấu thức ăn và nhớ chỗ giấu; quạ hay bám theo quạ khác để trộm
thức ăn; nếu con bị bám phát hiện, nó sẽ đánh lừa bằng cách bay tới chỗ ngẫu nhiên.

Mã giả gốc (không gian liên tục):
    Khởi tạo ngẫu nhiên vị trí x_i của N con quạ; trí nhớ m_i <- x_i
    for iter = 1..iter_max:
        for i = 1..N:
            chọn ngẫu nhiên con quạ j để bám theo
            if r_j >= AP:   x_i_new = x_i + r_i * fl * (m_j - x_i)     (j không phát hiện)
            else:           x_i_new = một vị trí ngẫu nhiên             (j phát hiện -> bị lừa)
        kiểm tra tính khả thi, cập nhật vị trí, đánh giá
        if f(x_i_new) tốt hơn f(m_i): m_i <- x_i_new                  (cập nhật trí nhớ)
    return trí nhớ tốt nhất

    AP (awareness probability): xác suất nhận biết -> điều khiển KHÁM PHÁ / KHAI THÁC
    fl (flight length)         : độ dài bước bay    -> điều khiển phạm vi tìm kiếm

RỜI RẠC HÓA cho bài toán xếp lịch (mỗi vị trí là 1 lịch, mỗi chiều là 1 gen (slot, phòng)):
    Phép trừ (m_j - x_i)  -> tập D các gen mà x_i KHÁC m_j ("khoảng cách" Hamming)
    Bước nhảy r_i * fl    -> step; quạ i sao chép round(min(step,1) * |D|) gen
                             chọn ngẫu nhiên trong D từ m_j sang mình (tiến lại gần m_j)
    Nếu step > 1          -> quạ bay "vượt qua" m_j: thêm round((step-1) * |D|) gen
                             (tối đa |D|) bị gán giá trị ngẫu nhiên
    Bay ngẫu nhiên        -> "toàn phần": sinh lịch ngẫu nhiên mới (đúng như bài báo gốc)
                             "một phần" : gán ngẫu nhiên lại tỷ lệ `random_ratio` số gen
Như vậy AP và fl giữ nguyên ý nghĩa như thuật toán gốc.
"""
import random
import time

from .result import AlgoResult


class CrowSearchAlgorithm:
    NAME = "CSA"

    def __init__(self, problem, N=50, AP=0.1, fl=2.0, max_iter=300,
                 flight_mode="một phần", random_ratio=0.2, seed=None):
        self.problem = problem
        self.N = int(N)
        self.AP = float(AP)
        self.fl = float(fl)
        self.max_iter = int(max_iter)
        self.flight_mode = flight_mode
        self.random_ratio = float(random_ratio)
        self.seed = seed
        self.rng = random.Random(seed)
        self._stop = False
        self.evaluations = 0

    def params(self):
        return dict(N=self.N, AP=self.AP, fl=self.fl, max_iter=self.max_iter,
                    flight_mode=self.flight_mode, random_ratio=self.random_ratio, seed=self.seed)

    def stop(self):
        self._stop = True

    def _evaluate(self, x):
        self.evaluations += 1
        return self.problem.cost(x)

    # ------------------------------------------------------------------
    # Quạ i bám theo trí nhớ m_j (trường hợp r_j >= AP)
    # ------------------------------------------------------------------
    def _follow(self, x_i, m_j):
        x_new = x_i[:]
        D = [k for k in range(len(x_i)) if x_i[k] != m_j[k]]   # (m_j - x_i)
        if not D:
            return x_new
        step = self.rng.random() * self.fl                    # r_i * fl
        n_copy = int(round(min(step, 1.0) * len(D)))
        for k in self.rng.sample(D, n_copy):
            x_new[k] = m_j[k]
        if step > 1.0:                                         # bay vượt qua m_j
            n_over = min(len(D), int(round((step - 1.0) * len(D))))
            for k in self.rng.sample(range(len(x_i)), min(n_over, len(x_i))):
                x_new[k] = self.problem.random_gene(k, self.rng)
        return x_new

    # ------------------------------------------------------------------
    # Quạ j phát hiện -> quạ i bay tới vị trí ngẫu nhiên (trường hợp r_j < AP)
    # ------------------------------------------------------------------
    def _random_flight(self, x_i):
        if self.flight_mode == "toàn phần":
            return self.problem.random_solution(self.rng)
        x_new = x_i[:]
        k_count = max(1, int(round(self.random_ratio * len(x_i))))
        for k in self.rng.sample(range(len(x_i)), min(k_count, len(x_i))):
            x_new[k] = self.problem.random_gene(k, self.rng)
        return x_new

    # ------------------------------------------------------------------
    # Vòng lặp chính
    # ------------------------------------------------------------------
    def run(self, callback=None):
        t0 = time.perf_counter()
        self._stop = False
        self.evaluations = 0
        P, N = self.problem, self.N

        # Bước 1-2: khởi tạo vị trí và trí nhớ
        x = [P.random_solution(self.rng) for _ in range(N)]
        fx = [self._evaluate(xi) for xi in x]
        m = [xi[:] for xi in x]
        fm = fx[:]

        b = min(range(N), key=fm.__getitem__)
        best, best_cost = m[b][:], fm[b]
        hist_best, hist_avg = [best_cost], [sum(fx) / N]
        if callback:
            callback(0, best_cost, hist_avg[-1], best)

        it = 0
        reason = "Đạt số vòng lặp tối đa"
        while it < self.max_iter:
            if self._stop:
                reason = "Người dùng dừng"
                break
            if best_cost == 0:
                reason = "Tìm được lời giải hoàn hảo (cost = 0)"
                break
            it += 1

            # Bước 3: sinh vị trí mới cho mọi con quạ
            new_x = []
            for i in range(N):
                j = self.rng.randrange(N - 1)
                j = j if j < i else j + 1              # chọn j != i
                if self.rng.random() >= self.AP:
                    new_x.append(self._follow(x[i], m[j]))
                else:
                    new_x.append(self._random_flight(x[i]))

            # Bước 4-5: (mọi vị trí đều khả thi do gen luôn lấy trong miền D)
            #           cập nhật vị trí và đánh giá
            x = new_x
            fx = [self._evaluate(xi) for xi in x]

            # Bước 6: cập nhật trí nhớ
            for i in range(N):
                if fx[i] < fm[i]:
                    m[i] = x[i][:]
                    fm[i] = fx[i]
                    if fm[i] < best_cost:
                        best, best_cost = m[i][:], fm[i]

            hist_best.append(best_cost)
            hist_avg.append(sum(fx) / N)
            if callback:
                callback(it, best_cost, hist_avg[-1], best)

        _, hard, soft = P.evaluate(best)
        return AlgoResult(self.NAME, best, best_cost, hard, soft, hist_best, hist_avg,
                          it, self.evaluations, time.perf_counter() - t0, self.params(), reason)
