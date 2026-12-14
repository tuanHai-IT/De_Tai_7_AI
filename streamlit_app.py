"""
streamlit_app.py - Giao diện WEB (Streamlit) để phân tích và so sánh GA với CSA.
Chạy:  python main.py --ui streamlit      (hoặc: streamlit run app_streamlit/streamlit_app.py)

Dùng chung phần lõi core/ với ứng dụng desktop PySide6.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import streamlit as st

from core.csa import CrowSearchAlgorithm
from core.experiments import compare, sensitivity
from core.ga import GeneticAlgorithm
from core.problem import DAY_NAMES, PERIOD_NAMES, PRESETS, make_preset

BLUE, GRAPE, MINT, CORAL, SUN = "#3B5BFF", "#8B5CF6", "#12B886", "#FF6B57", "#FFB020"
CARD = ["#DCE4FF", "#CFF5E7", "#FFEBC2", "#EADFFF", "#D3EEFF", "#FFE0DB"]

st.set_page_config(page_title="TKB Optimizer – Phân tích GA và CSA", page_icon=":material/calendar_month:", layout="wide")
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;600;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stButton button {{ font-family: 'Be Vietnam Pro', sans-serif; }}
div[data-testid="stMetric"] {{ background: white; border: 1px solid #E4E7EC; border-radius: 16px; padding: 14px 18px; }}
div[data-testid="stMetric"]:nth-of-type(1) {{ border-top: 4px solid {BLUE}; }}
.block-container {{ padding-top: 2rem; }}
</style>""", unsafe_allow_html=True)


# ------------------------------------------------------------------ thanh bên
@st.cache_resource
def get_problem(name):
    return make_preset(name)


with st.sidebar:
    st.markdown("### TKB Optimizer")
    st.caption("Xếp lịch bằng GA và Crow Search")
    preset = st.selectbox("Bộ dữ liệu", list(PRESETS), index=1)
    seed = st.number_input("Seed", 0, 999999, 42)
    st.markdown("**Di truyền (GA)**")
    n = st.slider("Quần thể n", 10, 200, 50, 10)
    gens = st.slider("Số thế hệ / vòng lặp", 50, 1000, 300, 50)
    rco = st.slider("Lai ghép rco", 0.0, 1.0, 0.8, 0.05)
    rmu = st.slider("Đột biến rmu", 0.0, 1.0, 0.3, 0.05)
    crossover = st.selectbox("Kiểu lai ghép", ["1 điểm", "2 điểm", "đồng nhất"], index=1)
    st.markdown("**Bầy quạ (CSA)**")
    AP = st.slider("Xác suất nhận biết AP", 0.0, 1.0, 0.1, 0.05)
    fl = st.slider("Độ dài bước bay fl", 0.0, 4.0, 2.0, 0.1)
    st.caption("CSA dùng cùng số cá thể và số vòng lặp với GA.")

problem = get_problem(preset)
ga_p = dict(n=n, rco=rco, rmu=rmu, max_gen=gens, crossover=crossover)
csa_p = dict(N=n, AP=AP, fl=fl, max_iter=gens)

st.title("Phân tích GA và CSA cho bài toán xếp lịch")
st.caption(problem.summary())

tab_run, tab_tkb, tab_exp = st.tabs(["So sánh một lần chạy", "Thời khóa biểu", "Thực nghiệm"])

# ------------------------------------------------------------------ so sánh
with tab_run:
    if st.button("Chạy GA và CSA", type="primary"):
        bar = st.progress(0.0, text="Đang chạy GA…")
        ga = GeneticAlgorithm(problem, seed=int(seed), **ga_p).run(
            lambda it, b, a, s: bar.progress(min(it / gens, 1) * 0.5, text=f"GA thế hệ {it}, cost {b:g}") if it % 10 == 0 else None)
        csa = CrowSearchAlgorithm(problem, seed=int(seed), **csa_p).run(
            lambda it, b, a, s: bar.progress(0.5 + min(it / gens, 1) * 0.5, text=f"CSA vòng {it}, cost {b:g}") if it % 10 == 0 else None)
        bar.empty()
        st.session_state["res"] = {"GA": ga, "CSA": csa, "preset": preset}
    res = st.session_state.get("res")
    if res and res["preset"] == preset:
        ga, csa = res["GA"], res["CSA"]
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("GA · cost tốt nhất", f"{ga.best_cost:g}", help=f"{ga.hard} vi phạm cứng, {ga.soft} vi phạm mềm")
        c2.metric("CSA · cost tốt nhất", f"{csa.best_cost:g}", help=f"{csa.hard} vi phạm cứng, {csa.soft} vi phạm mềm")
        c3.metric("Thời gian GA", f"{ga.time_sec:.2f}s")
        c4.metric("Thời gian CSA", f"{csa.time_sec:.2f}s")
        win = "Hòa" if ga.best_cost == csa.best_cost else ("GA tốt hơn" if ga.best_cost < csa.best_cost else "CSA tốt hơn")
        c5.metric("Kết luận", win)
        L = max(len(ga.history_best), len(csa.history_best))
        pad = lambda h: h + [h[-1]] * (L - len(h))
        df = pd.DataFrame({"GA": pad(ga.history_best), "CSA": pad(csa.history_best)})
        st.markdown("#### Đường cong hội tụ (cost tốt nhất theo vòng lặp)")
        st.line_chart(df, color=[BLUE, GRAPE], height=320)
        st.dataframe(pd.DataFrame([
            {"Thuật toán": r.algorithm, "Cost": r.best_cost, "Vi phạm cứng": r.hard, "Vi phạm mềm": r.soft,
             "Vòng lặp": r.iterations, "Số lần đánh giá": r.evaluations, "Thời gian (s)": round(r.time_sec, 3),
             "Lý do dừng": r.stopped_reason} for r in (ga, csa)]), hide_index=True, width="stretch")
    else:
        st.info("Chỉnh tham số ở thanh bên rồi bấm **Chạy GA và CSA**.")

# ------------------------------------------------------------------ thời khóa biểu
with tab_tkb:
    res = st.session_state.get("res")
    if not res or res["preset"] != preset:
        st.info("Hãy chạy ở tab đầu tiên trước.")
    else:
        a, b = st.columns([1, 2])
        algo = a.radio("Lịch của", ["GA", "CSA"], horizontal=True)
        group = b.selectbox("Lớp sinh viên", problem.groups)
        sol = res[algo].best_solution
        grid = [["" for _ in range(problem.n_days)] for _ in range(problem.n_periods)]
        color = [["" for _ in range(problem.n_days)] for _ in range(problem.n_periods)]
        bad = {i for code, _, idx in problem.violations(sol) if code.startswith("H") for i in idx}
        for i, (slot, room) in enumerate(sol):
            if problem.groups[problem.s_group[i]] != group:
                continue
            d, p = divmod(slot, problem.n_periods)
            c = problem.courses[problem.s_course[i]]
            grid[p][d] += ("\n" if grid[p][d] else "") + f"{c.name} | {problem.rooms[room].id} | {problem.teacher_name(c.teacher)}"
            color[p][d] = "#FFD6D0" if i in bad else CARD[problem.s_course[i] % len(CARD)]
        df = pd.DataFrame(grid, columns=DAY_NAMES[:problem.n_days], index=PERIOD_NAMES[:problem.n_periods])
        sty = df.style.apply(lambda col: [f"background-color:{color[r][df.columns.get_loc(col.name)]}; "
                                          "white-space:pre-wrap; font-weight:600" for r in range(len(col))], axis=0)
        st.dataframe(sty, width="stretch", height=60 + 70 * problem.n_periods)
        rows = []
        for i, (slot, room) in enumerate(sol):
            c = problem.courses[problem.s_course[i]]
            d, p = divmod(slot, problem.n_periods)
            rows.append({"Buổi": problem.session_label(i), "Học phần": c.name, "Lớp": c.group,
                         "Giảng viên": problem.teacher_name(c.teacher), "Ngày": DAY_NAMES[d],
                         "Ca": PERIOD_NAMES[p], "Phòng": problem.rooms[room].id})
        st.download_button("Tải toàn bộ lịch (CSV)", pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
                           f"tkb_{algo}.csv", "text/csv")

# ------------------------------------------------------------------ thực nghiệm
with tab_exp:
    kind = st.radio("Loại thực nghiệm", ["So sánh nhiều lần chạy", "Độ nhạy tham số"], horizontal=True)
    runs = st.slider("Số lần chạy lặp", 1, 10, 3)
    if kind == "Độ nhạy tham số":
        c1, c2 = st.columns(2)
        algo = c1.selectbox("Thuật toán", ["GA", "CSA"])
        options = {"GA": {"rmu": [0.05, 0.1, 0.2, 0.3, 0.5], "rco": [0.2, 0.4, 0.6, 0.8, 0.95]},
                   "CSA": {"AP": [0.0, 0.05, 0.1, 0.2, 0.4, 0.7], "fl": [0.5, 1.0, 1.5, 2.0, 3.0]}}[algo]
        param = c2.selectbox("Tham số", list(options))
        values = st.multiselect("Các giá trị", options[param], default=options[param])
    if st.button("Chạy thực nghiệm", type="primary"):
        bar = st.progress(0.0)
        prog = lambda d, t, m: bar.progress(d / t, text=m)
        if kind == "So sánh nhiều lần chạy":
            summary, raw = compare(problem, ga_p, csa_p, runs, progress=prog)
            st.dataframe(pd.DataFrame([dict(algorithm=k, **v) for k, v in summary.items()]), hide_index=True,
                         width="stretch")
            st.bar_chart(pd.DataFrame({"Cost TB": [summary[k]["mean"] for k in summary]}, index=list(summary)),
                         color=MINT)
        else:
            rows = sensitivity(problem, algo, ga_p if algo == "GA" else csa_p, param, sorted(values), runs, progress=prog)
            df = pd.DataFrame([{k: v for k, v in r.items() if k != "curve"} for r in rows])
            st.line_chart(df.set_index("value")[["mean"]], color=BLUE if algo == "GA" else GRAPE)
            st.dataframe(df, hide_index=True, width="stretch")
            st.download_button("Tải kết quả (CSV)", df.to_csv(index=False).encode("utf-8-sig"),
                               f"do_nhay_{algo}_{param}.csv", "text/csv")
        bar.empty()
