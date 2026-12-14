"""
experiments.py - THỰC NGHIỆM VÀ SO SÁNH HIỆU NĂNG GA vs CSA
==========================================================
Ba nhóm thực nghiệm (dùng cho Chương 4 của báo cáo):
  1. So sánh GA và CSA trên cùng bộ dữ liệu, chạy lặp nhiều lần (nhiều seed)
  2. Khả năng mở rộng: chạy trên các bộ dữ liệu Nhỏ -> Rất lớn
  3. Độ nhạy tham số: thay đổi 1 tham số (rmu, rco, n của GA; AP, fl, N của CSA)
Mỗi lần chạy GA và CSA đều được cấp CÙNG ngân sách: kích thước quần thể = số quạ,
số thế hệ = số vòng lặp  ->  cùng số lần đánh giá hàm fitness  ->  so sánh công bằng.
"""
import csv
import statistics as st

from .ga import GeneticAlgorithm
from .csa import CrowSearchAlgorithm
from .problem import make_preset


def build_algo(name, problem, params, seed):
    if name == "GA":
        return GeneticAlgorithm(problem, seed=seed, **params)
    return CrowSearchAlgorithm(problem, seed=seed, **params)


def summarize(results):
    """Thống kê nhiều lần chạy của 1 thuật toán."""
    costs = [r.best_cost for r in results]
    return dict(
        runs=len(results),
        best=min(costs),
        mean=round(st.mean(costs), 2),
        std=round(st.pstdev(costs), 2),
        worst=max(costs),
        feasible_rate=round(100 * sum(r.feasible for r in results) / len(results), 1),
        mean_hard=round(st.mean(r.hard for r in results), 2),
        mean_soft=round(st.mean(r.soft for r in results), 2),
        mean_iters=round(st.mean(r.iterations for r in results), 1),
        mean_evals=round(st.mean(r.evaluations for r in results), 1),
        mean_time=round(st.mean(r.time_sec for r in results), 3),
    )


def compare(problem, ga_params, csa_params, runs=5, base_seed=100, progress=None, stop_flag=None):
    """Thực nghiệm 1: so sánh GA và CSA trên cùng một bộ dữ liệu."""
    raw = {"GA": [], "CSA": []}
    total, done = 2 * runs, 0
    for r in range(runs):
        for name, prm in (("GA", ga_params), ("CSA", csa_params)):
            if stop_flag and stop_flag():
                break
            raw[name].append(build_algo(name, problem, prm, base_seed + r).run())
            done += 1
            if progress:
                progress(done, total, f"{name} lần {r + 1}/{runs}")
    return {k: summarize(v) for k, v in raw.items() if v}, raw


def scalability(preset_names, ga_params, csa_params, runs=3, base_seed=200, progress=None, stop_flag=None):
    """Thực nghiệm 2: khả năng mở rộng theo kích thước bài toán."""
    rows = []
    total, done = 2 * runs * len(preset_names), 0
    for pname in preset_names:
        problem = make_preset(pname)
        for name, prm in (("GA", ga_params), ("CSA", csa_params)):
            res = []
            for r in range(runs):
                if stop_flag and stop_flag():
                    return rows
                res.append(build_algo(name, problem, prm, base_seed + r).run())
                done += 1
                if progress:
                    progress(done, total, f"{pname} - {name} lần {r + 1}")
            s = summarize(res)
            s.update(dataset=pname, n_genes=problem.n_genes, algorithm=name)
            rows.append(s)
    return rows


def sensitivity(problem, algo, base_params, param, values, runs=3, base_seed=300,
                progress=None, stop_flag=None):
    """Thực nghiệm 3: độ nhạy của 1 tham số."""
    rows = []
    total, done = runs * len(values), 0
    for v in values:
        prm = dict(base_params)
        prm[param] = v
        res = []
        for r in range(runs):
            if stop_flag and stop_flag():
                return rows
            res.append(build_algo(algo, problem, prm, base_seed + r).run())
            done += 1
            if progress:
                progress(done, total, f"{algo}: {param} = {v} (lần {r + 1})")
        s = summarize(res)
        s.update(algorithm=algo, param=param, value=v,
                 curve=[st.mean(col) for col in zip(*[_pad(x.history_best, prm) for x in res])])
        rows.append(s)
    return rows


def _pad(hist, prm):
    L = prm.get("max_gen", prm.get("max_iter", len(hist) - 1)) + 1
    return hist + [hist[-1]] * (L - len(hist))


def save_csv(rows, path):
    if not rows:
        return
    keys = [k for k in rows[0].keys() if k != "curve"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
