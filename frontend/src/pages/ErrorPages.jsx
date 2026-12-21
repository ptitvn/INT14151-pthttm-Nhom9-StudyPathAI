import React from "react";
import { Link } from "react-router-dom";
import { AlertOctagon, Home, Lock, SearchX } from "lucide-react";

function ErrorView({ code, title, desc, icon: Icon }) {
  return (
    <div className="min-h-screen flex items-center justify-center p-6 bg-slate-50 dark:bg-slate-950">
      <div className="card max-w-md w-full p-10 text-center space-y-4">
        <div className="w-14 h-14 rounded-2xl bg-brand-50 dark:bg-brand-900/30 text-brand-600 flex items-center justify-center mx-auto">
          <Icon className="w-7 h-7" />
        </div>
        <p className="text-4xl font-extrabold text-brand-600">{code}</p>
        <h1 className="text-xl font-bold">{title}</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">{desc}</p>
        <Link to="/" className="btn-primary mt-2">
          <Home className="w-4 h-4" /> Về trang chủ
        </Link>
      </div>
    </div>
  );
}

export const ForbiddenPage = () => (
  <ErrorView code="403" title="Không có quyền truy cập" desc="Tài khoản của bạn chưa được cấp quyền xem trang này." icon={Lock} />
);

export const NotFoundPage = () => (
  <ErrorView code="404" title="Không tìm thấy trang" desc="Đường dẫn bạn truy cập không tồn tại hoặc đã được di chuyển." icon={SearchX} />
);

export const ServerErrorPage = () => (
  <ErrorView code="500" title="Lỗi hệ thống" desc="Đã xảy ra sự cố tạm thời. Vui lòng thử lại sau." icon={AlertOctagon} />
);
