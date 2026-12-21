import React, { useEffect, useState } from "react";
import { KeyRound, Laptop, Save, Trash2, Upload } from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { apiFetch, formatDateTime, ROLE_LABELS } from "../../services/api";

export default function ProfilePage() {
  const { user, setUser, refreshUser } = useAuth();
  const { showToast } = useToast();
  const [sessions, setSessions] = useState([]);
  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    university_name: user?.profile?.university_name || "",
    faculty_name: user?.profile?.faculty_name || "",
    major_name: user?.profile?.major_name || "",
    target_gpa: user?.profile?.target_gpa ?? "",
    weekly_study_hours: user?.profile?.weekly_study_hours ?? 10,
  });
  const [pw, setPw] = useState({ current_password: "", new_password: "" });

  const loadSessions = () => apiFetch("/api/auth/sessions").then(setSessions).catch(() => {});
  useEffect(() => { loadSessions(); }, []);

  const saveProfile = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/auth/profile", {
        method: "PUT",
        body: {
          ...form,
          target_gpa: form.target_gpa === "" ? null : Number(form.target_gpa),
          weekly_study_hours: Number(form.weekly_study_hours || 0),
        },
      });
      setUser(res.user);
      showToast("Đã cập nhật hồ sơ!", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const changePw = async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/auth/change-password", { method: "POST", body: pw });
      showToast(res.message, "success");
      setPw({ current_password: "", new_password: "" });
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const uploadAvatar = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      await apiFetch("/api/auth/avatar", { method: "POST", body: fd });
      await refreshUser();
      showToast("Đã cập nhật ảnh đại diện!", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      <div className="lg:col-span-7 space-y-5">
        <form onSubmit={saveProfile} className="card p-6 space-y-4">
          <div className="flex items-center gap-4 pb-3 border-b border-slate-100 dark:border-slate-800">
            <div className="w-16 h-16 rounded-2xl bg-brand-600 text-white text-xl font-extrabold flex items-center justify-center overflow-hidden shrink-0">
              {user?.avatar_url ? <img src={user.avatar_url} alt="" className="w-full h-full object-cover" /> : (user?.full_name || "U").slice(0, 1)}
            </div>
            <div>
              <h2 className="text-lg font-bold">{user?.full_name}</h2>
              <p className="text-xs text-slate-500">{ROLE_LABELS[user?.role]} · {user?.email}</p>
              <label className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-600 hover:underline cursor-pointer mt-1">
                <Upload className="w-3.5 h-3.5" /> Tải ảnh đại diện
                <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={uploadAvatar} />
              </label>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div><label className="label-text">Họ và tên</label><input className="input-field" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
            <div><label className="label-text">Trường học</label><input className="input-field" value={form.university_name} onChange={(e) => setForm({ ...form, university_name: e.target.value })} /></div>
            <div><label className="label-text">Khoa / Viện</label><input className="input-field" value={form.faculty_name} onChange={(e) => setForm({ ...form, faculty_name: e.target.value })} /></div>
            {user?.role === "STUDENT" && (
              <>
                <div><label className="label-text">Ngành học</label><input className="input-field" value={form.major_name} onChange={(e) => setForm({ ...form, major_name: e.target.value })} /></div>
                <div><label className="label-text">GPA mục tiêu</label><input type="number" step="0.1" className="input-field" value={form.target_gpa} onChange={(e) => setForm({ ...form, target_gpa: e.target.value })} /></div>
                <div><label className="label-text">Giờ tự học/tuần</label><input type="number" step="0.5" className="input-field" value={form.weekly_study_hours} onChange={(e) => setForm({ ...form, weekly_study_hours: e.target.value })} /></div>
              </>
            )}
          </div>
          <button type="submit" className="btn-primary"><Save className="w-4 h-4" /> Lưu thay đổi</button>
        </form>

        <div className="card p-6 space-y-3">
          <h3 className="text-sm font-bold flex items-center gap-2"><Laptop className="w-4 h-4 text-brand-600" /> Phiên đăng nhập đang hoạt động</h3>
          <div className="space-y-2">
            {sessions.map((s) => (
              <div key={s.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 flex items-center justify-between gap-2 text-xs">
                <div className="min-w-0">
                  <p className="font-semibold truncate">{s.user_agent} {s.is_current && <span className="text-emerald-600">(Hiện tại)</span>}</p>
                  <p className="text-slate-400">IP: {s.ip_address || "local"} · {formatDateTime(s.created_at)}</p>
                </div>
                {!s.is_current && (
                  <button
                    onClick={async () => {
                      await apiFetch(`/api/auth/sessions/${s.id}`, { method: "DELETE" });
                      loadSessions();
                    }}
                    className="p-1.5 text-rose-500 hover:bg-rose-50 rounded-lg"
                    aria-label="Thu hồi phiên"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      <form onSubmit={changePw} className="lg:col-span-5 card p-6 space-y-4 h-fit">
        <h3 className="text-base font-bold flex items-center gap-2"><KeyRound className="w-4 h-4 text-brand-600" /> Đổi mật khẩu</h3>
        <div>
          <label className="label-text">Mật khẩu hiện tại</label>
          <input required type="password" className="input-field" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
        </div>
        <div>
          <label className="label-text">Mật khẩu mới (ít nhất 8 ký tự)</label>
          <input required minLength={8} type="password" className="input-field" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
        </div>
        <button type="submit" className="btn-primary w-full">Cập nhật mật khẩu</button>
      </form>
    </div>
  );
}
