import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Award,
  BookOpen,
  BrainCircuit,
  CalendarDays,
  CheckCircle2,
  Clock,
  Flame,
  Lightbulb,
  SlidersHorizontal,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch, formatDate } from "../../services/api";
import { EmptyState, ErrorState, LoadingPage, RiskBadge, StatCard } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

export default function StudentDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const { showToast } = useToast();

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await apiFetch("/api/student/dashboard"));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const toggleTask = async (task) => {
    try {
      await apiFetch(`/api/tasks/${task.id}`, {
        method: "PUT",
        body: { completed: !task.completed },
      });
      showToast(!task.completed ? "Đã hoàn thành nhiệm vụ!" : "Đã bỏ đánh dấu nhiệm vụ.", "success");
      load();
    } catch (e) {
      showToast(e.message, "error");
    }
  };

  if (loading) return <LoadingPage />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  const s = data.summary;
  const isNew = s.total_subjects === 0 && !data.latest_assessment;

  return (
    <div className="space-y-6">
      {/* Greeting Banner — Refined Dark Editorial Card */}
      <div className="relative overflow-hidden rounded-2xl bg-slate-950 dark:bg-slate-900 border border-slate-800 p-6 sm:p-7 text-white flex flex-col md:flex-row md:items-center justify-between gap-5 shadow-card">
        <div className="absolute inset-0 bg-grid-dark opacity-60 pointer-events-none" />
        <div className="absolute -top-20 -right-16 w-72 h-72 rounded-full bg-brand-600/30 blur-3xl pointer-events-none" />
        <div className="relative z-10 space-y-1.5">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-white/10 border border-white/10 text-[11px] font-semibold text-brand-200">
            Không gian học tập cá nhân
          </span>
          <h2 className="text-2xl sm:text-[26px] font-extrabold tracking-tight">Xin chào, {data.user.full_name}</h2>
          <p className="text-sm text-slate-300">
            {isNew
              ? "Hãy thêm môn học đầu tiên hoặc đánh giá năng lực để nhận lộ trình cá nhân hóa."
              : `Bạn đang theo dõi ${s.total_subjects} môn học (${s.total_credits} tín chỉ) · Chuỗi học ${s.streak_days} ngày liên tục.`}
          </p>
        </div>
        <div className="relative z-10 flex flex-wrap gap-2.5 shrink-0">
          <Link to="/student/analysis" className="btn-primary bg-brand-500 hover:bg-brand-400 text-white border-0">
            <BrainCircuit className="w-4 h-4" /> Phân tích AI
          </Link>
          <Link to="/student/simulator" className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-white font-semibold text-sm transition-colors">
            <SlidersHorizontal className="w-4 h-4" /> Mô phỏng cải thiện
          </Link>
        </div>
      </div>

      {/* AI Insights (100% real data from DB) */}
      {(data.ai_insights || []).length > 0 && (
        <div className="card p-5 space-y-3 border-brand-200/70 dark:border-brand-900/60">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-extrabold flex items-center gap-2 text-brand-700 dark:text-brand-300">
              <Sparkles className="w-4 h-4" /> AI Insights — Nhận định học tập
            </h3>
            <span className="text-[11px] text-slate-400">Tổng hợp từ dữ liệu thực tế của bạn</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.ai_insights.map((ins, i) => (
              <Link
                key={i}
                to={ins.link || "/student/analysis"}
                className="p-3.5 rounded-xl border border-slate-100 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 hover:border-brand-300 dark:hover:border-brand-700 transition-colors"
              >
                <p className={`text-xs font-bold ${ins.tone === "danger" ? "text-rose-600" : ins.tone === "success" ? "text-emerald-600" : ins.tone === "warning" ? "text-amber-600" : "text-brand-600"}`}>
                  {ins.title}
                </p>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-1 leading-relaxed">{ins.detail}</p>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          icon={Award}
          label="GPA hiện tại (hệ 10 / 4)"
          value={s.current_gpa_10 !== null ? `${s.current_gpa_10}` : (s.profile_gpa !== null ? `${s.profile_gpa}` : "—")}
          sub={s.current_gpa_4 !== null ? `Hệ 4: ${s.current_gpa_4} · Mục tiêu: ${s.target_gpa ?? "—"}` : `Mục tiêu: ${s.target_gpa ?? "Chưa đặt"}`}
          tone="brand"
        />
        <StatCard
          icon={BookOpen}
          label="Môn học & Tín chỉ"
          value={s.total_subjects}
          sub={`${s.total_credits} tín chỉ · ${s.completed_subjects} đã hoàn thành`}
          tone="emerald"
        />
        <StatCard
          icon={AlertTriangle}
          label="Môn có nguy cơ"
          value={s.at_risk_subjects}
          sub={s.overdue_tasks > 0 ? `${s.overdue_tasks} nhiệm vụ quá hạn` : "Chưa có nhiệm vụ quá hạn"}
          tone={s.at_risk_subjects > 0 ? "rose" : "emerald"}
        />
        <StatCard
          icon={Clock}
          label="Thời gian tự học"
          value={`${Math.round((s.total_study_minutes / 60) * 10) / 10}g`}
          sub={`Tiến độ TB: ${s.progress_percent}% · Chuỗi ${s.streak_days} ngày`}
          tone="amber"
        />
      </div>

      {isNew && (
        <EmptyState
          icon={Target}
          title="Bắt đầu hành trình học tập của bạn"
          description="Tài khoản mới chưa có môn học hoặc kết quả đánh giá nào. Hãy hoàn tất hồ sơ, chọn môn học từ danh mục 56+ môn mẫu hoặc tự nhập môn học riêng của trường bạn."
          action={
            <div className="flex flex-wrap gap-3 justify-center">
              <Link to="/student/subjects" className="btn-primary">Thêm môn học đầu tiên <ArrowRight className="w-4 h-4" /></Link>
              <Link to="/student/analysis" className="btn-secondary">Đánh giá năng lực ngay</Link>
            </div>
          }
        />
      )}

      {!isNew && (
        <>
          {/* Alerts */}
          {data.alerts.length > 0 && (
            <div className="card p-4 border-rose-200 dark:border-rose-900 bg-rose-50/70 dark:bg-rose-950/30 space-y-2">
              <div className="flex items-center gap-2 text-rose-700 dark:text-rose-300 font-bold text-sm">
                <AlertTriangle className="w-4 h-4" />
                <span>Cảnh báo học tập cần lưu ý</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {data.alerts.map((al, i) => (
                  <Link
                    key={i}
                    to="/student/analysis"
                    className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white dark:bg-slate-900 border border-rose-200 dark:border-rose-800 text-xs font-medium"
                  >
                    <span>{al.subject}</span>
                    <RiskBadge level={al.risk_level} score={al.risk_score} />
                  </Link>
                ))}
              </div>
            </div>
          )}

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-bold text-sm flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-brand-600" />
                  Điểm theo môn học (hệ 10)
                </h3>
              </div>
              {data.subject_scores.some((x) => x.has_score) ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.subject_scores.filter((x) => x.has_score)}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="code" tick={{ fontSize: 12 }} />
                      <YAxis domain={[0, 10]} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="score" name="Điểm hiện tại" fill="#4f46e5" radius={[8, 8, 0, 0]} />
                      <Bar dataKey="target" name="Mục tiêu" fill="#10b981" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p className="text-sm text-slate-400 text-center py-14">Chưa có điểm số nào được nhập.</p>
              )}
            </div>

            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-bold text-sm flex items-center gap-2">
                  <Flame className="w-4 h-4 text-amber-500" />
                  Kết quả theo học kỳ (GPA hệ 10)
                </h3>
              </div>
              {data.term_gpa.some((t) => t.gpa_10 !== null) ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data.term_gpa.filter((t) => t.gpa_10 !== null)}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="term" tick={{ fontSize: 12 }} />
                      <YAxis domain={[0, 10]} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="gpa_10" name="GPA hệ 10" stroke="#4f46e5" strokeWidth={3} dot={{ r: 5 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p className="text-sm text-slate-400 text-center py-14">
                  GPA học kỳ sẽ hiển thị khi có ít nhất một môn đủ trọng số 100%.
                </p>
              )}
            </div>
          </div>

          {/* Tasks + Recommendations */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7 card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-sm flex items-center gap-2">
                  <CalendarDays className="w-4 h-4 text-brand-600" />
                  Công việc hôm nay & sắp tới
                </h3>
                <Link to="/student/schedule" className="text-xs font-semibold text-brand-600 hover:underline">Xem lịch đầy đủ</Link>
              </div>
              {[...data.today_tasks, ...data.upcoming_tasks].slice(0, 6).length === 0 ? (
                <p className="text-sm text-slate-400 py-6 text-center">Chưa có lịch học nào. Hãy tạo lộ trình cá nhân hóa!</p>
              ) : (
                <div className="space-y-2">
                  {[...data.today_tasks, ...data.upcoming_tasks].slice(0, 6).map((t) => (
                    <label
                      key={t.id}
                      className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${
                        t.completed
                          ? "bg-slate-50 dark:bg-slate-800/40 border-slate-100 dark:border-slate-800 opacity-70"
                          : "bg-white dark:bg-slate-900 border-slate-200/80 dark:border-slate-800 hover:border-brand-300"
                      }`}
                    >
                      <input type="checkbox" checked={t.completed} onChange={() => toggleTask(t)} className="mt-1 accent-brand-600 w-4 h-4" />
                      <div className="min-w-0 flex-1">
                        <p className={`text-sm font-semibold ${t.completed ? "line-through text-slate-400" : ""}`}>{t.title}</p>
                        <p className="text-xs text-slate-500 mt-0.5">{formatDate(t.scheduled_date)} · {t.duration_minutes} phút</p>
                      </div>
                    </label>
                  ))}
                </div>
              )}
            </div>

            <div className="lg:col-span-5 card p-5 space-y-3">
              <h3 className="font-bold text-sm flex items-center gap-2">
                <Lightbulb className="w-4 h-4 text-amber-500" />
                Gợi ý cải thiện
              </h3>
              {data.recommendations.length === 0 ? (
                <p className="text-sm text-slate-400 py-6 text-center">Chưa có gợi ý nào. Thực hiện phân tích năng lực để nhận khuyến nghị.</p>
              ) : (
                <div className="space-y-2.5">
                  {data.recommendations.map((r) => (
                    <div key={r.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
                      <p className="text-xs font-bold text-brand-700 dark:text-brand-300">{r.title}</p>
                      <p className="text-xs text-slate-600 dark:text-slate-300 mt-1 leading-relaxed">{r.content}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Recent Subjects */}
          <div className="card p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-bold text-sm">Môn học gần đây</h3>
              <Link to="/student/subjects" className="text-xs font-semibold text-brand-600 hover:underline">Xem tất cả</Link>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-slate-500 border-b border-slate-100 dark:border-slate-800">
                    <th className="py-2 pr-4">Môn học</th>
                    <th className="py-2 pr-4">Nhóm ngành</th>
                    <th className="py-2 pr-4">Tín chỉ</th>
                    <th className="py-2 pr-4">TB hiện tại</th>
                    <th className="py-2">Chữ / Hệ 4</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {data.recent_subjects.map((x) => (
                    <tr key={x.id}>
                      <td className="py-2.5 pr-4 font-medium">
                        {x.subject_name}
                        <span className="block text-xs text-slate-400">{x.subject_code}</span>
                      </td>
                      <td className="py-2.5 pr-4 text-xs text-slate-500">{x.major_group}</td>
                      <td className="py-2.5 pr-4">{x.credits}</td>
                      <td className="py-2.5 pr-4 font-semibold">{x.summary.current_average_10 ?? "Chưa nhập"}</td>
                      <td className="py-2.5">
                        {x.summary.letter_grade ? (
                          <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">
                            {x.summary.letter_grade} · {x.summary.gpa_4}
                          </span>
                        ) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
