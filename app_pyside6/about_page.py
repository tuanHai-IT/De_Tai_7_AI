"""about_page.py - Nội dung trang Giới thiệu."""
TITLE = ("Ứng dụng thuật toán Di truyền (GA) và thuật toán Tìm kiếm Bầy quạ (CSA) "
         "cho bài toán Sắp xếp lịch")

ABOUT_HTML = f"""<style>h2{{color:#111827;font-weight:600}} h3{{color:#3B5BFF;margin-top:18px;font-weight:600}}
pre{{background:#F9FAFB;color:#111827;padding:12px;border:1px solid #E5E7EB}} code{{color:#8B5CF6}}</style>

<h2>{TITLE}</h2>
<p><b>Học phần:</b> Trí tuệ nhân tạo &nbsp;|&nbsp; <b>Đề tài số 7</b> (GA × Scheduling) + thuật toán seminar: Crow Search Algorithm</p>

<h3>1. Bài toán</h3>
<p>Xếp mỗi buổi học của các học phần vào một <b>(khung giờ, phòng)</b> sao cho thỏa mãn các ràng buộc.
Bài toán được phát biểu theo dạng <b>CSP</b> (Chương 5): biến X = các buổi học, miền D = (khung giờ, phòng),
ràng buộc C gồm ràng buộc cứng H1–H6 và ràng buộc mềm S1–S2.</p>
<p><code>cost = 100 × vi phạm cứng + 1 × vi phạm mềm</code> &nbsp;&nbsp; <code>Fitness = 1 / (1 + cost)</code></p>

<h3>2. Giải thuật Di truyền – GA (theo bài giảng Chương 4)</h3>
<pre>
GA(Fitness, θ, n, rco, rmu)
  H ← sinh ngẫu nhiên n cá thể; tính Fitness(h)
  while max Fitness(h) &lt; θ:
      Tái sản xuất : chọn (1 − rco)·n cá thể theo P(hi) = Fitness(hi) / ΣFitness(hj)
      Lai ghép     : chọn rco·n/2 cặp theo P(hi), mỗi cặp sinh 2 con
      Đột biến     : chọn rmu·n cá thể (xác suất đều), đổi 1 gen ngẫu nhiên
      H ← Hnext
  return argmax Fitness(h)
</pre>
<p>Nhiễm sắc thể = danh sách gen, gen thứ i = (khung giờ, phòng) của buổi học i.</p>

<h3>3. Thuật toán Bầy quạ – CSA (Askarzadeh, 2016)</h3>
<pre>
Khởi tạo vị trí x_i của N con quạ; trí nhớ m_i ← x_i
for iter = 1..iter_max:
    for mỗi quạ i: chọn ngẫu nhiên quạ j
        if r_j ≥ AP : x_i ← x_i + r_i·fl·(m_j − x_i)    (bám theo quạ j)
        else        : x_i ← vị trí ngẫu nhiên             (quạ j phát hiện, đánh lừa)
    đánh giá; nếu f(x_i) tốt hơn f(m_i) thì m_i ← x_i
return trí nhớ tốt nhất
</pre>
<p><b>Rời rạc hóa:</b> (m_j − x_i) = tập gen khác nhau D; quạ i sao chép
round(min(r_i·fl, 1)·|D|) gen từ m_j; nếu r_i·fl &gt; 1 thì "bay vượt" bằng cách gán ngẫu nhiên thêm một số gen.
AP điều khiển <i>khám phá</i>, fl điều khiển <i>bước nhảy</i>.</p>

<h3>4. Hướng dẫn sử dụng</h3>
<ol>
<li><b>Dữ liệu</b>: chọn bộ mẫu (Nhỏ / Vừa / Lớn / Rất lớn), sinh ngẫu nhiên hoặc mở tệp JSON.</li>
<li><b>Lịch</b>: chỉnh tham số ở bảng bên phải, bấm ▶ trên thanh nổi để GA và CSA lần lượt xếp lịch; thời khóa biểu được vẽ lại trực tiếp trong lúc chạy. Thẻ viền đỏ là buổi vi phạm ràng buộc cứng.</li>
<li><b>Thực nghiệm</b>: so sánh nhiều lần chạy, khả năng mở rộng, độ nhạy tham số; xuất CSV.</li>
<li><b>Giao diện khác</b>: <code>python main.py --ui streamlit</code> (web), <code>--ui dpg</code> (Dear PyGui), <code>--ui ctk</code> (CustomTkinter).</li>
</ol>
"""



