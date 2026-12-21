import React, { useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BookOpen,
  CalendarDays,
  CheckCircle2,
  ChevronDown,
  ClipboardCheck,
  GraduationCap,
  Layers,
  Moon,
  Route,
  ShieldCheck,
  Sun,
  Target,
  TrendingUp,
  Users,
} from "lucide-react";
import { BrandLogo } from "../components/ui/Components";
import { useTheme } from "../contexts/ThemeContext";
import { useAuth } from "../contexts/AuthContext";
import { homePathByRole } from "../services/api";

const FEATURES = [
  {
    icon: Layers,
    title: "Đa trường, đa ngành, đa môn",
    desc: "Không giới hạn một trường hay một ngành. Tự do chọn từ 50+ môn học mẫu hoặc tự thêm môn, chương, chủ đề riêng.",
  },
  {
    icon: TrendingUp,
    title: "Quản lý điểm & GPA linh hoạt",
    desc: "Hỗ trợ thang điểm 4, 10, 100, điểm chữ. Tự cấu hình trọng số, tính điểm cuối kỳ cần đạt và mô phỏng GPA mục tiêu.",
  },
  {
    icon: Activity,
    title: "Phân tích nguy cơ học tập bằng ML",
    desc: "So sánh thực nghiệm 4 mô hình Học máy (Logistic, Decision Tree, XGBoost, K-Means + Logistic) chạy hoàn toàn nội bộ.",
  },
  {
    icon: Route,
    title: "Lộ trình thích ứng theo ngày thi",
    desc: "Tự động lập lịch 7, 14, 30, 60 ngày hoặc tùy chỉnh theo ngày thi, cảnh báo nếu mục tiêu vượt quỹ thời gian.",
  },
  {
    icon: CalendarDays,
    title: "Lịch học & Pomodoro Timer",
    desc: "Theo dõi công việc theo tháng/tuần/ngày, hoãn nhiệm vụ, thống kê chuỗi ngày học liên tục và thời lượng tập trung.",
  },
  {
    icon: ClipboardCheck,
    title: "Ngân hàng câu hỏi & Tự kiểm tra",
    desc: "Làm bài bấm giờ không lộ đáp án trước khi nộp, chấm điểm tự động và phát hiện ngay chủ đề cần ôn lại.",
  },
];

const PIPELINE = [
  { step: "01", title: "Nhập hồ sơ học tập", desc: "Điểm quá trình, thời gian tự học, số buổi vắng và số lần chưa đạt thực tế." },
  { step: "02", title: "Tiền xử lý & Kiểm định", desc: "Kiểm tra dữ liệu hợp lệ, phát hiện giá trị ngoài miền huấn luyện (OOD)." },
  { step: "03", title: "Dự đoán & Giải thích", desc: "Ước tính mức độ rủi ro, phân tích điểm mạnh, điểm yếu và các yếu tố liên quan." },
  { step: "04", title: "Đề xuất lộ trình", desc: "Phân bổ lịch học khả thi theo ngày thi, kết hợp nhận xét từ cố vấn học tập." },
];

const FAQS = [
  {
    q: "Sinh viên trường nào có thể sử dụng StudyPath AI?",
    a: "Tất cả sinh viên đại học, cao đẳng, học viện ở mọi ngành học đều có thể đăng ký dùng độc lập mà không cần trường tham gia hệ thống.",
  },
  {
    q: "Hệ thống có sử dụng API AI trả phí (như ChatGPT/Gemini) không?",
    a: "Không. Toàn bộ mô hình phân tích được huấn luyện bằng Python (Scikit-learn, XGBoost) và chạy nội bộ với chi phí vận hành 0 đồng.",
  },
  {
    q: "Dự đoán AI có áp dụng chính xác tuyệt đối cho mọi môn học không?",
    a: "Không. Mô hình ML thực nghiệm được huấn luyện trên dữ liệu công khai UCI Student Performance (môn Toán THPT). Với môn/ngành khác hoặc số lần chưa đạt ngoài 0–3, hệ thống luôn hiển thị cảnh báo rõ ràng để bạn dùng như chỉ dấu tham khảo.",
  },
  {
    q: "Nếu môn học của tôi chưa có trong danh sách thì sao?",
    a: "Bạn có thể tự tạo môn học mới, thêm chương, chủ đề, cấu hình đầu điểm và trọng số theo đúng đề cương của trường mình.",
  },
];

export default function LandingPage() {
  const { dark, toggleTheme } = useTheme();
  const { user } = useAuth();
  const [openFaq, setOpenFaq] = useState(0);

  return (
    <div className="min-h-screen bg-white dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      {/* Navbar */}
      <header className="sticky top-0 z-40 bg-white/85 dark:bg-slate-950/85 backdrop-blur border-b border-slate-100 dark:border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <Link to="/">
            <BrandLogo />
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600 dark:text-slate-300">
            <a href="#features" className="hover:text-brand-600 transition-colors">Tính năng</a>
            <a href="#workflow" className="hover:text-brand-600 transition-colors">Quy trình AI</a>
            <a href="#benefits" className="hover:text-brand-600 transition-colors">Lợi ích</a>
            <a href="#faq" className="hover:text-brand-600 transition-colors">Hỏi đáp</a>
          </nav>
          <div className="flex items-center gap-2">
            <button onClick={toggleTheme} aria-label="Đổi giao diện" className="p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300">
              {dark ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>
            {user ? (
              <Link to={homePathByRole(user.role)} className="btn-primary">
                Vào bảng điều khiển <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn-secondary hidden sm:inline-flex">Đăng nhập</Link>
                <Link to="/register" className="btn-primary">
                  Bắt đầu miễn phí <ArrowRight className="w-4 h-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden bg-[#f7f8fc] dark:bg-slate-950 border-b border-slate-200/70 dark:border-slate-800/80">
        <div className="absolute inset-0 bg-grid-light dark:bg-grid-dark pointer-events-none" />
        <div className="absolute -top-32 right-0 w-[460px] h-[460px] rounded-full bg-brand-500/10 dark:bg-brand-500/15 blur-3xl pointer-events-none" />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 py-16 lg:py-24 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 space-y-6">
            <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white dark:bg-slate-900 text-brand-700 dark:text-brand-300 text-xs font-semibold border border-brand-200/80 dark:border-brand-800 shadow-xs">
              <GraduationCap className="w-3.5 h-3.5" />
              Đề tài 13 · INT14151 · Hỗ trợ mọi trường & ngành học
            </span>
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight leading-[1.12] text-slate-900 dark:text-white">
              Hiểu năng lực,{" "}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-brand-600 to-teal-600 dark:from-brand-400 dark:to-teal-400">
                định hướng tương lai.
              </span>
            </h1>
            <p className="text-base sm:text-lg text-slate-600 dark:text-slate-300 leading-relaxed max-w-xl">
              StudyPath AI giúp sinh viên quản lý môn học, theo dõi GPA, phân tích nguy cơ học tập bằng Học máy nội bộ và xây dựng lộ trình ôn tập khả thi theo đúng lịch trình cá nhân.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link to="/register" className="btn-primary px-6 py-3 text-sm sm:text-base">
                Đăng ký miễn phí <ArrowRight className="w-4 h-4" />
              </Link>
              <Link to="/login" className="btn-secondary px-6 py-3 text-sm sm:text-base">
                Trải nghiệm bản demo
              </Link>
            </div>
            <div className="flex flex-wrap gap-5 pt-2 text-xs text-slate-500 dark:text-slate-400 font-medium">
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-emerald-500" /> Chi phí vận hành 0 đồng</span>
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-emerald-500" /> Không dùng API AI trả phí</span>
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-emerald-500" /> Phân quyền bảo mật 4 vai trò</span>
            </div>
          </div>

          {/* Refined Preview Dashboard Mockup */}
          <div className="lg:col-span-6">
            <div className="rounded-3xl bg-slate-950 p-2 shadow-2xl ring-1 ring-slate-900/10 dark:ring-white/10">
              <div className="rounded-2xl bg-white dark:bg-slate-900 p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
                  <div className="flex items-center gap-1.5">
                    <div className="w-2.5 h-2.5 rounded-full bg-rose-400" />
                    <div className="w-2.5 h-2.5 rounded-full bg-amber-400" />
                    <div className="w-2.5 h-2.5 rounded-full bg-emerald-400" />
                  </div>
                  <span className="text-[11px] font-semibold text-slate-400 bg-slate-100 dark:bg-slate-800 px-2.5 py-0.5 rounded-full">
                    study-path.local / dashboard
                  </span>
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <div className="rounded-xl bg-brand-50/80 dark:bg-brand-950/50 border border-brand-100 dark:border-brand-900/60 p-3">
                    <p className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Danh mục mẫu</p>
                    <p className="text-lg font-extrabold text-brand-700 dark:text-brand-300 mt-0.5">56 môn</p>
                  </div>
                  <div className="rounded-xl bg-emerald-50/80 dark:bg-emerald-950/50 border border-emerald-100 dark:border-emerald-900/60 p-3">
                    <p className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Câu hỏi kiểm tra</p>
                    <p className="text-lg font-extrabold text-emerald-700 dark:text-emerald-300 mt-0.5">112 câu</p>
                  </div>
                  <div className="rounded-xl bg-slate-100/80 dark:bg-slate-800 border border-slate-200/70 dark:border-slate-700 p-3">
                    <p className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Mô hình ML</p>
                    <p className="text-lg font-extrabold text-slate-800 dark:text-slate-100 mt-0.5">4 phương pháp</p>
                  </div>
                </div>
                <div className="space-y-2.5">
                  {[
                    { name: "Quản lý môn học đa ngành", tag: "16 nhóm ngành", pct: "w-11/12", color: "bg-brand-600" },
                    { name: "Lập lộ trình theo ngày thi", tag: "Tự kiểm tra quỹ giờ", pct: "w-4/5", color: "bg-teal-500" },
                    { name: "Cảnh báo sớm & Cố vấn", tag: "Phân quyền 4 vai trò", pct: "w-3/4", color: "bg-amber-500" },
                  ].map((row) => (
                    <div key={row.name} className="rounded-xl border border-slate-100 dark:border-slate-800 p-3 bg-slate-50/50 dark:bg-slate-800/30">
                      <div className="flex justify-between text-xs font-semibold mb-2">
                        <span>{row.name}</span>
                        <span className="text-slate-400 font-medium">{row.tag}</span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-200/70 dark:bg-slate-800 overflow-hidden">
                        <div className={`h-full rounded-full ${row.color} ${row.pct}`} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="max-w-7xl mx-auto px-4 sm:px-6 py-20">
        <div className="max-w-2xl mb-12">
          <p className="text-xs font-bold uppercase tracking-wider text-brand-600 mb-2">Tính năng cốt lõi</p>
          <h2 className="text-3xl font-extrabold tracking-tight">Mọi công cụ cần thiết cho hành trình học tập đại học</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="card p-6 hover:border-brand-200 dark:hover:border-brand-800 transition-colors">
                <div className="w-11 h-11 rounded-xl bg-brand-50 dark:bg-brand-900/30 text-brand-600 dark:text-brand-400 flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-base font-bold mb-2">{f.title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* AI Workflow */}
      <section id="workflow" className="bg-slate-50/70 dark:bg-slate-900/40 border-y border-slate-100 dark:border-slate-800 py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl mb-12">
            <p className="text-xs font-bold uppercase tracking-wider text-emerald-600 mb-2">Quy trình phân tích AI minh bạch</p>
            <h2 className="text-3xl font-extrabold tracking-tight">Từ dữ liệu học tập đến lộ trình hành động cụ thể</h2>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {PIPELINE.map((item) => (
              <div key={item.step} className="card p-6 relative">
                <span className="text-3xl font-extrabold text-brand-100 dark:text-brand-900/60">{item.step}</span>
                <h3 className="text-base font-bold mt-2 mb-2">{item.title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Benefits */}
      <section id="benefits" className="max-w-7xl mx-auto px-4 sm:px-6 py-20 grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-8 space-y-4">
          <div className="w-11 h-11 rounded-xl bg-brand-50 dark:bg-brand-900/30 text-brand-600 flex items-center justify-center">
            <BookOpen className="w-5 h-5" />
          </div>
          <h3 className="text-xl font-bold">Dành cho Sinh viên</h3>
          <ul className="space-y-2.5 text-sm text-slate-600 dark:text-slate-300">
            <li className="flex gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-500 mt-0.5 shrink-0" /><span>Tự quản lý toàn bộ môn học, tín chỉ, học lại và GPA tích lũy.</span></li>
            <li className="flex gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-500 mt-0.5 shrink-0" /><span>Nhận cảnh báo sớm và biết rõ điểm cuối kỳ cần đạt.</span></li>
            <li className="flex gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-500 mt-0.5 shrink-0" /><span>Sắp xếp lịch học vừa sức, có Pomodoro Timer và thống kê chuỗi ngày học.</span></li>
          </ul>
        </div>
        <div className="card p-8 space-y-4">
          <div className="w-11 h-11 rounded-xl bg-emerald-50 dark:bg-emerald-900/30 text-emerald-600 flex items-center justify-center">
            <Users className="w-5 h-5" />
          </div>
          <h3 className="text-xl font-bold">Dành cho Giảng viên & Cố vấn</h3>
          <ul className="space-y-2.5 text-sm text-slate-600 dark:text-slate-300">
            <li className="flex gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-500 mt-0.5 shrink-0" /><span>Tạo lớp học bằng mã tham gia riêng, duyệt sinh viên và xuất báo cáo CSV.</span></li>
            <li className="flex gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-500 mt-0.5 shrink-0" /><span>Lọc nhanh sinh viên được phân công có nguy cơ cao để hỗ trợ kịp thời.</span></li>
            <li className="flex gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-500 mt-0.5 shrink-0" /><span>Xây dựng ngân hàng câu hỏi và theo dõi kết quả sau tư vấn.</span></li>
          </ul>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="max-w-3xl mx-auto px-4 sm:px-6 pb-20">
        <h2 className="text-2xl font-extrabold text-center mb-8">Câu hỏi thường gặp</h2>
        <div className="space-y-3">
          {FAQS.map((item, idx) => (
            <div key={item.q} className="card overflow-hidden">
              <button
                onClick={() => setOpenFaq(openFaq === idx ? -1 : idx)}
                className="w-full px-5 py-4 flex items-center justify-between text-left font-semibold text-sm gap-4"
              >
                <span>{item.q}</span>
                <ChevronDown className={`w-4 h-4 shrink-0 transition-transform ${openFaq === idx ? "rotate-180" : ""}`} />
              </button>
              {openFaq === idx && (
                <div className="px-5 pb-4 text-sm text-slate-600 dark:text-slate-400 leading-relaxed border-t border-slate-100 dark:border-slate-800 pt-3">
                  {item.a}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pb-20">
        <div className="rounded-3xl bg-brand-600 text-white p-10 sm:p-14 text-center space-y-5">
          <Target className="w-10 h-10 mx-auto opacity-90" />
          <h2 className="text-3xl font-extrabold">Sẵn sàng chủ động hóa kế hoạch học tập?</h2>
          <p className="text-brand-100 max-w-xl mx-auto text-sm sm:text-base">
            Tạo tài khoản sinh viên miễn phí trong 30 giây. Dữ liệu của bạn được phân tách và bảo mật theo từng tài khoản.
          </p>
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            <Link to="/register" className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-white text-brand-700 font-bold text-sm hover:bg-brand-50 transition-colors">
              Đăng ký miễn phí <ArrowRight className="w-4 h-4" />
            </Link>
            <Link to="/login" className="inline-flex items-center gap-2 px-6 py-3 rounded-xl border border-white/30 text-white font-semibold text-sm hover:bg-white/10 transition-colors">
              Đăng nhập
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 dark:border-slate-800 py-8 px-4 sm:px-6">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-500" />
            <span>StudyPath AI — Đề tài 13 · Phát triển các hệ thống thông minh (INT14151) · Nhóm 9</span>
          </div>
          <span>Dữ liệu thực nghiệm ML: UCI Student Performance (CC BY 4.0)</span>
        </div>
      </footer>
    </div>
  );
}
