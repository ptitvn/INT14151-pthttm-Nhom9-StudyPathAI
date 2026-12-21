import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, CheckCircle2, GraduationCap } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { apiFetch } from "../services/api";
import { BrandLogo } from "../components/ui/Components";

const DAYS = [
  { v: 0, l: "T2" }, { v: 1, l: "T3" }, { v: 2, l: "T4" },
  { v: 3, l: "T5" }, { v: 4, l: "T6" }, { v: 5, l: "T7" }, { v: 6, l: "CN" },
];

export default function OnboardingPage() {
  const { user, setUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [unis, setUnis] = useState([]);
  const [majors, setMajors] = useState([]);
  const [busy, setBusy] = useState(false);

  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    university_name: user?.profile?.university_name || "",
    faculty_name: user?.profile?.faculty_name || "",
    major_name: user?.profile?.major_name || "",
    specialization: user?.profile?.specialization || "",
    student_code: user?.profile?.student_code || "",
    admission_year: user?.profile?.admission_year || 2025,
    current_year: user?.profile?.current_year || 1,
    current_term: user?.profile?.current_term || "HK1 2026-2027",
    education_system: user?.profile?.education_system || "Chính quy",
    grade_scale: user?.profile?.grade_scale || "SCALE_10",
    current_gpa: user?.profile?.current_gpa ?? "",
    target_gpa: user?.profile?.target_gpa ?? 8.0,
    learning_goal: user?.profile?.learning_goal || "",
    weekly_study_hours: user?.profile?.weekly_study_hours ?? 10,
    available_days: user?.profile?.available_days || [0, 1, 2, 3, 4, 5],
    preferred_time_slot: user?.profile?.preferred_time_slot || "Buổi tối (19:00-22:00)",
  });

  useEffect(() => {
    apiFetch("/api/catalog/universities").then(setUnis).catch(() => {});
    apiFetch("/api/catalog/majors").then(setMajors).catch(() => {});
  }, []);

  const toggleDay = (d) => {
    setForm((f) => ({
      ...f,
      available_days: f.available_days.includes(d)
        ? f.available_days.filter((x) => x !== d)
        : [...f.available_days, d].sort(),
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const payload = {
        ...form,
        admission_year: form.admission_year ? Number(form.admission_year) : null,
        current_year: form.current_year ? Number(form.current_year) : null,
        current_gpa: form.current_gpa === "" ? null : Number(form.current_gpa),
        target_gpa: form.target_gpa === "" ? null : Number(form.target_gpa),
        weekly_study_hours: Number(form.weekly_study_hours || 0),
        onboarding_completed: true,
      };
      const res = await apiFetch("/api/auth/profile", { method: "PUT", body: payload });
      setUser(res.user);
      showToast("Đã lưu hồ sơ học tập!", "success");
      navigate("/student/dashboard");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 py-10 px-4">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <BrandLogo />
          <button onClick={() => navigate("/student/dashboard")} className="text-sm text-slate-500 hover:text-brand-600 font-medium">
            Bỏ qua bước này →
          </button>
        </div>

        <div className="card p-6 sm:p-8 space-y-6">
          <div className="flex items-start gap-3">
            <div className="w-11 h-11 rounded-xl bg-brand-50 dark:bg-brand-900/30 text-brand-600 flex items-center justify-center shrink-0">
              <GraduationCap className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-extrabold">Thiết lập hồ sơ học tập</h1>
              <p className="text-sm text-slate-500 mt-1">
                Bạn có thể chọn từ danh sách gợi ý hoặc <strong>tự nhập tên trường, khoa, ngành</strong> chưa tồn tại.
              </p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="label-text">Họ và tên</label>
                <input required className="input-field" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Mã sinh viên (tùy chọn)</label>
                <input className="input-field" value={form.student_code} onChange={(e) => setForm({ ...form, student_code: e.target.value })} placeholder="Không bắt buộc" />
              </div>
              <div>
                <label className="label-text">Tên trường đại học / cao đẳng / học viện</label>
                <input
                  list="uni-list"
                  className="input-field"
                  value={form.university_name}
                  onChange={(e) => setForm({ ...form, university_name: e.target.value })}
                  placeholder="Tìm hoặc tự nhập tên trường..."
                />
                <datalist id="uni-list">
                  {unis.map((u) => <option key={u.id} value={u.name} />)}
                </datalist>
              </div>
              <div>
                <label className="label-text">Khoa / Viện</label>
                <input className="input-field" value={form.faculty_name} onChange={(e) => setForm({ ...form, faculty_name: e.target.value })} placeholder="Ví dụ: Khoa Kinh tế..." />
              </div>
              <div>
                <label className="label-text">Ngành học</label>
                <input
                  list="major-list"
                  className="input-field"
                  value={form.major_name}
                  onChange={(e) => setForm({ ...form, major_name: e.target.value })}
                  placeholder="Tìm hoặc tự nhập ngành học..."
                />
                <datalist id="major-list">
                  {majors.map((m) => <option key={m.id} value={m.name} />)}
                </datalist>
              </div>
              <div>
                <label className="label-text">Chuyên ngành (nếu có)</label>
                <input className="input-field" value={form.specialization} onChange={(e) => setForm({ ...form, specialization: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Năm nhập học</label>
                <input type="number" min={1990} max={2035} className="input-field" value={form.admission_year} onChange={(e) => setForm({ ...form, admission_year: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Năm học hiện tại</label>
                <select className="input-field" value={form.current_year} onChange={(e) => setForm({ ...form, current_year: e.target.value })}>
                  {[1, 2, 3, 4, 5, 6].map((y) => <option key={y} value={y}>Năm {y}</option>)}
                </select>
              </div>
              <div>
                <label className="label-text">Hệ đào tạo</label>
                <select className="input-field" value={form.education_system} onChange={(e) => setForm({ ...form, education_system: e.target.value })}>
                  <option>Chính quy</option>
                  <option>Chất lượng cao</option>
                  <option>Liên thông</option>
                  <option>Từ xa</option>
                  <option>Vừa làm vừa học</option>
                </select>
              </div>
              <div>
                <label className="label-text">Thang điểm sử dụng</label>
                <select className="input-field" value={form.grade_scale} onChange={(e) => setForm({ ...form, grade_scale: e.target.value })}>
                  <option value="SCALE_10">Thang điểm 10</option>
                  <option value="SCALE_4">Thang điểm 4</option>
                  <option value="SCALE_20">Thang điểm 20</option>
                  <option value="SCALE_100">Thang điểm 100</option>
                  <option value="LETTER">Thang điểm chữ</option>
                </select>
              </div>
              <div>
                <label className="label-text">GPA hiện tại (bỏ trống nếu chưa có)</label>
                <input type="number" step="0.01" min={0} max={100} className="input-field" value={form.current_gpa} onChange={(e) => setForm({ ...form, current_gpa: e.target.value })} />
              </div>
              <div>
                <label className="label-text">GPA mục tiêu</label>
                <input type="number" step="0.01" min={0} max={100} className="input-field" value={form.target_gpa} onChange={(e) => setForm({ ...form, target_gpa: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Thời gian tự học mỗi tuần (giờ)</label>
                <input type="number" step="0.5" min={0} max={120} className="input-field" value={form.weekly_study_hours} onChange={(e) => setForm({ ...form, weekly_study_hours: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Khung giờ học mong muốn</label>
                <select className="input-field" value={form.preferred_time_slot} onChange={(e) => setForm({ ...form, preferred_time_slot: e.target.value })}>
                  <option>Buổi sáng (07:00-11:00)</option>
                  <option>Buổi chiều (13:30-17:30)</option>
                  <option>Buổi tối (19:00-22:00)</option>
                  <option>Linh hoạt trong ngày</option>
                </select>
              </div>
            </div>

            <div>
              <label className="label-text">Những ngày có thể tự học trong tuần</label>
              <div className="flex flex-wrap gap-2">
                {DAYS.map((d) => {
                  const active = form.available_days.includes(d.v);
                  return (
                    <button
                      type="button"
                      key={d.v}
                      onClick={() => toggleDay(d.v)}
                      className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors ${
                        active
                          ? "bg-brand-600 text-white border-brand-600"
                          : "bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300"
                      }`}
                    >
                      {d.l}
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <label className="label-text">Mục tiêu học tập</label>
              <textarea
                rows={2}
                className="input-field"
                value={form.learning_goal}
                onChange={(e) => setForm({ ...form, learning_goal: e.target.value })}
                placeholder="Ví dụ: Qua toàn bộ môn kỳ này và đạt học bổng khuyến khích..."
              />
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <button type="submit" disabled={busy} className="btn-primary px-6">
                <CheckCircle2 className="w-4 h-4" />
                {busy ? "Đang lưu..." : "Hoàn tất & Vào học"}
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
