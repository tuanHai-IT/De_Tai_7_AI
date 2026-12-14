"""
race_monitor.py - Màn hình "Cuộc đua GA và CSA" bằng Dear PyGui (vẽ bằng GPU, cập nhật từng khung hình).
Chạy:  python main.py --ui dpg

GA và CSA chạy SONG SONG trên hai luồng với cùng seed và cùng ngân sách; đồ thị hội tụ,
con số cost và thanh tiến độ của hai bên được vẽ lại liên tục để thấy bên nào "về đích" trước.
Dùng chung phần lõi core/ với các giao diện khác.
"""
import math
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import dearpygui.dearpygui as dpg

from core.csa import CrowSearchAlgorithm
from core.ga import GeneticAlgorithm
from core.problem import PRESETS, make_preset

BLUE, GRAPE, MINT, CORAL = (59, 91, 255), (139, 92, 246), (18, 184, 134), (255, 107, 87)
INK, MUTED, CANVAS, WHITE, LINE = (16, 24, 40), (102, 112, 133), (238, 241, 248), (255, 255, 255), (228, 231, 236)
FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app_pyside6", "assets", "fonts")


class Race:
    """Trạng thái dùng chung giữa luồng tính toán và vòng vẽ."""

    def __init__(self):
        self.lock = threading.Lock()
        self.reset(1)

    def reset(self, total):
        with self.lock:
            self.data = {"GA": ([], []), "CSA": ([], [])}
            self.cost = {"GA": None, "CSA": None}
            self.done = {"GA": None, "CSA": None}
            self.total = total
        self.algos = []

    def push(self, name, it, best):
        with self.lock:
            xs, ys = self.data[name]
            xs.append(it); ys.append(math.log10(best + 1))
            self.cost[name] = best


race = Race()


def start_race():
    if any(t.is_alive() for t in getattr(race, "threads", [])):
        return
    p = make_preset(dpg.get_value("preset"))
    seed = dpg.get_value("seed")
    n, gens = dpg.get_value("n"), dpg.get_value("gens")
    race.reset(gens)
    ga = GeneticAlgorithm(p, n=n, max_gen=gens, rco=dpg.get_value("rco"), rmu=dpg.get_value("rmu"), seed=seed)
    csa = CrowSearchAlgorithm(p, N=n, max_iter=gens, AP=dpg.get_value("ap"), fl=dpg.get_value("fl"), seed=seed)
    race.algos = [ga, csa]
    dpg.set_value("summary", p.summary())

    def work(algo):
        res = algo.run(lambda it, b, a, s: race.push(algo.NAME, it, b))
        with race.lock:
            race.done[algo.NAME] = res

    race.threads = [threading.Thread(target=work, args=(a,), daemon=True) for a in race.algos]
    for t in race.threads:
        t.start()


def stop_race():
    for a in race.algos:
        a.stop()


def frame_update():
    with race.lock:
        for name, tag in (("GA", "ga"), ("CSA", "csa")):
            xs, ys = race.data[name]
            dpg.set_value(f"{tag}_series", [list(xs), list(ys)])
            c = race.cost[name]
            dpg.set_value(f"{tag}_cost", "–" if c is None else f"{c:g}")
            dpg.set_value(f"{tag}_prog", (xs[-1] / race.total) if xs else 0.0)
            r = race.done[name]
            dpg.set_value(f"{tag}_info", "đang chạy…" if xs and not r else
                          (f"{r.hard} vi phạm cứng, {r.soft} mềm, {r.time_sec:.2f}s" if r else "chưa chạy"))
        g, c = race.done["GA"], race.done["CSA"]
    if g and c:
        msg = "Hai thuật toán hòa" if g.best_cost == c.best_cost else \
            f"{'GA' if g.best_cost < c.best_cost else 'CSA'} thắng: cost {min(g.best_cost, c.best_cost):g} so với {max(g.best_cost, c.best_cost):g}"
        dpg.set_value("winner", msg)
    elif race.algos:
        dpg.set_value("winner", "Cuộc đua đang diễn ra…")
    dpg.fit_axis_data("x_axis"); dpg.fit_axis_data("y_axis")


def build_theme():
    with dpg.theme() as t:
        with dpg.theme_component(dpg.mvAll):
            for k, v in [(dpg.mvThemeCol_WindowBg, CANVAS), (dpg.mvThemeCol_ChildBg, WHITE), (dpg.mvThemeCol_Text, INK),
                         (dpg.mvThemeCol_FrameBg, (242, 244, 247)), (dpg.mvThemeCol_FrameBgHovered, (228, 233, 255)),
                         (dpg.mvThemeCol_FrameBgActive, (220, 228, 255)), (dpg.mvThemeCol_SliderGrab, BLUE),
                         (dpg.mvThemeCol_SliderGrabActive, (43, 63, 214)), (dpg.mvThemeCol_Button, BLUE),
                         (dpg.mvThemeCol_ButtonHovered, (43, 63, 214)), (dpg.mvThemeCol_ButtonActive, (30, 46, 160)),
                         (dpg.mvThemeCol_Border, LINE), (dpg.mvThemeCol_PopupBg, WHITE),
                         (dpg.mvThemeCol_Header, (220, 228, 255)), (dpg.mvThemeCol_HeaderHovered, (220, 228, 255)),
                         (dpg.mvThemeCol_PlotHistogram, BLUE), (dpg.mvThemeCol_CheckMark, BLUE)]:
                dpg.add_theme_color(k, v)
            for k, v in [(dpg.mvStyleVar_FrameRounding, 8), (dpg.mvStyleVar_ChildRounding, 16),
                         (dpg.mvStyleVar_WindowRounding, 0), (dpg.mvStyleVar_GrabRounding, 8),
                         (dpg.mvStyleVar_WindowPadding, (18, 18)), (dpg.mvStyleVar_ChildBorderSize, 1)]:
                dpg.add_theme_style(k, *(v if isinstance(v, tuple) else (v,)))
            dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 10, 7)
            dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 10, 10)
        with dpg.theme_component(dpg.mvButton):
            dpg.add_theme_color(dpg.mvThemeCol_Text, WHITE)
        with dpg.theme_component(dpg.mvPlot):
            dpg.add_theme_color(dpg.mvPlotCol_PlotBg, WHITE, category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_FrameBg, WHITE, category=dpg.mvThemeCat_Plots)
    return t


def series_theme(color):
    with dpg.theme() as t:
        with dpg.theme_component(dpg.mvLineSeries):
            dpg.add_theme_color(dpg.mvPlotCol_Line, color, category=dpg.mvThemeCat_Plots)
            dpg.add_theme_style(dpg.mvPlotStyleVar_LineWeight, 3, category=dpg.mvThemeCat_Plots)
    return t


def bar_theme(color):
    with dpg.theme() as t:
        with dpg.theme_component(dpg.mvProgressBar):
            dpg.add_theme_color(dpg.mvThemeCol_PlotHistogram, color)
            dpg.add_theme_color(dpg.mvThemeCol_FrameBg, LINE)
    return t


def lane(tag, title, color, fonts):
    with dpg.child_window(width=-1, height=-1, border=True, no_scrollbar=True):
        dpg.add_text(title, color=color)
        dpg.bind_item_font(dpg.last_item(), fonts["bold"])
        dpg.add_text("–", tag=f"{tag}_cost", color=color)
        dpg.bind_item_font(dpg.last_item(), fonts["big"])
        dpg.add_progress_bar(tag=f"{tag}_prog", width=-1, height=8)
        dpg.bind_item_theme(dpg.last_item(), bar_theme(color))
        dpg.add_text("chưa chạy", tag=f"{tag}_info", color=MUTED)


def run():
    dpg.create_context()
    fonts = {}
    with dpg.font_registry():
        for key, file, size in (("body", "BeVietnamPro-Regular.ttf", 17), ("bold", "BeVietnamPro-Bold.ttf", 18),
                                ("big", "BeVietnamPro-ExtraBold.ttf", 52), ("title", "BeVietnamPro-ExtraBold.ttf", 28)):
            with dpg.font(os.path.join(FONT_DIR, file), size) as f:
                pass
            fonts[key] = f
    dpg.bind_font(fonts["body"])
    dpg.bind_theme(build_theme())

    with dpg.window(tag="main"):
        with dpg.group(horizontal=True):
            with dpg.child_window(width=320, border=True):
                dpg.add_text("Cuộc đua GA và CSA")
                dpg.bind_item_font(dpg.last_item(), fonts["title"])
                dpg.add_text("Dear PyGui, vẽ bằng GPU", color=MUTED)
                dpg.add_spacer(height=6)
                dpg.add_text("Bộ dữ liệu", color=MUTED)
                dpg.add_combo(list(PRESETS), default_value="Lớn", tag="preset", width=-1)
                dpg.add_input_int(label="Seed", default_value=42, tag="seed", width=150)
                dpg.add_slider_int(label="n = N", default_value=50, min_value=10, max_value=200, tag="n", width=170)
                dpg.add_slider_int(label="Vòng lặp", default_value=300, min_value=50, max_value=1500, tag="gens", width=170)
                dpg.add_separator()
                dpg.add_text("Di truyền", color=BLUE)
                dpg.add_slider_float(label="rco", default_value=0.8, min_value=0, max_value=1, tag="rco", width=170, format="%.2f")
                dpg.add_slider_float(label="rmu", default_value=0.3, min_value=0, max_value=1, tag="rmu", width=170, format="%.2f")
                dpg.add_text("Bầy quạ", color=GRAPE)
                dpg.add_slider_float(label="AP", default_value=0.1, min_value=0, max_value=1, tag="ap", width=170, format="%.2f")
                dpg.add_slider_float(label="fl", default_value=2.0, min_value=0, max_value=4, tag="fl", width=170, format="%.1f")
                dpg.add_spacer(height=8)
                dpg.add_button(label="Bắt đầu cuộc đua", width=-1, height=44, callback=start_race)
                dpg.add_button(label="Dừng", width=-1, height=36, callback=stop_race)
            with dpg.group():
                dpg.add_text("Nhấn Bắt đầu để hai thuật toán chạy song song", tag="winner")
                dpg.bind_item_font(dpg.last_item(), fonts["title"])
                dpg.add_text("", tag="summary", color=MUTED)
                with dpg.group(horizontal=True):
                    with dpg.child_window(width=440, height=190, border=False, no_scrollbar=True):
                        lane("ga", "Giải thuật Di truyền (GA)", BLUE, fonts)
                    with dpg.child_window(width=-1, height=190, border=False, no_scrollbar=True):
                        lane("csa", "Thuật toán Bầy quạ (CSA)", GRAPE, fonts)
                with dpg.child_window(width=-1, height=-1, border=True):
                    with dpg.plot(label="Cost tốt nhất theo vòng lặp (thang log10(cost + 1))", height=-1, width=-1):
                        dpg.add_plot_legend()
                        dpg.add_plot_axis(dpg.mvXAxis, label="Vòng lặp", tag="x_axis")
                        with dpg.plot_axis(dpg.mvYAxis, label="log10(cost + 1)", tag="y_axis"):
                            dpg.add_line_series([], [], label="GA", tag="ga_series")
                            dpg.bind_item_theme("ga_series", series_theme(BLUE))
                            dpg.add_line_series([], [], label="CSA", tag="csa_series")
                            dpg.bind_item_theme("csa_series", series_theme(GRAPE))

    dpg.create_viewport(title="TKB Optimizer – Cuộc đua GA và CSA (Dear PyGui)", width=1320, height=820,
                        clear_color=CANVAS)
    dpg.setup_dearpygui()
    dpg.show_viewport()
    dpg.set_primary_window("main", True)
    while dpg.is_dearpygui_running():
        frame_update()
        dpg.render_dearpygui_frame()
    stop_race()
    dpg.destroy_context()


if __name__ == "__main__":
    run()
