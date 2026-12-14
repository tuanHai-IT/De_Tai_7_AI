"""
problem.py - MÔ HÌNH HÓA BÀI TOÁN SẮP XẾP THỜI KHÓA BIỂU
=========================================================
Bài toán được phát biểu dưới dạng bài toán thỏa mãn ràng buộc (CSP - Chương 5)
kết hợp tối ưu hóa:

  X (tập biến)       : mỗi BUỔI HỌC (session) của mỗi học phần cần được xếp lịch
  D (miền giá trị)   : cặp (khung giờ, phòng học)
  C (tập ràng buộc)  :
     Ràng buộc CỨNG (bắt buộc thỏa mãn)
       H1. Một phòng không được có 2 buổi học cùng khung giờ
       H2. Một giảng viên không dạy 2 buổi cùng khung giờ
       H3. Một lớp sinh viên không học 2 buổi cùng khung giờ
       H4. Sức chứa phòng >= sĩ số lớp                    (ràng buộc đơn)
       H5. Loại phòng phải đúng (lý thuyết LT / thực hành TH) (ràng buộc đơn)
       H6. Không xếp vào khung giờ giảng viên bận           (ràng buộc đơn)
     Ràng buộc MỀM (nên thỏa mãn, càng ít vi phạm càng tốt)
       S1. Các buổi của cùng 1 học phần không nên rơi vào cùng 1 ngày
       S2. Lịch trong ngày của lớp sinh viên không nên có "tiết trống" xen giữa

Hàm chi phí (càng nhỏ càng tốt):
    cost(s) = W_HARD * (số vi phạm cứng) + W_SOFT * (số vi phạm mềm)
Hàm thích nghi (fitness, càng lớn càng tốt) dùng cho GA và CSA:
    Fitness(s) = 1 / (1 + cost(s))        ->  Fitness = 1  <=> lời giải hoàn hảo

Một LỜI GIẢI (nhiễm sắc thể trong GA / vị trí con quạ trong CSA) là một danh sách
có độ dài bằng số buổi học; phần tử thứ i (gen thứ i) = (slot, room) của buổi i.
"""

from dataclasses import dataclass, field, asdict
import json
import random

DAY_NAMES = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"]
PERIOD_NAMES = ["Ca 1 (7h-9h)", "Ca 2 (9h-11h)", "Ca 3 (13h-15h)",
                "Ca 4 (15h-17h)", "Ca 5 (17h-19h)", "Ca 6 (19h-21h)"]

W_HARD = 100   # trọng số vi phạm ràng buộc cứng
W_SOFT = 1     # trọng số vi phạm ràng buộc mềm


# ----------------------------------------------------------------------------
# Các thực thể dữ liệu
# ----------------------------------------------------------------------------
@dataclass
class Course:
    id: str
    name: str
    teacher: str          # id giảng viên
    group: str            # lớp sinh viên học học phần này
    students: int         # sĩ số
    sessions: int = 1     # số buổi / tuần
    room_type: str = "LT"  # "LT" (lý thuyết) hoặc "TH" (thực hành)


@dataclass
class Room:
    id: str
    capacity: int
    type: str = "LT"


@dataclass
class Teacher:
    id: str
    name: str
    unavailable: list = field(default_factory=list)  # các slot bận


# ----------------------------------------------------------------------------
# Lớp bài toán
# ----------------------------------------------------------------------------
class SchedulingProblem:
    def __init__(self, courses, rooms, teachers, n_days=5, n_periods=4,
                 name="Bài toán", use_domain_filter=True):
        self.name = name
        self.courses = list(courses)
        self.rooms = list(rooms)
        self.teachers = list(teachers)
        self.n_days = n_days
        self.n_periods = n_periods
        self.n_slots = n_days * n_periods
        self.use_domain_filter = use_domain_filter

        self.groups = sorted({c.group for c in self.courses})
        self._teacher_idx = {t.id: k for k, t in enumerate(self.teachers)}
        self._group_idx = {g: k for k, g in enumerate(self.groups)}

        # Danh sách biến X: mỗi buổi học là một biến
        self.sessions = []  # (chỉ số học phần, thứ tự buổi)
        for ci, c in enumerate(self.courses):
            for k in range(c.sessions):
                self.sessions.append((ci, k))
        self.n_genes = len(self.sessions)

        # Mảng tra cứu nhanh (tăng tốc hàm đánh giá)
        self.s_course = [ci for ci, _ in self.sessions]
        self.s_teacher = [self._teacher_idx[self.courses[ci].teacher] for ci, _ in self.sessions]
        self.s_group = [self._group_idx[self.courses[ci].group] for ci, _ in self.sessions]
        self.s_students = [self.courses[ci].students for ci, _ in self.sessions]
        self.s_type = [self.courses[ci].room_type for ci, _ in self.sessions]
        self.r_cap = [r.capacity for r in self.rooms]
        self.r_type = [r.type for r in self.rooms]
        self.t_unavail = [set(t.unavailable) for t in self.teachers]

        self._build_domains()

    # ------------------------------------------------------------------
    # Miền giá trị D. Nếu bật lọc miền (node consistency - Chương 5) thì
    # loại sẵn các giá trị vi phạm ràng buộc đơn H4, H5, H6.
    # ------------------------------------------------------------------
    def _build_domains(self):
        all_slots = list(range(self.n_slots))
        all_rooms = list(range(len(self.rooms)))
        self.dom_slots, self.dom_rooms = [], []
        for i in range(self.n_genes):
            if self.use_domain_filter:
                slots = [s for s in all_slots if s not in self.t_unavail[self.s_teacher[i]]]
                rooms = [r for r in all_rooms
                         if self.r_cap[r] >= self.s_students[i] and self.r_type[r] == self.s_type[i]]
                self.dom_slots.append(slots or all_slots)
                self.dom_rooms.append(rooms or all_rooms)
            else:
                self.dom_slots.append(all_slots)
                self.dom_rooms.append(all_rooms)

    def set_domain_filter(self, on):
        self.use_domain_filter = on
        self._build_domains()

    # ------------------------------------------------------------------
    # Sinh lời giải / gen ngẫu nhiên
    # ------------------------------------------------------------------
    def random_gene(self, i, rng=random):
        return (rng.choice(self.dom_slots[i]), rng.choice(self.dom_rooms[i]))

    def random_solution(self, rng=random):
        return [self.random_gene(i, rng) for i in range(self.n_genes)]

    # ------------------------------------------------------------------
    # Hàm đánh giá: trả về (cost, số vi phạm cứng, số vi phạm mềm)
    # ------------------------------------------------------------------
    def evaluate(self, sol):
        R, T, G = len(self.rooms), len(self.teachers), len(self.groups)
        P = self.n_periods
        room_cnt = {}
        teach_cnt = {}
        group_cnt = {}
        hard = 0
        course_days = {}
        group_day_periods = {}

        for i, (slot, room) in enumerate(sol):
            key = slot * R + room
            c = room_cnt.get(key, 0); hard += c; room_cnt[key] = c + 1           # H1
            key = slot * T + self.s_teacher[i]
            c = teach_cnt.get(key, 0); hard += c; teach_cnt[key] = c + 1         # H2
            g = self.s_group[i]
            key = slot * G + g
            c = group_cnt.get(key, 0); hard += c; group_cnt[key] = c + 1         # H3
            if self.r_cap[room] < self.s_students[i]:                             # H4
                hard += 1
            if self.r_type[room] != self.s_type[i]:                               # H5
                hard += 1
            if slot in self.t_unavail[self.s_teacher[i]]:                         # H6
                hard += 1

            day, period = divmod(slot, P)
            course_days.setdefault(self.s_course[i], []).append(day)
            group_day_periods.setdefault((g, day), set()).add(period)

        soft = 0
        for days in course_days.values():                                         # S1
            if len(days) > 1:
                soft += len(days) - len(set(days))
        for periods in group_day_periods.values():                                # S2
            if len(periods) > 1:
                soft += (max(periods) - min(periods) + 1) - len(periods)

        return W_HARD * hard + W_SOFT * soft, hard, soft

    def cost(self, sol):
        return self.evaluate(sol)[0]

    def fitness(self, sol):
        return 1.0 / (1.0 + self.cost(sol))

    # ------------------------------------------------------------------
    # Liệt kê chi tiết vi phạm (dùng cho giao diện)
    # ------------------------------------------------------------------
    def violations(self, sol):
        out = []           # (mã, mô tả, [chỉ số buổi học liên quan])
        by_room, by_teacher, by_group = {}, {}, {}
        for i, (slot, room) in enumerate(sol):
            by_room.setdefault((slot, room), []).append(i)
            by_teacher.setdefault((slot, self.s_teacher[i]), []).append(i)
            by_group.setdefault((slot, self.s_group[i]), []).append(i)
        for (slot, room), lst in by_room.items():
            if len(lst) > 1:
                out.append(("H1", f"Trùng phòng {self.rooms[room].id} lúc {self.slot_name(slot)}: "
                            + ", ".join(self.session_label(i) for i in lst), lst))
        for (slot, t), lst in by_teacher.items():
            if len(lst) > 1:
                out.append(("H2", f"GV {self.teachers[t].name} dạy trùng giờ {self.slot_name(slot)}: "
                            + ", ".join(self.session_label(i) for i in lst), lst))
        for (slot, g), lst in by_group.items():
            if len(lst) > 1:
                out.append(("H3", f"Lớp {self.groups[g]} học trùng giờ {self.slot_name(slot)}: "
                            + ", ".join(self.session_label(i) for i in lst), lst))
        for i, (slot, room) in enumerate(sol):
            if self.r_cap[room] < self.s_students[i]:
                out.append(("H4", f"{self.session_label(i)}: phòng {self.rooms[room].id} "
                            f"({self.r_cap[room]} chỗ) < sĩ số {self.s_students[i]}", [i]))
            if self.r_type[room] != self.s_type[i]:
                out.append(("H5", f"{self.session_label(i)}: cần phòng {self.s_type[i]} "
                            f"nhưng xếp phòng {self.r_type[room]}", [i]))
            if slot in self.t_unavail[self.s_teacher[i]]:
                out.append(("H6", f"{self.session_label(i)}: GV bận lúc {self.slot_name(slot)}", [i]))
        days_of = {}
        for i, (slot, _) in enumerate(sol):
            days_of.setdefault(self.s_course[i], []).append((slot // self.n_periods, i))
        for ci, lst in days_of.items():
            seen = {}
            for d, i in lst:
                seen.setdefault(d, []).append(i)
            for d, idx in seen.items():
                if len(idx) > 1:
                    out.append(("S1", f"Học phần {self.courses[ci].id} có {len(idx)} buổi cùng {DAY_NAMES[d]}", idx))
        gdp = {}
        for i, (slot, _) in enumerate(sol):
            d, p = divmod(slot, self.n_periods)
            gdp.setdefault((self.s_group[i], d), set()).add(p)
        for (g, d), ps in gdp.items():
            gap = (max(ps) - min(ps) + 1) - len(ps)
            if gap > 0:
                out.append(("S2", f"Lớp {self.groups[g]} có {gap} ca trống xen giữa vào {DAY_NAMES[d]}", []))
        return out

    # ------------------------------------------------------------------
    # Tiện ích hiển thị
    # ------------------------------------------------------------------
    def slot_name(self, slot):
        d, p = divmod(slot, self.n_periods)
        return f"{DAY_NAMES[d]} - {PERIOD_NAMES[p]}"

    def session_label(self, i):
        ci, k = self.sessions[i]
        c = self.courses[ci]
        return f"{c.id}" + (f"#{k + 1}" if c.sessions > 1 else "")

    def teacher_name(self, tid):
        return self.teachers[self._teacher_idx[tid]].name

    def summary(self):
        return (f"{self.name}: {len(self.courses)} học phần, {self.n_genes} buổi học, "
                f"{len(self.groups)} lớp SV, {len(self.teachers)} GV, {len(self.rooms)} phòng, "
                f"{self.n_days} ngày x {self.n_periods} ca = {self.n_slots} khung giờ")

    # ------------------------------------------------------------------
    # Lưu / đọc JSON
    # ------------------------------------------------------------------
    def to_dict(self):
        return {"name": self.name, "n_days": self.n_days, "n_periods": self.n_periods,
                "courses": [asdict(c) for c in self.courses],
                "rooms": [asdict(r) for r in self.rooms],
                "teachers": [asdict(t) for t in self.teachers]}

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @staticmethod
    def from_dict(d):
        return SchedulingProblem([Course(**c) for c in d["courses"]],
                                 [Room(**r) for r in d["rooms"]],
                                 [Teacher(**t) for t in d["teachers"]],
                                 d.get("n_days", 5), d.get("n_periods", 4), d.get("name", "Bài toán"))

    @staticmethod
    def load(path):
        with open(path, encoding="utf-8") as f:
            return SchedulingProblem.from_dict(json.load(f))


# ----------------------------------------------------------------------------
# Sinh dữ liệu ngẫu nhiên và các bộ dữ liệu mẫu
# ----------------------------------------------------------------------------
SUBJECTS = ["Trí tuệ nhân tạo", "Cấu trúc dữ liệu", "Cơ sở dữ liệu", "Mạng máy tính",
            "Hệ điều hành", "Lập trình Python", "Toán rời rạc", "Xác suất thống kê",
            "Kinh tế vi mô", "Kinh tế vĩ mô", "Marketing căn bản", "Kế toán tài chính",
            "Phân tích dữ liệu", "Học máy", "Lập trình Web", "Phát triển ứng dụng di động",
            "An toàn thông tin", "Kỹ thuật phần mềm", "Đồ họa máy tính", "Tiếng Anh chuyên ngành",
            "Quản trị học", "Tài chính doanh nghiệp", "Thương mại điện tử", "Hệ thống thông tin"]
LAST_NAMES = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Võ", "Đặng", "Bùi", "Đỗ", "Huỳnh"]
FIRST_NAMES = ["An", "Bình", "Châu", "Dũng", "Hà", "Hùng", "Khoa", "Lan", "Minh", "Nam",
               "Ngọc", "Phong", "Quân", "Sơn", "Tâm", "Thảo", "Trang", "Tuấn", "Vy", "Yến"]


def generate_problem(n_groups=4, courses_per_group=4, n_teachers=8, n_lt_rooms=4, n_th_rooms=1,
                     n_days=5, n_periods=4, lab_ratio=0.2, two_session_ratio=0.4,
                     busy_slots_per_teacher=2, seed=1, name="Ngẫu nhiên"):
    rng = random.Random(seed)
    n_slots = n_days * n_periods
    teachers = []
    for k in range(n_teachers):
        busy = rng.sample(range(n_slots), min(busy_slots_per_teacher, n_slots))
        teachers.append(Teacher(f"GV{k + 1:02d}",
                                f"{rng.choice(LAST_NAMES)} {rng.choice(FIRST_NAMES)}", sorted(busy)))
    rooms = []
    caps = [40, 50, 60, 80, 100]
    for k in range(n_lt_rooms):
        rooms.append(Room(f"A{101 + k}", caps[k % len(caps)] if k else 100, "LT"))
    for k in range(n_th_rooms):
        rooms.append(Room(f"LAB{k + 1}", 60, "TH"))
    max_lt = max([r.capacity for r in rooms if r.type == "LT"] or [100])

    courses = []
    cid = 1
    for g in range(n_groups):
        group = f"K{47 + g // 3}-{chr(65 + g % 3)}" if n_groups > 3 else f"K47-{chr(65 + g)}"
        students = rng.choice([35, 45, 55, 60, 70, 80])
        students = min(students, max_lt)
        subjects = rng.sample(SUBJECTS, min(courses_per_group, len(SUBJECTS)))
        for s_idx in range(courses_per_group):
            is_lab = n_th_rooms > 0 and rng.random() < lab_ratio
            sess = 2 if rng.random() < two_session_ratio else 1
            courses.append(Course(f"HP{cid:03d}", subjects[s_idx % len(subjects)] + (" (TH)" if is_lab else ""),
                                  f"GV{rng.randrange(n_teachers) + 1:02d}", group,
                                  min(students, 60) if is_lab else students, sess,
                                  "TH" if is_lab else "LT"))
            cid += 1
    return SchedulingProblem(courses, rooms, teachers, n_days, n_periods, name)


PRESETS = {
    "Nhỏ":   dict(n_groups=3, courses_per_group=4, n_teachers=6, n_lt_rooms=3, n_th_rooms=1,
                  n_days=5, n_periods=4, seed=11),
    "Vừa":   dict(n_groups=6, courses_per_group=5, n_teachers=12, n_lt_rooms=4, n_th_rooms=1,
                  n_days=5, n_periods=4, seed=22),
    "Lớn":   dict(n_groups=10, courses_per_group=6, n_teachers=20, n_lt_rooms=6, n_th_rooms=2,
                  n_days=6, n_periods=4, seed=33),
    "Rất lớn": dict(n_groups=15, courses_per_group=6, n_teachers=28, n_lt_rooms=8, n_th_rooms=2,
                    n_days=6, n_periods=5, seed=44),
}


def make_preset(name):
    p = generate_problem(name=f"Bộ dữ liệu {name}", **PRESETS[name])
    return p
