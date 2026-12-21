import React, { useEffect, useState } from "react";
import { AlertTriangle, BarChart3, MessageSquare, ShieldAlert, TrendingDown, Users } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch, formatDateTime } from "../../services/api";
import { EmptyState, LoadingPage, Modal, RiskBadge, StatCard } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

const FILTERS = [
  { id: "ALL", label: "Tất cả" },
  { id: "HIGH", label: "Rủi ro cao" },
  { id: "WATCH", label: "Cần theo dõi" },
  { id: "STABLE", label: "Ổn định" },
  { id: "NO_DATA", label: "Chưa đủ dữ liệu" },
  { id: "OOD", label: "Ngoài phạm vi ML" },
];

export default function EarlyWarningPage() {
  const { showToast } = useToast();
  const [analytics, setAnalytics] = useState(null);
  const [rows, setRows] = useState([]);
  const [filter, setFilter] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);
  const [note, setNote] = useState("");
  const [action, setAction] = useState("");
  const [escalate, setEscalate] = useState(false);

  const load = async (rf = filter) => {
    setLoading(true);
    try {
      const [an, ew] = await Promise.all([
        apiFetch("/api/lecturer/analytics"),
        apiFetch(`/api/lecturer/early-warning?risk_filter=${rf}`),
      ]);
      setAnalytics(an);
      setRows(ew);
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(filter);
  }, [filter]);

  const sendSupport = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch(`/api/lecturer/early-warning/notify?escalate_advisor=${escalate}`, {
        method: "POST",
        body: {
          student_id: selected.student_id,
          assessment_id: selected.assessment_id,
          content: note,
          suggested_action: action,
        },
      });
      showToast(
        escalate && res.escalated_advisors > 0
          ? "Đã gửi nhận xét cho sinh viên và chuyển cảnh báo tới cố vấn!"
          : "Đã gửi nhận xét hỗ trợ cho sinh viên!",
        "success"
      );
      setSelected(null);
      setNote("");
      setAction("");
      setEscalate(false);
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (loading && !analytics) return <LoadingPage />;

  const rc = analytics?.risk_counts || {};
  const pieData = [
    { name: "Rủi ro cao", value: rc.high || 0, color: "#f43f5e" },
    { name: "Cần theo dõi", value: rc.watch || 0, color: "#f59e0b" },
    { name: "Ổn định", value: rc.stable || 0, color: "#10b981" },
    { name: "Chưa đủ dữ liệu", value: rc.no_data || 0, color: "#94a3b8" },
  ].filter((x) => x.value > 0);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard icon={Users} label="Sinh viên phụ trách" value={analytics?.total_students ?? 0} sub={`Trong ${analytics?.total_classes ?? 0} lớp học`} tone="brand" />
        <StatCard icon={BarChart3} label="Điểm trung bình lớp" value={analytics?.avg_score ?? "—"} sub="Tính trên dữ liệu đánh giá thật" tone="emerald" />
        <StatCard icon={ShieldAlert} label="Sinh viên cần hỗ trợ" value={rc.high || 0} sub={`${rc.ood || 0} hồ sơ ngoài phạm vi ML`} tone="rose" />
        <StatCard icon={TrendingDown} label="Xu hướng giảm điểm" value={analytics?.declining_students ?? 0} sub="Cần trao đổi sớm" tone="amber" />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 card p-5">
          <h3 className="text-sm font-bold mb-3">Phân bố mức độ rủi ro</h3>
          {pieData.length === 0 ? (
            <p className="text-xs text-slate-400 text-center py-12">Chưa có dữ liệu đánh giá từ sinh viên trong lớp.</p>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={80} paddingAngle={3}>
                    {pieData.map((d, i) => <Cell key={i} fill={d.color} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
        <div className="lg:col-span-7 card p-5">
          <h3 className="text-sm font-bold mb-3">So sánh các lớp phụ trách</h3>
          {(analytics?.class_comparison || []).length === 0 ? (
            <p className="text-xs text-slate-400 text-center py-12">Chưa có lớp học nào.</p>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.class_comparison}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="code" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="student_count" name="Sĩ số" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="at_risk_count" name="Cần hỗ trợ" fill="#f43f5e" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Early Warning Table */}
      <div className="card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-extrabold flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-rose-500" />
              Danh sách cảnh báo học tập bằng AI ({rows.length})
            </h3>
            <p className="text-[11px] text-slate-500 mt-0.5">
              Chỉ dùng để hỗ trợ học tập kịp thời — tuyệt đối không dùng để tự động đánh trượt hay kỷ luật sinh viên.
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {FILTERS.map((f) => (
              <button
                key={f.id}
                onClick={() => setFilter(f.id)}
                className={filter === f.id ? "btn-primary py-1.5 px-3 text-xs" : "btn-secondary py-1.5 px-3 text-xs"}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>

        {rows.length === 0 ? (
          <EmptyState title="Không có sinh viên trong bộ lọc này" description="Chỉ hiển thị sinh viên thuộc các lớp học bạn được phân công." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-100 dark:border-slate-800">
                  <th className="py-2.5 pr-3">Sinh viên</th>
                  <th className="py-2.5 pr-3">Lớp / Môn</th>
                  <th className="py-2.5 pr-3">Điểm gần nhất</th>
                  <th className="py-2.5 pr-3">Xu hướng</th>
                  <th className="py-2.5 pr-3">Cảnh báo AI</th>
                  <th className="py-2.5 pr-3">Ngày phân tích</th>
                  <th className="py-2.5 text-right">Hành động</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {rows.map((r) => (
                  <tr key={`${r.class_id}-${r.student_id}`}>
                    <td className="py-3 pr-3 font-semibold">
                      {r.full_name}
                      <span className="block text-[11px] text-slate-400 font-normal">{r.student_code}</span>
                    </td>
                    <td className="py-3 pr-3">
                      <span className="font-semibold text-brand-600">{r.class_code}</span>
                      <span className="block text-slate-500">{r.subject_name}</span>
                    </td>
                    <td className="py-3 pr-3 font-bold">{r.current_score ?? "—"}</td>
                    <td className="py-3 pr-3">{r.trend}</td>
                    <td className="py-3 pr-3">
                      <RiskBadge level={r.risk_level} score={r.risk_score} />
                      {r.out_of_distribution && <span className="block text-[10px] text-amber-600 mt-0.5">Ngoài phạm vi ML</span>}
                    </td>
                    <td className="py-3 pr-3 text-slate-500">{formatDateTime(r.analyzed_at)}</td>
                    <td className="py-3 text-right">
                      <button onClick={() => setSelected(r)} className="btn-secondary py-1.5 px-3 text-xs">
                        <MessageSquare className="w-3.5 h-3.5" /> Hỗ trợ
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Modal: Send feedback / escalate to advisor */}
      <Modal open={Boolean(selected)} onClose={() => setSelected(null)} title={`Hỗ trợ sinh viên: ${selected?.full_name || ""}`}>
        {selected && (
          <form onSubmit={sendSupport} className="space-y-3.5">
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs space-y-1">
              <p>Lớp <strong>{selected.class_code}</strong> · Môn <strong>{selected.subject_name}</strong></p>
              <p>Điểm G1 → G2: <strong>{selected.g1 ?? "—"} → {selected.current_score ?? "—"}</strong> · Chưa đạt trước: <strong>{selected.failures}</strong></p>
            </div>
            <div>
              <label className="label-text">Nhận xét & lời khuyên học tập</label>
              <textarea required rows={3} className="input-field" value={note} onChange={(e) => setNote(e.target.value)} placeholder="Nhập nhận xét chi tiết gửi sinh viên..." />
            </div>
            <div>
              <label className="label-text">Đề xuất bài tập / hành động tiếp theo</label>
              <input className="input-field" value={action} onChange={(e) => setAction(e.target.value)} placeholder="VD: Ôn lại chương 2 và làm 10 câu trắc nghiệm mức trung bình" />
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
              <input type="checkbox" checked={escalate} onChange={(e) => setEscalate(e.target.checked)} className="accent-brand-600 w-4 h-4" />
              Đồng thời chuyển thông tin cảnh báo cho Cố vấn học tập được phân công
            </label>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setSelected(null)} className="btn-secondary">Hủy</button>
              <button type="submit" className="btn-primary">Gửi hỗ trợ</button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}
