import React, { useEffect, useState } from "react";
import { Plus, Trash2, Upload } from "lucide-react";
import { apiFetch, DIFFICULTY_LABELS } from "../../services/api";
import { LoadingPage, Modal } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

export default function QuestionBankPage() {
  const { showToast } = useToast();
  const [questions, setQuestions] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);

  const [form, setForm] = useState({
    subject_id: "",
    chapter: "Chương 1",
    topic_name: "",
    content: "",
    explanation: "",
    difficulty: "MEDIUM",
    opts: ["", "", "", ""],
    correctIdx: 0,
  });

  const load = async () => {
    setLoading(true);
    try {
      const [q, s] = await Promise.all([apiFetch("/api/questions"), apiFetch("/api/subjects?scope=shared")]);
      setQuestions(q);
      setSubjects(s);
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const create = async (e) => {
    e.preventDefault();
    try {
      const options = form.opts
        .map((c, idx) => ({ content: c.trim(), is_correct: idx === Number(form.correctIdx) }))
        .filter((o) => o.content);
      await apiFetch("/api/questions", {
        method: "POST",
        body: {
          subject_id: form.subject_id ? Number(form.subject_id) : null,
          chapter: form.chapter,
          topic_name: form.topic_name || "Tổng hợp",
          content: form.content,
          explanation: form.explanation,
          difficulty: form.difficulty,
          options,
        },
      });
      showToast("Đã thêm câu hỏi mới vào ngân hàng!", "success");
      setOpen(false);
      setForm({ ...form, content: "", explanation: "", opts: ["", "", "", ""] });
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const importFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fmt = file.name.toLowerCase().endsWith(".csv") ? "csv" : "xlsx";
    try {
      const res = await apiFetch(`/api/questions/import?fmt=${fmt}`, { method: "POST", body: file });
      showToast(`Đã import ${res.created} câu hỏi!`, "success");
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (loading) return <LoadingPage />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-extrabold">Ngân hàng câu hỏi ({questions.length})</h2>
          <p className="text-xs text-slate-500">Hỗ trợ CRUD và import câu hỏi từ Excel/CSV (UTF-8).</p>
        </div>
        <div className="flex gap-2">
          <label className="btn-secondary cursor-pointer">
            <Upload className="w-4 h-4" /> Import Excel/CSV
            <input type="file" accept=".xlsx,.csv" className="hidden" onChange={importFile} />
          </label>
          <button onClick={() => setOpen(true)} className="btn-primary"><Plus className="w-4 h-4" /> Thêm câu hỏi</button>
        </div>
      </div>

      <div className="space-y-3">
        {questions.map((q) => (
          <div key={q.id} className="card p-4 space-y-2">
            <div className="flex items-start justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">{q.topic_name}</span>
                <span className="badge bg-slate-100 dark:bg-slate-800">{DIFFICULTY_LABELS[q.difficulty]}</span>
                <span className="text-slate-400">{q.chapter}</span>
              </div>
              <button
                onClick={async () => {
                  await apiFetch(`/api/questions/${q.id}`, { method: "DELETE" });
                  load();
                }}
                className="p-1 text-rose-500 hover:bg-rose-50 rounded-lg"
                aria-label="Xóa câu hỏi"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
            <p className="text-sm font-semibold">{q.content}</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-xs">
              {q.options.map((o) => (
                <div key={o.id} className={`px-3 py-1.5 rounded-lg border ${o.is_correct ? "border-emerald-300 bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200 font-semibold" : "border-slate-100 dark:border-slate-800 text-slate-600 dark:text-slate-300"}`}>
                  {o.content}
                </div>
              ))}
            </div>
            {q.explanation && <p className="text-xs text-slate-500">Giải thích: {q.explanation}</p>}
          </div>
        ))}
      </div>

      <Modal open={open} onClose={() => setOpen(false)} title="Thêm câu hỏi trắc nghiệm" maxWidth="max-w-xl">
        <form onSubmit={create} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label-text">Môn học</label>
              <select className="input-field" value={form.subject_id} onChange={(e) => setForm({ ...form, subject_id: e.target.value })}>
                <option value="">Chung</option>
                {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} - {s.name}</option>)}
              </select>
            </div>
            <div>
              <label className="label-text">Độ khó</label>
              <select className="input-field" value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}>
                <option value="EASY">Dễ</option>
                <option value="MEDIUM">Trung bình</option>
                <option value="HARD">Khó</option>
              </select>
            </div>
            <div><label className="label-text">Chương</label><input className="input-field" value={form.chapter} onChange={(e) => setForm({ ...form, chapter: e.target.value })} /></div>
            <div><label className="label-text">Chủ đề</label><input required className="input-field" value={form.topic_name} onChange={(e) => setForm({ ...form, topic_name: e.target.value })} /></div>
          </div>
          <div><label className="label-text">Nội dung câu hỏi</label><textarea required rows={2} className="input-field" value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} /></div>
          <div className="space-y-2">
            <label className="label-text">Đáp án (chọn nút tròn trước đáp án đúng)</label>
            {form.opts.map((v, i) => (
              <div key={i} className="flex items-center gap-2">
                <input type="radio" name="correct" checked={form.correctIdx === i} onChange={() => setForm({ ...form, correctIdx: i })} />
                <input required={i < 2} className="input-field py-2" placeholder={`Đáp án ${String.fromCharCode(65 + i)}`} value={v} onChange={(e) => {
                  const next = [...form.opts];
                  next[i] = e.target.value;
                  setForm({ ...form, opts: next });
                }} />
              </div>
            ))}
          </div>
          <div><label className="label-text">Giải thích đáp án</label><textarea rows={2} className="input-field" value={form.explanation} onChange={(e) => setForm({ ...form, explanation: e.target.value })} /></div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setOpen(false)} className="btn-secondary">Hủy</button>
            <button type="submit" className="btn-primary">Lưu câu hỏi</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
