# Ứng dụng thuật toán Di truyền (GA) và thuật toán Tìm kiếm Bầy quạ (CSA) cho bài toán Sắp xếp lịch

Đồ án học phần **Trí tuệ nhân tạo**, đề tài số 7 (GA × Scheduling). Thuật toán seminar của nhóm là **Crow Search Algorithm (CSA)**.

## 1. Cài đặt và chạy

```bash
pip install -r requirements.txt

python main.py                   # PySide6      : ứng dụng desktop chính (mặc định)
python main.py --ui streamlit    # Streamlit    : trang web phân tích, mở trên trình duyệt
python main.py --ui dpg          # Dear PyGui   : màn hình "cuộc đua" GA và CSA chạy song song
python main.py --ui ctk          # CustomTkinter: bản gọn nhẹ

python run_experiments.py --runs 10   # chạy toàn bộ thực nghiệm, xuất CSV + PNG vào results/
```
Cần Python 3.9 trở lên. Hai thuật toán GA và CSA **tự cài đặt từ đầu**, không dùng thư viện tối ưu nào.
Bản CustomTkinter cần Tkinter (có sẵn khi cài Python từ python.org; trên Linux cài thêm gói `python3-tk`).

### Các thư viện giao diện sử dụng (theo danh sách pythonguis.com)

| Thư viện | Vai trò trong đồ án | Vì sao chọn |
|---|---|---|
| **PySide6** (Qt 6) | Ứng dụng desktop chính: dữ liệu, xếp lịch trực tiếp, thực nghiệm | Bài viết khuyên dùng PySide6 thay cho PyQt5 (bản cũ); giấy phép LGPL |
| **Streamlit** | Trang web phân tích và so sánh GA/CSA, tải CSV | Hợp với dashboard dữ liệu và demo thuật toán |
| **Dear PyGui** | Màn hình theo dõi cuộc đua GA và CSA theo thời gian thực | Vẽ bằng GPU, hợp với trực quan hóa thời gian thực |
| **CustomTkinter** | Bản giao diện gọn nhẹ | Giao diện hiện đại trên nền Tkinter có sẵn của Python |
| matplotlib | Biểu đồ trong PySide6, CustomTkinter và báo cáo | |

Cả 4 giao diện **dùng chung phần lõi `core/`**: sửa thuật toán một lần, mọi giao diện đều nhận.

## 2. Cấu trúc chương trình

```
DoAn_v4/
├── main.py                  # Điểm khởi chạy chung, chọn giao diện bằng --ui
├── run_experiments.py       # Chạy thực nghiệm không cần giao diện (cho Chương 4)
├── core/                    # PHẦN LÕI (không phụ thuộc giao diện)
│   ├── problem.py           # Mô hình bài toán: biến, miền, ràng buộc, hàm cost/fitness, sinh dữ liệu
│   ├── result.py            # Cấu trúc kết quả chung của các thuật toán
│   ├── ga.py                # Giải thuật Di truyền (bám mã giả GA(Fitness, θ, n, rco, rmu) trong bài giảng)
│   ├── csa.py               # Thuật toán Bầy quạ (Askarzadeh 2016), rời rạc hóa cho bài toán xếp lịch
│   └── experiments.py       # So sánh GA/CSA, khả năng mở rộng, độ nhạy tham số
├── app_pyside6/             # GIAO DIỆN CHÍNH - PySide6
│   ├── main_window.py       # Cửa sổ chính, thanh điều hướng, thẻ bộ dữ liệu
│   ├── schedule_page.py     # Trang Lịch: thời khóa biểu trực tiếp, bảng tham số, thanh điều khiển nổi
│   ├── data_page.py         # Trang Dữ liệu
│   ├── experiment_page.py   # Trang Thực nghiệm
│   ├── about_page.py        # Trang Giới thiệu
│   ├── theme.py             # Hệ thống thiết kế: màu, font, QSS, thanh kéo, công tắc, sparkline
│   ├── workers.py           # Luồng chạy nền (QThread), biểu đồ matplotlib nhúng
│   └── assets/              # Font Be Vietnam Pro, icon SVG
├── app_streamlit/streamlit_app.py      # GIAO DIỆN WEB - Streamlit
├── app_dearpygui/race_monitor.py       # CUỘC ĐUA THỜI GIAN THỰC - Dear PyGui
├── app_customtkinter/lite_app.py       # BẢN GỌN - CustomTkinter
├── data/                    # 4 bộ dữ liệu mẫu (.json)
├── results/                 # Kết quả thực nghiệm (CSV + PNG) đã chạy sẵn
└── screenshots/             # Ảnh chụp các giao diện (dùng cho báo cáo)
```

## 3. Phát biểu bài toán (CSP, Chương 5)

| Thành phần | Nội dung |
|---|---|
| Biến **X** | Mỗi buổi học của mỗi học phần (một học phần có thể có 1 hoặc 2 buổi/tuần) |
| Miền **D** | Cặp (khung giờ, phòng). Khung giờ = ngày × ca |
| Ràng buộc cứng | H1 trùng phòng · H2 trùng giảng viên · H3 trùng lớp SV · H4 sức chứa · H5 loại phòng LT/TH · H6 giảng viên bận |
| Ràng buộc mềm | S1 các buổi của cùng học phần nên khác ngày · S2 không có ca trống xen giữa trong ngày |
| Hàm mục tiêu | `cost = 100·(vi phạm cứng) + 1·(vi phạm mềm)`, `Fitness = 1/(1+cost)` |

H4, H5, H6 là **ràng buộc đơn**. Khi bật tùy chọn "Lọc miền giá trị", chương trình loại các giá trị vi phạm khỏi miền ngay từ đầu (node consistency, Chương 5). Tắt tùy chọn này để quan sát thuật toán phải tự xử lý các ràng buộc đó.

## 4. Thuật toán

**GA**: mỗi nhiễm sắc thể là một lịch, gen thứ i = (slot, phòng) của buổi i. Thuật toán gồm 3 toán tử theo bài giảng: tái sản xuất (1−rco)·n cá thể, lai ghép rco·n/2 cặp, đột biến rmu·n cá thể. Các tùy chọn để làm thực nghiệm: chọn lọc roulette hoặc tournament, lai ghép 1 điểm / 2 điểm / đồng nhất, có hoặc không có elitism.

**CSA**: mỗi con quạ giữ một lịch (vị trí) và nhớ lịch tốt nhất nó từng tìm được (trí nhớ). Ở mỗi vòng lặp, quạ i bám theo quạ j ngẫu nhiên:
- Nếu `r ≥ AP`: quạ i sao chép `round(min(r·fl, 1)·|D|)` gen từ trí nhớ m_j, trong đó D là tập gen mà x_i khác m_j. Trường hợp `r·fl > 1` tương ứng "bay vượt qua" m_j: một số gen được gán ngẫu nhiên.
- Nếu `r < AP` (quạ j phát hiện bị bám): quạ i bay ngẫu nhiên, theo kiểu toàn phần (đúng bài báo gốc) hoặc một phần.

## 5. Kết quả thực nghiệm tóm tắt (10 lần chạy, n = N = 50, 300 vòng lặp)

| Bộ dữ liệu | Số buổi | GA cost TB | CSA cost TB | GA khả thi | CSA khả thi |
|---|---|---|---|---|---|
| Nhỏ | 16 | 0 | 0 | 100% | 100% |
| Vừa | 42 | 0 | 0 | 100% | 100% |
| Lớn | 85 | 0.2 | 9.8 | 100% | 100% |
| Rất lớn | 126 | 9.4 | 81.2 | 100% | 70% |

Nhận xét chính:
- Trên dữ liệu nhỏ, cả hai thuật toán đều tìm được lời giải hoàn hảo.
- Khi bài toán lớn dần, GA hội tụ nhanh hơn và ổn định hơn nhờ lai ghép kết hợp được nhiều lời giải tốt.
- CSA nhạy với AP. AP quá lớn (≥ 0.4) làm quạ bay ngẫu nhiên quá nhiều nên kết quả xấu đi rõ rệt.

Chi tiết xem `results/*.csv` và `results/*.png`.

## 6. Phân công nhiệm vụ (4 thành viên)

Chi tiết công việc và đóng góp của từng thành viên:

| Thành viên | Mã nguồn | Báo cáo | Thuyết trình và trả lời câu hỏi | Đóng góp |
|---|---|---|---|---|
| **Lý Minh Đạt** | Mô hình bài toán và dữ liệu (`core/problem.py`, `core/result.py`), điểm khởi động `main.py`, ghép nối các mô-đun; giao diện chính PySide6 (`app_pyside6/`); lập kế hoạch và phân công | Lời cảm ơn, Chương 1, mục 2.3.4, tổng hợp và định dạng báo cáo | Giới thiệu đề tài, mô hình CSP và hàm cost; demo ứng dụng PySide6 | 100% |
| **Lê Dương Anh Khoa** | Giải thuật Di truyền (`core/ga.py`): chọn lọc, ba kiểu lai ghép, đột biến, elitism; giao diện CustomTkinter (`app_customtkinter/`) | Mục 2.1, 2.3.1, 2.3.2 và phần GA của mục 2.3.3 | Trình bày GA và cách mã hóa lời giải; demo bản gọn CustomTkinter | 100% |
| **Võ Hoàng Tuấn Hải** | Thuật toán Bầy quạ và rời rạc hóa (`core/csa.py`); giao diện Dear PyGui (`app_dearpygui/`) | Mục 2.2, phần CSA của mục 2.3.3, Chương 4 | Trình bày CSA và cách rời rạc hóa; demo cuộc đua GA và CSA | 100% |
| **Nguyễn Đức Trung** | Thực nghiệm (`core/experiments.py`, `run_experiments.py`), xuất CSV và biểu đồ; giao diện web Streamlit (`app_streamlit/`) | Chương 3, Phụ lục | Trình bày kết quả thực nghiệm; demo Streamlit | 100% |

**Lưu ý**: Cả 4 thành viên đều cần đọc hiểu toàn bộ mã nguồn để phục vụ phần trình bày và trả lời câu hỏi vấn đáp.

## 7. Câu hỏi vấn đáp thường gặp (gợi ý)

1. *Vì sao dùng Fitness = 1/(1+cost)?* Để chuyển bài toán cực tiểu cost thành cực đại fitness. Cách này cho giá trị nằm trong (0, 1], dùng được trực tiếp cho chọn lọc roulette P(hi) = Fitness(hi)/ΣFitness, và θ = 1 tương ứng lời giải hoàn hảo.
2. *Tại sao trọng số vi phạm cứng là 100?* Để một vi phạm cứng luôn "đắt" hơn mọi tổ hợp vi phạm mềm có thể xảy ra, nên thuật toán ưu tiên lời giải khả thi trước.
3. *CSA gốc chạy trên số thực, nhóm áp dụng cho lịch như thế nào?* Xem mục 4. AP và fl vẫn giữ đúng vai trò: AP quyết định khám phá hay khai thác, fl quyết định độ dài bước nhảy.
4. *Điểm khác nhau cốt lõi giữa GA và CSA?* GA không có trí nhớ cá thể; thế hệ mới thay thế thế hệ cũ và thông tin được trao đổi qua lai ghép. CSA có trí nhớ m_i; mỗi con quạ học từ trí nhớ của con khác.
5. *Elitism có trong slide không?* Không. Đây là phần mở rộng để không làm mất lời giải tốt nhất. Có thể tắt elitism trên giao diện để so sánh.
6. *So sánh có công bằng không?* Có. Hai thuật toán dùng cùng kích thước quần thể, cùng số vòng lặp (tức cùng số lần đánh giá fitness) và cùng seed.
