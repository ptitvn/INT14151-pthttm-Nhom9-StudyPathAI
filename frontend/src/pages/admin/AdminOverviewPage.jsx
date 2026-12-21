import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, BookOpen, Database, Shield, Users } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { apiFetch } from "../../services/api";
import { LoadingPage, StatCard } from "../../components/ui/Components";

export default function AdminOverviewPage() {
  const [data, setData] = useState(null);

  useEffect(() => {
    apiFetch("/api/admin/overview").then(setData).catch(() => {});
  }, []);

  if (!data) return <LoadingPage />;
  const c = data.counts;
  const rd = data.risk_distribution;
  const pie = [
    { name: "Ổn định (<25%)", value: rd.stable, color: "#10b981" },
    { name: "Theo dõi (25-49%)", value: rd.watch, color: "#f59e0b" },
    { name: "Cần hỗ trợ (≥50%)", value: rd.at_risk, color: "#f43f5e" },
  ].filter((x) => x.value > 0);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard icon={Users} label="Tổng người dùng" value={c.users} sub={`${c.students} SV · ${c.lecturers} GV · ${c.advisors} Cố vấn`} tone="brand" />
        <StatCard icon={BookOpen} label="Môn học / Trường / Ngành" value={c.subjects} sub={`${c.universities} trường · ${c.majors} ngành`} tone="emerald" />
        <StatCard icon={Database} label="Ngân hàng câu hỏi & Lớp" value={c.questions} sub={`${c.classes} lớp học · ${c.assessments} đánh giá`} tone="amber" />
        <StatCard icon={Activity} label="Mô hình AI đang dùng" value={data.active_model.name} sub={`v${data.active_model.version}`} tone="brand" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6 card p-6">
          <h3 className="font-bold text-sm mb-3">Phân bố kết quả đánh giá rủi ro</h3>
          {pie.length === 0 ? (
            <p className="text-sm text-slate-400 text-center py-14">Chưa có lượt đánh giá nào.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pie} dataKey="value" nameKey="name" innerRadius={55} outerRadius={90} paddingAngle={3}>
                    {pie.map((entry, idx) => <Cell key={idx} fill={entry.color} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
          <p className="text-xs text-slate-500 text-center">Số lượt cảnh báo ngoài phạm vi huấn luyện (OOD): <strong>{rd.ood}</strong></p>
        </div>

        <div className="lg:col-span-6 card p-6 space-y-3">
          <h3 className="font-bold text-sm">Truy cập nhanh quản trị</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Link to="/admin/users" className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-brand-400 transition-colors">
              <Users className="w-5 h-5 text-brand-600 mb-2" />
              <p className="font-bold text-sm">Quản lý người dùng</p>
              <p className="text-xs text-slate-500 mt-0.5">{c.pending_users} tài khoản chờ duyệt</p>
            </Link>
            <Link to="/admin/models" className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-brand-400 transition-colors">
              <Activity className="w-5 h-5 text-emerald-600 mb-2" />
              <p className="font-bold text-sm">So sánh 4 mô hình AI</p>
              <p className="text-xs text-slate-500 mt-0.5">Registry, huấn luyện lại & biểu đồ</p>
            </Link>
            <Link to="/admin/audit" className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-brand-400 transition-colors">
              <Shield className="w-5 h-5 text-amber-600 mb-2" />
              <p className="font-bold text-sm">Nhật ký & Giám sát</p>
              <p className="text-xs text-slate-500 mt-0.5">Audit log & Prometheus metrics</p>
            </Link>
            <a href="/metrics" target="_blank" rel="noreferrer" className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-brand-400 transition-colors">
              <Database className="w-5 h-5 text-brand-600 mb-2" />
              <p className="font-bold text-sm">Endpoint /metrics ↗</p>
              <p className="text-xs text-slate-500 mt-0.5">Dữ liệu cho Prometheus/Grafana</p>
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
