import React, { useEffect, useState } from "react";
import { Shield } from "lucide-react";
import { apiFetch, formatDateTime } from "../../services/api";
import { LoadingPage } from "../../components/ui/Components";

export default function AdminAuditPage() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch("/api/admin/audit-logs")
      .then(setLogs)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingPage />;

  return (
    <div className="card p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-extrabold flex items-center gap-2">
          <Shield className="w-5 h-5 text-brand-600" /> Nhật ký hoạt động (Audit Log)
        </h2>
        <a href="/metrics" target="_blank" rel="noreferrer" className="btn-secondary text-xs py-2">
          Mở Prometheus /metrics ↗
        </a>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-left text-slate-500 border-b border-slate-100 dark:border-slate-800">
              <th className="py-2 pr-4">Thời gian</th>
              <th className="py-2 pr-4">Người thực hiện</th>
              <th className="py-2 pr-4">Hành động</th>
              <th className="py-2 pr-4">Tài nguyên</th>
              <th className="py-2">Chi tiết</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {logs.map((l) => (
              <tr key={l.id}>
                <td className="py-2.5 pr-4 whitespace-nowrap text-slate-500">{formatDateTime(l.created_at)}</td>
                <td className="py-2.5 pr-4 font-semibold">{l.actor_username}</td>
                <td className="py-2.5 pr-4"><span className="badge bg-slate-100 dark:bg-slate-800">{l.action}</span></td>
                <td className="py-2.5 pr-4">{l.resource_type} #{l.resource_id}</td>
                <td className="py-2.5 text-slate-500 truncate max-w-xs">{JSON.stringify(l.detail)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
