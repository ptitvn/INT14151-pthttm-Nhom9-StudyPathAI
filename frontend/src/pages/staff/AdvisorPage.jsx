import React, { useEffect, useState } from "react";
import { AlertTriangle, ClipboardList, MessageSquare, Plus, Users } from "lucide-react";
import { apiFetch, formatDate, formatDateTime } from "../../services/api";
import { EmptyState, LoadingPage, Modal, RiskBadge } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

const PLAN_STATUS_LABELS = {
  PENDING: "Chờ xử lý",
  IN_PROGRESS: "Đang hỗ trợ",
  MONITORING: "Đang theo dõi",
  COMPLETED: "Đã hoàn thành",
  CANCELLED: "Đã hủy",
};

const PLAN_STATUS_CLS = {
  PENDING: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  IN_PROGRESS: "bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300",
  MONITORING: "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300",
  COMPLETED: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300",
  CANCELLED: "bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300",
};

export default function AdvisorPage() {
  const { showToast } = useToast();
  const [tab, setTab] = useState("students"); // students | plans
  const [students, setStudents] = useState([]);
  const [plans, setPlans] = useState([]);
  const [riskOnly, setRiskOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [detail, setDetail] = useState(null);
  const [note, setNote] = useState("");
  const [suggested, setSuggested] = useState("");

  const [planModal, setPlanModal] = useState(false);
  const [planForm, setPlanForm] = useState({
    student_id: "",
    title: "",
    goal: "",
    action_steps: "",
    priority: "HIGH",
    next_review_date: "",
  });

  const load = async (rf = riskOnly) => {
    setLoading(true);
    try {
      const [s, p] = await Promise.all([
        apiFetch(`/api/advisor/students?risk_only=${rf}`),
        apiFetch("/api/advisor/support-plans"),
      ]);
      setStudents(s);
      setPlans(p);
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(riskOnly);
  }, [riskOnly]);

  const openStudent = async (sid) => {
    try {
      const d = await apiFetch(`/api/advisor/students/${sid}`);
      setDetail(d);
      setNote("");
      setSuggested("");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const submitFeedback = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/advisor/feedback", {
        method: "POST",
        body: {
          student_id: detail.student.id,
          assessment_id: detail.assessments[0]?.id || null,
          content: note,
          suggested_action: suggested,
        },
      });
      showToast("Đã gửi nhận xét tư vấn cho sinh viên!", "success");
      setDetail(null);
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const createSupportPlan = async (e) => {
    e.preventDefault();
    try {
      await apiFetch("/api/advisor/support-plans", {
        method: "POST",
        body: {
          ...planForm,
          student_id: Number(planForm.student_id),
          next_review_date: planForm.next_review_date || null,
        },
      });
      showToast("Đã tạo kế hoạch hỗ trợ học tập!", "success");
      setPlanModal(false);
      setPlanForm({ student_id: "", title: "", goal: "", action_steps: "", priority: "HIGH", next_review_date: "" });
      setTab("plans");
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const updatePlanStatus = async (planId, status) => {
    try {
      await apiFetch(`/api/advisor/support-plans/${planId}`, { method: "PUT", body: { status } });
      showToast(`Đã cập nhật trạng thái: ${PLAN_STATUS_LABELS[status]}`, "success");
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (loading) return <LoadingPage />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <button onClick={() => setTab("students")} className={tab === "students" ? "btn-primary" : "btn-secondary"}>
            <Users className="w-4 h-4" /> Sinh viên phụ trách ({students.length})
          </button>
          <button onClick={() => setTab("plans")} className={tab === "plans" ? "btn-primary" : "btn-secondary"}>
            <ClipboardList className="w-4 h-4" /> Kế hoạch hỗ trợ ({plans.length})
          </button>
        </div>
        <div className="flex flex-wrap gap-2">
          {tab === "students" && (
            <button onClick={() => setRiskOnly(!riskOnly)} className={riskOnly ? "btn-danger" : "btn-secondary"}>
              <AlertTriangle className="w-4 h-4" />
              {riskOnly ? "Đang lọc: Cần hỗ trợ" : "Lọc sinh viên có nguy cơ"}
            </button>
          )}
          <button onClick={() => setPlanModal(true)} className="btn-primary">
            <Plus className="w-4 h-4" /> Tạo kế hoạch hỗ trợ
          </button>
        </div>
      </div>

      {tab === "students" && (
        students.length === 0 ? (
          <EmptyState icon={Users} title="Không có sinh viên phù hợp" description="Chỉ hiển thị những sinh viên đã được phân công cho bạn." />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {students.map((s) => (
              <div key={s.student_id} className="card card-hover p-5 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-bold text-sm">{s.full_name}</h3>
                    <p className="text-xs text-slate-500">{s.university_name || "Đa trường"} · {s.major_name || "Chưa cập nhật"}</p>
                  </div>
                  {s.latest_assessment ? (
                    <RiskBadge level={s.latest_assessment.risk_level} score={s.latest_assessment.risk_score} />
                  ) : (
                    <span className="badge bg-slate-100 text-slate-500">Chưa đánh giá</span>
                  )}
                </div>
                {s.latest_assessment && (
                  <div className="text-xs bg-slate-50 dark:bg-slate-800/60 rounded-xl p-3 space-y-1">
                    <p>Môn gần nhất: <strong>{s.latest_assessment.subject_name}</strong></p>
                    <p>Điểm G1 → G2: <strong>{s.latest_assessment.g1} → {s.latest_assessment.g2}</strong> · Chưa đạt: <strong>{s.latest_assessment.failures}</strong></p>
                    <p>Tiến độ lộ trình: <strong>{s.plan_progress}%</strong></p>
                  </div>
                )}
                <div className="flex gap-2">
                  <button onClick={() => openStudent(s.student_id)} className="btn-primary flex-1 py-2 text-xs">
                    <MessageSquare className="w-3.5 h-3.5" /> Tư vấn
                  </button>
                  <button
                    onClick={() => {
                      setPlanForm({ ...planForm, student_id: String(s.student_id), title: `Hỗ trợ học tập - ${s.full_name}` });
                      setPlanModal(true);
                    }}
                    className="btn-secondary py-2 px-3 text-xs"
                  >
                    <Plus className="w-3.5 h-3.5" /> Kế hoạch
                  </button>
                </div>
              </div>
            ))}
          </div>
        )
      )}

      {tab === "plans" && (
        plans.length === 0 ? (
          <EmptyState
            icon={ClipboardList}
            title="Chưa có kế hoạch hỗ trợ nào"
            description="Tạo kế hoạch can thiệp cho sinh viên có nguy cơ cao và theo dõi chuyển biến trước/sau hỗ trợ."
            action={<button onClick={() => setPlanModal(true)} className="btn-primary">Tạo kế hoạch đầu tiên</button>}
          />
        ) : (
          <div className="space-y-3">
            {plans.map((p) => (
              <div key={p.id} className="card p-5 space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className={`badge ${PLAN_STATUS_CLS[p.status]}`}>{PLAN_STATUS_LABELS[p.status]}</span>
                      <span className="text-xs font-semibold text-brand-600">{p.student_name}</span>
                      {p.next_review_date && <span className="text-xs text-slate-400">Đánh giá lại: {formatDate(p.next_review_date)}</span>}
                    </div>
                    <h3 className="text-base font-bold mt-1">{p.title}</h3>
                    {p.goal && <p className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">Mục tiêu: {p.goal}</p>}
                    {p.action_steps && <p className="text-xs text-slate-500 mt-1">Hành động: {p.action_steps}</p>}
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      className="input-field py-1.5 text-xs w-40"
                      value={p.status}
                      onChange={(e) => updatePlanStatus(p.id, e.target.value)}
                    >
                      {Object.entries(PLAN_STATUS_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                    </select>
                  </div>
                </div>
                <div className="flex flex-wrap gap-4 text-xs text-slate-500 pt-2 border-t border-slate-100 dark:border-slate-800">
                  <span>Rủi ro ban đầu: <strong>{p.baseline_risk !== null ? `${p.baseline_risk}%` : "—"}</strong></span>
                  <span>Rủi ro hiện tại: <strong>{p.current_risk !== null ? `${p.current_risk}%` : "—"}</strong></span>
                  <span>Cập nhật: {formatDateTime(p.updated_at)}</span>
                </div>
              </div>
            ))}
          </div>
        )
      )}

      {/* Student Detail & Feedback Modal */}
      <Modal open={Boolean(detail)} onClose={() => setDetail(null)} title={`Tư vấn: ${detail?.student.full_name || ""}`} maxWidth="max-w-xl">
        {detail && (
          <div className="space-y-4">
            <div className="space-y-2 max-h-48 overflow-y-auto">
              <p className="text-xs font-bold text-slate-500 uppercase">Lịch sử đánh giá</p>
              {detail.assessments.map((a) => (
                <div key={a.id} className="p-2.5 rounded-xl border border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
                  <span>{a.subject_name} ({a.g1}→{a.g2}, chưa đạt {a.failures}) · {formatDateTime(a.created_at)}</span>
                  <RiskBadge level={a.risk_level} score={a.risk_score} />
                </div>
              ))}
            </div>
            <form onSubmit={submitFeedback} className="space-y-3 border-t border-slate-100 dark:border-slate-800 pt-3">
              <div>
                <label className="label-text">Nhận xét gửi sinh viên</label>
                <textarea required rows={3} className="input-field" value={note} onChange={(e) => setNote(e.target.value)} placeholder="Nhập lời khuyên, hướng ôn tập cụ thể..." />
              </div>
              <div>
                <label className="label-text">Hành động đề xuất</label>
                <input className="input-field" value={suggested} onChange={(e) => setSuggested(e.target.value)} placeholder="VD: Hẹn gặp cố vấn vào thứ 4 tuần này" />
              </div>
              <button type="submit" className="btn-primary w-full">Gửi tư vấn</button>
            </form>
          </div>
        )}
      </Modal>

      {/* Create Support Plan Modal */}
      <Modal open={planModal} onClose={() => setPlanModal(false)} title="Tạo kế hoạch hỗ trợ học tập">
        <form onSubmit={createSupportPlan} className="space-y-3">
          <div>
            <label className="label-text">Sinh viên được phân công</label>
            <select required className="input-field" value={planForm.student_id} onChange={(e) => setPlanForm({ ...planForm, student_id: e.target.value })}>
              <option value="">-- Chọn sinh viên --</option>
              {students.map((s) => <option key={s.student_id} value={s.student_id}>{s.full_name} ({s.username})</option>)}
            </select>
          </div>
          <div>
            <label className="label-text">Tiêu đề kế hoạch</label>
            <input required className="input-field" value={planForm.title} onChange={(e) => setPlanForm({ ...planForm, title: e.target.value })} placeholder="VD: Hỗ trợ ôn thi Giải tích 1 trong 3 tuần" />
          </div>
          <div>
            <label className="label-text">Mục tiêu hỗ trợ</label>
            <input className="input-field" value={planForm.goal} onChange={(e) => setPlanForm({ ...planForm, goal: e.target.value })} placeholder="VD: Giảm chỉ số rủi ro xuống dưới 35%, đạt tối thiểu 5.5 cuối kỳ" />
          </div>
          <div>
            <label className="label-text">Các bước hành động</label>
            <textarea rows={3} className="input-field" value={planForm.action_steps} onChange={(e) => setPlanForm({ ...planForm, action_steps: e.target.value })} placeholder="Liệt kê các mốc gặp mặt, bài tập ôn tập..." />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label-text">Mức ưu tiên</label>
              <select className="input-field" value={planForm.priority} onChange={(e) => setPlanForm({ ...planForm, priority: e.target.value })}>
                <option value="URGENT">Khẩn cấp</option>
                <option value="HIGH">Cao</option>
                <option value="MEDIUM">Trung bình</option>
              </select>
            </div>
            <div>
              <label className="label-text">Ngày đánh giá lại</label>
              <input type="date" className="input-field" value={planForm.next_review_date} onChange={(e) => setPlanForm({ ...planForm, next_review_date: e.target.value })} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setPlanModal(false)} className="btn-secondary">Hủy</button>
            <button type="submit" className="btn-primary">Lưu kế hoạch</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
