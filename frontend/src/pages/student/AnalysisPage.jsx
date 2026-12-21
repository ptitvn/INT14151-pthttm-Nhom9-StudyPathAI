import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  HelpCircle,
  History,
  Info,
  Lightbulb,
  TrendingUp,
} from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch, formatDateTime, STUDYTIME_LABELS } from "../../services/api";
import { RiskBadge } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

const STEPS = [
  { id: 1, label: "Môn học" },
  { id: 2, label: "Kết quả" },
  { id: 3, label: "Thói quen" },
  { id: 4, label: "Mục tiêu" },
  { id: 5, label: "Kết quả AI" },
];

export default function AnalysisPage() {
  const { showToast } = useToast();
  const [step, setStep] = useState(1);
  const [subjects, setSubjects] = useState([]);
  const [history, setHistory] = useState([]);
  const [latest, setLatest] = useState(null);
  const [recs, setRecs] = useState([]);
  const [busy, setBusy] = useState(false);

  const [form, setForm] = useState({
    subject_id: "",
    subject_name: "Giải tích 1",
    topic_name: "Đạo hàm & vi phân",
    g1: 6,
    g2: 5.5,
    grade_scale: "SCALE_10",
    studytime: 2,
    failures: 0,
    absences: 1,
    attendance_rate: 90,
    assignment_completion: 80,
    create_plan: true,
    duration_days: 30,
    daily_hours: 1.5,
  });

  const loadHistory = async () => {
    try {
      const h = await apiFetch("/api/assessments/history");
      setHistory(h);
      if (h.length > 0 && !latest) setLatest(h[0]);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    apiFetch("/api/subjects").then(setSubjects).catch(() => {});
    loadHistory();
  }, []);

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    setBusy(true);
    try {
      const res = await apiFetch("/api/assessments/analyze", {
        method: "POST",
        body: {
          ...form,
          subject_id: form.subject_id ? Number(form.subject_id) : null,
          g1: Number(form.g1),
          g2: Number(form.g2),
          studytime: Number(form.studytime),
          failures: Number(form.failures),
          absences: Number(form.absences || 0),
          attendance_rate: form.attendance_rate === "" ? null : Number(form.attendance_rate),
          assignment_completion: form.assignment_completion === "" ? null : Number(form.assignment_completion),
          duration_days: Number(form.duration_days),
          daily_hours: Number(form.daily_hours),
        },
      });
      setLatest(res.assessment);
      setRecs(res.recommendations || []);
      setStep(5);
      showToast(
        res.plan ? `Đã phân tích và tạo lộ trình "${res.plan.title}"!` : "Đã hoàn tất phân tích năng lực!",
        "success"
      );
      loadHistory();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const chartData = history
    .slice(0, 10)
    .reverse()
    .map((h, i) => ({
      label: `#${i + 1}`,
      risk: h.risk_score,
      g2: h.g2,
    }));

  const prev = history.length > 1 && latest?.id === history[0]?.id ? history[1] : null;
  const scaleMax = { SCALE_4: 4, SCALE_10: 10, SCALE_20: 20, SCALE_100: 100 }[form.grade_scale] || 10;

  return (
    <div className="space-y-6">
      {/* Stepper Header */}
      <div className="card p-4">
        <div className="flex items-center justify-between gap-2 overflow-x-auto">
          {STEPS.map((st, idx) => {
            const active = step === st.id;
            const done = step > st.id || (st.id === 5 && Boolean(latest));
            return (
              <React.Fragment key={st.id}>
                <button
                  type="button"
                  onClick={() => (st.id < 5 || latest ? setStep(st.id) : null)}
                  className={`flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-colors ${
                    active
                      ? "bg-brand-600 text-white"
                      : done
                        ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300"
                        : "text-slate-400"
                  }`}
                >
                  <span className="w-5 h-5 rounded-full border border-current flex items-center justify-center text-[11px]">
                    {st.id}
                  </span>
                  <span className="hidden sm:inline">{st.label}</span>
                </button>
                {idx < STEPS.length - 1 && <div className="h-px flex-1 bg-slate-200 dark:bg-slate-800 min-w-[12px]" />}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Stepper Form */}
        <form onSubmit={handleSubmit} className="lg:col-span-5 card p-6 space-y-4 h-fit">
          <div>
            <h2 className="text-lg font-extrabold flex items-center gap-2">
              <Activity className="w-5 h-5 text-brand-600" />
              Đánh giá năng lực (Bước {Math.min(step, 4)}/4)
            </h2>
            <p className="text-xs text-slate-500 mt-1">
              Hỗ trợ mọi môn học, thang điểm 4/10/20/100 và <strong>không giới hạn cứng số lần chưa đạt</strong>.
            </p>
          </div>

          {step === 1 && (
            <div className="space-y-3">
              <div>
                <label className="label-text">Chọn môn học từ hệ thống</label>
                <select
                  className="input-field"
                  value={form.subject_id}
                  onChange={(e) => {
                    const sid = e.target.value;
                    const found = subjects.find((s) => String(s.id) === sid);
                    setForm({
                      ...form,
                      subject_id: sid,
                      subject_name: found ? found.name : form.subject_name,
                      topic_name: found?.topics?.[0]?.name || form.topic_name,
                    });
                  }}
                >
                  <option value="">-- Tự nhập môn học --</option>
                  {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} - {s.name}</option>)}
                </select>
              </div>
              <div>
                <label className="label-text">Tên môn học</label>
                <input required className="input-field" value={form.subject_name} onChange={(e) => setForm({ ...form, subject_name: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Chủ đề còn yếu / muốn cải thiện</label>
                <input className="input-field" value={form.topic_name} onChange={(e) => setForm({ ...form, topic_name: e.target.value })} />
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-3">
              <div>
                <label className="label-text">Thang điểm đang sử dụng</label>
                <select className="input-field" value={form.grade_scale} onChange={(e) => setForm({ ...form, grade_scale: e.target.value })}>
                  <option value="SCALE_10">Thang điểm 10</option>
                  <option value="SCALE_4">Thang điểm 4</option>
                  <option value="SCALE_20">Thang điểm 20</option>
                  <option value="SCALE_100">Thang điểm 100</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label-text">Điểm đợt 1 (0–{scaleMax})</label>
                  <input required type="number" step="0.1" min={0} max={scaleMax} className="input-field" value={form.g1} onChange={(e) => setForm({ ...form, g1: e.target.value })} />
                </div>
                <div>
                  <label className="label-text">Điểm giữa kỳ / đợt 2</label>
                  <input required type="number" step="0.1" min={0} max={scaleMax} className="input-field" value={form.g2} onChange={(e) => setForm({ ...form, g2: e.target.value })} />
                </div>
              </div>
              <div>
                <label className="label-text">Số lần chưa đạt trước đây (số nguyên ≥ 0)</label>
                <input
                  required
                  type="number"
                  step={1}
                  min={0}
                  className="input-field"
                  value={form.failures}
                  onChange={(e) => setForm({ ...form, failures: e.target.value })}
                />
                {Number(form.failures) > 3 && (
                  <p className="text-[11px] text-amber-600 mt-1">
                    Giá trị {form.failures} vượt miền huấn luyện UCI (0–3). Hệ thống vẫn lưu nguyên {form.failures} và sẽ bật cảnh báo rõ ràng.
                  </p>
                )}
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-3">
              <div>
                <label className="label-text">Thời gian tự học mỗi tuần</label>
                <select className="input-field" value={form.studytime} onChange={(e) => setForm({ ...form, studytime: Number(e.target.value) })}>
                  {Object.entries(STUDYTIME_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label-text">Số buổi vắng học</label>
                  <input type="number" step={1} min={0} className="input-field" value={form.absences} onChange={(e) => setForm({ ...form, absences: e.target.value })} />
                </div>
                <div>
                  <label className="label-text">Tỷ lệ hoàn thành BT (%)</label>
                  <input type="number" min={0} max={100} className="input-field" value={form.assignment_completion} onChange={(e) => setForm({ ...form, assignment_completion: e.target.value })} />
                </div>
              </div>
            </div>
          )}

          {(step === 4 || step === 5) && (
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label-text">Thời lượng lộ trình (ngày)</label>
                  <select className="input-field" value={form.duration_days} onChange={(e) => setForm({ ...form, duration_days: Number(e.target.value) })}>
                    <option value={7}>7 ngày</option>
                    <option value={14}>14 ngày</option>
                    <option value={30}>30 ngày</option>
                    <option value={56}>8 tuần (56 ngày)</option>
                    <option value={84}>12 tuần (84 ngày)</option>
                  </select>
                </div>
                <div>
                  <label className="label-text">Giờ học mỗi buổi</label>
                  <input type="number" step="0.5" min={0.5} max={12} className="input-field" value={form.daily_hours} onChange={(e) => setForm({ ...form, daily_hours: e.target.value })} />
                </div>
              </div>
              <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
                <input type="checkbox" checked={form.create_plan} onChange={(e) => setForm({ ...form, create_plan: e.target.checked })} className="accent-brand-600 w-4 h-4" />
                Tự động tạo lộ trình học tập sau khi phân tích
              </label>
            </div>
          )}

          <div className="flex items-center justify-between gap-2 pt-2">
            {step > 1 && step < 5 ? (
              <button type="button" onClick={() => setStep(step - 1)} className="btn-secondary">
                <ArrowLeft className="w-4 h-4" /> Quay lại
              </button>
            ) : (
              <button type="button" onClick={() => setStep(1)} className="btn-secondary text-xs">
                Bước đầu
              </button>
            )}

            {step < 4 ? (
              <button type="button" onClick={() => setStep(step + 1)} className="btn-primary">
                Tiếp tục <ArrowRight className="w-4 h-4" />
              </button>
            ) : (
              <button type="submit" disabled={busy} className="btn-primary">
                {busy ? "Đang phân tích..." : "Phân tích năng lực ngay"} <ArrowRight className="w-4 h-4" />
              </button>
            )}
          </div>
        </form>

        {/* Student-Friendly Result View (NO ML technical internals!) */}
        <div className="lg:col-span-7 space-y-5">
          {!latest ? (
            <div className="card p-10 text-center text-slate-500 text-sm">
              Hoàn thành các bước bên trái để xem kết quả đánh giá năng lực, điểm mạnh, điểm yếu và giải thích chi tiết.
            </div>
          ) : (
            <>
              <div className="card p-6 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-xs text-slate-400">{formatDateTime(latest.created_at)}</p>
                    <h3 className="text-xl font-extrabold mt-0.5">{latest.subject_name}</h3>
                    <p className="text-sm text-slate-500">Chủ đề: {latest.topic_name} · {latest.failures} lần chưa đạt trước đây</p>
                  </div>
                  <RiskBadge level={latest.risk_level} score={latest.risk_score} />
                </div>

                {/* Progress Bar Visualization */}
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs font-semibold">
                    <span>
                      Chỉ số rủi ro tham khảo{latest.out_of_distribution ? " (ngoài miền huấn luyện)" : ""}
                    </span>
                    <span>{latest.risk_score}%</span>
                  </div>
                  <div className="h-3 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${
                        latest.risk_level === "Cần hỗ trợ" || latest.risk_score >= 50
                          ? "bg-rose-500"
                          : latest.risk_level === "Theo dõi" || latest.risk_score >= 25
                            ? "bg-amber-500"
                            : "bg-emerald-500"
                      }`}
                      style={{ width: `${Math.min(100, Math.max(latest.risk_level === "Cần hỗ trợ" ? 8 : 2, latest.risk_score))}%` }}
                    />
                  </div>
                  {latest.failures >= 3 && latest.risk_score < 50 && (
                    <p className="text-[11px] text-rose-600 dark:text-rose-400">
                      Lưu ý: Mức cảnh báo được nâng lên <strong>Cần hỗ trợ</strong> theo quy tắc học vụ do bạn có {latest.failures} lần chưa đạt trước đây (ngay cả khi xác suất tham khảo từ mô hình ML thấp).
                    </p>
                  )}
                  {prev && (
                    <p className="text-xs text-slate-500">
                      So với lần đánh giá trước ({prev.risk_score}%):{" "}
                      <strong>
                        {latest.risk_score < prev.risk_score
                          ? `Giảm ${Math.round((prev.risk_score - latest.risk_score) * 10) / 10}% rủi ro`
                          : latest.risk_score > prev.risk_score
                            ? `Tăng ${Math.round((latest.risk_score - prev.risk_score) * 10) / 10}% rủi ro`
                            : "Không thay đổi"}
                      </strong>
                    </p>
                  )}
                </div>

                {/* OOD & Scope Warnings */}
                {latest.warnings?.length > 0 && (
                  <div className="rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 p-3.5 space-y-1.5">
                    {latest.warnings.map((w, i) => (
                      <p key={i} className="text-xs text-amber-800 dark:text-amber-200 flex gap-2">
                        <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                        <span>{w}</span>
                      </p>
                    ))}
                  </div>
                )}

                {/* Explainability Block */}
                <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800 p-4 space-y-2">
                  <h4 className="text-xs font-bold uppercase text-slate-600 dark:text-slate-300 flex items-center gap-1.5">
                    <HelpCircle className="w-4 h-4 text-brand-600" /> Vì sao hệ thống đưa ra kết quả này?
                  </h4>
                  <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                    • <strong>Dự đoán Học máy:</strong> Ước tính từ xu hướng dữ liệu lịch sử dựa trên 5 yếu tố (điểm 2 đợt, mức tự học, số lần chưa đạt, số buổi vắng).<br />
                    • <strong>Quy tắc học vụ:</strong> Tự động nâng mức cảnh báo nếu số lần chưa đạt ≥ 3 và phân tích điểm mạnh/yếu.<br />
                    • <strong>Lộ trình & gợi ý:</strong> Sinh từ thuật toán lập lịch theo quỹ giờ thực tế (không dùng LLM trả phí).
                  </p>
                </div>

                {/* Strengths & Weaknesses */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="rounded-xl bg-emerald-50/70 dark:bg-emerald-950/30 p-4 space-y-2">
                    <h4 className="text-xs font-bold uppercase text-emerald-700 dark:text-emerald-300 flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4" /> Điểm mạnh
                    </h4>
                    <ul className="space-y-1.5 text-xs text-slate-700 dark:text-slate-200">
                      {(latest.strengths || []).map((s, i) => <li key={i}>• {s}</li>)}
                    </ul>
                  </div>
                  <div className="rounded-xl bg-rose-50/70 dark:bg-rose-950/30 p-4 space-y-2">
                    <h4 className="text-xs font-bold uppercase text-rose-700 dark:text-rose-300 flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4" /> Cần cải thiện
                    </h4>
                    <ul className="space-y-1.5 text-xs text-slate-700 dark:text-slate-200">
                      {(latest.weaknesses || []).map((w, i) => <li key={i}>• {w}</li>)}
                    </ul>
                  </div>
                </div>

                <p className="text-[11px] text-slate-400 flex items-start gap-1.5">
                  <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                  <span>Chỉ số rủi ro chỉ phản ánh tương quan tham khảo, chưa hiệu chuẩn thành xác suất tuyệt đối và không chứng minh quan hệ nhân quả.</span>
                </p>
              </div>

              {recs.length > 0 && (
                <div className="card p-5 space-y-2.5">
                  <h4 className="text-sm font-bold flex items-center gap-2"><Lightbulb className="w-4 h-4 text-amber-500" /> Gợi ý hành động tiếp theo</h4>
                  {recs.map((r, i) => (
                    <div key={i} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs">
                      <p className="font-bold">{r.title}</p>
                      <p className="text-slate-600 dark:text-slate-300 mt-0.5">{r.content}</p>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* History Trend */}
      {history.length > 0 && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-6 card p-5">
            <h3 className="text-sm font-bold mb-4 flex items-center gap-2"><TrendingUp className="w-4 h-4 text-brand-600" /> Lịch sử thay đổi điểm & rủi ro</h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="risk" name="Chỉ số rủi ro (%)" stroke="#f43f5e" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="lg:col-span-6 card p-5">
            <h3 className="text-sm font-bold mb-3 flex items-center gap-2"><History className="w-4 h-4 text-brand-600" /> Các lần đánh giá gần đây</h3>
            <div className="space-y-2 max-h-56 overflow-y-auto">
              {history.map((item) => (
                <button
                  key={item.id}
                  onClick={() => {
                    setLatest(item);
                    setStep(5);
                  }}
                  className={`w-full text-left p-3 rounded-xl border flex items-center justify-between gap-2 transition-colors ${
                    latest?.id === item.id ? "border-brand-500 bg-brand-50/50 dark:bg-brand-900/20" : "border-slate-100 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/40"
                  }`}
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold truncate">{item.subject_name}</p>
                    <p className="text-xs text-slate-400">{formatDateTime(item.created_at)} · Trượt trước: {item.failures}</p>
                  </div>
                  <RiskBadge level={item.risk_level} score={item.risk_score} />
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
