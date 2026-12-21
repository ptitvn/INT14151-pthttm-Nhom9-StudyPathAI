import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  BookOpen,
  Calculator,
  Download,
  Edit3,
  Plus,
  Search,
  Trash2,
  Upload,
} from "lucide-react";
import { apiFetch, SCALE_LABELS, STATUS_LABELS } from "../../services/api";
import { EmptyState, LoadingPage, Modal } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";
import { useAuth } from "../../contexts/AuthContext";

export default function SubjectsPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [params] = useSearchParams();
  const isStudent = user?.role === "STUDENT";

  const [tab, setTab] = useState(isStudent ? "enrolled" : "catalog");
  const [enrollData, setEnrollData] = useState({ items: [], gpa: {}, term_gpa: [] });
  const [catalog, setCatalog] = useState([]);
  const [groups, setGroups] = useState([]);
  const [groupFilter, setGroupFilter] = useState("");
  const [q, setQ] = useState(params.get("q") || "");
  const [loading, setLoading] = useState(true);

  const [createOpen, setCreateOpen] = useState(false);
  const [gradeModal, setGradeModal] = useState(null);
  const [enrollModal, setEnrollModal] = useState(null);
  const [simModal, setSimModal] = useState(false);
  const [simForm, setSimForm] = useState({ current_weighted_sum: 3.5, remaining_weight: 50, target_score: 8.0 });
  const [simResult, setSimResult] = useState(null);

  const [newSub, setNewSub] = useState({
    code: "",
    name: "",
    major_group: "Tự nhập",
    credits: 3,
    term_name: "HK1 2026-2027",
    grade_scale: "SCALE_10",
    pass_score: 4,
    topicText: "",
  });

  const [enrollForm, setEnrollForm] = useState({
    term_name: "HK1 2026-2027",
    past_failures: 0,
    absences: 0,
    target_score: 8,
    attempt_number: 1,
    is_retake: false,
  });

  const [gradeDraft, setGradeDraft] = useState({});

  const load = async () => {
    setLoading(true);
    try {
      const [cats, grps] = await Promise.all([
        apiFetch(`/api/subjects?q=${encodeURIComponent(q)}&major_group=${encodeURIComponent(groupFilter)}`),
        apiFetch("/api/catalog/major-groups"),
      ]);
      setCatalog(cats);
      setGroups(grps);
      if (isStudent) {
        setEnrollData(await apiFetch("/api/enrollments"));
      }
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [groupFilter]);

  const handleCreateSubject = async (e) => {
    e.preventDefault();
    try {
      const topics = newSub.topicText
        .split("\n")
        .map((t) => t.trim())
        .filter(Boolean)
        .map((name, i) => ({ chapter: `Chương ${i + 1}`, name, order_index: i }));
      await apiFetch("/api/subjects", {
        method: "POST",
        body: {
          code: newSub.code,
          name: newSub.name,
          major_group: newSub.major_group,
          credits: Number(newSub.credits),
          term_name: newSub.term_name,
          grade_scale: newSub.grade_scale,
          pass_score: Number(newSub.pass_score),
          is_shared: user?.role === "ADMIN",
          topics,
        },
      });
      showToast("Đã thêm môn học mới!", "success");
      setCreateOpen(false);
      setNewSub({ code: "", name: "", major_group: "Tự nhập", credits: 3, term_name: "HK1 2026-2027", grade_scale: "SCALE_10", pass_score: 4, topicText: "" });
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleEnroll = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/enrollments", {
        method: "POST",
        body: {
          subject_id: enrollModal.id,
          term_name: enrollForm.term_name,
          past_failures: Number(enrollForm.past_failures),
          absences: Number(enrollForm.absences),
          target_score: Number(enrollForm.target_score),
          attempt_number: Number(enrollForm.attempt_number),
          is_retake: enrollForm.is_retake || Number(enrollForm.past_failures) > 0,
        },
      });
      showToast(`Đã thêm "${enrollModal.name}" vào danh sách đang học!`, "success");
      setEnrollModal(null);
      setTab("enrolled");
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const openGradeEditor = (enr) => {
    const draft = {};
    enr.components.forEach((c) => {
      const g = enr.grades[c.id];
      draft[c.id] = {
        score: g?.score ?? "",
        is_expected: Boolean(g?.is_expected),
      };
    });
    setGradeDraft(draft);
    setGradeModal(enr);
  };

  const saveGrades = async (e) => {
    e.preventDefault();
    try {
      const entries = gradeModal.components.map((c) => ({
        component_id: c.id,
        score: gradeDraft[c.id]?.score === "" ? null : Number(gradeDraft[c.id].score),
        is_expected: Boolean(gradeDraft[c.id]?.is_expected),
      }));
      await apiFetch(`/api/enrollments/${gradeModal.id}/grades`, {
        method: "PUT",
        body: entries,
      });
      showToast("Đã cập nhật bảng điểm!", "success");
      setGradeModal(null);
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const handleImportFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fmt = file.name.toLowerCase().endsWith(".csv") ? "csv" : "xlsx";
    try {
      const res = await apiFetch(`/api/subjects/import?fmt=${fmt}`, { method: "POST", body: file });
      showToast(`Đã import thành công ${res.created} môn học!`, "success");
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const runSim = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch(
        `/api/gpa/simulate?current_weighted_sum=${simForm.current_weighted_sum}&remaining_weight=${simForm.remaining_weight}&target_score=${simForm.target_score}`
      );
      setSimResult(res);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (loading && !catalog.length) return <LoadingPage />;

  return (
    <div className="space-y-5">
      {/* Header Toolbar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          {isStudent && (
            <button onClick={() => setTab("enrolled")} className={tab === "enrolled" ? "btn-primary" : "btn-secondary"}>
              Môn học của tôi ({enrollData.items.length})
            </button>
          )}
          <button onClick={() => setTab("catalog")} className={tab === "catalog" ? "btn-primary" : "btn-secondary"}>
            Danh mục đa ngành ({catalog.length})
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {isStudent && (
            <>
              <button onClick={() => setSimModal(true)} className="btn-secondary">
                <Calculator className="w-4 h-4" /> Mô phỏng điểm
              </button>
              <a href="/api/enrollments/export" className="btn-secondary">
                <Download className="w-4 h-4" /> Xuất CSV
              </a>
            </>
          )}
          <label className="btn-secondary cursor-pointer">
            <Upload className="w-4 h-4" /> Import Excel/CSV
            <input type="file" accept=".xlsx,.csv" className="hidden" onChange={handleImportFile} />
          </label>
          <button onClick={() => setCreateOpen(true)} className="btn-primary">
            <Plus className="w-4 h-4" /> Thêm môn mới
          </button>
        </div>
      </div>

      {/* Student Enrolled Tab */}
      {tab === "enrolled" && isStudent && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="card p-4">
              <p className="text-xs text-slate-500">GPA tích lũy (hệ 10)</p>
              <p className="text-2xl font-extrabold mt-1">{enrollData.gpa.gpa_10 ?? "—"}</p>
              <p className="text-xs text-slate-400">Tính trên {enrollData.gpa.counted_credits || 0} tín chỉ đã đủ 100% trọng số</p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500">GPA tích lũy (hệ 4)</p>
              <p className="text-2xl font-extrabold text-brand-600 mt-1">{enrollData.gpa.gpa_4 ?? "—"}</p>
              <p className="text-xs text-slate-400">Tự động chọn điểm cao nhất khi học lại</p>
            </div>
            <div className="card p-4">
              <p className="text-xs text-slate-500">Lưu ý minh bạch</p>
              <p className="text-xs text-slate-600 dark:text-slate-300 mt-1.5 leading-relaxed">
                Điểm chưa nhập <strong>không bị coi là 0</strong>. Quy tắc quy đổi có thể khác nhau giữa các trường.
              </p>
            </div>
          </div>

          {enrollData.items.length === 0 ? (
            <EmptyState
              icon={BookOpen}
              title="Bạn chưa đăng ký môn học nào"
              description="Chuyển sang tab 'Danh mục đa ngành' để chọn từ 56 môn mẫu minh họa hoặc bấm 'Thêm môn mới' để tự nhập môn học của trường bạn."
              action={<button onClick={() => setTab("catalog")} className="btn-primary">Mở danh mục môn học</button>}
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {enrollData.items.map((x) => (
                <div key={x.id} className="card p-5 space-y-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <span className="text-[11px] font-bold text-brand-600 uppercase">{x.subject_code} · {x.major_group}</span>
                      <h3 className="text-base font-bold mt-0.5">{x.subject_name}</h3>
                      <p className="text-xs text-slate-500 mt-0.5">
                        {x.credits} tín chỉ · {x.term_name} · {STATUS_LABELS[x.status] || x.status}
                      </p>
                    </div>
                    <span className="badge bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200">
                      {x.summary.letter_grade ? `${x.summary.letter_grade} (${x.summary.gpa_4})` : "Chưa đủ điểm"}
                    </span>
                  </div>

                  <div className="grid grid-cols-3 gap-2 text-xs bg-slate-50 dark:bg-slate-800/50 rounded-xl p-3">
                    <div>
                      <span className="text-slate-400 block">TB hiện tại</span>
                      <strong className="text-sm">{x.summary.current_average_10 ?? "—"}</strong>
                    </div>
                    <div>
                      <span className="text-slate-400 block">Tổng kết</span>
                      <strong className="text-sm text-brand-600">{x.summary.final_score_actual_10 ?? "—"}</strong>
                    </div>
                    <div>
                      <span className="text-slate-400 block">Chưa đạt trước</span>
                      <strong className={`text-sm ${x.past_failures > 0 ? "text-rose-600" : ""}`}>{x.past_failures} lần</strong>
                    </div>
                  </div>

                  {x.summary.needed_final_score_to_pass_10 !== null && (
                    <p className="text-xs text-slate-600 dark:text-slate-300">
                      Điểm cuối kỳ cần đạt để qua môn:{" "}
                      <strong className="text-emerald-600">{x.summary.needed_final_score_to_pass_10}/10</strong>
                    </p>
                  )}

                  <div className="flex items-center justify-end gap-2 pt-1">
                    <button onClick={() => openGradeEditor(x)} className="btn-primary py-2 text-xs">
                      <Edit3 className="w-3.5 h-3.5" /> Nhập / Sửa điểm
                    </button>
                    <button
                      onClick={async () => {
                        if (!confirm(`Xóa môn "${x.subject_name}" khỏi danh sách của bạn?`)) return;
                        await apiFetch(`/api/enrollments/${x.id}`, { method: "DELETE" });
                        showToast("Đã xóa môn học khỏi danh sách.", "success");
                        load();
                      }}
                      className="btn-secondary py-2 text-xs text-rose-600"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Catalog Tab */}
      {tab === "catalog" && (
        <div className="space-y-4">
          <div className="card p-4 flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                className="input-field pl-9"
                placeholder="Tìm theo tên môn hoặc mã môn..."
                value={q}
                onChange={(e) => setQ(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && load()}
              />
            </div>
            <select className="input-field sm:w-56" value={groupFilter} onChange={(e) => setGroupFilter(e.target.value)}>
              <option value="">Tất cả nhóm ngành</option>
              {groups.map((g) => <option key={g} value={g}>{g}</option>)}
            </select>
            <button onClick={load} className="btn-primary">Tìm kiếm</button>
          </div>
          <p className="text-xs text-slate-500">
            * Danh mục 56 môn học mẫu đa ngành chỉ mang tính minh họa, không phải chương trình đào tạo chính thức của trường cụ thể nào.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {catalog.map((s) => (
              <div key={s.id} className="card p-5 flex flex-col justify-between gap-3">
                <div>
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">{s.code}</span>
                    <span className="text-xs text-slate-400">{s.credits} TC · {SCALE_LABELS[s.grade_scale]}</span>
                  </div>
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">{s.name}</h3>
                  <p className="text-xs text-slate-500 mt-1">{s.major_group} · {s.topics.length} chủ đề</p>
                </div>
                {isStudent && (
                  <button
                    onClick={() => {
                      setEnrollForm({ term_name: "HK1 2026-2027", past_failures: 0, absences: 0, target_score: 8, attempt_number: 1, is_retake: false });
                      setEnrollModal(s);
                    }}
                    className="btn-secondary w-full py-2 text-xs"
                  >
                    <Plus className="w-3.5 h-3.5" /> Thêm vào môn đang học
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Modal: Create custom subject */}
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Thêm môn học mới (Đa ngành)">
        <form onSubmit={handleCreateSubject} className="space-y-3.5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label-text">Mã môn học</label>
              <input required className="input-field" value={newSub.code} onChange={(e) => setNewSub({ ...newSub, code: e.target.value })} placeholder="VD: LAW201" />
            </div>
            <div>
              <label className="label-text">Số tín chỉ</label>
              <input required type="number" step="0.5" min={0} max={30} className="input-field" value={newSub.credits} onChange={(e) => setNewSub({ ...newSub, credits: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="label-text">Tên môn học</label>
            <input required className="input-field" value={newSub.name} onChange={(e) => setNewSub({ ...newSub, name: e.target.value })} placeholder="Tự nhập bất kỳ môn học nào..." />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label-text">Nhóm ngành / Ngành</label>
              <input className="input-field" value={newSub.major_group} onChange={(e) => setNewSub({ ...newSub, major_group: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Thang điểm</label>
              <select className="input-field" value={newSub.grade_scale} onChange={(e) => setNewSub({ ...newSub, grade_scale: e.target.value })}>
                <option value="SCALE_10">Thang 10</option>
                <option value="SCALE_4">Thang 4</option>
                <option value="SCALE_20">Thang 20</option>
                <option value="SCALE_100">Thang 100</option>
                <option value="LETTER">Thang chữ</option>
              </select>
            </div>
          </div>
          <div>
            <label className="label-text">Danh sách chương / chủ đề (mỗi dòng một chủ đề)</label>
            <textarea rows={4} className="input-field" value={newSub.topicText} onChange={(e) => setNewSub({ ...newSub, topicText: e.target.value })} placeholder={"Tổng quan môn học\nNội dung trọng tâm chương 2\nBài tập thực hành"} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="btn-secondary">Hủy</button>
            <button type="submit" className="btn-primary">Lưu môn học</button>
          </div>
        </form>
      </Modal>

      {/* Modal: Enroll */}
      <Modal open={Boolean(enrollModal)} onClose={() => setEnrollModal(null)} title={`Đăng ký học: ${enrollModal?.name || ""}`}>
        <form onSubmit={handleEnroll} className="space-y-3.5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="label-text">Học kỳ</label>
              <input required className="input-field" value={enrollForm.term_name} onChange={(e) => setEnrollForm({ ...enrollForm, term_name: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Lần học</label>
              <input required type="number" min={1} className="input-field" value={enrollForm.attempt_number} onChange={(e) => setEnrollForm({ ...enrollForm, attempt_number: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Số lần chưa đạt trước đây (không giới hạn ≤ 3)</label>
              <input required type="number" min={0} step={1} className="input-field" value={enrollForm.past_failures} onChange={(e) => setEnrollForm({ ...enrollForm, past_failures: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Mục tiêu điểm</label>
              <input type="number" step="0.5" min={0} max={100} className="input-field" value={enrollForm.target_score} onChange={(e) => setEnrollForm({ ...enrollForm, target_score: e.target.value })} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setEnrollModal(null)} className="btn-secondary">Hủy</button>
            <button type="submit" className="btn-primary">Xác nhận thêm</button>
          </div>
        </form>
      </Modal>

      {/* Modal: Edit Grades */}
      <Modal open={Boolean(gradeModal)} onClose={() => setGradeModal(null)} title={`Nhập điểm: ${gradeModal?.subject_name || ""}`}>
        {gradeModal && (
          <form onSubmit={saveGrades} className="space-y-4">
            <p className="text-xs text-slate-500">
              Tổng trọng số hiện tại: <strong>{gradeModal.summary.total_weight}%</strong>. Để trống nếu chưa có điểm (hệ thống không coi ô trống là 0).
            </p>
            <div className="space-y-3">
              {gradeModal.components.map((c) => (
                <div key={c.id} className="grid grid-cols-12 gap-2 items-center p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                  <div className="col-span-5">
                    <p className="text-sm font-semibold">{c.name}</p>
                    <p className="text-xs text-slate-500">Trọng số {c.weight}% · Tối đa {c.max_score}</p>
                  </div>
                  <div className="col-span-4">
                    <input
                      type="number"
                      step="0.1"
                      min={0}
                      max={c.max_score}
                      placeholder="Chưa nhập"
                      className="input-field py-1.5"
                      value={gradeDraft[c.id]?.score ?? ""}
                      onChange={(e) =>
                        setGradeDraft((prev) => ({
                          ...prev,
                          [c.id]: { ...prev[c.id], score: e.target.value },
                        }))
                      }
                    />
                  </div>
                  <label className="col-span-3 flex items-center gap-1.5 text-xs text-slate-600 dark:text-slate-300">
                    <input
                      type="checkbox"
                      checked={Boolean(gradeDraft[c.id]?.is_expected)}
                      onChange={(e) =>
                        setGradeDraft((prev) => ({
                          ...prev,
                          [c.id]: { ...prev[c.id], is_expected: e.target.checked },
                        }))
                      }
                    />
                    Dự kiến
                  </label>
                </div>
              ))}
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setGradeModal(null)} className="btn-secondary">Hủy</button>
              <button type="submit" className="btn-primary">Lưu bảng điểm</button>
            </div>
          </form>
        )}
      </Modal>

      {/* Modal: Grade Simulator */}
      <Modal open={simModal} onClose={() => setSimModal(false)} title="Mô phỏng điểm cuối kỳ cần đạt">
        <form onSubmit={runSim} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="label-text">Điểm tích lũy đã có (đã nhân trọng số)</label>
              <input type="number" step="0.1" min={0} max={10} className="input-field" value={simForm.current_weighted_sum} onChange={(e) => setSimForm({ ...simForm, current_weighted_sum: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Trọng số còn lại (%)</label>
              <input type="number" step="1" min={0} max={100} className="input-field" value={simForm.remaining_weight} onChange={(e) => setSimForm({ ...simForm, remaining_weight: e.target.value })} />
            </div>
            <div>
              <label className="label-text">Điểm tổng kết mục tiêu</label>
              <input type="number" step="0.1" min={0} max={10} className="input-field" value={simForm.target_score} onChange={(e) => setSimForm({ ...simForm, target_score: e.target.value })} />
            </div>
          </div>
          <button type="submit" className="btn-primary w-full">Tính toán ngay</button>
          {simResult && (
            <div className={`p-4 rounded-xl text-sm ${simResult.reachable ? "bg-emerald-50 text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-200" : "bg-rose-50 text-rose-800 dark:bg-rose-950/50 dark:text-rose-200"}`}>
              <p className="font-bold">
                Điểm cần đạt ở phần còn lại: {simResult.required_score_10 ?? "—"}/10
              </p>
              <p className="text-xs mt-1">
                {simResult.already_achieved
                  ? "Bạn đã vượt mục tiêu dựa trên điểm hiện tại."
                  : simResult.reachable
                    ? "Mục tiêu hoàn toàn khả thi với trọng số còn lại."
                    : "Mục tiêu vượt thang 10. Hãy cân nhắc điều chỉnh mục tiêu thực tế hơn."}
              </p>
            </div>
          )}
        </form>
      </Modal>
    </div>
  );
}
