import React, { useEffect, useState } from "react";
import { AlertTriangle, MessageSquare, Users } from "lucide-react";
import { apiFetch, formatDateTime } from "../../services/api";
import { EmptyState, LoadingPage, Modal, RiskBadge } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

export default function AdvisorPage() {
  const { showToast } = useToast();
  const [students, setStudents] = useState([]);
  const [riskOnly, setRiskOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [detail, setDetail] = useState(null);
  const [note, setNote] = useState("");
  const [suggested, setSuggested] = useState("");

  const load = async (rf = riskOnly) => {
    setLoading(true);
    try {
      setStudents(await apiFetch(`/api/advisor/students?risk_only=${rf}`));
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(riskOnly); }, [riskOnly]);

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

  if (loading) return <LoadingPage />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-extrabold">Sinh viên phụ trách ({students.length})</h2>
          <p className="text-xs text-slate-500">Chỉ hiển thị những sinh viên đã được quản trị viên phân công cho bạn.</p>
        </div>
        <button onClick={() => setRiskOnly(!riskOnly)} className={riskOnly ? "btn-danger" : "btn-secondary"}>
          <AlertTriangle className="w-4 h-4" />
          {riskOnly ? "Đang lọc: Cần hỗ trợ" : "Lọc sinh viên có nguy cơ"}
        </button>
      </div>

      {students.length === 0 ? (
        <EmptyState icon={Users} title="Không có sinh viên phù hợp" description="Hiện chưa có sinh viên nào thuộc bộ lọc này." />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {students.map((s) => (
            <div key={s.student_id} className="card p-5 space-y-3">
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
                  <p>Điểm G1 → G2: <strong>{s.latest_assessment.g1} → {s.latest_assessment.g2}</strong> · Trượt trước: <strong>{s.latest_assessment.failures}</strong></p>
                  <p>Tiến độ lộ trình: <strong>{s.plan_progress}%</strong></p>
                </div>
              )}
              <button onClick={() => openStudent(s.student_id)} className="btn-primary w-full py-2 text-xs">
                <MessageSquare className="w-3.5 h-3.5" /> Xem chi tiết & Tư vấn
              </button>
            </div>
          ))}
        </div>
      )}

      <Modal open={Boolean(detail)} onClose={() => setDetail(null)} title={`Tư vấn: ${detail?.student.full_name || ""}`} maxWidth="max-w-xl">
        {detail && (
          <div className="space-y-4">
            <div className="space-y-2 max-h-48 overflow-y-auto">
              <p className="text-xs font-bold text-slate-500 uppercase">Lịch sử đánh giá</p>
              {detail.assessments.map((a) => (
                <div key={a.id} className="p-2.5 rounded-xl border border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
                  <span>{a.subject_name} ({a.g1}→{a.g2}, trượt {a.failures}) · {formatDateTime(a.created_at)}</span>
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
                <label className="label-text">Hành động đề xuất (tùy chọn)</label>
                <input className="input-field" value={suggested} onChange={(e) => setSuggested(e.target.value)} placeholder="VD: Hẹn gặp cố vấn vào thứ 4 tuần này" />
              </div>
              <button type="submit" className="btn-primary w-full">Gửi tư vấn</button>
            </form>
          </div>
        )}
      </Modal>
    </div>
  );
}
