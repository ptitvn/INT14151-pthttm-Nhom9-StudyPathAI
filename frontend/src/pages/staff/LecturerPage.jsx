import React, { useEffect, useState } from "react";
import { Check, Download, Plus, Users, X } from "lucide-react";
import { apiFetch } from "../../services/api";
import { EmptyState, LoadingPage, Modal } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

export default function LecturerPage() {
  const { showToast } = useToast();
  const [classes, setClasses] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ code: "", name: "", subject_id: "", term_name: "HK1 2026-2027", university_name: "", description: "" });

  const load = async () => {
    setLoading(true);
    try {
      const [c, s] = await Promise.all([apiFetch("/api/lecturer/classes"), apiFetch("/api/subjects?scope=shared")]);
      setClasses(c);
      setSubjects(s);
    } catch (e) {
      showToast(e.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const createClass = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/lecturer/classes", {
        method: "POST",
        body: { ...form, subject_id: form.subject_id ? Number(form.subject_id) : null },
      });
      showToast(`Đã tạo lớp ${res.code} · Mã tham gia: ${res.join_code}`, "success");
      setOpen(false);
      setForm({ code: "", name: "", subject_id: "", term_name: "HK1 2026-2027", university_name: "", description: "" });
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const moderate = async (classId, studentId, status) => {
    try {
      await apiFetch(`/api/lecturer/classes/${classId}/members/${studentId}?status=${status}`, { method: "PUT" });
      showToast(status === "APPROVED" ? "Đã duyệt sinh viên vào lớp." : "Đã từ chối yêu cầu.", "success");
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
          <h2 className="text-xl font-extrabold">Lớp học phụ trách</h2>
          <p className="text-xs text-slate-500">Bạn chỉ nhìn thấy và quản lý các lớp do mình phụ trách.</p>
        </div>
        <button onClick={() => setOpen(true)} className="btn-primary">
          <Plus className="w-4 h-4" /> Tạo lớp học mới
        </button>
      </div>

      {classes.length === 0 ? (
        <EmptyState icon={Users} title="Chưa có lớp học nào" description="Tạo lớp mới để nhận mã tham gia gửi cho sinh viên." action={<button onClick={() => setOpen(true)} className="btn-primary">Tạo lớp đầu tiên</button>} />
      ) : (
        <div className="space-y-4">
          {classes.map((cls) => (
            <div key={cls.id} className="card p-6 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">{cls.code}</span>
                    <span className="badge bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                      Mã tham gia: {cls.join_code}
                    </span>
                  </div>
                  <h3 className="text-lg font-bold mt-1">{cls.name}</h3>
                  <p className="text-xs text-slate-500">{cls.term_name} · {cls.member_count} sinh viên đã duyệt · {cls.pending_count} chờ duyệt</p>
                </div>
                <a href={`/api/lecturer/classes/${cls.id}/export`} className="btn-secondary text-xs py-2">
                  <Download className="w-3.5 h-3.5" /> Xuất báo cáo CSV
                </a>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-xs text-slate-500 border-b border-slate-100 dark:border-slate-800">
                      <th className="py-2 pr-4">Sinh viên</th>
                      <th className="py-2 pr-4">Email</th>
                      <th className="py-2 pr-4">Trạng thái</th>
                      <th className="py-2">Thao tác</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {cls.members.map((m) => (
                      <tr key={m.student_id}>
                        <td className="py-2.5 pr-4 font-medium">{m.full_name} <span className="text-xs text-slate-400">({m.username})</span></td>
                        <td className="py-2.5 pr-4 text-xs text-slate-500">{m.email}</td>
                        <td className="py-2.5 pr-4">
                          <span className={`badge ${m.status === "APPROVED" ? "bg-emerald-50 text-emerald-700" : m.status === "PENDING" ? "bg-amber-50 text-amber-700" : "bg-rose-50 text-rose-700"}`}>
                            {m.status === "APPROVED" ? "Đã duyệt" : m.status === "PENDING" ? "Chờ duyệt" : "Từ chối"}
                          </span>
                        </td>
                        <td className="py-2.5">
                          {m.status === "PENDING" && (
                            <div className="flex gap-1.5">
                              <button onClick={() => moderate(cls.id, m.student_id, "APPROVED")} className="btn-primary py-1 px-2 text-xs"><Check className="w-3.5 h-3.5" /></button>
                              <button onClick={() => moderate(cls.id, m.student_id, "REJECTED")} className="btn-danger py-1 px-2 text-xs"><X className="w-3.5 h-3.5" /></button>
                            </div>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Tạo lớp học mới">
        <form onSubmit={createClass} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label-text">Mã lớp</label><input required className="input-field" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="VD: IT201-02" /></div>
            <div><label className="label-text">Học kỳ</label><input className="input-field" value={form.term_name} onChange={(e) => setForm({ ...form, term_name: e.target.value })} /></div>
          </div>
          <div><label className="label-text">Tên lớp học</label><input required className="input-field" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
          <div>
            <label className="label-text">Môn học liên kết</label>
            <select className="input-field" value={form.subject_id} onChange={(e) => setForm({ ...form, subject_id: e.target.value })}>
              <option value="">-- Không chọn --</option>
              {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} - {s.name}</option>)}
            </select>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setOpen(false)} className="btn-secondary">Hủy</button>
            <button type="submit" className="btn-primary">Tạo lớp</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
