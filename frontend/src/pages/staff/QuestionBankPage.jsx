import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Archive,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  Copy,
  Download,
  Eye,
  FileSpreadsheet,
  LayoutGrid,
  List,
  Pencil,
  Plus,
  RotateCcw,
  Search,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import { apiFetch, DIFFICULTY_LABELS, formatDateTime } from "../../services/api";
import { EmptyState, LoadingPage, Modal } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

const STATUS_LABELS = {
  PUBLISHED: "Đã xuất bản",
  DRAFT: "Bản nháp",
  ARCHIVED: "Lưu trữ",
};

const STATUS_BADGE = {
  PUBLISHED: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300",
  DRAFT: "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300",
  ARCHIVED: "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400",
};

const EMPTY_FORM = {
  id: null,
  subject_id: "",
  chapter: "Chương 1",
  topic_name: "",
  content: "",
  explanation: "",
  difficulty: "MEDIUM",
  status: "PUBLISHED",
  opts: ["", "", "", ""],
  correctIdx: 0,
};

export default function QuestionBankPage() {
  const { showToast } = useToast();
  const [data, setData] = useState({ items: [], total: 0, page: 1, page_size: 20, total_pages: 1, stats: {} });
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters & view
  const [q, setQ] = useState("");
  const [subjectId, setSubjectId] = useState("");
  const [topic, setTopic] = useState("");
  const [chapter, setChapter] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [status, setStatus] = useState("");
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [viewMode, setViewMode] = useState("list"); // list | table
  const [selectedIds, setSelectedIds] = useState([]);

  // Modals
  const [editorOpen, setEditorOpen] = useState(false);
  const [detailItem, setDetailItem] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);

  // Similar question detection (debounced 500ms)
  const [similar, setSimilar] = useState([]);
  const [simLoading, setSimLoading] = useState(false);
  const debounceRef = useRef(null);

  const load = async (targetPage = page) => {
    setLoading(true);
    try {
      const qs = new URLSearchParams({
        paginated: "true",
        page: String(targetPage),
        page_size: String(pageSize),
        sort,
      });
      if (q.trim()) qs.set("q", q.trim());
      if (subjectId) qs.set("subject_id", subjectId);
      if (topic.trim()) qs.set("topic", topic.trim());
      if (chapter.trim()) qs.set("chapter", chapter.trim());
      if (difficulty) qs.set("difficulty", difficulty);
      if (status) qs.set("status", status);

      const res = await apiFetch(`/api/questions?${qs.toString()}`);
      setData(res);
      setSelectedIds([]);
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    apiFetch("/api/subjects?scope=shared").then(setSubjects).catch(() => {});
  }, []);

  useEffect(() => {
    load(page);
  }, [page, pageSize, subjectId, difficulty, status, sort]);

  // Debounced similarity search when editing/creating content
  useEffect(() => {
    if (!editorOpen) {
      setSimilar([]);
      return;
    }
    clearTimeout(debounceRef.current);
    const text = form.content.trim();
    if (text.length < 8) {
      setSimilar([]);
      return;
    }
    debounceRef.current = setTimeout(async () => {
      setSimLoading(true);
      try {
        const params = new URLSearchParams({ q: text, difficulty: form.difficulty, limit: "5" });
        if (form.id) params.set("exclude_id", String(form.id));
        const res = await apiFetch(`/api/questions/similar?${params.toString()}`);
        setSimilar(res);
      } catch {
        setSimilar([]);
      } finally {
        setSimLoading(false);
      }
    }, 500);
    return () => clearTimeout(debounceRef.current);
  }, [form.content, form.difficulty, form.id, editorOpen]);

  const openCreate = () => {
    setForm(EMPTY_FORM);
    setSimilar([]);
    setEditorOpen(true);
  };

  const openEdit = (item) => {
    const opts = item.options.map((o) => o.content);
    while (opts.length < 2) opts.push("");
    const rightIdx = Math.max(0, item.options.findIndex((o) => o.is_correct));
    setForm({
      id: item.id,
      subject_id: item.subject_id ? String(item.subject_id) : "",
      chapter: item.chapter || "Chương 1",
      topic_name: item.topic_name || "",
      content: item.content || "",
      explanation: item.explanation || "",
      difficulty: item.difficulty || "MEDIUM",
      status: item.status || "PUBLISHED",
      opts,
      correctIdx: rightIdx,
    });
    setSimilar([]);
    setEditorOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    const cleaned = form.opts.map((s) => s.trim());
    if (cleaned.some((s) => !s)) {
      showToast("Không được để trống nội dung đáp án.", "error");
      return;
    }
    const lower = cleaned.map((s) => s.toLowerCase());
    if (new Set(lower).size !== lower.length) {
      showToast("Các đáp án không được trùng nhau.", "error");
      return;
    }

    setSaving(true);
    try {
      const body = {
        subject_id: form.subject_id ? Number(form.subject_id) : null,
        chapter: form.chapter.trim() || "Chương 1",
        topic_name: form.topic_name.trim() || "Tổng hợp",
        content: form.content.trim(),
        explanation: form.explanation.trim(),
        difficulty: form.difficulty,
        status: form.status,
        options: cleaned.map((content, idx) => ({ content, is_correct: idx === Number(form.correctIdx) })),
      };
      if (form.id) {
        await apiFetch(`/api/questions/${form.id}`, { method: "PUT", body });
        showToast("Đã lưu thay đổi câu hỏi thành công!", "success");
      } else {
        await apiFetch("/api/questions", { method: "POST", body });
        showToast("Đã thêm câu hỏi mới vào ngân hàng!", "success");
      }
      setEditorOpen(false);
      load(page);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleDuplicate = async (item) => {
    try {
      await apiFetch(`/api/questions/${item.id}/duplicate`, { method: "POST" });
      showToast("Đã tạo bản sao câu hỏi (trạng thái Bản nháp).", "success");
      load(1);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleDelete = async (item) => {
    if (!confirm(`Bạn có chắc muốn xóa câu hỏi #${item.id}?`)) return;
    try {
      await apiFetch(`/api/questions/${item.id}`, { method: "DELETE" });
      showToast("Đã xóa câu hỏi.", "success");
      load(page);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleBulk = async (action) => {
    if (!selectedIds.length) return;
    const label = { PUBLISH: "xuất bản", ARCHIVE: "lưu trữ", DELETE: "xóa vĩnh viễn" }[action] || action;
    if (!confirm(`Xác nhận ${label} ${selectedIds.length} câu hỏi đã chọn?`)) return;
    try {
      const res = await apiFetch("/api/questions/bulk-action", {
        method: "POST",
        body: { ids: selectedIds, action },
      });
      showToast(`Đã cập nhật ${res.affected} câu hỏi.`, "success");
      load(page);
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
      showToast(`Đã nhập thành công ${res.created} câu hỏi!`, "success");
      load(1);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const resetFilters = () => {
    setQ("");
    setSubjectId("");
    setTopic("");
    setChapter("");
    setDifficulty("");
    setStatus("");
    setSort("newest");
    setPage(1);
    setTimeout(() => load(1), 0);
  };

  const toggleSelect = (id) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const toggleAllOnPage = () => {
    const pageIds = data.items.map((x) => x.id);
    if (pageIds.every((id) => selectedIds.includes(id))) {
      setSelectedIds((prev) => prev.filter((id) => !pageIds.includes(id)));
    } else {
      setSelectedIds((prev) => Array.from(new Set([...prev, ...pageIds])));
    }
  };

  const st = data.stats || {};

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-extrabold">Ngân hàng câu hỏi</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Quản lý, chỉnh sửa và tổ chức câu hỏi theo môn học, chủ đề và độ khó.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <a href="/api/questions/template" className="btn-secondary py-2 text-xs">
            <FileSpreadsheet className="w-3.5 h-3.5" /> File mẫu
          </a>
          <a href="/api/questions/export" className="btn-secondary py-2 text-xs">
            <Download className="w-3.5 h-3.5" /> Xuất CSV
          </a>
          <label className="btn-secondary py-2 text-xs cursor-pointer">
            <Upload className="w-3.5 h-3.5" /> Nhập Excel/CSV
            <input type="file" accept=".xlsx,.csv" className="hidden" onChange={importFile} />
          </label>
          <button onClick={openCreate} className="btn-primary py-2 text-xs">
            <Plus className="w-4 h-4" /> Thêm câu hỏi
          </button>
        </div>
      </div>

      {/* 6 Summary Cards from DB */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: "Tổng câu hỏi", val: st.total ?? 0, tone: "text-brand-600" },
          { label: "Số môn học", val: st.subjects_count ?? 0, tone: "text-teal-600" },
          { label: "Mức Dễ", val: st.easy ?? 0, tone: "text-emerald-600" },
          { label: "Trung bình", val: st.medium ?? 0, tone: "text-amber-600" },
          { label: "Mức Khó", val: st.hard ?? 0, tone: "text-rose-600" },
          { label: "Chưa xuất bản", val: st.unpublished ?? 0, tone: "text-slate-600 dark:text-slate-300" },
        ].map((c) => (
          <div key={c.label} className="card p-3.5">
            <p className="text-[11px] font-semibold text-slate-500">{c.label}</p>
            <p className={`text-xl font-extrabold mt-1 ${c.tone}`}>{c.val}</p>
          </div>
        ))}
      </div>

      {/* Filter Toolbar */}
      <div className="card p-4 space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-2.5">
          <div className="lg:col-span-2 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              className="input-field pl-9 py-2 text-xs"
              placeholder="Tìm theo nội dung câu hỏi..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && (setPage(1), load(1))}
            />
          </div>
          <select className="input-field py-2 text-xs" value={subjectId} onChange={(e) => (setSubjectId(e.target.value), setPage(1))}>
            <option value="">Tất cả môn học</option>
            {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} - {s.name}</option>)}
          </select>
          <select className="input-field py-2 text-xs" value={difficulty} onChange={(e) => (setDifficulty(e.target.value), setPage(1))}>
            <option value="">Tất cả độ khó</option>
            <option value="EASY">Dễ</option>
            <option value="MEDIUM">Trung bình</option>
            <option value="HARD">Khó</option>
          </select>
          <select className="input-field py-2 text-xs" value={status} onChange={(e) => (setStatus(e.target.value), setPage(1))}>
            <option value="">Tất cả trạng thái</option>
            <option value="PUBLISHED">Đã xuất bản</option>
            <option value="DRAFT">Bản nháp</option>
            <option value="ARCHIVED">Lưu trữ</option>
          </select>
          <select className="input-field py-2 text-xs" value={sort} onChange={(e) => (setSort(e.target.value), setPage(1))}>
            <option value="newest">Mới nhất</option>
            <option value="oldest">Cũ nhất</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-1 border-t border-slate-100 dark:border-slate-800">
          <div className="flex flex-wrap items-center gap-2">
            <input
              className="input-field py-1.5 text-xs w-40"
              placeholder="Lọc chủ đề..."
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
            />
            <input
              className="input-field py-1.5 text-xs w-32"
              placeholder="Lọc chương..."
              value={chapter}
              onChange={(e) => setChapter(e.target.value)}
            />
            <button onClick={() => (setPage(1), load(1))} className="btn-primary py-1.5 px-3 text-xs">Lọc</button>
            <button onClick={resetFilters} className="btn-secondary py-1.5 px-3 text-xs">
              <RotateCcw className="w-3.5 h-3.5" /> Đặt lại
            </button>
          </div>
          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-xl border border-slate-200 dark:border-slate-700 p-0.5">
              <button
                onClick={() => setViewMode("list")}
                title="Chế độ danh sách"
                className={`p-1.5 rounded-lg ${viewMode === "list" ? "bg-brand-600 text-white" : "text-slate-500"}`}
              >
                <List className="w-3.5 h-3.5" />
              </button>
              <button
                onClick={() => setViewMode("table")}
                title="Chế độ bảng"
                className={`p-1.5 rounded-lg ${viewMode === "table" ? "bg-brand-600 text-white" : "text-slate-500"}`}
              >
                <LayoutGrid className="w-3.5 h-3.5" />
              </button>
            </div>
            <select
              className="input-field py-1.5 text-xs w-28"
              value={pageSize}
              onChange={(e) => (setPageSize(Number(e.target.value)), setPage(1))}
            >
              {[10, 20, 50, 100].map((n) => <option key={n} value={n}>{n} / trang</option>)}
            </select>
          </div>
        </div>

        {/* Bulk Action Bar */}
        {selectedIds.length > 0 && (
          <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 rounded-xl bg-brand-50 dark:bg-brand-950/50 border border-brand-200 dark:border-brand-800 text-xs">
            <span className="font-semibold text-brand-700 dark:text-brand-300 flex items-center gap-1.5">
              <CheckSquare className="w-4 h-4" /> Đã chọn {selectedIds.length} câu hỏi
            </span>
            <div className="flex flex-wrap gap-1.5">
              <button onClick={() => handleBulk("PUBLISH")} className="btn-secondary py-1 px-2.5 text-xs">Xuất bản</button>
              <button onClick={() => handleBulk("ARCHIVE")} className="btn-secondary py-1 px-2.5 text-xs">
                <Archive className="w-3.5 h-3.5" /> Lưu trữ
              </button>
              <button onClick={() => handleBulk("DELETE")} className="btn-danger py-1 px-2.5 text-xs">
                <Trash2 className="w-3.5 h-3.5" /> Xóa đã chọn
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Content */}
      {loading ? (
        <LoadingPage />
      ) : data.items.length === 0 ? (
        <EmptyState
          title="Không tìm thấy câu hỏi phù hợp"
          description="Thử thay đổi bộ lọc hoặc bấm Thêm câu hỏi để bổ sung vào ngân hàng."
          action={<button onClick={openCreate} className="btn-primary">Thêm câu hỏi mới</button>}
        />
      ) : viewMode === "table" ? (
        <div className="card overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-100 dark:border-slate-800">
                <th className="p-3 w-8">
                  <input type="checkbox" checked={data.items.every((x) => selectedIds.includes(x.id))} onChange={toggleAllOnPage} />
                </th>
                <th className="p-3">Câu hỏi</th>
                <th className="p-3">Môn / Chủ đề</th>
                <th className="p-3">Độ khó</th>
                <th className="p-3">Trạng thái</th>
                <th className="p-3 text-right">Thao tác</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {data.items.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                  <td className="p-3">
                    <input type="checkbox" checked={selectedIds.includes(item.id)} onChange={() => toggleSelect(item.id)} />
                  </td>
                  <td className="p-3 max-w-md font-medium text-slate-800 dark:text-slate-100">
                    <p className="line-clamp-2">{item.content}</p>
                  </td>
                  <td className="p-3 whitespace-nowrap">
                    <span className="font-semibold text-brand-600">{item.subject_code || "Chung"}</span>
                    <span className="block text-slate-400">{item.topic_name}</span>
                  </td>
                  <td className="p-3"><span className="badge bg-slate-100 dark:bg-slate-800">{DIFFICULTY_LABELS[item.difficulty]}</span></td>
                  <td className="p-3"><span className={`badge ${STATUS_BADGE[item.status]}`}>{STATUS_LABELS[item.status]}</span></td>
                  <td className="p-3 text-right whitespace-nowrap">
                    <div className="inline-flex items-center gap-1">
                      <button onClick={() => setDetailItem(item)} title="Xem chi tiết" aria-label="Xem chi tiết" className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"><Eye className="w-4 h-4" /></button>
                      <button onClick={() => openEdit(item)} title="Chỉnh sửa câu hỏi" aria-label="Chỉnh sửa câu hỏi" className="p-1.5 rounded-lg text-brand-600 hover:bg-brand-50 dark:hover:bg-brand-950/40"><Pencil className="w-4 h-4" /></button>
                      <button onClick={() => handleDuplicate(item)} title="Sao chép câu hỏi" aria-label="Sao chép câu hỏi" className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"><Copy className="w-4 h-4" /></button>
                      <button onClick={() => handleDelete(item)} title="Xóa câu hỏi" aria-label="Xóa câu hỏi" className="p-1.5 rounded-lg text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40"><Trash2 className="w-4 h-4" /></button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="space-y-3">
          {data.items.map((item) => (
            <div key={item.id} className="card p-4 space-y-2.5">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-2.5 flex-wrap text-xs">
                  <input type="checkbox" checked={selectedIds.includes(item.id)} onChange={() => toggleSelect(item.id)} className="accent-brand-600" />
                  <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">
                    {item.subject_code ? `${item.subject_code} · ` : ""}{item.topic_name}
                  </span>
                  <span className="badge bg-slate-100 dark:bg-slate-800">{DIFFICULTY_LABELS[item.difficulty]}</span>
                  <span className={`badge ${STATUS_BADGE[item.status]}`}>{STATUS_LABELS[item.status]}</span>
                  <span className="text-slate-400">{item.chapter} · v{item.version || 1}</span>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <button onClick={() => setDetailItem(item)} title="Xem chi tiết" aria-label="Xem chi tiết" className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800">
                    <Eye className="w-4 h-4" />
                  </button>
                  <button onClick={() => openEdit(item)} title="Chỉnh sửa câu hỏi" aria-label="Chỉnh sửa câu hỏi" className="p-1.5 rounded-lg text-brand-600 hover:bg-brand-50 dark:hover:bg-brand-950/40">
                    <Pencil className="w-4 h-4" />
                  </button>
                  <button onClick={() => handleDuplicate(item)} title="Sao chép câu hỏi" aria-label="Sao chép câu hỏi" className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800">
                    <Copy className="w-4 h-4" />
                  </button>
                  <button onClick={() => handleDelete(item)} title="Xóa câu hỏi" aria-label="Xóa câu hỏi" className="p-1.5 rounded-lg text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
              <p className="text-sm font-semibold text-slate-900 dark:text-white">{item.content}</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-xs">
                {item.options.map((o) => (
                  <div
                    key={o.id}
                    className={`px-3 py-1.5 rounded-lg border ${
                      o.is_correct
                        ? "border-emerald-300 bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200 font-semibold"
                        : "border-slate-100 dark:border-slate-800 text-slate-600 dark:text-slate-300"
                    }`}
                  >
                    {o.content}
                  </div>
                ))}
              </div>
              {item.explanation && <p className="text-xs text-slate-500">Giải thích: {item.explanation}</p>}
            </div>
          ))}
        </div>
      )}

      {/* Server Pagination */}
      {data.total > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
          <span>
            Hiển thị {(data.page - 1) * data.page_size + 1}–{Math.min(data.page * data.page_size, data.total)} / {data.total} câu hỏi
          </span>
          <div className="flex items-center gap-1.5">
            <button disabled={page <= 1} onClick={() => setPage(page - 1)} className="btn-secondary py-1.5 px-2.5 text-xs">
              <ChevronLeft className="w-4 h-4" /> Trước
            </button>
            <span className="px-2 font-semibold">Trang {data.page} / {data.total_pages}</span>
            <button disabled={page >= data.total_pages} onClick={() => setPage(page + 1)} className="btn-secondary py-1.5 px-2.5 text-xs">
              Sau <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Create / Edit Modal with Debounced Similarity Detection */}
      <Modal
        open={editorOpen}
        onClose={() => setEditorOpen(false)}
        title={form.id ? `Chỉnh sửa câu hỏi #${form.id}` : "Thêm câu hỏi trắc nghiệm mới"}
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSave} className="space-y-3.5">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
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
            <div>
              <label className="label-text">Trạng thái</label>
              <select className="input-field" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                <option value="PUBLISHED">Xuất bản</option>
                <option value="DRAFT">Lưu nháp</option>
                <option value="ARCHIVED">Lưu trữ</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div><label className="label-text">Chương</label><input className="input-field" value={form.chapter} onChange={(e) => setForm({ ...form, chapter: e.target.value })} /></div>
            <div><label className="label-text">Chủ đề</label><input required className="input-field" value={form.topic_name} onChange={(e) => setForm({ ...form, topic_name: e.target.value })} placeholder="VD: Đạo hàm & vi phân" /></div>
          </div>

          <div>
            <label className="label-text">Nội dung câu hỏi</label>
            <textarea
              required
              rows={2}
              className="input-field"
              value={form.content}
              onChange={(e) => setForm({ ...form, content: e.target.value })}
              placeholder="Nhập câu hỏi (hệ thống sẽ tự kiểm tra câu hỏi tương tự)..."
            />
          </div>

          {/* Similar Question Detection Panel */}
          {(simLoading || similar.length > 0) && (
            <div className="rounded-xl border border-amber-200 dark:border-amber-800 bg-amber-50/70 dark:bg-amber-950/30 p-3 space-y-2 text-xs">
              <div className="flex items-center justify-between font-bold text-amber-800 dark:text-amber-200">
                <span className="flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5" />
                  {simLoading ? "Đang kiểm tra câu hỏi tương tự..." : `Tìm thấy ${similar.length} câu hỏi tương tự (Cosine Similarity)`}
                </span>
                {similar.some((s) => s.is_potential_duplicate) && (
                  <span className="badge bg-rose-100 text-rose-700">
                    <AlertTriangle className="w-3 h-3" /> Có khả năng trùng lặp
                  </span>
                )}
              </div>
              {similar.map((s) => (
                <div key={s.id} className="p-2 rounded-lg bg-white/90 dark:bg-slate-900 border border-amber-100 dark:border-slate-800 flex items-start justify-between gap-2">
                  <p className="text-slate-700 dark:text-slate-200 line-clamp-2">#{s.id}: {s.content}</p>
                  <span className="font-bold text-amber-700 shrink-0">{Math.round(s.similarity * 100)}%</span>
                </div>
              ))}
            </div>
          )}

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="label-text mb-0">Danh sách đáp án (chọn 1 đáp án đúng)</label>
              {form.opts.length < 6 && (
                <button
                  type="button"
                  onClick={() => setForm({ ...form, opts: [...form.opts, ""] })}
                  className="text-xs font-semibold text-brand-600 hover:underline"
                >
                  + Thêm đáp án
                </button>
              )}
            </div>
            {form.opts.map((v, i) => (
              <div key={i} className="flex items-center gap-2">
                <input
                  type="radio"
                  name="correctOpt"
                  checked={Number(form.correctIdx) === i}
                  onChange={() => setForm({ ...form, correctIdx: i })}
                  className="accent-brand-600"
                />
                <input
                  required
                  className="input-field py-2"
                  placeholder={`Đáp án ${String.fromCharCode(65 + i)}`}
                  value={v}
                  onChange={(e) => {
                    const next = [...form.opts];
                    next[i] = e.target.value;
                    setForm({ ...form, opts: next });
                  }}
                />
                {form.opts.length > 2 && (
                  <button
                    type="button"
                    onClick={() => {
                      const next = form.opts.filter((_, idx) => idx !== i);
                      setForm({ ...form, opts: next, correctIdx: Math.min(form.correctIdx, next.length - 1) });
                    }}
                    className="p-1.5 text-rose-500 hover:bg-rose-50 rounded-lg"
                    title="Xóa đáp án"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            ))}
          </div>

          <div>
            <label className="label-text">Giải thích đáp án</label>
            <textarea rows={2} className="input-field" value={form.explanation} onChange={(e) => setForm({ ...form, explanation: e.target.value })} />
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
            <button type="button" onClick={() => setEditorOpen(false)} className="btn-secondary">Hủy</button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? "Đang lưu..." : form.id ? "Lưu thay đổi" : "Tạo câu hỏi"}
            </button>
          </div>
        </form>
      </Modal>

      {/* View Detail Modal */}
      <Modal open={Boolean(detailItem)} onClose={() => setDetailItem(null)} title={`Chi tiết câu hỏi #${detailItem?.id || ""}`}>
        {detailItem && (
          <div className="space-y-3 text-sm">
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="badge bg-brand-50 text-brand-700">{detailItem.subject_name}</span>
              <span className="badge bg-slate-100 dark:bg-slate-800">{detailItem.chapter} · {detailItem.topic_name}</span>
              <span className="badge bg-slate-100 dark:bg-slate-800">{DIFFICULTY_LABELS[detailItem.difficulty]}</span>
              <span className={`badge ${STATUS_BADGE[detailItem.status]}`}>{STATUS_LABELS[detailItem.status]}</span>
            </div>
            <p className="font-bold text-base">{detailItem.content}</p>
            <div className="space-y-1.5">
              {detailItem.options.map((o, idx) => (
                <div key={o.id} className={`p-2.5 rounded-xl border text-xs ${o.is_correct ? "border-emerald-300 bg-emerald-50 text-emerald-800 font-semibold" : "border-slate-100 dark:border-slate-800"}`}>
                  <strong>{String.fromCharCode(65 + idx)}.</strong> {o.content}
                </div>
              ))}
            </div>
            {detailItem.explanation && (
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs">
                <strong>Giải thích:</strong> {detailItem.explanation}
              </div>
            )}
            <p className="text-[11px] text-slate-400">
              Phiên bản v{detailItem.version || 1} · Cập nhật: {formatDateTime(detailItem.updated_at)}
            </p>
            <div className="flex justify-end gap-2 pt-2">
              <button onClick={() => setDetailItem(null)} className="btn-secondary">Đóng</button>
              <button onClick={() => { const it = detailItem; setDetailItem(null); openEdit(it); }} className="btn-primary">
                <Pencil className="w-3.5 h-3.5" /> Chỉnh sửa
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
