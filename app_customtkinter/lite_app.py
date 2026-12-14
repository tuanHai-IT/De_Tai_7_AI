"""
lite_app.py - Bản giao diện gọn nhẹ bằng CustomTkinter (dựa trên Tkinter có sẵn trong Python).
Chạy:  python main.py --ui ctk

Dùng khi máy không cài được Qt: chọn bộ dữ liệu, chỉnh tham số, chạy GA và CSA,
xem kết quả, biểu đồ hội tụ và thời khóa biểu theo lớp. Dùng chung phần lõi core/.
"""
import os
import queue
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from core.csa import CrowSearchAlgorithm
from core.ga import GeneticAlgorithm
from core.problem import DAY_NAMES, PERIOD_NAMES, PRESETS, make_preset

BLUE, BLUE_D, GRAPE, MINT, CORAL, SUN = "#3B5BFF", "#2B3FD6", "#8B5CF6", "#12B886", "#FF6B57", "#FFB020"
INK, MUTED, CANVAS, LINE = "#101828", "#667085", "#EEF1F8", "#E4E7EC"
CARD = [("#DCE4FF", "#1C2E99"), ("#CFF5E7", "#0B5B42"), ("#FFEBC2", "#7A4300"),
        ("#EADFFF", "#4C1D95"), ("#D3EEFF", "#074A75"), ("#FFE0DB", "#9A1B0B")]
FONT = "Be Vietnam Pro"


FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app_pyside6", "assets", "fonts")
for _f in ("BeVietnamPro-Regular.ttf", "BeVietnamPro-Bold.ttf"):
    try:  # nạp font đi kèm (hỗ trợ Windows/Linux; macOS sẽ dùng font hệ thống)
        ctk.FontManager.load_font(os.path.join(FONT_DIR, _f))
    except Exception:
        pass


class LiteApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("light")
        self.title("TKB Optimizer – Bản gọn (CustomTkinter)")
        self.geometry("1280x800")
        self.configure(fg_color=CANVAS)
        self.problem = make_preset("Vừa")
        self.results = {}
        self.curves = {"GA": [], "CSA": []}
        self.q = queue.Queue()
        self.worker = None
        f = lambda s, w="normal": ctk.CTkFont(FONT, s, w)

        # ---------------- thanh bên
        side = ctk.CTkFrame(self, width=300, corner_radius=20, fg_color="white", border_width=1, border_color=LINE)
        side.pack(side="left", fill="y", padx=12, pady=12)
        side.pack_propagate(False)
        ctk.CTkLabel(side, text="TKB Optimizer", font=f(20, "bold"), text_color=INK).pack(anchor="w", padx=20, pady=(20, 0))
        ctk.CTkLabel(side, text="Bản gọn chạy bằng CustomTkinter", font=f(12), text_color=MUTED).pack(anchor="w", padx=20)
        ctk.CTkLabel(side, text="Bộ dữ liệu", font=f(12), text_color=MUTED).pack(anchor="w", padx=20, pady=(18, 2))
        self.preset = ctk.CTkSegmentedButton(side, values=list(PRESETS), command=self._preset,
                                             selected_color=BLUE, selected_hover_color=BLUE_D, font=f(12))
        self.preset.set("Vừa"); self.preset.pack(fill="x", padx=20)
        self.sliders = {}
        for key, label, lo, hi, step, val, color in [
                ("n", "Quần thể n = số quạ N", 10, 200, 10, 50, BLUE), ("gens", "Số vòng lặp", 50, 1000, 50, 300, BLUE),
                ("rco", "GA: lai ghép rco", 0, 1, 0.05, 0.8, BLUE), ("rmu", "GA: đột biến rmu", 0, 1, 0.05, 0.3, BLUE),
                ("ap", "CSA: nhận biết AP", 0, 1, 0.05, 0.1, GRAPE), ("fl", "CSA: bước bay fl", 0, 4, 0.1, 2.0, GRAPE)]:
            row = ctk.CTkFrame(side, fg_color="transparent"); row.pack(fill="x", padx=20, pady=(14, 0))
            ctk.CTkLabel(row, text=label, font=f(13), text_color=INK).pack(side="left")
            vl = ctk.CTkLabel(row, text="", font=f(13, "bold"), text_color=color); vl.pack(side="right")
            s = ctk.CTkSlider(side, from_=lo, to=hi, number_of_steps=int(round((hi - lo) / step)), button_color=color,
                              button_hover_color=color, progress_color=color)
            s.set(val); s.pack(fill="x", padx=14, pady=(4, 0))
            fmt = (lambda v: f"{int(round(v))}") if step >= 1 else (lambda v: f"{v:.2f}")
            s.configure(command=lambda v, l=vl, fm=fmt: l.configure(text=fm(v)))
            vl.configure(text=fmt(val))
            self.sliders[key] = s
        self.seed = ctk.CTkEntry(side, placeholder_text="Seed", font=f(13)); self.seed.insert(0, "42")
        self.seed.pack(fill="x", padx=20, pady=(18, 0))
        self.b_run = ctk.CTkButton(side, text="Chạy GA và CSA", height=44, corner_radius=12, fg_color=BLUE,
                                   hover_color=BLUE_D, font=f(14, "bold"), command=self.start)
        self.b_run.pack(fill="x", padx=20, pady=(18, 6))
        self.progress = ctk.CTkProgressBar(side, progress_color=GRAPE); self.progress.set(0)
        self.progress.pack(fill="x", padx=20, pady=4)
        self.status = ctk.CTkLabel(side, text="Sẵn sàng", font=f(12), text_color=MUTED); self.status.pack(anchor="w", padx=20)

        # ---------------- nội dung
        main = ctk.CTkFrame(self, fg_color="transparent"); main.pack(side="left", fill="both", expand=True, padx=(0, 12), pady=12)
        cards = ctk.CTkFrame(main, fg_color="transparent"); cards.pack(fill="x")
        self.kpi = {}
        for key, title, color, tint in (("GA", "GA · cost tốt nhất", BLUE, "#DCE4FF"), ("CSA", "CSA · cost tốt nhất", GRAPE, "#EADFFF"),
                                        ("win", "Kết luận", MINT, "#CFF5E7")):
            c = ctk.CTkFrame(cards, corner_radius=16, fg_color=tint); c.pack(side="left", fill="x", expand=True, padx=(0, 10))
            ctk.CTkLabel(c, text=title, font=f(12), text_color=INK).pack(anchor="w", padx=16, pady=(12, 0))
            v = ctk.CTkLabel(c, text="–", font=f(30, "bold"), text_color=color); v.pack(anchor="w", padx=16)
            s = ctk.CTkLabel(c, text="", font=f(12), text_color=INK); s.pack(anchor="w", padx=16, pady=(0, 12))
            self.kpi[key] = (v, s)
        tabs = ctk.CTkTabview(main, corner_radius=20, fg_color="white", segmented_button_selected_color=BLUE,
                              segmented_button_selected_hover_color=BLUE_D, border_width=1, border_color=LINE)
        tabs.pack(fill="both", expand=True, pady=(12, 0))
        t1, t2 = tabs.add("Hội tụ"), tabs.add("Thời khóa biểu")
        self.fig = Figure(figsize=(7, 4), dpi=100); self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=t1); self.canvas.get_tk_widget().pack(fill="both", expand=True)
        top = ctk.CTkFrame(t2, fg_color="transparent"); top.pack(fill="x")
        self.algo = ctk.CTkSegmentedButton(top, values=["GA", "CSA"], command=lambda _: self.draw_tkb(),
                                           selected_color=BLUE, font=f(12)); self.algo.set("GA"); self.algo.pack(side="left")
        self.group = ctk.CTkOptionMenu(top, values=self.problem.groups, command=lambda _: self.draw_tkb(),
                                       fg_color=BLUE, button_color=BLUE_D, font=f(12)); self.group.pack(side="left", padx=10)
        self.grid_frame = ctk.CTkFrame(t2, fg_color="transparent"); self.grid_frame.pack(fill="both", expand=True, pady=8)
        self._font = f
        self.draw_chart()
        self.after(60, self.poll)

    # ------------------------------------------------------------------
    def _preset(self, name):
        self.problem = make_preset(name)
        self.results.clear()
        self.group.configure(values=self.problem.groups); self.group.set(self.problem.groups[0])
        self.status.configure(text=self.problem.summary()[:60] + "…")
        self.draw_tkb()

    def start(self):
        if self.worker and self.worker.is_alive():
            return
        g = {k: s.get() for k, s in self.sliders.items()}
        n, gens = int(round(g["n"])), int(round(g["gens"]))
        try:
            seed = int(self.seed.get())
        except ValueError:
            seed = 42
        algos = [GeneticAlgorithm(self.problem, n=n, max_gen=gens, rco=round(g["rco"], 2), rmu=round(g["rmu"], 2), seed=seed),
                 CrowSearchAlgorithm(self.problem, N=n, max_iter=gens, AP=round(g["ap"], 2), fl=round(g["fl"], 1), seed=seed)]
        self.curves = {"GA": [], "CSA": []}
        self.b_run.configure(state="disabled")

        def work():
            for k, a in enumerate(algos):
                res = a.run(lambda it, b, av, s, name=a.NAME, k=k: self.q.put(("p", name, it, b, k, gens)))
                self.q.put(("r", res))
            self.q.put(("done",))
        self.worker = threading.Thread(target=work, daemon=True); self.worker.start()

    def poll(self):
        """Nhận tiến độ từ luồng nền (Tkinter chỉ được vẽ ở luồng chính)."""
        changed = False
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == "p":
                    _, name, it, b, k, gens = m
                    self.curves[name].append(b)
                    self.progress.set((k + it / gens) / 2)
                    self.status.configure(text=f"{name}: vòng {it}, cost {b:g}")
                    self.kpi[name][0].configure(text=f"{b:g}")
                    changed = True
                elif m[0] == "r":
                    r = m[1]; self.results[r.algorithm] = r
                    self.kpi[r.algorithm][1].configure(text=f"{r.hard} vi phạm cứng, {r.soft} mềm, {r.time_sec:.2f}s")
                else:
                    self.b_run.configure(state="normal"); self.progress.set(1)
                    g, c = self.results["GA"], self.results["CSA"]
                    win = "Hòa" if g.best_cost == c.best_cost else ("GA" if g.best_cost < c.best_cost else "CSA") + " tốt hơn"
                    self.kpi["win"][0].configure(text=win)
                    self.kpi["win"][1].configure(text=f"GA {g.best_cost:g} so với CSA {c.best_cost:g}")
                    self.status.configure(text="Hoàn tất"); self.draw_tkb()
        except queue.Empty:
            pass
        if changed:
            self.draw_chart()
        self.after(120, self.poll)

    def draw_chart(self):
        ax = self.ax; ax.clear()
        for name, color in (("GA", BLUE), ("CSA", GRAPE)):
            if self.curves[name]:
                ax.plot(self.curves[name], color=color, lw=2.4, label=name)
        ax.set_yscale("symlog", linthresh=10)
        ax.set_xlabel("Vòng lặp"); ax.set_ylabel("Cost tốt nhất")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color="#EEF1F5")
        if any(self.curves.values()):
            ax.legend(frameon=False)
        self.fig.tight_layout(); self.canvas.draw_idle()

    def draw_tkb(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        p, f = self.problem, self._font
        res = self.results.get(self.algo.get())
        for d in range(p.n_days):
            ctk.CTkLabel(self.grid_frame, text=DAY_NAMES[d], font=f(13, "bold"), text_color=INK).grid(row=0, column=d + 1, pady=4)
            self.grid_frame.grid_columnconfigure(d + 1, weight=1, uniform="day")
        for per in range(p.n_periods):
            ctk.CTkLabel(self.grid_frame, text=PERIOD_NAMES[per].split(" (")[0], font=f(12), text_color=MUTED).grid(
                row=per + 1, column=0, padx=6, sticky="n")
            self.grid_frame.grid_rowconfigure(per + 1, weight=1, uniform="per")
        if not res:
            return
        bad = {i for code, _, idx in p.violations(res.best_solution) if code.startswith("H") for i in idx}
        cells = {}
        for i, (slot, room) in enumerate(res.best_solution):
            if p.groups[p.s_group[i]] == self.group.get():
                cells.setdefault(slot, []).append(i)
        for slot, idxs in cells.items():
            d, per = divmod(slot, p.n_periods)
            i = idxs[0]
            bg, fg = ("#FFD6D0", "#9A1B0B") if i in bad else CARD[p.s_course[i] % len(CARD)]
            c = p.courses[p.s_course[i]]
            txt = f"{c.name}\n{p.rooms[res.best_solution[i][1]].id}, {p.teacher_name(c.teacher)}"
            if len(idxs) > 1:
                txt += f"\n+{len(idxs) - 1} buổi trùng"
            ctk.CTkLabel(self.grid_frame, text=txt, fg_color=bg, text_color=fg, corner_radius=12, font=f(12, "bold"),
                         wraplength=150, justify="left").grid(row=per + 1, column=d + 1, sticky="nsew", padx=3, pady=3)


def run():
    LiteApp().mainloop()


if __name__ == "__main__":
    run()
