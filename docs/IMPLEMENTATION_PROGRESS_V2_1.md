# Tiến độ Triển khai StudyPath AI v2.1 (AI Intelligence & UX Enhancement)

| Phase | Nội dung | File / API chính | Trạng thái |
|---|---|---|---|
| Phase 17 | Ngân hàng câu hỏi full CRUD, phân trang, lọc, bulk, export/template, snapshot lịch sử, phát hiện tương tự | `quizzes.py`, `QuestionBankPage.jsx`, `PUT /api/questions/{id}`, `POST /api/questions/{id}/duplicate`, `bulk-action`, `export`, `template` | DONE |
| Phase 18 | Trung tâm Phân tích AI (AI Overview, Stepper 4 bước, ghi rõ trường ML, modal *"AI hoạt động như thế nào?"*, In/PDF) | `AnalysisPage.jsx`, `AppLayout.jsx` | DONE |
| Phase 19 | AI Explainability thật (TreeSHAP `pred_contribs`, Decision Path, Logistic Coef + biểu đồ đóng góp cục bộ) | `machine-learning/inference/predictor.py`, `AnalysisPage.jsx` | DONE |
| Phase 20 | AI What-If Simulator (slider realtime debounced, 4 preset, gọi model thật, lưu kịch bản, không ghi đè dữ liệu thật) | `ai.py` (`POST /api/ai/simulate`, `/api/ai/scenarios`), `SimulatorPage.jsx` | DONE |
| Phase 21 | AI hỗ trợ Giảng viên (Analytics + Early Warning 6 bộ lọc + gửi hỗ trợ & chuyển cố vấn) | `staff.py` (`GET /api/lecturer/analytics`, `early-warning`, `notify`), `EarlyWarningPage.jsx` | DONE |
| Phase 22 | AI hỗ trợ Cố vấn (Kế hoạch hỗ trợ lưu DB có 5 trạng thái + theo dõi rủi ro trước/sau) | `entities.py` (`support_plans`), `staff.py` (`/api/advisor/support-plans`), `AdvisorPage.jsx` | DONE |
| Phase 23 | Vòng lặp cá nhân hóa bài tập & lộ trình (ưu tiên câu sai/chưa làm + nút cập nhật chủ đề yếu vào lộ trình có xác nhận) | `quizzes.py`, `ai.py` (`POST /api/plans/from-weak-topics`), `QuizzesPage.jsx` | DONE |
| Phase 24 | Dashboard Sinh viên với **AI Insights** từ DB thật + nút Phân tích AI & Mô phỏng cải thiện | `ai.py`, `StudentDashboard.jsx` | DONE |
| Phase 25 | Polish UI/UX SaaS, loại bỏ thuật ngữ kỹ thuật trên màn hình người dùng cuối | `index.css`, `Components.jsx`, `AuthPages.jsx`, `LandingPage.jsx`, `QuestionBankPage.jsx` | DONE |
| Phase 26 | Kiểm tra luồng ML, OOD & dataset (40 bảng DB + Alembic migration `a91c3e2b7f10`) | `a91c3e2b7f10_v2_1_question_status_snapshot_support_plans.py` | DONE |
| Phase 27 | Kiểm thử thực tế Pytest (9/9) + Playwright E2E đủ 4 vai trò & 8 viewports | `backend/tests/test_api.py`, `tests/e2e/test_responsive.py` | DONE |
| Phase 28 | 4 tài liệu tiếng Việt bảo vệ (`HIEU_DU_AN_TU_DAU.md`, `AI_HOAT_DONG_NHU_THE_NAO.md`, `KICH_BAN_DEMO_NHOM_9.md`, `CAU_HOI_BAO_VE.md` 52 câu) | `docs/` | DONE |
