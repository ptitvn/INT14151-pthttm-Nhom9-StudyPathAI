import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Layers,
  Lock,
  Mail,
  Moon,
  Route,
  Settings,
  ShieldCheck,
  Sun,
  User,
  UserCheck,
  Users,
} from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useTheme } from "../contexts/ThemeContext";
import { useToast } from "../contexts/ToastContext";
import { apiFetch, homePathByRole } from "../services/api";
import { BrandLogo } from "../components/ui/Components";

function AuthShell({ title, subtitle, children }) {
  const { dark, toggleTheme } = useTheme();
  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-[#f7f8fc] dark:bg-slate-950">
      {/* Left Brand Showcase Panel — Dark Editorial SaaS */}
      <div className="hidden lg:flex lg:col-span-5 xl:col-span-5 relative overflow-hidden bg-slate-950 text-white p-10 xl:p-12 flex-col justify-between border-r border-slate-800/80">
        {/* Subtle Grid + Ambient Glow */}
        <div className="absolute inset-0 bg-grid-dark opacity-70 pointer-events-none" />
        <div className="absolute -top-24 -left-24 w-96 h-96 rounded-full bg-brand-600/25 blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -right-24 w-80 h-80 rounded-full bg-teal-500/20 blur-3xl pointer-events-none" />

        <div className="relative z-10 flex items-center justify-between">
          <Link to="/">
            <BrandLogo inverted />
          </Link>
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-white/10 border border-white/10 text-slate-200">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" /> v2.0
          </span>
        </div>

        <div className="relative z-10 space-y-8 my-auto py-8">
          <div className="space-y-4">
            <p className="text-xs font-bold uppercase tracking-widest text-brand-300">
              Nền tảng học tập thông minh
            </p>
            <h2 className="text-3xl xl:text-4xl font-extrabold tracking-tight leading-[1.18]">
              Hiểu năng lực,{" "}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-brand-300 to-teal-300">
                định hướng tương lai.
              </span>
            </h2>
            <p className="text-slate-300/90 text-sm leading-relaxed max-w-md">
              Dành cho sinh viên mọi trường đại học, cao đẳng, học viện và mọi ngành học — tự quản lý GPA, đánh giá nguy cơ bằng Học máy nội bộ và lập lịch học khả thi.
            </p>
          </div>

          {/* Feature Preview Cards */}
          <div className="space-y-3">
            {[
              {
                icon: Layers,
                title: "Đa trường, đa ngành, 56+ môn học mẫu",
                desc: "Tự do thêm môn, chương, chủ đề và cấu hình trọng số điểm.",
                accent: "text-brand-300 bg-brand-500/15 border-brand-400/20",
              },
              {
                icon: Activity,
                title: "Phân tích ML minh bạch & cảnh báo OOD",
                desc: "4 mô hình Học máy chạy nội bộ, không dùng API trả phí.",
                accent: "text-emerald-300 bg-emerald-500/15 border-emerald-400/20",
              },
              {
                icon: Route,
                title: "Lộ trình thích ứng theo ngày thi",
                desc: "Tự kiểm tra quỹ giờ, kèm Pomodoro Timer & 112 câu hỏi trắc nghiệm.",
                accent: "text-amber-300 bg-amber-500/15 border-amber-400/20",
              },
            ].map(({ icon: Icon, title: t, desc, accent }) => (
              <div
                key={t}
                className="flex items-start gap-3.5 p-3.5 rounded-2xl bg-white/[0.04] border border-white/[0.08] backdrop-blur-sm"
              >
                <div className={`w-9 h-9 rounded-xl border flex items-center justify-center shrink-0 ${accent}`}>
                  <Icon className="w-4 h-4" />
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-white leading-snug">{t}</p>
                  <p className="text-xs text-slate-400 mt-0.5 leading-relaxed">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="relative z-10 flex items-center justify-between text-xs text-slate-400 pt-4 border-t border-white/10">
          <span>INT14151 · Đề tài 13 · Nhóm 9</span>
          <span className="inline-flex items-center gap-1 text-emerald-400 font-medium">
            <CheckCircle2 className="w-3.5 h-3.5" /> Chi phí 0đ
          </span>
        </div>
      </div>

      {/* Right Form Column */}
      <div className="lg:col-span-7 xl:col-span-7 flex flex-col min-h-screen">
        <div className="flex items-center justify-between px-6 sm:px-10 pt-6">
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-brand-600 dark:text-slate-400 dark:hover:text-brand-400 transition-colors"
          >
            <ArrowLeft className="w-4 h-4" /> Về trang chủ
          </Link>
          <div className="flex items-center gap-2">
            <div className="lg:hidden">
              <BrandLogo compact />
            </div>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Đổi giao diện sáng tối"
              className="p-2 rounded-xl text-slate-500 hover:bg-slate-200/60 dark:hover:bg-slate-800 transition-colors"
            >
              {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
          </div>
        </div>

        <div className="flex-1 flex items-center justify-center p-6 sm:p-10">
          <div className="w-full max-w-[440px] space-y-6">
            <div className="space-y-1.5">
              <h1 className="text-2xl sm:text-[28px] font-extrabold tracking-tight text-slate-900 dark:text-white">
                {title}
              </h1>
              {subtitle && <p className="text-sm text-slate-500 dark:text-slate-400">{subtitle}</p>}
            </div>
            {children}
          </div>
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
  const [showPw, setShowPw] = useState(false);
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
      <form onSubmit={handleSubmit} className="card p-6 sm:p-7 space-y-4">
        <div>
          <label className="label-text">Tên đăng nhập hoặc email</label>
          <div className="relative">
            <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              required
              className="input-field pl-10"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder="sinhvien hoặc email@domain.com"
            />
          </div>
        </div>
        <div>
          <div className="flex items-center justify-between">
            <label className="label-text">Mật khẩu</label>
            <Link to="/forgot-password" className="text-xs text-brand-600 dark:text-brand-400 hover:underline font-semibold mb-1.5">
              Quên mật khẩu?
            </Link>
          </div>
          <div className="relative">
            <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              required
              type={showPw ? "text" : "password"}
              className="input-field pl-10 pr-10"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Nhập mật khẩu"
            />
            <button
              type="button"
              onClick={() => setShowPw(!showPw)}
              aria-label={showPw ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-1"
            >
              {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
        </div>
        <button type="submit" disabled={busy} className="btn-primary w-full py-3">
          {busy ? "Đang đăng nhập..." : "Đăng nhập"} <ArrowRight className="w-4 h-4" />
        </button>
      </form>

      <p className="text-sm text-center text-slate-600 dark:text-slate-400">
        Chưa có tài khoản?{" "}
        <Link to="/register" className="text-brand-600 dark:text-brand-400 font-semibold hover:underline">
          Đăng ký miễn phí
        </Link>
      </p>

      {demoMode && (
        <div className="card p-4 sm:p-5 space-y-3 bg-white/70 dark:bg-slate-900/60">
          <div className="flex items-center gap-2">
            <div className="h-px flex-1 bg-slate-200 dark:bg-slate-800" />
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              Trải nghiệm nhanh · Study@123
            </span>
            <div className="h-px flex-1 bg-slate-200 dark:bg-slate-800" />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {[
              { id: "sinhvien", label: "Sinh viên", Icon: BookOpen, color: "text-brand-600 bg-brand-50 dark:bg-brand-950/60" },
              { id: "giangvien", label: "Giảng viên", Icon: Users, color: "text-teal-600 bg-teal-50 dark:bg-teal-950/60" },
              { id: "covan", label: "Cố vấn", Icon: UserCheck, color: "text-amber-600 bg-amber-50 dark:bg-amber-950/60" },
              { id: "admin", label: "Quản trị", Icon: Settings, color: "text-slate-700 bg-slate-100 dark:text-slate-300 dark:bg-slate-800" },
            ].map(({ id, label, Icon, color }) => (
              <button
                key={id}
                type="button"
                disabled={busy}
                onClick={() => quickLogin(id)}
                className="group flex flex-col items-center gap-1.5 p-2.5 rounded-xl border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900 hover:border-brand-400 dark:hover:border-brand-600 hover:shadow-sm transition-all text-xs font-semibold text-slate-700 dark:text-slate-200"
              >
                <span className={`w-8 h-8 rounded-lg flex items-center justify-center ${color} group-hover:scale-105 transition-transform`}>
                  <Icon className="w-4 h-4" />
                </span>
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
      <form onSubmit={handleSubmit} className="card p-6 sm:p-7 space-y-4">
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
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input required type="email" className="input-field pl-9" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="ban@email.com" />
            </div>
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
        <p className="text-[11px] text-slate-500 leading-relaxed">
          Vai trò Giảng viên / Cố vấn / Quản trị do Quản trị viên cấp, không thể tự đăng ký.
        </p>
        <button type="submit" disabled={busy} className="btn-primary w-full py-3">
          {busy ? "Đang tạo tài khoản..." : "Đăng ký miễn phí"} <ArrowRight className="w-4 h-4" />
        </button>
      </form>
      <p className="text-sm text-center text-slate-600 dark:text-slate-400">
        Đã có tài khoản?{" "}
        <Link to="/login" className="text-brand-600 dark:text-brand-400 font-semibold hover:underline">Đăng nhập</Link>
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
        <form onSubmit={requestReset} className="card p-6 sm:p-7 space-y-4">
          <div>
            <label className="label-text">Email tài khoản</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input required type="email" className="input-field pl-10" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="email@domain.com" />
            </div>
          </div>
          <button type="submit" disabled={busy} className="btn-primary w-full py-3">
            <KeyRound className="w-4 h-4" /> Gửi mã đặt lại mật khẩu
          </button>
        </form>
      ) : (
        <form onSubmit={confirmReset} className="card p-6 sm:p-7 space-y-4">
          <div>
            <label className="label-text">Mã đặt lại mật khẩu</label>
            <input required className="input-field font-mono text-xs" value={token} onChange={(e) => setToken(e.target.value)} placeholder="Dán mã nhận được" />
            <p className="text-[11px] text-slate-500 mt-1">Ở chế độ Demo không cấu hình SMTP, mã được điền tự động để kiểm thử.</p>
          </div>
          <div>
            <label className="label-text">Mật khẩu mới (ít nhất 8 ký tự)</label>
            <input required minLength={8} type="password" className="input-field" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
          </div>
          <button type="submit" disabled={busy} className="btn-primary w-full py-3">Xác nhận đổi mật khẩu</button>
        </form>
      )}
      <p className="text-sm text-center"><Link to="/login" className="text-brand-600 dark:text-brand-400 font-semibold hover:underline">Quay lại đăng nhập</Link></p>
    </AuthShell>
  );
}
