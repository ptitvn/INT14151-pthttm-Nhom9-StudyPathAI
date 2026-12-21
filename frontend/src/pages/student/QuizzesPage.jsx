import React, { useEffect, useState } from "react";
import { CheckCircle2, ClipboardCheck, History, Play, Search, XCircle } from "lucide-react";
import { apiFetch, DIFFICULTY_LABELS, formatDateTime } from "../../services/api";
import { useToast } from "../../contexts/ToastContext";

export default function QuizzesPage() {
  const { showToast } = useToast();
  const [subjects, setSubjects] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [cfg, setCfg] = useState({ subject_id: "", difficulty: "", question_count: 5, time_limit_minutes: 15 });
  const [active, setActive] = useState(null);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [searchQ, setSearchQ] = useState("");
  const [similar, setSimilar] = useState([]);

  const load = async () => {
    const [s, a] = await Promise.all([
      apiFetch("/api/subjects?scope=shared"),
      apiFetch("/api/quizzes/attempts"),
    ]);
    setSubjects(s);
    setAttempts(a);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const start = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/quizzes/start", {
        method: "POST",
        body: {
          subject_id: cfg.subject_id ? Number(cfg.subject_id) : null,
          difficulty: cfg.difficulty || null,
          question_count: Number(cfg.question_count),
          time_limit_minutes: Number(cfg.time_limit_minutes),
        },
      });
      setActive(res);
      setAnswers({});
      setResult(null);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const submit = async () => {
    try {
      const res = await apiFetch(`/api/quizzes/${active.attempt_id}/submit`, {
        method: "POST",
        body: { answers },
      });
      setResult(res);
      setActive(null);
      showToast(`Đã nộp bài! Điểm: ${res.score}/10`, "success");
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const findSimilar = async (e) => {
    e.preventDefault();
    if (!searchQ.trim()) return;
    try {
      setSimilar(await apiFetch(`/api/questions/similar?q=${encodeURIComponent(searchQ)}&limit=4`));
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      {!active && !result && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <form onSubmit={start} className="lg:col-span-6 card p-6 space-y-4">
            <h2 className="text-lg font-extrabold flex items-center gap-2">
              <ClipboardCheck className="w-5 h-5 text-brand-600" /> Tạo bài kiểm tra nhanh
            </h2>
            <p className="text-xs text-slate-500">Đáp án đúng chỉ được trả về sau khi nộp bài (bảo mật phía Backend).</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="sm:col-span-2">
                <label className="label-text">Môn học</label>
                <select className="input-field" value={cfg.subject_id} onChange={(e) => setCfg({ ...cfg, subject_id: e.target.value })}>
                  <option value="">Tất cả môn có câu hỏi</option>
                  {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} - {s.name}</option>)}
                </select>
              </div>
              <div>
                <label className="label-text">Mức độ khó</label>
                <select className="input-field" value={cfg.difficulty} onChange={(e) => setCfg({ ...cfg, difficulty: e.target.value })}>
                  <option value="">Ngẫu nhiên</option>
                  <option value="EASY">Dễ</option>
                  <option value="MEDIUM">Trung bình</option>
                  <option value="HARD">Khó</option>
                </select>
              </div>
              <div>
                <label className="label-text">Số câu hỏi</label>
                <input type="number" min={1} max={30} className="input-field" value={cfg.question_count} onChange={(e) => setCfg({ ...cfg, question_count: e.target.value })} />
              </div>
            </div>
            <button type="submit" className="btn-primary w-full">
              <Play className="w-4 h-4" /> Bắt đầu làm bài
            </button>
          </form>

          {/* Vector Similarity Search */}
          <div className="lg:col-span-6 card p-6 space-y-4">
            <h3 className="text-base font-bold flex items-center gap-2">
              <Search className="w-4 h-4 text-emerald-600" /> Tìm câu hỏi tương tự (Vector Search)
            </h3>
            <p className="text-xs text-slate-500">
              Tìm kiếm theo độ tương đồng Cosine giữa vectơ khái niệm (hỗ trợ PostgreSQL pgvector).
            </p>
            <form onSubmit={findSimilar} className="flex gap-2">
              <input className="input-field" placeholder="VD: đạo hàm, xác suất, SQL, cung cầu..." value={searchQ} onChange={(e) => setSearchQ(e.target.value)} />
              <button type="submit" className="btn-secondary shrink-0">Tìm</button>
            </form>
            <div className="space-y-2 max-h-56 overflow-y-auto">
              {similar.map((q) => (
                <div key={q.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs">
                  <div className="flex justify-between gap-2 mb-1">
                    <span className="font-semibold text-brand-600">{q.topic_name}</span>
                    <span className="text-slate-400">Độ tương đồng: {Math.round(q.similarity * 100)}%</span>
                  </div>
                  <p>{q.content}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Active Quiz */}
      {active && (
        <div className="card p-6 space-y-6">
          <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-4">
            <div>
              <h2 className="text-lg font-extrabold">{active.title}</h2>
              <p className="text-xs text-slate-500">{active.total_count} câu hỏi · Thời gian gợi ý: {active.time_limit_minutes} phút</p>
            </div>
            <button onClick={() => setActive(null)} className="btn-secondary text-xs">Hủy bài</button>
          </div>
          <div className="space-y-5">
            {active.questions.map((q, idx) => (
              <div key={q.id} className="p-4 rounded-xl bg-slate-50/80 dark:bg-slate-800/40 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-brand-600">Câu {idx + 1} · {q.topic_name}</span>
                  <span className="badge bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700">{DIFFICULTY_LABELS[q.difficulty]}</span>
                </div>
                <p className="text-sm font-semibold">{q.content}</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {q.options.map((opt) => {
                    const picked = answers[String(q.id)] === opt.id;
                    return (
                      <button
                        type="button"
                        key={opt.id}
                        onClick={() => setAnswers((prev) => ({ ...prev, [String(q.id)]: opt.id }))}
                        className={`text-left px-4 py-2.5 rounded-xl border text-sm transition-colors ${
                          picked
                            ? "border-brand-600 bg-brand-50 text-brand-800 dark:bg-brand-900/40 dark:text-brand-200 font-semibold"
                            : "border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 hover:border-brand-300"
                        }`}
                      >
                        {opt.content}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
          <div className="flex justify-end">
            <button onClick={submit} className="btn-primary px-8">Nộp bài & Chấm điểm</button>
          </div>
        </div>
      )}

      {/* Result Review */}
      {result && (
        <div className="card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
            <div>
              <h2 className="text-xl font-extrabold">Kết quả bài kiểm tra: {result.score}/10</h2>
              <p className="text-sm text-slate-500">Trả lời đúng {result.correct_count}/{result.total_count} câu hỏi.</p>
            </div>
            <button onClick={() => setResult(null)} className="btn-primary">Làm bài mới</button>
          </div>
          {result.weak_topics.length > 0 && (
            <div className="rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 p-4 text-xs space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-bold text-amber-800 dark:text-amber-200">Chủ đề cần ôn lại:</p>
                <button
                  type="button"
                  onClick={async () => {
                    if (!confirm("Bổ sung các chủ đề yếu này thành nhiệm vụ ôn tập vào lộ trình học của bạn?")) return;
                    try {
                      const r = await apiFetch("/api/plans/from-weak-topics", {
                        method: "POST",
                        body: {
                          topics: result.weak_topics.map((w) => w.topic),
                          subject_id: cfg.subject_id ? Number(cfg.subject_id) : null,
                        },
                      });
                      showToast(`Đã bổ sung ${r.added_tasks} nhiệm vụ ôn tập vào lộ trình!`, "success");
                    } catch (err) {
                      showToast(err.message, "error");
                    }
                  }}
                  className="btn-primary py-1.5 px-3 text-xs"
                >
                  Cập nhật lộ trình từ chủ đề yếu
                </button>
              </div>
              <div className="flex flex-wrap gap-2">
                {result.weak_topics.map((wt, i) => (
                  <span key={i} className="badge bg-white dark:bg-slate-900 text-amber-700 border border-amber-200">
                    {wt.topic} ({wt.accuracy}%)
                  </span>
                ))}
              </div>
            </div>
          )}
          <div className="space-y-3">
            {result.review.map((r, i) => (
              <div key={r.id} className={`p-4 rounded-xl border text-sm space-y-1.5 ${r.is_correct ? "border-emerald-200 bg-emerald-50/40 dark:border-emerald-900 dark:bg-emerald-950/20" : "border-rose-200 bg-rose-50/40 dark:border-rose-900 dark:bg-rose-950/20"}`}>
                <p className="font-semibold flex items-start gap-2">
                  {r.is_correct ? <CheckCircle2 className="w-4 h-4 text-emerald-600 mt-0.5 shrink-0" /> : <XCircle className="w-4 h-4 text-rose-600 mt-0.5 shrink-0" />}
                  <span>Câu {i + 1}: {r.content}</span>
                </p>
                <p className="text-xs text-slate-600 dark:text-slate-300 pl-6">
                  Đáp án đúng: <strong>{r.options.find((o) => o.id === r.correct_option_id)?.content}</strong>
                </p>
                {r.explanation && <p className="text-xs text-slate-500 pl-6">Giải thích: {r.explanation}</p>}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Attempt History */}
      {attempts.length > 0 && (
        <div className="card p-5 space-y-3">
          <h3 className="text-sm font-bold flex items-center gap-2"><History className="w-4 h-4 text-brand-600" /> Lịch sử kiểm tra</h3>
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {attempts.map((a) => (
              <div key={a.id} className="py-2.5 flex items-center justify-between text-sm">
                <div>
                  <p className="font-medium">{a.title}</p>
                  <p className="text-xs text-slate-400">{formatDateTime(a.started_at)}</p>
                </div>
                <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">
                  {a.score !== null ? `${a.score}/10 (${a.correct_count}/${a.total_count})` : "Chưa nộp"}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
