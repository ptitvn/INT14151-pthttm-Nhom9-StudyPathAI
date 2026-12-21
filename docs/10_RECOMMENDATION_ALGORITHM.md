# 10 · Thuật toán Gợi ý & Lập lịch Học tập

File triển khai: `backend/app/services/planner.py`.

1. **Phân tích điểm mạnh / điểm yếu / yếu tố liên quan (`analyze_strengths_weaknesses`):** Kết hợp quy tắc rõ ràng dựa trên `G1`, `G2`, xu hướng `G2 - G1`, `studytime`, `failures`, `absences`, `attendance_rate`, `assignment_completion` và chỉ số rủi ro từ mô hình ML. Phân biệt rõ tương quan và nhân quả.
2. **Lập lịch cá nhân hóa (`generate_personalized_schedule`):**
   - Không xếp lịch trong quá khứ (`effective_start = max(start_date, today)`).
   - Bỏ qua các ngày bận (`busy_days`) và tôn trọng số buổi tối đa mỗi tuần (`days_per_week`).
   - Kiểm tra **tính khả thi**: so sánh tổng quỹ giờ (`available_hours`) với số giờ ước tính (`required_hours`). Nếu thiếu, bật `is_feasible = false` và hiển thị cảnh báo tiếng Việt cụ thể.
   - Tự động chèn các buổi ôn tập (`REVIEW`) và kiểm tra thử (`EXAM`) vào cuối lộ trình.
3. **Gợi ý câu hỏi tương tự (`vector_search.py`):** Cosine Similarity trên vectơ khái niệm 13 chiều (hỗ trợ PostgreSQL `pgvector` và fallback Python).
