import React from "react";
import { AlertTriangle, GraduationCap, Inbox, WifiOff, X } from "lucide-react";

export function BrandLogo({ compact = false, inverted = false }) {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <div
        className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 shadow-sm ${
          inverted
            ? "bg-white/10 border border-white/15 text-white backdrop-blur"
            : "bg-gradient-to-br from-brand-500 to-brand-700 text-white ring-1 ring-brand-600/20"
        }`}
      >
        <GraduationCap className="w-5 h-5" />
      </div>
      {!compact && (
        <span
          className={`text-[17px] font-extrabold tracking-tight whitespace-nowrap ${
            inverted ? "text-white" : "text-slate-900 dark:text-white"
          }`}
        >
          StudyPath{" "}
          <span className={inverted ? "text-brand-300" : "text-brand-600 dark:text-brand-400"}>
            AI
          </span>
        </span>
      )}
    </div>
  );
}

export function Skeleton({ className = "h-4 w-full" }) {
  return <div className={`animate-pulse rounded-xl bg-slate-200/75 dark:bg-slate-800 ${className}`} />;
}

export function LoadingPage() {
  return (
    <div className="p-2 space-y-5">
      <Skeleton className="h-32 w-full rounded-2xl" />
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <Skeleton className="h-28 rounded-2xl" />
        <Skeleton className="h-28 rounded-2xl" />
        <Skeleton className="h-28 rounded-2xl" />
        <Skeleton className="h-28 rounded-2xl" />
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Skeleton className="h-72 rounded-2xl" />
        <Skeleton className="h-72 rounded-2xl" />
      </div>
    </div>
  );
}

export function EmptyState({ icon: Icon = Inbox, title, description, action }) {
  return (
    <div className="card p-10 text-center flex flex-col items-center justify-center gap-3">
      <div className="w-12 h-12 rounded-2xl bg-brand-50 dark:bg-brand-900/30 text-brand-600 dark:text-brand-400 ring-1 ring-brand-200/60 dark:ring-brand-800/60 flex items-center justify-center">
        <Icon className="w-6 h-6" />
      </div>
      <h3 className="text-base font-bold text-slate-900 dark:text-white">{title}</h3>
      {description && <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md leading-relaxed">{description}</p>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function ErrorState({ message = "Không thể tải dữ liệu.", onRetry }) {
  return (
    <div className="card p-8 text-center flex flex-col items-center gap-3 border-rose-200 dark:border-rose-900/60">
      <div className="w-11 h-11 rounded-2xl bg-rose-50 dark:bg-rose-900/30 text-rose-600 dark:text-rose-400 flex items-center justify-center">
        <AlertTriangle className="w-5 h-5" />
      </div>
      <p className="text-sm font-medium text-slate-700 dark:text-slate-200">{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="btn-secondary">
          Thử lại
        </button>
      )}
    </div>
  );
}

export function OfflineBanner() {
  return (
    <div className="bg-amber-500 text-white text-xs font-semibold px-4 py-2 flex items-center justify-center gap-2 shrink-0">
      <WifiOff className="w-4 h-4" />
      <span>Mất kết nối mạng. Một số chức năng có thể tạm gián đoạn.</span>
    </div>
  );
}

export function Modal({ open, onClose, title, children, maxWidth = "max-w-lg" }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-xs">
      <div className={`card w-full ${maxWidth} max-h-[90vh] overflow-y-auto p-6 relative shadow-2xl`}>
        <div className="flex items-center justify-between gap-4 pb-4 border-b border-slate-100 dark:border-slate-800">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">{title}</h3>
          <button
            onClick={onClose}
            aria-label="Đóng hộp thoại"
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="pt-4">{children}</div>
      </div>
    </div>
  );
}

export function RiskBadge({ level, score }) {
  const isHigh = level === "Cần hỗ trợ" || score >= 50;
  const isMid = !isHigh && (level === "Theo dõi" || score >= 25);
  const cls = isHigh
    ? "bg-rose-50 text-rose-700 ring-1 ring-inset ring-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:ring-rose-800"
    : isMid
      ? "bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:ring-amber-800"
      : "bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:ring-emerald-800";
  const dot = isHigh ? "bg-rose-500" : isMid ? "bg-amber-500" : "bg-emerald-500";
  return (
    <span className={`badge ${cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${dot}`} />
      {level}
      {score !== undefined && score !== null ? ` · ${score}%` : ""}
    </span>
  );
}

export function StatCard({ icon: Icon, label, value, sub, tone = "brand" }) {
  const tones = {
    brand: "bg-brand-50 text-brand-600 ring-1 ring-brand-100 dark:bg-brand-950/60 dark:text-brand-400 dark:ring-brand-900",
    emerald: "bg-emerald-50 text-emerald-600 ring-1 ring-emerald-100 dark:bg-emerald-950/60 dark:text-emerald-400 dark:ring-emerald-900",
    amber: "bg-amber-50 text-amber-600 ring-1 ring-amber-100 dark:bg-amber-950/60 dark:text-amber-400 dark:ring-amber-900",
    rose: "bg-rose-50 text-rose-600 ring-1 ring-rose-100 dark:bg-rose-950/60 dark:text-rose-400 dark:ring-rose-900",
  };
  return (
    <div className="card card-hover p-5 flex items-start justify-between gap-4">
      <div className="min-w-0 flex-1">
        <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 truncate">{label}</p>
        <p className="text-2xl sm:text-[26px] font-extrabold tracking-tight text-slate-900 dark:text-white mt-1.5 leading-none">
          {value}
        </p>
        {sub && <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 truncate">{sub}</p>}
      </div>
      <div className={`w-11 h-11 rounded-xl flex items-center justify-center shrink-0 ${tones[tone] || tones.brand}`}>
        <Icon className="w-5 h-5" />
      </div>
    </div>
  );
}
