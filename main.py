"""
main.py - Điểm khởi chạy chung cho mọi giao diện của đồ án
Đề tài: Ứng dụng thuật toán Di truyền (GA) và thuật toán Tìm kiếm Bầy quạ (CSA)
        cho bài toán Sắp xếp lịch

Cả 4 giao diện dùng CHUNG phần lõi trong core/ (mô hình bài toán, GA, CSA, thực nghiệm).

    python main.py                  -> PySide6   : ứng dụng desktop chính (mặc định)
    python main.py --ui streamlit   -> Streamlit : trang web phân tích và so sánh
    python main.py --ui dpg         -> Dear PyGui: màn hình theo dõi cuộc đua thời gian thực
    python main.py --ui ctk         -> CustomTkinter: bản gọn nhẹ
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main():
    ap = argparse.ArgumentParser(description="TKB Optimizer - GA và CSA cho bài toán xếp lịch")
    ap.add_argument("--ui", default="qt", choices=["qt", "streamlit", "dpg", "ctk"],
                    help="qt (PySide6, mặc định), streamlit, dpg (Dear PyGui), ctk (CustomTkinter)")
    ui = ap.parse_args().ui
    print(f"TKB Optimizer v4 - giao diện: {ui}")
    if ui == "qt":
        from app_pyside6.main_window import run
        sys.exit(run())
    if ui == "streamlit":
        app = os.path.join(HERE, "app_streamlit", "streamlit_app.py")
        theme = ["--theme.base", "light", "--theme.primaryColor", "#3B5BFF", "--theme.backgroundColor", "#FFFFFF",
                 "--theme.secondaryBackgroundColor", "#EEF1F8", "--theme.textColor", "#101828"]
        sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run", app, *theme]))
    if ui == "dpg":
        from app_dearpygui.race_monitor import run
        run()
    if ui == "ctk":
        from app_customtkinter.lite_app import run
        run()


if __name__ == "__main__":
    main()
