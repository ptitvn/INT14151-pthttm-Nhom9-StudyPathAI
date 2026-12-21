import React, { useEffect, useState } from "react";
import { AlertTriangle, CalendarCheck2, Plus, Route, Trash2 } from "lucide-react";
import { apiFetch, formatDate } from "../../services/api";
import { EmptyState, LoadingPage, Modal } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

const DAY_OPTS = [
  { v: 0, l: "T2" }, { v: 1, l: "T3" }, { v: 2, l: "T4" },
  { v: 3, l: "T5" }, { v: 4, l: "T6" }, { v: 5, l: "T7" }, { v: 6, l: "CN" },
];

export default function PlansPage() {
  const { showToast } = useToast();
  const [plans, setPlans] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);

  const [form, setForm] = useState({
    subject_id: "",
    title: "",
    duration_days: 30,
    exam_date: "",
    target_score: 8.0,
    daily_hours: 1.5,
    days_per_week: 5,
    busy_days: [6],
    priority: "HIGH",
    topicsText: "",
  });

  const load = async () => {
    setLoading(true);
    try {
      const [p, s] = await Promise.all([apiFetch("/api/plans"), apiFetch("/api/subjects")]);
      setPlans(p);
      setSubjects(s);
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/plans", {
        method: "POST",
        body: {
          subject_id: form.subject_id ? Number(form.subject_id) : null,
          title: form.title,
          duration_days: Number(form.duration_days),
          exam_date: form.exam_date || null,
          target_score: Number(form.target_score),
          daily_hours: Number(form.daily_hours),
          days_per_week: Number(form.days_per_week),
          busy_days: form.busy_days,
          priority: form.priority,
          topics: form.topicsText.split("\n").map((x) => x.trim()).filter(Boolean),
        },
      });
      showToast(
        res.is_feasible ? "Đã tạo lộ trình học tập khả thi!" : "Đã tạo lộ trình kèm cảnh báo quỹ thời gian.",
        res.is_feasible ? "success" : "info"
      );
      setOpen(false);
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const toggleTask = async (t) => {
    try {
      await apiFetch(`/api/tasks/${t.id}`, { method: "PUT", body: { completed: !t.completed } });
      load();
    } catch (e) {
      showToast(e.message, "error");
    }
  };

  if (loading) return <LoadingPage />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-extrabold">Lộ trình học tập cá nhân hóa</h2>
          <p className="text-xs text-slate-500">Hỗ trợ linh hoạt 7, 14, 30, 60 ngày hoặc tự tính theo ngày thi thực tế.</p>
        </div>
        <button onClick={() => setOpen(true)} className="btn-primary">
          <Plus className="w-4 h-4" /> Tạo lộ trình mới
        </button>
      </div>

      {plans.length === 0 ? (
        <EmptyState
          icon={Route}
          title="Chưa có lộ trình học tập nào"
          description="Thiết lập ngày thi, số giờ tự học mỗi ngày và ngày bận để hệ thống tự động phân bổ nhiệm vụ hợp lý."
          action={<button onClick={() => setOpen(true)} className="btn-primary">Tạo lộ trình đầu tiên</button>}
        />
      ) : (
        <div className="space-y-5">
          {plans.map((p) => (
            <div key={p.id} className="card p-6 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="text-lg font-bold">{p.title}</h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {formatDate(p.start_date)} → {p.exam_date ? formatDate(p.exam_date) : `${p.duration_days} ngày`} · {p.daily_hours}g/ngày · {p.days_per_week} buổi/tuần
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">
                    Tiến độ {p.progress_percent}%
                  </span>
                  <button
                    onClick={async () => {
                      if (!confirm("Xóa lộ trình này?")) return;
                      await apiFetch(`/api/plans/${p.id}`, { method: "DELETE" });
                      showToast("Đã xóa lộ trình.", "success");
                      load();
                    }}
                    className="p-1.5 rounded-lg text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40"
                    aria-label="Xóa lộ trình"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <div className="h-2.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div className="h-full bg-emerald-500 rounded-full transition-all" style={{ width: `${p.progress_percent}%` }} />
              </div>

              {!p.is_feasible && p.feasibility_warning && (
                <div className="rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 p-3 flex gap-2 text-xs text-amber-800 dark:text-amber-200">
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{p.feasibility_warning}</span>
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 max-h-96 overflow-y-auto pr-1">
                {p.tasks.map((t) => (
                  <label
                    key={t.id}
                    className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer text-xs transition-colors ${
                      t.completed
                        ? "bg-slate-50 dark:bg-slate-800/40 border-slate-100 dark:border-slate-800 opacity-70"
                        : "bg-white dark:bg-slate-900 border-slate-200/80 dark:border-slate-800"
                    }`}
                  >
                    <input type="checkbox" checked={t.completed} onChange={() => toggleTask(t)} className="mt-0.5 accent-brand-600 w-4 h-4" />
                    <div className="min-w-0">
                      <p className={`font-semibold text-sm ${t.completed ? "line-through text-slate-400" : ""}`}>{t.title}</p>
                      <p className="text-slate-500 mt-0.5">{t.description}</p>
                      <p className="text-brand-600 font-medium mt-1 flex items-center gap-1">
                        <CalendarCheck2 className="w-3.5 h-3.5" /> {formatDate(t.scheduled_date)} · {t.duration_minutes} phút
                        {t.advisor_edited && <span className="ml-1 badge bg-amber-100 text-amber-700">Cố vấn chỉnh</span>}
                      </p>
                    </div>
                  </label>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Thiết lập lộ trình cá nhân hóa" maxWidth="max-w-xl">
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="sm:col-span-2">
              <label className="label-text">Chọn môn học (tùy chọn)</label>
              <select
                className="input-field"
                value={form.subject_id}
                onChange={(e) => {
                  const sid = e.target.value;
                  const sub = subjects.find((s) => String(s.id) === sid);
                  setForm({
                    ...form,
                    subject_id: sid,
                    title: sub ? `Lộ trình ôn tập ${sub.name}` : form.title,
                    topicsText: sub ? sub.topics.map((t) => t.name).join("\n") : form.topicsText,
                  });
                }}
              >
                <option value="">-- Tự đặt tên lộ trình --</option>
                {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} - {s.name}</option>)}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="label-text">Tên lộ trình</label>
              <input required className="input-field" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="VD: Ôn thi giữa kỳ Giải tích 1" />
            </div>
            <div>
              <label className="label-text">Thời lượng nhanh</label>
              <select className="input-field" value={form.duration_days} onChange={(e) => setForm({ ...form, duration_days: Number(e.target.value) })}>
                <option value={7}>7 ngày (Cấp tốc)</option>
                <option value={14}>14 ngày (Ngắn hạn)</option>
                <option value={30}>30 ngày (Tiêu chuẩn)</option>
                <option value={60}>60 ngày (Dài hạn)</option>
              </select>
            </div>
            <div>
              <label className="label-text">Ngày thi (ưu tiên hơn thời lượng)</label>
              <input type="date" className="input-field" value={form.exam_date} onChange={(e) => setForm({ ...form, exam_date: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Số giờ học mỗi buổi</label>
              <input type="number" step="0.5" min={0.5} max={12} className="input-field" value={form.daily_hours} onChange={(e) => setForm({ ...form, daily_hours: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Số buổi học mỗi tuần</label>
              <input type="number" min={1} max={7} className="input-field" value={form.days_per_week} onChange={(e) => setForm({ ...form, days_per_week: e.target.value })} />
            </div>
          </div>

          <div>
            <label className="label-text">Ngày bận (không xếp lịch)</label>
            <div className="flex flex-wrap gap-2">
              {DAY_OPTS.map((d) => {
                const busy = form.busy_days.includes(d.v);
                return (
                  <button
                    key={d.v}
                    type="button"
                    onClick={() =>
                      setForm((f) => ({
                        ...f,
                        busy_days: busy ? f.busy_days.filter((x) => x !== d.v) : [...f.busy_days, d.v],
                      }))
                    }
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border ${
                      busy ? "bg-rose-500 text-white border-rose-500" : "border-slate-200 dark:border-slate-700"
                    }`}
                  >
                    {d.l}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="label-text">Các chủ đề cần học (mỗi dòng 1 chủ đề)</label>
            <textarea rows={3} className="input-field" value={form.topicsText} onChange={(e) => setForm({ ...form, topicsText: e.target.value })} placeholder="Để trống nếu muốn hệ thống tạo tự động." />
          </div>

          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="btn-secondary">Hủy</button>
            <button type="submit" className="btn-primary">Tạo lộ trình</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
