import React, { useEffect, useRef, useState } from "react";
import { CalendarDays, Clock, Pause, Play, Plus, RotateCcw, Trash2 } from "lucide-react";
import { apiFetch, formatDate } from "../../services/api";
import { LoadingPage, Modal } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

export default function SchedulePage() {
  const { showToast } = useToast();
  const [tasks, setTasks] = useState([]);
  const [stats, setStats] = useState({ total_minutes: 0, week_minutes: 0, session_count: 0 });
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState("list"); // list | week
  const [open, setOpen] = useState(false);

  const [newTask, setNewTask] = useState({
    title: "",
    description: "",
    task_type: "STUDY",
    priority: "MEDIUM",
    scheduled_date: new Date().toISOString().slice(0, 10),
    start_time: "19:00",
    duration_minutes: 60,
  });

  // Pomodoro Timer
  const [secondsLeft, setSecondsLeft] = useState(25 * 60);
  const [running, setRunning] = useState(false);
  const timerRef = useRef(null);

  const load = async () => {
    setLoading(true);
    try {
      const [t, s] = await Promise.all([apiFetch("/api/tasks"), apiFetch("/api/study-sessions/stats")]);
      setTasks(t);
      setStats(s);
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    if (!running) {
      clearInterval(timerRef.current);
      return;
    }
    timerRef.current = setInterval(() => {
      setSecondsLeft((s) => {
        if (s <= 1) {
          setRunning(false);
          apiFetch("/api/study-sessions", {
            method: "POST",
            body: { duration_minutes: 25, mode: "POMODORO", note: "Phiên tập trung 25 phút" },
          }).then(() => {
            showToast("Hoàn thành phiên Pomodoro 25 phút!", "success");
            load();
          }).catch(() => {});
          return 25 * 60;
        }
        return s - 1;
      });
    }, 1000);
    return () => clearInterval(timerRef.current);
  }, [running]);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/tasks", {
        method: "POST",
        body: { ...newTask, duration_minutes: Number(newTask.duration_minutes) },
      });
      showToast("Đã thêm nhiệm vụ học tập!", "success");
      setOpen(false);
      setNewTask({ ...newTask, title: "", description: "" });
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const toggle = async (t) => {
    await apiFetch(`/api/tasks/${t.id}`, { method: "PUT", body: { completed: !t.completed } });
    load();
  };

  const postpone = async (t) => {
    await apiFetch(`/api/tasks/${t.id}`, { method: "PUT", body: { postpone_days: 1 } });
    showToast("Đã hoãn nhiệm vụ sang ngày hôm sau.", "info");
    load();
  };

  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const ss = String(secondsLeft % 60).padStart(2, "0");
  const todayStr = new Date().toISOString().slice(0, 10);
  const doneCount = tasks.filter((t) => t.completed).length;
  const overdueCount = tasks.filter((t) => !t.completed && t.scheduled_date < todayStr).length;

  // Group next 7 days for week view
  const weekDays = Array.from({ length: 7 }, (_, i) => {
    const d = new Date();
    d.setDate(d.getDate() + i);
    const iso = d.toISOString().slice(0, 10);
    return { iso, label: d.toLocaleDateString("vi-VN", { weekday: "short", day: "2-digit", month: "2-digit" }) };
  });

  if (loading) return <LoadingPage />;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Pomodoro Card */}
        <div className="lg:col-span-4 card p-6 flex flex-col items-center text-center space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-600 dark:text-slate-300">
            <Clock className="w-4 h-4 text-brand-600" /> Pomodoro Timer
          </div>
          <div className="text-5xl font-extrabold tabular-nums tracking-tight text-brand-600 dark:text-brand-400">
            {mm}:{ss}
          </div>
          <div className="flex items-center gap-2">
            <button onClick={() => setRunning(!running)} className="btn-primary">
              {running ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
              {running ? "Tạm dừng" : "Bắt đầu"}
            </button>
            <button
              onClick={() => {
                setRunning(false);
                setSecondsLeft(25 * 60);
              }}
              className="btn-secondary"
              aria-label="Đặt lại đồng hồ"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
          </div>
          <div className="w-full grid grid-cols-3 gap-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-xs">
            <div><span className="text-slate-400 block">Tuần này</span><strong>{stats.week_minutes}p</strong></div>
            <div><span className="text-slate-400 block">Hoàn thành</span><strong>{doneCount}/{tasks.length}</strong></div>
            <div><span className="text-slate-400 block">Quá hạn</span><strong className={overdueCount > 0 ? "text-rose-600" : ""}>{overdueCount}</strong></div>
          </div>
        </div>

        {/* Tasks List / Week Calendar */}
        <div className="lg:col-span-8 card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <button onClick={() => setView("list")} className={view === "list" ? "btn-primary py-2 text-xs" : "btn-secondary py-2 text-xs"}>
                Danh sách ({tasks.length})
              </button>
              <button onClick={() => setView("week")} className={view === "week" ? "btn-primary py-2 text-xs" : "btn-secondary py-2 text-xs"}>
                <CalendarDays className="w-3.5 h-3.5" /> Lịch 7 ngày
              </button>
            </div>
            <button onClick={() => setOpen(true)} className="btn-primary py-2 text-xs">
              <Plus className="w-3.5 h-3.5" /> Thêm nhiệm vụ
            </button>
          </div>

          {view === "list" ? (
            <div className="space-y-2 max-h-[500px] overflow-y-auto pr-1">
              {tasks.length === 0 ? (
                <p className="text-sm text-slate-400 text-center py-10">Chưa có nhiệm vụ nào.</p>
              ) : (
                tasks.map((t) => (
                  <div key={t.id} className="flex items-center gap-3 p-3 rounded-xl border border-slate-100 dark:border-slate-800">
                    <input type="checkbox" checked={t.completed} onChange={() => toggle(t)} className="accent-brand-600 w-4 h-4 shrink-0" />
                    <div className="min-w-0 flex-1">
                      <p className={`text-sm font-semibold truncate ${t.completed ? "line-through text-slate-400" : ""}`}>{t.title}</p>
                      <p className="text-xs text-slate-500">
                        {formatDate(t.scheduled_date)} · {t.start_time || "19:00"} · {t.duration_minutes}p
                        {!t.completed && t.scheduled_date < todayStr && <span className="ml-2 text-rose-600 font-semibold">Quá hạn</span>}
                      </p>
                    </div>
                    {!t.completed && (
                      <button onClick={() => postpone(t)} className="btn-secondary py-1 px-2.5 text-xs">
                        Hoãn +1d
                      </button>
                    )}
                    <button
                      onClick={async () => {
                        await apiFetch(`/api/tasks/${t.id}`, { method: "DELETE" });
                        load();
                      }}
                      className="p-1.5 text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40 rounded-lg"
                      aria-label="Xóa nhiệm vụ"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))
              )}
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
              {weekDays.map((d) => {
                const dayTasks = tasks.filter((t) => t.scheduled_date === d.iso);
                return (
                  <div key={d.iso} className={`rounded-xl border p-3 space-y-2 ${d.iso === todayStr ? "border-brand-400 bg-brand-50/40 dark:bg-brand-900/20" : "border-slate-100 dark:border-slate-800"}`}>
                    <p className="text-xs font-bold uppercase text-slate-600 dark:text-slate-300">{d.label}</p>
                    {dayTasks.length === 0 ? (
                      <p className="text-[11px] text-slate-400">Trống</p>
                    ) : (
                      dayTasks.map((t) => (
                        <div key={t.id} onClick={() => toggle(t)} className={`p-2 rounded-lg text-[11px] cursor-pointer ${t.completed ? "bg-emerald-50 text-emerald-700 line-through dark:bg-emerald-950/50" : "bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700"}`}>
                          {t.title}
                        </div>
                      ))
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Thêm nhiệm vụ / deadline">
        <form onSubmit={handleCreate} className="space-y-3">
          <div>
            <label className="label-text">Tiêu đề nhiệm vụ</label>
            <input required className="input-field" value={newTask.title} onChange={(e) => setNewTask({ ...newTask, title: e.target.value })} placeholder="VD: Nộp bài tập lớn chương 3" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label-text">Loại</label>
              <select className="input-field" value={newTask.task_type} onChange={(e) => setNewTask({ ...newTask, task_type: e.target.value })}>
                <option value="STUDY">Tự học</option>
                <option value="ASSIGNMENT">Bài tập</option>
                <option value="REVIEW">Ôn tập</option>
                <option value="QUIZ">Kiểm tra</option>
                <option value="EXAM">Lịch thi</option>
                <option value="DEADLINE">Deadline</option>
              </select>
            </div>
            <div>
              <label className="label-text">Ngày thực hiện</label>
              <input required type="date" className="input-field" value={newTask.scheduled_date} onChange={(e) => setNewTask({ ...newTask, scheduled_date: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Giờ bắt đầu</label>
              <input type="time" className="input-field" value={newTask.start_time} onChange={(e) => setNewTask({ ...newTask, start_time: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Thời lượng (phút)</label>
              <input type="number" min={5} max={480} className="input-field" value={newTask.duration_minutes} onChange={(e) => setNewTask({ ...newTask, duration_minutes: e.target.value })} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setOpen(false)} className="btn-secondary">Hủy</button>
            <button type="submit" className="btn-primary">Lưu nhiệm vụ</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
