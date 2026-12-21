"""Seed reference catalogs (56+ multi-major illustrative subjects, question bank, universities) and optional demo accounts."""

import json
import unicodedata
from datetime import date, timedelta
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import generate_join_code, hash_password
from app.models.entities import (
    AcademicTerm,
    AdvisorAssignment,
    Assessment,
    Classroom,
    ClassMember,
    DatasetRecord,
    Enrollment,
    Faculty,
    Grade,
    GradeComponent,
    LecturerProfile,
    Major,
    ModelMetric,
    ModelVersion,
    Notification,
    Question,
    QuestionOption,
    Role,
    StudentProfile,
    StudyPlan,
    StudyTask,
    Subject,
    SubjectTopic,
    SystemSetting,
    University,
    User,
)
from app.services.grading import calculate_subject_grade
from app.services.planner import analyze_strengths_weaknesses, generate_personalized_schedule
from app.services.vector_search import sync_pgvector_table, text_to_embedding


def normalize_text(text: str) -> str:
    s = (text or "").strip().lower()
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return " ".join(s.replace("đ", "d").split())


UNIVERSITIES = [
    ("Đại học Bách khoa Hà Nội", "HUST", "Đại học"),
    ("Đại học Quốc gia Hà Nội", "VNU-HN", "Đại học"),
    ("Đại học Quốc gia TP.HCM", "VNU-HCM", "Đại học"),
    ("Học viện Công nghệ Bưu chính Viễn thông", "PTIT", "Học viện"),
    ("Đại học Kinh tế Quốc dân", "NEU", "Đại học"),
    ("Đại học Kinh tế TP.HCM", "UEH", "Đại học"),
    ("Đại học Ngoại thương", "FTU", "Đại học"),
    ("Đại học Sư phạm Hà Nội", "HNUE", "Đại học"),
    ("Đại học Y Hà Nội", "HMU", "Đại học"),
    ("Đại học Luật Hà Nội", "HLU", "Đại học"),
    ("Đại học Kiến trúc Hà Nội", "HAU", "Đại học"),
    ("Đại học FPT", "FPTU", "Đại học"),
    ("Đại học Tôn Đức Thắng", "TDTU", "Đại học"),
    ("Đại học Đà Nẵng", "UDN", "Đại học"),
    ("Đại học Cần Thơ", "CTU", "Đại học"),
    ("Học viện Ngân hàng", "BAV", "Học viện"),
    ("Học viện Tài chính", "AOF", "Học viện"),
    ("Cao đẳng FPT Polytechnic", "FPOLY", "Cao đẳng"),
]

# 16 nhóm ngành, 56 môn học mẫu minh họa (không đại diện chương trình đào tạo chính thức của trường cụ thể nào)
SUBJECT_CATALOG: list[tuple[str, str, str, float, list[str]]] = [
    # Công nghệ thông tin (5)
    ("IT101", "Nhập môn Lập trình (Python/C)", "Công nghệ thông tin", 3, ["Biến & kiểu dữ liệu", "Cấu trúc điều khiển", "Hàm & đệ quy", "Mảng & chuỗi", "Đọc/ghi tệp"]),
    ("IT201", "Cấu trúc dữ liệu và Giải thuật", "Công nghệ thông tin", 4, ["Độ phức tạp thuật toán", "Danh sách liên kết, Stack & Queue", "Cây nhị phân & Heap", "Đồ thị (BFS/DFS/Dijkstra)", "Quy hoạch động"]),
    ("IT202", "Cơ sở dữ liệu", "Công nghệ thông tin", 3, ["Mô hình ER", "Đại số quan hệ", "Ngôn ngữ SQL", "Chuẩn hóa dữ liệu", "Giao dịch & Index"]),
    ("IT301", "Mạng máy tính", "Công nghệ thông tin", 3, ["Mô hình OSI & TCP/IP", "Tầng ứng dụng (HTTP/DNS)", "Tầng giao vận (TCP/UDP)", "Địa chỉ IP & Định tuyến", "An toàn mạng cơ bản"]),
    ("IT305", "Trí tuệ nhân tạo & Học máy cơ bản", "Công nghệ thông tin", 3, ["Tìm kiếm & Heuristic", "Tiền xử lý dữ liệu", "Học có giám sát", "Phân cụm K-Means", "Đánh giá mô hình"]),
    # Kinh tế (4)
    ("EC101", "Kinh tế vi mô", "Kinh tế", 3, ["Cung, cầu & cân bằng thị trường", "Độ co giãn", "Hành vi người tiêu dùng", "Chi phí sản xuất", "Cấu trúc thị trường"]),
    ("EC102", "Kinh tế vĩ mô", "Kinh tế", 3, ["Đo lường GDP & CPI", "Tổng cung - tổng cầu", "Chính sách tài khóa", "Chính sách tiền tệ", "Lạm phát & thất nghiệp"]),
    ("EC201", "Kinh tế lượng", "Kinh tế", 3, ["Mô hình hồi quy tuyến tính", "Kiểm định giả thuyết", "Đa cộng tuyến", "Phương sai sai số thay đổi", "Chuỗi thời gian cơ bản"]),
    ("EC205", "Kinh tế quốc tế", "Kinh tế", 3, ["Lý thuyết lợi thế so sánh", "Thuế quan & hạn ngạch", "Tỷ giá hối đoái", "Cán cân thanh toán"]),
    # Tài chính ngân hàng (4)
    ("FB101", "Tài chính doanh nghiệp", "Tài chính ngân hàng", 3, ["Giá trị thời gian của tiền", "Định giá trái phiếu & cổ phiếu", "Ngân sách vốn (NPV/IRR)", "Chi phí vốn & cơ cấu vốn"]),
    ("FB102", "Tiền tệ và Ngân hàng", "Tài chính ngân hàng", 3, ["Bản chất tiền tệ", "Ngân hàng trung ương", "Ngân hàng thương mại", "Lãi suất & thị trường tiền tệ"]),
    ("FB201", "Đầu tư tài chính", "Tài chính ngân hàng", 3, ["Rủi ro & tỷ suất sinh lời", "Danh mục đầu tư Markowitz", "Mô hình CAPM", "Phái sinh cơ bản"]),
    ("FB204", "Quản trị rủi ro tài chính", "Tài chính ngân hàng", 3, ["Rủi ro tín dụng", "Rủi ro thị trường (VaR)", "Rủi ro thanh khoản", "Phòng ngừa rủi ro"]),
    # Kế toán (3)
    ("AC101", "Nguyên lý kế toán", "Kế toán", 3, ["Đối tượng kế toán", "Phương trình kế toán", "Tài khoản & ghi sổ kép", "Chứng từ & sổ kế toán", "Lập báo cáo tài chính"]),
    ("AC201", "Kế toán tài chính", "Kế toán", 4, ["Kế toán tiền & phải thu", "Kế toán hàng tồn kho", "Kế toán tài sản cố định", "Kế toán doanh thu & chi phí"]),
    ("AC205", "Kế toán quản trị", "Kế toán", 3, ["Phân loại chi phí", "Phân tích CVP (hòa vốn)", "Dự toán ngân sách", "Đánh giá hiệu quả"]),
    # Marketing (3)
    ("MK101", "Nguyên lý Marketing", "Marketing", 3, ["Môi trường marketing", "Hành vi khách hàng", "STP (Phân khúc - Chọn mục tiêu - Định vị)", "Marketing Mix 4P"]),
    ("MK201", "Digital Marketing", "Marketing", 3, ["SEO & Content Marketing", "Social Media Marketing", "Email & Automation", "Phân tích chỉ số KPI/ROI"]),
    ("MK204", "Nghiên cứu thị trường", "Marketing", 3, ["Thiết kế bảng hỏi", "Chọn mẫu khảo sát", "Thu thập dữ liệu", "Phân tích & báo cáo insight"]),
    # Ngoại ngữ (4)
    ("FL101", "Tiếng Anh học thuật 1", "Ngoại ngữ", 3, ["Ngữ pháp nền tảng", "Kỹ năng đọc hiểu (Skimming/Scanning)", "Viết đoạn văn học thuật", "Nghe hiểu & phát âm"]),
    ("FL102", "Tiếng Anh học thuật 2", "Ngoại ngữ", 3, ["Viết luận cấu trúc", "Thuyết trình học thuật", "Từ vựng chuyên ngành", "Phản biện nghe nói"]),
    ("FL201", "Tiếng Nhật giao tiếp sơ cấp", "Ngoại ngữ", 3, ["Bảng chữ cái Hiragana/Katakana", "Mẫu câu giới thiệu", "Động từ nhóm 1-2-3", "Hội thoại sinh hoạt"]),
    ("FL202", "Tiếng Hàn sơ cấp", "Ngoại ngữ", 3, ["Bảng chữ cái Hangul", "Trợ từ cơ bản", "Thì hiện tại/quá khứ", "Giao tiếp cơ bản"]),
    # Kỹ thuật (4)
    ("EN101", "Cơ học kỹ thuật", "Kỹ thuật", 3, ["Tĩnh học & hệ lực", "Cân bằng vật rắn", "Động học chất điểm", "Động lực học cơ bản"]),
    ("EN102", "Vẽ kỹ thuật & CAD", "Kỹ thuật", 3, ["Hình chiếu vuông góc", "Mặt cắt & hình cắt", "Ghi kích thước", "Thực hành AutoCAD 2D"]),
    ("EN201", "Sức bền vật liệu", "Kỹ thuật", 3, ["Kéo - nén đúng tâm", "Xoắn thuần túy", "Uốn phẳng ngang", "Ổn định thanh chịu nén"]),
    ("EN204", "Nhiệt động lực học", "Kỹ thuật", 3, ["Định luật 1 nhiệt động", "Định luật 2 & entropy", "Chu trình nhiệt", "Truyền nhiệt cơ bản"]),
    # Điện tử viễn thông (4)
    ("ET101", "Lý thuyết mạch điện", "Điện tử viễn thông", 3, ["Định luật Kirchhoff", "Phân tích nút & vòng", "Mạch xoay chiều", "Cộng hưởng & mạch RLC"]),
    ("ET201", "Điện tử tương tự", "Điện tử viễn thông", 3, ["Diode & mạch chỉnh lưu", "Transistor BJT", "MOSFET", "Khuếch đại thuật toán Op-Amp"]),
    ("ET202", "Xử lý tín hiệu số", "Điện tử viễn thông", 3, ["Tín hiệu rời rạc", "Biến đổi Z", "Biến đổi Fourier (DFT/FFT)", "Thiết kế bộ lọc số"]),
    ("ET301", "Kỹ thuật thông tin số", "Điện tử viễn thông", 3, ["Lấy mẫu & lượng tử hóa", "Điều chế số (ASK/PSK/QAM)", "Mã hóa kênh", "Đánh giá tỷ số SNR/BER"]),
    # Y dược (4)
    ("MD101", "Giải phẫu học đại cương", "Y dược", 3, ["Hệ vận động", "Hệ tuần hoàn", "Hệ hô hấp", "Hệ tiêu hóa", "Hệ thần kinh"]),
    ("MD102", "Sinh lý học", "Y dược", 3, ["Sinh lý tế bào", "Sinh lý máu & tim mạch", "Sinh lý hô hấp", "Sinh lý nội tiết"]),
    ("MD201", "Dược lý học cơ bản", "Y dược", 3, ["Dược động học (ADME)", "Dược lực học", "Thuốc kháng sinh", "Thuốc giảm đau & kháng viêm"]),
    ("MD204", "Vi sinh & Ký sinh trùng", "Y dược", 3, ["Cấu tạo vi khuẩn & virus", "Cơ chế gây bệnh", "Miễn dịch học cơ bản", "Phòng chống nhiễm khuẩn"]),
    # Luật (3)
    ("LW101", "Lý luận nhà nước và pháp luật", "Luật", 3, ["Nguồn gốc nhà nước", "Quy phạm pháp luật", "Quan hệ pháp luật", "Vi phạm & trách nhiệm pháp lý"]),
    ("LW102", "Luật hiến pháp", "Luật", 3, ["Nguyên tắc hiến pháp", "Quyền & nghĩa vụ cơ bản", "Bộ máy nhà nước", "Kiểm soát quyền lực"]),
    ("LW201", "Luật dân sự & Hợp đồng", "Luật", 3, ["Giao dịch dân sự", "Quyền sở hữu", "Giao kết hợp đồng", "Bồi thường thiệt hại"]),
    # Sư phạm (3)
    ("ED101", "Tâm lý học đại cương", "Sư phạm", 3, ["Bản chất tâm lý người", "Quá trình nhận thức", "Cảm xúc & ý chí", "Nhân cách & động cơ học tập"]),
    ("ED102", "Giáo dục học đại cương", "Sư phạm", 3, ["Mục tiêu giáo dục", "Nguyên tắc dạy học", "Phương pháp dạy học tích cực", "Đánh giá kết quả học tập"]),
    ("ED201", "Thiết kế bài giảng & Đánh giá", "Sư phạm", 3, ["Xây dựng chuẩn đầu ra", "Soạn giáo án", "Công cụ đánh giá rubric", "Ứng dụng công nghệ dạy học"]),
    # Kiến trúc (3)
    ("AR101", "Cơ sở tạo hình kiến trúc", "Kiến trúc", 3, ["Điểm, nét, diện, khối", "Tỷ lệ & nhịp điệu", "Ánh sáng & màu sắc", "Bố cục không gian"]),
    ("AR102", "Lịch sử kiến trúc", "Kiến trúc", 3, ["Kiến trúc cổ đại", "Kiến trúc phương Đông & Việt Nam", "Kiến trúc hiện đại", "Kiến trúc đương đại bền vững"]),
    ("AR201", "Nguyên lý thiết kế nhà ở", "Kiến trúc", 4, ["Phân khu chức năng", "Giao thông & chiếu sáng", "Thông gió tự nhiên", "Đồ án nhà ở đơn giản"]),
    # Du lịch (3)
    ("TR101", "Tổng quan du lịch", "Du lịch", 3, ["Hệ thống du lịch", "Tài nguyên du lịch", "Hành vi du khách", "Phát triển du lịch bền vững"]),
    ("TR201", "Quản trị lữ hành", "Du lịch", 3, ["Thiết kế chương trình tour", "Định giá dịch vụ", "Điều hành tour", "Chăm sóc khách hàng"]),
    ("TR202", "Quản trị khách sạn", "Du lịch", 3, ["Bộ phận tiền sảnh", "Bộ phận buồng phòng", "Quản trị ẩm thực (F&B)", "Tiêu chuẩn chất lượng dịch vụ"]),
    # Quản trị kinh doanh (3)
    ("BA101", "Quản trị học", "Quản trị kinh doanh", 3, ["Hoạch định", "Tổ chức", "Lãnh đạo", "Kiểm soát"]),
    ("BA201", "Quản trị nhân lực", "Quản trị kinh doanh", 3, ["Tuyển dụng & phỏng vấn", "Đào tạo & phát triển", "Đánh giá KPI", "Lương thưởng & phúc lợi"]),
    ("BA205", "Quản trị dự án", "Quản trị kinh doanh", 3, ["Khởi tạo & phạm vi", "Lập tiến độ (Gantt/CPM)", "Quản lý chi phí & rủi ro", "Nghiệm thu & tổng kết"]),
    # Khoa học cơ bản (3)
    ("SC101", "Giải tích 1", "Khoa học cơ bản", 3, ["Giới hạn & liên tục", "Đạo hàm & vi phân", "Tích phân bất định & xác định", "Chuỗi số"]),
    ("SC102", "Đại số tuyến tính", "Khoa học cơ bản", 3, ["Ma trận & định thức", "Hệ phương trình tuyến tính", "Không gian vectơ", "Giá trị riêng & vectơ riêng"]),
    ("SC103", "Xác suất và Thống kê", "Khoa học cơ bản", 3, ["Xác suất & định lý Bayes", "Biến ngẫu nhiên", "Phân phối xác suất", "Ước lượng & kiểm định giả thuyết"]),
    # Môn đại cương (3)
    ("GE101", "Triết học Mác - Lênin", "Môn đại cương", 3, ["Chủ nghĩa duy vật biện chứng", "Hai nguyên lý & ba quy luật", "Chủ nghĩa duy vật lịch sử", "Hình thái kinh tế - xã hội"]),
    ("GE102", "Pháp luật đại cương", "Môn đại cương", 2, ["Khái niệm nhà nước & pháp luật", "Hệ thống pháp luật Việt Nam", "Vi phạm pháp luật", "Phòng chống tham nhũng"]),
    ("GE103", "Kỹ năng mềm & Tư duy phản biện", "Môn đại cương", 2, ["Quản lý thời gian", "Làm việc nhóm", "Kỹ năng thuyết trình", "Tư duy phản biện & giải quyết vấn đề"]),
]

# Ngân hàng câu hỏi đa ngành chính xác
SEED_QUESTIONS: list[tuple[str, str, str, str, str, list[tuple[str, bool]], str]] = [
    # Giải tích 1 (SC101)
    ("SC101", "Chương 2", "Đạo hàm & vi phân", "Đạo hàm của hàm số f(x) = 3x² + 5x − 2 là gì?", "EASY",
     [("6x + 5", True), ("3x + 5", False), ("6x − 2", False), ("6x² + 5", False)],
     "Áp dụng quy tắc (xⁿ)' = n·xⁿ⁻¹ và đạo hàm hằng số bằng 0."),
    ("SC101", "Chương 2", "Đạo hàm & vi phân", "Nếu f(x) = (2x + 1)³ thì f'(1) bằng bao nhiêu?", "MEDIUM",
     [("54", True), ("27", False), ("18", False), ("12", False)],
     "Theo quy tắc hàm hợp: f'(x) = 3(2x + 1)²·2 = 6(2x + 1)². Tại x = 1: 6·9 = 54."),
    ("SC101", "Chương 3", "Tích phân bất định & xác định", "Giá trị tích phân ∫₀² 2x dx bằng bao nhiêu?", "EASY",
     [("4", True), ("2", False), ("6", False), ("8", False)],
     "Nguyên hàm của 2x là x². Thế cận từ 0 đến 2: 2² − 0² = 4."),
    ("SC101", "Chương 1", "Giới hạn & liên tục", "Giá trị giới hạn lim(x→0) sin(x)/x bằng:", "EASY",
     [("1", True), ("0", False), ("∞", False), ("Không tồn tại", False)],
     "Đây là giới hạn lượng giác cơ bản, kết quả bằng 1."),
    # Xác suất và Thống kê (SC103)
    ("SC103", "Chương 1", "Xác suất & định lý Bayes", "Gieo một con xúc xắc cân đối 6 mặt. Xác suất ra mặt số chẵn là:", "EASY",
     [("1/2", True), ("1/3", False), ("2/3", False), ("1/6", False)],
     "Có 3 mặt chẵn {2, 4, 6} trên tổng 6 kết quả đồng khả năng."),
    ("SC103", "Chương 1", "Xác suất & định lý Bayes", "Tung đồng xu cân đối 3 lần độc lập. Xác suất thu được đúng 2 mặt ngửa là:", "MEDIUM",
     [("3/8", True), ("1/4", False), ("1/2", False), ("1/8", False)],
     "Có C(3,2) = 3 kết quả có 2 ngửa trong tổng 2³ = 8 kết quả."),
    ("SC103", "Chương 4", "Ước lượng & kiểm định giả thuyết", "Trong kiểm định giả thuyết, bác bỏ H₀ khi H₀ thực tế đúng gọi là sai lầm gì?", "MEDIUM",
     [("Sai lầm loại I (α)", True), ("Sai lầm loại II (β)", False), ("Sai số chuẩn", False), ("Rò rỉ dữ liệu", False)],
     "Sai lầm loại I xảy ra khi bác bỏ giả thuyết không dù giả thuyết đó đúng."),
    # Đại số tuyến tính (SC102)
    ("SC102", "Chương 1", "Ma trận & định thức", "Định thức của ma trận 2×2 [[3, 2], [1, 4]] bằng:", "EASY",
     [("10", True), ("14", False), ("12", False), ("2", False)],
     "det([[a,b],[c,d]]) = ad − bc = 3·4 − 2·1 = 10."),
    # Nhập môn Lập trình (IT101)
    ("IT101", "Chương 1", "Biến & kiểu dữ liệu", "Trong Python, kiểu dữ liệu nào là bất biến (immutable)?", "EASY",
     [("tuple", True), ("list", False), ("dict", False), ("set", False)],
     "tuple và str là bất biến trong Python; list, dict, set có thể thay đổi phần tử."),
    ("IT101", "Chương 2", "Cấu trúc điều khiển", "Kết quả của biểu thức [x*2 for x in range(3)] trong Python là:", "EASY",
     [("[0, 2, 4]", True), ("[2, 4, 6]", False), ("[0, 1, 2]", False), ("[1, 2, 3]", False)],
     "range(3) sinh ra 0, 1, 2; nhân 2 cho mỗi phần tử được [0, 2, 4]."),
    # Cấu trúc dữ liệu & Giải thuật (IT201)
    ("IT201", "Chương 1", "Độ phức tạp thuật toán", "Độ phức tạp thời gian trung bình của thuật toán tìm kiếm nhị phân (Binary Search) là:", "EASY",
     [("O(log n)", True), ("O(n)", False), ("O(n log n)", False), ("O(1)", False)],
     "Mỗi bước chia đôi không gian tìm kiếm nên số bước tỷ lệ với log₂(n)."),
    ("IT201", "Chương 2", "Danh sách liên kết, Stack & Queue", "Cấu trúc dữ liệu ngăn xếp (Stack) hoạt động theo nguyên tắc nào?", "EASY",
     [("LIFO (Vào sau ra trước)", True), ("FIFO (Vào trước ra trước)", False), ("Ngẫu nhiên", False), ("Ưu tiên nhỏ nhất", False)],
     "Stack là Last-In, First-Out (ví dụ chồng đĩa hoặc ngăn xếp lời gọi hàm)."),
    ("IT201", "Chương 4", "Đồ thị (BFS/DFS/Dijkstra)", "Thuật toán nào phù hợp nhất để tìm đường đi ngắn nhất trên đồ thị có trọng số KHÔNG âm?", "MEDIUM",
     [("Dijkstra", True), ("DFS", False), ("Kruskal", False), ("Bubble Sort", False)],
     "Dijkstra đảm bảo tìm đường đi ngắn nhất từ một đỉnh nguồn khi mọi cạnh có trọng số ≥ 0."),
    # Cơ sở dữ liệu (IT202)
    ("IT202", "Chương 3", "Ngôn ngữ SQL", "Mệnh đề SQL nào dùng để lọc kết quả SAU khi nhóm bằng GROUP BY?", "EASY",
     [("HAVING", True), ("WHERE", False), ("ORDER BY", False), ("LIMIT", False)],
     "WHERE lọc dòng trước khi gom nhóm; HAVING lọc nhóm sau khi thực hiện GROUP BY."),
    ("IT202", "Chương 4", "Chuẩn hóa dữ liệu", "Khóa ngoại (Foreign Key) dùng để đảm bảo điều gì?", "EASY",
     [("Toàn vẹn tham chiếu giữa hai bảng", True), ("Tốc độ CPU tối đa", False), ("Mã hóa mật khẩu", False), ("Xóa trùng lặp cột", False)],
     "Foreign Key ràng buộc giá trị ở bảng con phải tồn tại ở bảng cha."),
    # Trí tuệ nhân tạo & ML (IT305)
    ("IT305", "Chương 2", "Tiền xử lý dữ liệu", "Vì sao cần chia tập Train/Test TRƯỚC khi fit StandardScaler?", "MEDIUM",
     [("Tránh rò rỉ dữ liệu (Data Leakage)", True), ("Tăng tốc độ đọc CSV", False), ("Giảm số dòng tập Test", False), ("Bắt buộc do Pandas yêu cầu", False)],
     "Nếu fit scaler trên cả tập Test, thông tin phân phối (mean/std) của Test bị lộ vào quá trình huấn luyện."),
    ("IT305", "Chương 4", "Phân cụm K-Means", "K-Means thuộc nhóm thuật toán học máy nào?", "EASY",
     [("Học không giám sát (Unsupervised Learning)", True), ("Học có giám sát (Supervised Learning)", False), ("Học tăng cường", False), ("Học sâu hồi quy", False)],
     "K-Means phân cụm dữ liệu dựa trên khoảng cách mà không sử dụng nhãn mục tiêu."),
    ("IT305", "Chương 5", "Đánh giá mô hình", "Khi dữ liệu mất cân bằng lớp, chỉ số nào phản ánh tốt hơn Accuracy giữa Precision và Recall?", "MEDIUM",
     [("F1-score", True), ("Mean Absolute Error", False), ("R-squared", False), ("Entropy", False)],
     "F1-score là trung bình điều hòa của Precision và Recall, nhạy với lớp thiểu số."),
    # Kinh tế vi mô (EC101)
    ("EC101", "Chương 1", "Cung, cầu & cân bằng thị trường", "Khi giá hàng hóa X tăng và các yếu tố khác không đổi, lượng cầu về X thường:", "EASY",
     [("Giảm xuống", True), ("Tăng lên", False), ("Không đổi", False), ("Bằng 0 ngay lập tức", False)],
     "Theo quy luật cầu, giá và lượng cầu biến động ngược chiều (ceteris paribus)."),
    ("EC101", "Chương 2", "Độ co giãn", "Nếu cầu về một hàng hóa là không co giãn theo giá (|Ed| < 1), khi tăng giá doanh nghiệp sẽ:", "MEDIUM",
     [("Tăng tổng doanh thu", True), ("Giảm tổng doanh thu", False), ("Doanh thu không đổi", False), ("Chắc chắn thua lỗ", False)],
     "Phần trăm giảm lượng cầu nhỏ hơn phần trăm tăng giá nên tổng doanh thu tăng."),
    # Kinh tế vĩ mô (EC102)
    ("EC102", "Chương 1", "Đo lường GDP & CPI", "Chỉ số nào thường dùng để đo lường mức giá tiêu dùng và lạm phát?", "EASY",
     [("CPI", True), ("FDI", False), ("ROE", False), ("NPV", False)],
     "CPI (Consumer Price Index) đo sự thay đổi giá của giỏ hàng hóa tiêu dùng cơ bản."),
    # Nguyên lý kế toán (AC101)
    ("AC101", "Chương 2", "Phương trình kế toán", "Phương trình kế toán cơ bản là:", "EASY",
     [("Tài sản = Nợ phải trả + Vốn chủ sở hữu", True), ("Doanh thu = Tài sản + Chi phí", False), ("Tài sản = Doanh thu − Chi phí", False), ("Nợ phải trả = Tài sản + Vốn", False)],
     "Đây là nguyên tắc cân bằng bảng cân đối kế toán."),
    # Marketing (MK101)
    ("MK101", "Chương 4", "Marketing Mix 4P", "Chữ 'P' nào KHÔNG thuộc mô hình 4P truyền thống của Marketing?", "EASY",
     [("Process", True), ("Product", False), ("Price", False), ("Promotion", False)],
     "4P truyền thống gồm Product, Price, Place, Promotion. Process thuộc mô hình 7P dịch vụ."),
    # Luật đại cương (GE102)
    ("GE102", "Chương 1", "Khái niệm nhà nước & pháp luật", "Văn bản pháp luật có giá trị pháp lý cao nhất tại Việt Nam là:", "EASY",
     [("Hiến pháp", True), ("Nghị định", False), ("Thông tư", False), ("Quyết định hành chính", False)],
     "Hiến pháp là đạo luật gốc, mọi văn bản khác không được trái Hiến pháp."),
    # Tiếng Anh học thuật (FL101)
    ("FL101", "Chương 2", "Kỹ năng đọc hiểu (Skimming/Scanning)", "Kỹ thuật đọc 'Scanning' được sử dụng khi bạn muốn:", "EASY",
     [("Tìm một thông tin cụ thể (ngày, số, tên)", True), ("Dịch từng từ sang tiếng Việt", False), ("Học thuộc toàn bộ bài văn", False), ("Chấm điểm ngữ pháp", False)],
     "Scanning là đọc lướt nhanh để định vị dữ kiện cụ thể trong văn bản."),
    # Tài chính doanh nghiệp (FB101)
    ("FB101", "Chương 3", "Ngân sách vốn (NPV/IRR)", "Một dự án đầu tư độc lập thường được chấp nhận về mặt tài chính khi:", "MEDIUM",
     [("NPV > 0", True), ("NPV < 0", False), ("Chi phí vốn > IRR", False), ("Thời gian hoàn vốn vô hạn", False)],
     "NPV > 0 nghĩa là dự án tạo ra giá trị ròng dương vượt chi phí cơ hội của vốn."),
]


def _seed_ml_metadata(db: Session) -> None:
    report_path = settings.ML_REPORTS_DIR / "metrics.json"
    if not report_path.exists():
        return
    report = json.loads(report_path.read_text(encoding="utf-8"))
    ds_info = report.get("dataset", {})
    ds_name = ds_info.get("name", "UCI Student Performance (Math)")
    if not db.scalar(select(DatasetRecord).where(DatasetRecord.name == ds_name)):
        db.add(DatasetRecord(
            name=ds_name,
            source_url=ds_info.get("source_url", "https://doi.org/10.24432/C5TG7T"),
            license=ds_info.get("license", "CC BY 4.0"),
            row_count=int(ds_info.get("row_count", 0)),
            feature_count=int(ds_info.get("column_count", 0)),
            sha256=report.get("source_sha256", ""),
            description="Dữ liệu học sinh môn Toán tại hai trường THPT Bồ Đào Nha (P. Cortez, 2008).",
            limitations="Không phải dữ liệu sinh viên đại học Việt Nam; failures gốc 0-3; chỉ áp dụng tham khảo.",
        ))

    version = report.get("version", "")
    if version and not db.scalar(select(ModelVersion).where(ModelVersion.version == version)):
        # Mark older versions inactive
        for old in db.scalars(select(ModelVersion)).all():
            old.is_active = False
        mv = ModelVersion(
            version=version,
            model_name=report.get("best", ""),
            dataset_name=ds_name,
            train_size=int(report.get("train", 0)),
            test_size=int(report.get("test", 0)),
            is_active=True,
            artifact_path=f"machine-learning/models/registry/{version}",
            notes=report.get("selection_criterion", ""),
        )
        db.add(mv)
        db.flush()
        for row in report.get("rows", []):
            db.add(ModelMetric(
                model_version_id=mv.id,
                algorithm_name=row["name"],
                cv_f1=float(row["cv"]),
                accuracy=float(row["accuracy"]),
                precision=float(row["precision"]),
                recall=float(row["recall"]),
                f1=float(row["f1"]),
                roc_auc=float(row.get("roc_auc", 0.0)),
                train_time_ms=float(row.get("train_time_ms", 0.0)),
                inference_time_ms=float(row.get("inference_time_ms", 0.0)),
                confusion_matrix=row.get("matrix", []),
                is_selected=(row["name"] == report.get("best")),
            ))


def seed_database(db: Session) -> None:
    # 1. Roles
    roles_data = [
        ("STUDENT", "Sinh viên", "Tự quản lý môn học, điểm số, phân tích năng lực và lộ trình."),
        ("LECTURER", "Giảng viên", "Quản lý lớp học được phân công, nhập điểm và ngân hàng câu hỏi."),
        ("ADVISOR", "Cố vấn học tập", "Theo dõi và tư vấn cho sinh viên được phân công."),
        ("ADMIN", "Quản trị viên", "Quản lý toàn hệ thống, danh mục, tài khoản và mô hình AI."),
    ]
    for code, name, desc in roles_data:
        if not db.scalar(select(Role).where(Role.code == code)):
            db.add(Role(code=code, name=name, description=desc))

    # 2. Academic Terms
    for code, name, current in [
        ("HK1-2526", "HK1 2025-2026", False),
        ("HK2-2526", "HK2 2025-2026", False),
        ("HK1-2627", "HK1 2026-2027", True),
        ("HK2-2627", "HK2 2026-2027", False),
    ]:
        if not db.scalar(select(AcademicTerm).where(AcademicTerm.code == code)):
            db.add(AcademicTerm(code=code, name=name, is_current=current))

    # 3. Universities
    uni_map: dict[str, University] = {}
    for name, code, utype in UNIVERSITIES:
        norm = normalize_text(name)
        existing = db.scalar(select(University).where(University.normalized_name == norm))
        if not existing:
            existing = University(name=name, normalized_name=norm, code=code, institution_type=utype)
            db.add(existing)
            db.flush()
        uni_map[code] = existing

    # 4. Faculties & Majors
    major_groups = sorted({item[2] for item in SUBJECT_CATALOG})
    for mg in major_groups:
        norm = normalize_text(mg)
        if not db.scalar(select(Major).where(Major.normalized_name == norm)):
            db.add(Major(group_name=mg, name=mg, normalized_name=norm))

    # 5. 56 Shared Illustrative Subjects + Topics + Grade Components
    subject_by_code: dict[str, Subject] = {}
    for code, name, group, credits, topics in SUBJECT_CATALOG:
        sub = db.scalar(select(Subject).where(Subject.code == code, Subject.is_shared.is_(True)))
        if not sub:
            sub = Subject(
                code=code,
                name=name,
                major_group=group,
                major_name=group,
                credits=credits,
                term_name="HK1 2026-2027",
                description=f"Môn học mẫu minh họa thuộc nhóm ngành {group}. Nội dung chỉ mang tính tham khảo.",
                learning_outcomes=f"Nắm vững kiến thức nền tảng và vận dụng thực hành môn {name}.",
                grade_scale="SCALE_10",
                pass_score=4.0,
                is_shared=True,
                resources=["Giáo trình cơ bản", "Slide bài giảng", "Bộ bài tập thực hành"],
            )
            db.add(sub)
            db.flush()
            for idx, t_name in enumerate(topics):
                db.add(SubjectTopic(
                    subject_id=sub.id,
                    chapter=f"Chương {idx + 1}",
                    name=t_name,
                    difficulty="EASY" if idx == 0 else "HARD" if idx == len(topics) - 1 else "MEDIUM",
                    estimated_hours=3.0,
                    order_index=idx,
                ))
            for comp_name, ctype, weight, is_final in [
                ("Chuyên cần", "ATTENDANCE", 10.0, False),
                ("Bài tập & Thực hành", "ASSIGNMENT", 20.0, False),
                ("Giữa kỳ", "MIDTERM", 20.0, False),
                ("Cuối kỳ", "FINAL", 50.0, True),
            ]:
                db.add(GradeComponent(
                    subject_id=sub.id,
                    name=comp_name,
                    component_type=ctype,
                    weight=weight,
                    max_score=10.0,
                    is_final=is_final,
                ))
        subject_by_code[code] = sub
    db.flush()

    # 6. Multi-subject Question Bank (112 verified questions across 15 subjects)
    from app.database.question_bank import EXTENDED_QUESTIONS

    all_seed_questions = list(SEED_QUESTIONS) + list(EXTENDED_QUESTIONS)
    existing_contents = set(db.scalars(select(Question.content)).all())
    vec_items = []
    for scode, chapter, tname, content, diff, opts, expl in all_seed_questions:
        if content in existing_contents:
            continue
        sub = subject_by_code.get(scode)
        emb = text_to_embedding(f"{tname} {content}", diff)
        q = Question(
            subject_id=sub.id if sub else None,
            chapter=chapter,
            topic_name=tname,
            content=content,
            explanation=expl,
            difficulty=diff,
            embedding=emb,
        )
        db.add(q)
        db.flush()
        for oi, (otext, is_ok) in enumerate(opts):
            db.add(QuestionOption(
                question_id=q.id,
                content=otext,
                is_correct=is_ok,
                order_index=oi,
            ))
        existing_contents.add(content)
        vec_items.append((q.id, emb))
    if vec_items:
        try:
            sync_pgvector_table(db, vec_items)
        except Exception:
            pass

    # 7. Default system settings
    if not db.scalar(select(SystemSetting).where(SystemSetting.key == "general")):
        db.add(SystemSetting(
            key="general",
            value={"allow_self_register": True, "require_staff_approval": True, "demo_mode": settings.DEMO},
            description="Cấu hình chung hệ thống StudyPath AI.",
        ))

    # 8. ML Metadata
    _seed_ml_metadata(db)

    # 9. Demo accounts (only when DEMO=1)
    if not settings.DEMO:
        return

    demo_users = [
        ("admin", "admin@studypath.demo", "Quản trị viên Demo", "ADMIN"),
        ("giangvien", "giangvien@studypath.demo", "TS. Trần Quang Minh", "LECTURER"),
        ("covan", "covan@studypath.demo", "ThS. Nguyễn Thu Hà", "ADVISOR"),
        ("sinhvien", "sinhvien@studypath.demo", "Nguyễn Minh Anh", "STUDENT"),
        ("minhkhoa", "minhkhoa@studypath.demo", "Phạm Minh Khoa", "STUDENT"),
        ("baotram", "baotram@studypath.demo", "Võ Bảo Trâm", "STUDENT"),
    ]
    created_users: dict[str, User] = {}
    pw = hash_password("Study@123")
    for uname, email, fname, role in demo_users:
        u = db.scalar(select(User).where(User.username == uname))
        if not u:
            u = User(
                username=uname,
                email=email,
                full_name=fname,
                password_hash=pw,
                role=role,
                status="ACTIVE",
                email_verified=True,
                onboarding_completed=True,
            )
            db.add(u)
            db.flush()
            if role == "STUDENT":
                uni_name = "Đại học Kinh tế Quốc dân" if uname == "baotram" else "Đại học Bách khoa Hà Nội"
                major_name = "Tài chính ngân hàng" if uname == "baotram" else "Công nghệ thông tin"
                db.add(StudentProfile(
                    user_id=u.id,
                    university_name=uni_name,
                    faculty_name="Khoa chuyên ngành",
                    major_name=major_name,
                    admission_year=2025,
                    current_year=2,
                    current_term="HK1 2026-2027",
                    grade_scale="SCALE_10",
                    target_gpa=8.0,
                    learning_goal="Nâng cao điểm các môn cơ sở ngành và duy trì lịch tự học đều đặn.",
                    weekly_study_hours=12.0,
                    available_days=[0, 1, 2, 3, 4, 5],
                ))
            elif role in ("LECTURER", "ADVISOR"):
                db.add(LecturerProfile(
                    user_id=u.id,
                    university_name="Hệ thống Demo StudyPath AI",
                    faculty_name="Khoa Đa ngành",
                    title="Giảng viên" if role == "LECTURER" else "Cố vấn học tập",
                ))
        created_users[uname] = u
    db.flush()

    # Demo classroom & assignments (idempotent)
    lec = created_users["giangvien"]
    adv = created_users["covan"]
    sv1 = created_users["sinhvien"]
    sv2 = created_users["minhkhoa"]
    sv3 = created_users["baotram"]

    if not db.scalar(select(Classroom).where(Classroom.code == "IT201-DEMO")):
        cls = Classroom(
            code="IT201-DEMO",
            join_code="SPAI09",
            name="Cấu trúc dữ liệu & Giải thuật - Nhóm Demo",
            subject_id=subject_by_code["IT201"].id,
            lecturer_id=lec.id,
            term_name="HK1 2026-2027",
            university_name="Đa trường (Demo)",
            description="Lớp học minh họa cho giảng viên và sinh viên.",
        )
        db.add(cls)
        db.flush()
        for sv in (sv1, sv2):
            db.add(ClassMember(class_id=cls.id, student_id=sv.id, status="APPROVED"))

    for sv in (sv1, sv2, sv3):
        if not db.scalar(select(AdvisorAssignment).where(
            AdvisorAssignment.advisor_id == adv.id, AdvisorAssignment.student_id == sv.id
        )):
            db.add(AdvisorAssignment(advisor_id=adv.id, student_id=sv.id, note="Phân công demo"))

    # Demo enrollments, grades, assessment & study plan for sv1, sv2, sv3
    if not db.scalar(select(Enrollment).where(Enrollment.user_id == sv1.id)):
        demo_records = [
            (sv1, "SC101", 6.0, 5.5, 2, 0, 2, [(0, 9.0), (1, 7.0), (2, 5.5)], "IN_PROGRESS"),
            (sv1, "IT201", 7.5, 8.0, 3, 0, 1, [(0, 9.5), (1, 8.5), (2, 8.0)], "IN_PROGRESS"),
            (sv1, "SC103", 8.0, 8.5, 3, 0, 0, [(0, 10.0), (1, 8.5), (2, 8.0), (3, 8.5)], "COMPLETED"),
            (sv2, "SC101", 4.5, 3.5, 1, 2, 6, [(0, 7.0), (1, 4.5), (2, 3.5)], "IN_PROGRESS"),
            (sv2, "IT101", 6.0, 5.0, 2, 1, 3, [(0, 8.0), (1, 6.0), (2, 5.0)], "IN_PROGRESS"),
            (sv3, "EC101", 8.0, 8.5, 3, 0, 0, [(0, 9.5), (1, 8.5), (2, 8.5), (3, 8.8)], "COMPLETED"),
            (sv3, "FB101", 6.5, 7.0, 2, 0, 1, [(0, 9.0), (1, 7.5), (2, 7.0)], "IN_PROGRESS"),
        ]
        # Import predictor safely (if trained)
        predictor_fn = None
        try:
            import sys
            from app.core.config import ML_DIR
            if str(ML_DIR) not in sys.path:
                sys.path.insert(0, str(ML_DIR))
            from inference.predictor import predict_risk
            predictor_fn = predict_risk
        except Exception:
            pass

        for sv, scode, g1, g2, stime, fails, abs_n, g_entries, status in demo_records:
            sub = subject_by_code[scode]
            enr = Enrollment(
                user_id=sv.id,
                subject_id=sub.id,
                term_name="HK1 2026-2027",
                status=status,
                past_failures=fails,
                absences=abs_n,
                attendance_rate=max(40.0, 100.0 - abs_n * 5.0),
                study_hours_per_week=float(stime * 2.5),
                target_score=8.0,
                exam_date=date.today() + timedelta(days=28),
                progress_percent=100.0 if status == "COMPLETED" else 45.0,
            )
            db.add(enr)
            db.flush()
            comps = list(sub.components)
            for idx, score in g_entries:
                if idx < len(comps):
                    db.add(Grade(enrollment_id=enr.id, component_id=comps[idx].id, score=score, is_expected=False))

            # Run real prediction if model is ready
            if status == "IN_PROGRESS" and predictor_fn:
                is_non_math = scode not in ("SC101", "SC102", "SC103")
                pred = predictor_fn(g1 * 2, g2 * 2, stime, fails, abs_n, is_non_math_subject=is_non_math)
                strengths, weaknesses, factors, _ = analyze_strengths_weaknesses(
                    g1, g2, stime, fails, abs_n, enr.attendance_rate, 75.0, pred["risk_score"]
                )
                a = Assessment(
                    user_id=sv.id,
                    subject_id=sub.id,
                    subject_name=sub.name,
                    topic_name=sub.topics[1].name if len(sub.topics) > 1 else "Tổng hợp",
                    g1=g1,
                    g2=g2,
                    grade_scale="SCALE_10",
                    studytime=stime,
                    failures=fails,
                    absences=abs_n,
                    attendance_rate=enr.attendance_rate,
                    assignment_completion=75.0,
                    risk_score=pred["risk_score"],
                    risk_level=pred["risk_level"],
                    analysis_type=pred["analysis_type"],
                    out_of_distribution=pred["out_of_distribution"],
                    warnings=pred["warnings"],
                    strengths=strengths,
                    weaknesses=weaknesses,
                    factors=factors,
                    model_version=pred["model_version"],
                )
                db.add(a)
                db.flush()

                if sv.id == sv1.id and scode == "SC101":
                    plan_data = generate_personalized_schedule(
                        subject_name=sub.name,
                        topics=[t.name for t in sub.topics],
                        start_date=date.today(),
                        exam_date=date.today() + timedelta(days=21),
                        duration_days=21,
                        daily_hours=1.5,
                        days_per_week=5,
                        busy_days=[6],
                        risk_score=pred["risk_score"],
                        target_score=8.0,
                    )
                    plan = StudyPlan(
                        user_id=sv.id,
                        subject_id=sub.id,
                        assessment_id=a.id,
                        title=f"Lộ trình ôn tập {sub.name}",
                        duration_days=plan_data["duration_days"],
                        start_date=plan_data["start_date"],
                        exam_date=plan_data["exam_date"],
                        target_score=8.0,
                        daily_hours=1.5,
                        days_per_week=5,
                        busy_days=[6],
                        priority="HIGH" if pred["risk_score"] >= 50 else "MEDIUM",
                        current_level="Cơ bản" if g2 >= 5 else "Cần củng cố",
                        is_feasible=plan_data["is_feasible"],
                        feasibility_warning=plan_data["feasibility_warning"],
                    )
                    db.add(plan)
                    db.flush()
                    for ti, td in enumerate(plan_data["tasks"]):
                        db.add(StudyTask(
                            plan_id=plan.id,
                            user_id=sv.id,
                            subject_id=sub.id,
                            completed=(ti < 2),
                            **td,
                        ))
                    plan.progress_percent = round(2 / max(1, len(plan_data["tasks"])) * 100, 1)

        db.add(Notification(
            user_id=sv1.id,
            title="Chào mừng đến với StudyPath AI",
            message="Bạn có thể xem lộ trình ôn tập Giải tích 1 hoặc thêm môn học thuộc bất kỳ ngành nào.",
            category="WELCOME",
            link="/student/dashboard",
        ))
        db.add(Notification(
            user_id=adv.id,
            title="Sinh viên cần lưu ý",
            message="Phạm Minh Khoa có chỉ số rủi ro cao ở môn Giải tích 1 và 2 lần chưa đạt trước đây.",
            category="ALERT",
            link="/advisor",
        ))
