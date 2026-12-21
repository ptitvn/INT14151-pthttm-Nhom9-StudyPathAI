import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, BookOpen, GraduationCap, KeyRound, Settings, UserCheck, Users } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { apiFetch, homePathByRole } from "../services/api";
import { BrandLogo } from "../components/ui/Components";

function AuthShell({ title, subtitle, children }) {
  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-slate-50 dark:bg-slate-950">
      <div className="hidden lg:flex lg:col-span-5 bg-brand-600 text-white p-12 flex-col justify-between">
        <Link to="/" className="inline-flex items-center gap-2.5 text-white">
          <div className="w-10 h-10 rounded-xl bg-white/15 flex items-center justify-center">
            <GraduationCap className="w-6 h-6" />
          </div>
          <span className="text-xl font-extrabold">StudyPath AI</span>
        </Link>
        <div className="space-y-4">
          <h2 className="text-3xl font-extrabold leading-tight">
            Hiểu năng lực,
            <br />
            định hướng tương lai.
          </h2>
          <p className="text-brand-100 text-sm leading-relaxed">
            Hỗ trợ sinh viên thuộc tất cả trường đại học, cao đẳng, học viện và mọi ngành học. Quản lý môn học động, GPA linh hoạt, lộ trình thích ứng và phân tích học máy minh bạch.
          </p>
        </div>
        <p className="text-xs text-brand-200">
          INT14151 · Nhóm 9 · Chi phí vận hành nội bộ 0 đồng
        </p>
      </div>
      <div className="lg:col-span-7 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-6">
          <div className="lg:hidden">
            <Link to="/"><BrandLogo /></Link>
          </div>
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white">{title}</h1>
            {subtitle && <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{subtitle}</p>}
          </div>
          {children}
        </div>
      </div>
    </div>
  );
}

export function LoginPage() {
  const { login, demoMode } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const u = await login(identifier, password);
      showToast(`Chào mừng trở lại, ${u.full_name}!`, "success");
      if (u.role === "STUDENT" && !u.onboarding_completed) navigate("/onboarding");
      else navigate(homePathByRole(u.role));
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const quickLogin = async (uname) => {
    setBusy(true);
    try {
      const u = await login(uname, "Study@123");
      navigate(homePathByRole(u.role));
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell title="Đăng nhập" subtitle="Tiếp tục hành trình học tập của bạn trên StudyPath AI.">
      <form onSubmit={handleSubmit} className="card p-6 space-y-4">
        <div>
          <label className="label-text">Tên đăng nhập hoặc email</label>
          <input
            required
            className="input-field"
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            placeholder="Ví dụ: sinhvien hoặc email@..."
          />
        </div>
        <div>
          <div className="flex items-center justify-between">
            <label className="label-text">Mật khẩu</label>
            <Link to="/forgot-password" className="text-xs text-brand-600 hover:underline font-medium mb-1.5">
              Quên mật khẩu?
            </Link>
          </div>
          <input
            required
            type="password"
            className="input-field"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Nhập mật khẩu"
          />
        </div>
        <button type="submit" disabled={busy} className="btn-primary w-full">
          {busy ? "Đang đăng nhập..." : "Đăng nhập"} <ArrowRight className="w-4 h-4" />
        </button>
      </form>

      <p className="text-sm text-center text-slate-600 dark:text-slate-400">
        Chưa có tài khoản?{" "}
        <Link to="/register" className="text-brand-600 font-semibold hover:underline">Đăng ký miễn phí</Link>
      </p>

      {demoMode && (
        <div className="card p-4 space-y-3 bg-slate-50/70 dark:bg-slate-900/60">
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500 text-center">
            Truy cập nhanh chế độ Demo (Mật khẩu: Study@123)
          </p>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {[
              { id: "sinhvien", label: "Sinh viên", Icon: BookOpen },
              { id: "giangvien", label: "Giảng viên", Icon: Users },
              { id: "covan", label: "Cố vấn", Icon: UserCheck },
              { id: "admin", label: "Quản trị", Icon: Settings },
            ].map(({ id, label, Icon }) => (
              <button
                key={id}
                type="button"
                disabled={busy}
                onClick={() => quickLogin(id)}
                className="btn-secondary flex-col py-2.5 text-xs gap-1"
              >
                <Icon className="w-4 h-4 text-brand-600" />
                <span>{label}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </AuthShell>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    username: "",
    email: "",
    password: "",
    confirm_password: "",
  });
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (form.password !== form.confirm_password) {
      showToast("Mật khẩu xác nhận không khớp.", "error");
      return;
    }
    setBusy(true);
    try {
      const res = await register(form);
      showToast(res.message, "success");
      navigate("/onboarding");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell title="Tạo tài khoản sinh viên" subtitle="Mặc định là tài khoản Sinh viên — dùng được cho mọi trường và ngành học.">
      <form onSubmit={handleSubmit} className="card p-6 space-y-4">
        <div>
          <label className="label-text">Họ và tên</label>
          <input required minLength={2} className="input-field" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Nguyễn Văn A" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="label-text">Tên đăng nhập</label>
            <input required minLength={2} pattern="[A-Za-z0-9_.]{2,40}" className="input-field" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} placeholder="nguyenvana" />
          </div>
          <div>
            <label className="label-text">Email</label>
            <input required type="email" className="input-field" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="ban@email.com" />
          </div>
        </div>
        <div>
          <label className="label-text">Mật khẩu (ít nhất 8 ký tự)</label>
          <input required minLength={8} type="password" className="input-field" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="••••••••" />
        </div>
        <div>
          <label className="label-text">Xác nhận mật khẩu</label>
          <input required minLength={8} type="password" className="input-field" value={form.confirm_password} onChange={(e) => setForm({ ...form, confirm_password: e.target.value })} placeholder="Nhập lại mật khẩu" />
        </div>
        <p className="text-[11px] text-slate-500">
          Vai trò Giảng viên / Cố vấn / Quản trị do Quản trị viên cấp, không thể tự đăng ký.
        </p>
        <button type="submit" disabled={busy} className="btn-primary w-full">
          {busy ? "Đang tạo tài khoản..." : "Đăng ký miễn phí"} <ArrowRight className="w-4 h-4" />
        </button>
      </form>
      <p className="text-sm text-center text-slate-600 dark:text-slate-400">
        Đã có tài khoản?{" "}
        <Link to="/login" className="text-brand-600 font-semibold hover:underline">Đăng nhập</Link>
      </p>
    </AuthShell>
  );
}

export function ForgotPasswordPage() {
  const { showToast } = useToast();
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState(1);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  const requestReset = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await apiFetch("/api/auth/forgot-password", { method: "POST", body: { email } });
      showToast(res.message, "success");
      if (res.demo_reset_token) setToken(res.demo_reset_token);
      setStep(2);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const confirmReset = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await apiFetch("/api/auth/reset-password", {
        method: "POST",
        body: { token, new_password: newPassword },
      });
      showToast(res.message, "success");
      navigate("/login");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell title="Đặt lại mật khẩu" subtitle="Nhập email để nhận mã xác nhận khôi phục mật khẩu.">
      {step === 1 ? (
        <form onSubmit={requestReset} className="card p-6 space-y-4">
          <div>
            <label className="label-text">Email tài khoản</label>
            <input required type="email" className="input-field" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="email@domain.com" />
          </div>
          <button type="submit" disabled={busy} className="btn-primary w-full">
            <KeyRound className="w-4 h-4" /> Gửi mã đặt lại mật khẩu
          </button>
        </form>
      ) : (
        <form onSubmit={confirmReset} className="card p-6 space-y-4">
          <div>
            <label className="label-text">Mã đặt lại mật khẩu</label>
            <input required className="input-field" value={token} onChange={(e) => setToken(e.target.value)} placeholder="Dán mã nhận được" />
            <p className="text-[11px] text-slate-500 mt-1">Ở chế độ Demo không cấu hình SMTP, mã được điền tự động để kiểm thử.</p>
          </div>
          <div>
            <label className="label-text">Mật khẩu mới (ít nhất 8 ký tự)</label>
            <input required minLength={8} type="password" className="input-field" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
          </div>
          <button type="submit" disabled={busy} className="btn-primary w-full">Xác nhận đổi mật khẩu</button>
        </form>
      )}
      <p className="text-sm text-center"><Link to="/login" className="text-brand-600 font-semibold hover:underline">Quay lại đăng nhập</Link></p>
    </AuthShell>
  );
}
