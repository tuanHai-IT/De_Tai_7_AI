"""
run_experiments.py - Chạy toàn bộ thực nghiệm KHÔNG cần giao diện, xuất bảng CSV và
biểu đồ PNG vào thư mục results/ để đưa vào Chương 4 của báo cáo.
Chạy:  python run_experiments.py            (mặc định 10 lần chạy mỗi cấu hình)
       python run_experiments.py --runs 3   (chạy nhanh)
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from core import experiments as ex
from core.problem import make_preset, PRESETS

GA = dict(n=50, rco=0.8, rmu=0.3, theta=1.0, max_gen=300, selection="roulette",
          crossover="2 điểm", elitism=True)
CSA = dict(N=50, AP=0.1, fl=2.0, max_iter=300, flight_mode="một phần", random_ratio=0.2)
COL = {"GA": "#1f77b4", "CSA": "#d62728"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    log = lambda d, t, m: print(f"\r  [{d}/{t}] {m}".ljust(60), end="", flush=True)

    # 1. So sánh trên bộ "Lớn"
    print("TN1: So sánh GA vs CSA trên bộ dữ liệu Lớn")
    prob = make_preset("Lớn")
    summary, raw = ex.compare(prob, GA, CSA, a.runs, progress=log)
    rows = [dict(algorithm=k, **v) for k, v in summary.items()]
    ex.save_csv(rows, f"{a.out}/tn1_so_sanh.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    ax1.boxplot([[r.best_cost for r in raw[k]] for k in raw])
    ax1.set_xticks(range(1, len(raw) + 1)); ax1.set_xticklabels(list(raw))
    ax1.set_title("Phân bố cost cuối cùng (bộ Lớn)"); ax1.grid(alpha=.3)
    for k in raw:
        L = max(len(r.history_best) for r in raw[k])
        cs = [r.history_best + [r.history_best[-1]] * (L - len(r.history_best)) for r in raw[k]]
        ax2.plot([sum(c) / len(c) for c in zip(*cs)], color=COL[k], lw=2, label=k)
    ax2.set_yscale("symlog", linthresh=10); ax2.set_title("Đường cong hội tụ trung bình")
    ax2.set_xlabel("Vòng lặp"); ax2.set_ylabel("Cost"); ax2.legend(); ax2.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(f"{a.out}/tn1_so_sanh.png", dpi=150); plt.close(fig)
    print()

    # 2. Khả năng mở rộng
    print("TN2: Khả năng mở rộng")
    rows = ex.scalability(list(PRESETS), GA, CSA, a.runs, progress=log)
    ex.save_csv(rows, f"{a.out}/tn2_mo_rong.csv")
    fig, axs = plt.subplots(1, 3, figsize=(14, 4))
    for algo in ("GA", "CSA"):
        rs = [r for r in rows if r["algorithm"] == algo]
        x = [f"{r['dataset']}\n({r['n_genes']} buổi)" for r in rs]
        axs[0].plot(x, [r["mean"] for r in rs], "o-", color=COL[algo], label=algo)
        axs[1].plot(x, [r["feasible_rate"] for r in rs], "o-", color=COL[algo], label=algo)
        axs[2].plot(x, [r["mean_time"] for r in rs], "o-", color=COL[algo], label=algo)
    for ax, t in zip(axs, ["Cost trung bình", "% lần chạy khả thi", "Thời gian TB (s)"]):
        ax.set_title(t); ax.legend(); ax.grid(alpha=.3)
    axs[0].set_yscale("symlog", linthresh=10)
    fig.tight_layout(); fig.savefig(f"{a.out}/tn2_mo_rong.png", dpi=150); plt.close(fig)
    print()

    # 3. Độ nhạy tham số
    sens = [("GA", GA, "rmu", [0.05, 0.1, 0.2, 0.3, 0.5, 0.8]),
            ("GA", GA, "rco", [0.2, 0.4, 0.6, 0.8, 0.95]),
            ("GA", GA, "crossover", ["1 điểm", "2 điểm", "đồng nhất"]),
            ("CSA", CSA, "AP", [0.0, 0.05, 0.1, 0.2, 0.4, 0.7]),
            ("CSA", CSA, "fl", [0.5, 1.0, 1.5, 2.0, 3.0]),
            ("CSA", CSA, "flight_mode", ["một phần", "toàn phần"])]
    prob = make_preset("Vừa")
    for algo, base, param, vals in sens:
        print(f"TN3: Độ nhạy {algo} - {param}")
        rows = ex.sensitivity(prob, algo, base, param, vals, a.runs, progress=log)
        ex.save_csv(rows, f"{a.out}/tn3_{algo}_{param}.csv")
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
        ax1.errorbar([str(r["value"]) for r in rows], [r["mean"] for r in rows],
                     yerr=[r["std"] for r in rows], fmt="o-", color=COL[algo], capsize=4)
        ax1.set_title(f"{algo}: cost TB theo {param} (bộ Vừa)"); ax1.set_xlabel(param); ax1.grid(alpha=.3)
        for r in rows:
            ax2.plot(r["curve"], label=f"{param}={r['value']}")
        ax2.set_yscale("symlog", linthresh=10); ax2.set_title("Hội tụ trung bình")
        ax2.legend(fontsize=7); ax2.grid(alpha=.3)
        fig.tight_layout(); fig.savefig(f"{a.out}/tn3_{algo}_{param}.png", dpi=150); plt.close(fig)
        print()
    print(f"Xong. Kết quả lưu trong thư mục '{a.out}/'")


if __name__ == "__main__":
    main()
