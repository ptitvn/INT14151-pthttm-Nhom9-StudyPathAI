import React, { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Award,
  Bell,
  BookOpen,
  BrainCircuit,
  CalendarDays,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  Database,
  FileQuestion,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Route,
  Search,
  Settings,
  Shield,
  ShieldAlert,
  SlidersHorizontal,
  Sun,
  UserCircle2,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useTheme } from "../contexts/ThemeContext";
import { apiFetch, ROLE_LABELS } from "../services/api";
import { BrandLogo, OfflineBanner } from "../components/ui/Components";

const NAV_BY_ROLE = {
  STUDENT: [
    { to: "/student/dashboard", icon: LayoutDashboard, label: "Tổng quan" },
    { to: "/student/subjects", icon: BookOpen, label: "Môn học & Điểm" },
    { to: "/student/analysis", icon: BrainCircuit, label: "Phân tích AI" },
    { to: "/student/simulator", icon: SlidersHorizontal, label: "Mô phỏng cải thiện" },
    { to: "/student/plans", icon: Route, label: "Lộ trình học tập" },
    { to: "/student/schedule", icon: CalendarDays, label: "Lịch & Nhiệm vụ" },
    { to: "/student/quizzes", icon: ClipboardCheck, label: "Kiểm tra & Luyện tập" },
    { to: "/profile", icon: UserCircle2, label: "Hồ sơ cá nhân" },
  ],
  LECTURER: [
    { to: "/lecturer", icon: Users, label: "Lớp học phụ trách" },
    { to: "/lecturer/early-warning", icon: ShieldAlert, label: "Cảnh báo học tập" },
    { to: "/lecturer/questions", icon: FileQuestion, label: "Ngân hàng câu hỏi" },
    { to: "/student/subjects", icon: BookOpen, label: "Danh mục môn học" },
    { to: "/profile", icon: UserCircle2, label: "Hồ sơ cá nhân" },
  ],
  ADVISOR: [
    { to: "/advisor", icon: Users, label: "Cố vấn & Kế hoạch" },
    { to: "/student/subjects", icon: BookOpen, label: "Danh mục môn học" },
    { to: "/profile", icon: UserCircle2, label: "Hồ sơ cá nhân" },
  ],
  ADMIN: [
    { to: "/admin", icon: LayoutDashboard, label: "Tổng quan hệ thống" },
    { to: "/admin/users", icon: Users, label: "Người dùng & Quyền" },
    { to: "/admin/models", icon: BrainCircuit, label: "Quản trị Mô hình AI" },
    { to: "/student/subjects", icon: BookOpen, label: "Danh mục môn học" },
    { to: "/lecturer/questions", icon: FileQuestion, label: "Ngân hàng câu hỏi" },
    { to: "/admin/audit", icon: Shield, label: "Nhật ký & Giám sát" },
    { to: "/profile", icon: Settings, label: "Hồ sơ & Bảo mật" },
  ],
};

const BREADCRUMBS = {
  "/student/dashboard": "Tổng quan học tập",
  "/student/subjects": "Môn học & Quản lý điểm",
  "/student/analysis": "Phân tích AI",
  "/student/simulator": "Mô phỏng cải thiện (What-If)",
  "/student/plans": "Lộ trình học tập cá nhân hóa",
  "/student/schedule": "Lịch học & Nhiệm vụ",
  "/student/quizzes": "Ngân hàng câu hỏi & Kiểm tra",
  "/lecturer": "Lớp học phụ trách",
  "/lecturer/early-warning": "Phân tích lớp & Cảnh báo học tập",
  "/lecturer/questions": "Ngân hàng câu hỏi",
  "/advisor": "Cố vấn & Kế hoạch hỗ trợ",
  "/admin": "Bảng điều khiển Quản trị",
  "/admin/users": "Quản lý người dùng",
  "/admin/models": "Quản trị Mô hình AI (MLOps)",
  "/admin/audit": "Nhật ký kiểm toán & Giám sát",
  "/profile": "Hồ sơ & Bảo mật",
};

export default function AppLayout() {
  const { user, logout } = useAuth();
  const { dark, toggleTheme } = useTheme();
  const location = useLocation();
  const navigate = useNavigate();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchQ, setSearchQ] = useState("");
  const [notifOpen, setNotifOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [notifs, setNotifs] = useState([]);
  const [online, setOnline] = useState(navigator.onLine);

  const items = NAV_BY_ROLE[user?.role] || NAV_BY_ROLE.STUDENT;
  const pageTitle = BREADCRUMBS[location.pathname] || "StudyPath AI";
  const unread = notifs.filter((n) => !n.is_read).length;

  useEffect(() => {
    const on = () => setOnline(true);
    const off = () => setOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);

  useEffect(() => {
    setMobileOpen(false);
    setNotifOpen(false);
    setMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!user) return;
    apiFetch("/api/notifications").then(setNotifs).catch(() => {});
  }, [user, location.pathname]);

  const handleMarkAll = async () => {
    await apiFetch("/api/notifications/read-all", { method: "POST" }).catch(() => {});
    setNotifs((prev) => prev.map((n) => ({ ...n, is_read: true })));
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (!searchQ.trim()) return;
    navigate(`/student/subjects?q=${encodeURIComponent(searchQ.trim())}`);
  };

  const sidebarContent = (
    <div className="flex flex-col h-full">
      <div className={`h-16 px-4 flex items-center ${collapsed ? "justify-center" : "justify-between"} border-b border-slate-100 dark:border-slate-800`}>
        <Link to={items[0]?.to || "/"} className="min-w-0">
          <BrandLogo compact={collapsed} />
        </Link>
        <button
          onClick={() => setCollapsed(!collapsed)}
          aria-label={collapsed ? "Mở rộng menu" : "Thu gọn menu"}
          className="hidden lg:inline-flex p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700"
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          aria-label="Đóng menu"
          className="lg:hidden p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto p-3 space-y-1">
        {items.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/admin" || item.to === "/lecturer" || item.to === "/advisor"}
              className={({ isActive }) =>
                `relative flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150 ${
                  isActive
                    ? "bg-brand-50/90 text-brand-700 dark:bg-brand-500/15 dark:text-brand-300 font-semibold shadow-[inset_0_0_0_1px_rgba(79,70,229,0.14)] dark:shadow-[inset_0_0_0_1px_rgba(99,102,241,0.25)]"
                    : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100/80 dark:hover:bg-slate-800/70"
                } ${collapsed ? "justify-center" : ""}`
              }
              title={collapsed ? item.label : undefined}
            >
              <Icon className="w-5 h-5 shrink-0" />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>

      <div className="p-3 border-t border-slate-100 dark:border-slate-800">
        {!collapsed && (
          <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-3 mb-2 text-xs text-slate-500 dark:text-slate-400">
            <div className="flex items-center gap-1.5 font-semibold text-slate-700 dark:text-slate-200 mb-0.5">
              <Award className="w-3.5 h-3.5 text-brand-600" />
              <span>{ROLE_LABELS[user?.role] || "Người dùng"}</span>
            </div>
            <p className="truncate">{user?.profile?.university_name || "Hỗ trợ mọi trường & ngành học"}</p>
          </div>
        )}
        <button
          onClick={async () => {
            await logout();
            navigate("/");
          }}
          className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors ${
            collapsed ? "justify-center" : ""
          }`}
        >
          <LogOut className="w-5 h-5 shrink-0" />
          {!collapsed && <span>Đăng xuất</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="h-screen flex bg-slate-50 dark:bg-slate-950 overflow-hidden">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:flex flex-col shrink-0 h-full bg-white dark:bg-slate-900 border-r border-slate-200/80 dark:border-slate-800 transition-all duration-200 ${
          collapsed ? "w-[74px]" : "w-64"
        }`}
      >
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-950/50" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-72 max-w-[85vw] bg-white dark:bg-slate-900 h-full shadow-2xl">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        {!online && <OfflineBanner />}
        <header className="shrink-0 z-30 h-16 bg-white/90 dark:bg-slate-900/90 backdrop-blur border-b border-slate-200/80 dark:border-slate-800 px-4 lg:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              aria-label="Mở menu"
              className="lg:hidden p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <div className="flex items-center gap-1.5 text-xs text-slate-400">
                <GraduationCap className="w-3.5 h-3.5" />
                <span>StudyPath AI</span>
                <span>/</span>
                <span className="truncate text-slate-600 dark:text-slate-300 font-medium">{pageTitle}</span>
              </div>
              <h1 className="text-sm sm:text-base font-bold text-slate-900 dark:text-white truncate">{pageTitle}</h1>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <form onSubmit={handleSearch} className="hidden md:flex items-center relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3" />
              <input
                type="search"
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder="Tìm môn học..."
                className="w-44 lg:w-60 pl-9 pr-3 py-1.5 text-sm rounded-xl bg-slate-100 dark:bg-slate-800 border border-transparent focus:border-brand-500 focus:bg-white dark:focus:bg-slate-900 focus:outline-none transition-all"
              />
            </form>

            <button
              onClick={toggleTheme}
              aria-label="Đổi giao diện sáng tối"
              className="p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              {dark ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>

            <div className="relative">
              <button
                onClick={() => {
                  setNotifOpen(!notifOpen);
                  setMenuOpen(false);
                }}
                aria-label="Thông báo"
                className="p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 relative"
              >
                <Bell className="w-5 h-5" />
                {unread > 0 && (
                  <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-rose-500" />
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 max-w-[90vw] card p-3 shadow-xl z-40">
                  <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-100 dark:border-slate-800">
                    <span className="text-sm font-bold">Thông báo ({unread})</span>
                    {unread > 0 && (
                      <button onClick={handleMarkAll} className="text-xs text-brand-600 hover:underline font-medium">
                        Đọc tất cả
                      </button>
                    )}
                  </div>
                  <div className="max-h-72 overflow-y-auto space-y-2">
                    {notifs.length === 0 ? (
                      <p className="text-xs text-slate-400 text-center py-4">Chưa có thông báo mới.</p>
                    ) : (
                      notifs.slice(0, 8).map((n) => (
                        <div
                          key={n.id}
                          className={`p-2.5 rounded-xl text-xs ${
                            n.is_read ? "bg-slate-50 dark:bg-slate-800/40" : "bg-brand-50/70 dark:bg-brand-900/25 border border-brand-100 dark:border-brand-800"
                          }`}
                        >
                          <p className="font-semibold text-slate-800 dark:text-slate-100">{n.title}</p>
                          <p className="text-slate-500 dark:text-slate-400 mt-0.5">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="relative">
              <button
                onClick={() => {
                  setMenuOpen(!menuOpen);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2 pl-1.5 pr-2 py-1 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              >
                <div className="w-8 h-8 rounded-lg bg-brand-600 text-white text-xs font-bold flex items-center justify-center overflow-hidden shrink-0">
                  {user?.avatar_url ? (
                    <img src={user.avatar_url} alt="" className="w-full h-full object-cover" />
                  ) : (
                    (user?.full_name || "U").slice(0, 1).toUpperCase()
                  )}
                </div>
                <span className="hidden sm:block text-sm font-medium text-slate-700 dark:text-slate-200 max-w-[130px] truncate">
                  {user?.full_name}
                </span>
                <ChevronDown className="w-4 h-4 text-slate-400 hidden sm:block" />
              </button>
              {menuOpen && (
                <div className="absolute right-0 mt-2 w-56 card p-1.5 shadow-xl z-40">
                  <div className="px-3 py-2 border-b border-slate-100 dark:border-slate-800">
                    <p className="text-sm font-semibold truncate">{user?.full_name}</p>
                    <p className="text-xs text-slate-500 truncate">{user?.email}</p>
                  </div>
                  <Link
                    to="/profile"
                    className="flex items-center gap-2 px-3 py-2 text-sm rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 mt-1"
                  >
                    <UserCircle2 className="w-4 h-4" /> Hồ sơ & Bảo mật
                  </Link>
                  <button
                    onClick={async () => {
                      await logout();
                      navigate("/");
                    }}
                    className="w-full flex items-center gap-2 px-3 py-2 text-sm rounded-lg text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40"
                  >
                    <LogOut className="w-4 h-4" /> Đăng xuất
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <div className="flex-1 overflow-y-auto overflow-x-hidden flex flex-col">
          <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
            <Outlet />
          </main>

          <footer className="px-6 py-4 text-center text-xs text-slate-400 border-t border-slate-200/60 dark:border-slate-800/60">
            StudyPath AI · Đề tài 13 · INT14151 · Nhóm 9 — Công cụ hỗ trợ học tập miễn phí, không thay thế quyết định đào tạo.
          </footer>
        </div>
      </div>
    </div>
  );
}
