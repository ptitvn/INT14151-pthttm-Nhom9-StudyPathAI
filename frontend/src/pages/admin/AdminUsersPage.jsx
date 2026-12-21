import React, { useEffect, useState } from "react";
import { Lock, Unlock, UserCheck } from "lucide-react";
import { apiFetch, ROLE_LABELS } from "../../services/api";
import { LoadingPage } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

export default function AdminUsersPage() {
  const { showToast } = useToast();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      setUsers(await apiFetch("/api/admin/users"));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const update = async (id, body, msg) => {
    try {
      await apiFetch(`/api/admin/users/${id}`, { method: "PUT", body });
      showToast(msg, "success");
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (loading) return <LoadingPage />;

  return (
    <div className="card p-5 space-y-4">
      <h2 className="text-lg font-extrabold">Quản lý người dùng & Phân quyền ({users.length})</h2>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-slate-500 border-b border-slate-100 dark:border-slate-800">
              <th className="py-2 pr-4">Người dùng</th>
              <th className="py-2 pr-4">Email</th>
              <th className="py-2 pr-4">Vai trò</th>
              <th className="py-2 pr-4">Trạng thái</th>
              <th className="py-2">Thao tác</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="py-3 pr-4 font-medium">{u.full_name}<span className="block text-xs text-slate-400">@{u.username}</span></td>
                <td className="py-3 pr-4 text-xs text-slate-500">{u.email}</td>
                <td className="py-3 pr-4">
                  <select
                    className="input-field py-1.5 text-xs w-36"
                    value={u.role}
                    onChange={(e) => update(u.id, { role: e.target.value }, `Đã đổi vai trò sang ${ROLE_LABELS[e.target.value]}`)}
                  >
                    <option value="STUDENT">Sinh viên</option>
                    <option value="LECTURER">Giảng viên</option>
                    <option value="ADVISOR">Cố vấn</option>
                    <option value="ADMIN">Quản trị viên</option>
                  </select>
                </td>
                <td className="py-3 pr-4">
                  <span className={`badge ${u.status === "ACTIVE" ? "bg-emerald-50 text-emerald-700" : u.status === "PENDING" ? "bg-amber-50 text-amber-700" : "bg-rose-50 text-rose-700"}`}>
                    {u.status === "ACTIVE" ? "Hoạt động" : u.status === "PENDING" ? "Chờ duyệt" : "Đã khóa"}
                  </span>
                </td>
                <td className="py-3">
                  <div className="flex items-center gap-1.5">
                    {u.status === "PENDING" && (
                      <button onClick={() => update(u.id, { status: "ACTIVE" }, "Đã phê duyệt tài khoản!")} className="btn-primary py-1.5 px-2.5 text-xs">
                        <UserCheck className="w-3.5 h-3.5" /> Duyệt
                      </button>
                    )}
                    {u.status === "ACTIVE" ? (
                      <button onClick={() => update(u.id, { status: "LOCKED" }, "Đã khóa tài khoản.")} className="btn-secondary py-1.5 px-2.5 text-xs text-rose-600">
                        <Lock className="w-3.5 h-3.5" /> Khóa
                      </button>
                    ) : (
                      <button onClick={() => update(u.id, { status: "ACTIVE" }, "Đã mở khóa tài khoản.")} className="btn-secondary py-1.5 px-2.5 text-xs text-emerald-600">
                        <Unlock className="w-3.5 h-3.5" /> Mở
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
