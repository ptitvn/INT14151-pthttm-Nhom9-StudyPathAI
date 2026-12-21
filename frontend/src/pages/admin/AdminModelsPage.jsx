import React, { useEffect, useState } from "react";
import { CheckCircle2, Database, RefreshCw, Star } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch, formatDateTime } from "../../services/api";
import { LoadingPage } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

function HigherEdExperiment() {
  const [data, setData] = useState(null);
  useEffect(() => {
    fetch("/ml-reports/higher_ed_metrics.json")
      .then((r) => (r.ok ? r.json() : null))
      .then(setData)
      .catch(() => setData(null));
  }, []);
  if (!data) return null;
  return (
    <details className="card p-5 space-y-3">
      <summary className="font-bold cursor-pointer text-sm flex items-center gap-2">
        <Database className="w-4 h-4 text-brand-600" />
        Thí nghiệm độc lập · Dự báo bỏ học đại học sau Học kỳ 1 (UCI #697)
      </summary>
      <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
        Nguồn:{" "}
        <a className="underline text-brand-600" href={data.dataset.url} target="_blank" rel="noreferrer">
          UCI ML Repository #697 (CC BY 4.0)
        </a>{" "}
        · Tổng {data.dataset.rows.toLocaleString("vi-VN")} sinh viên đại học, loại {data.dataset.excluded_enrolled} sinh viên đang học (chưa rõ kết quả cuối), còn{" "}
        <strong>{data.dataset.used_rows.toLocaleString("vi-VN")}</strong> mẫu (Train: {data.dataset.train_rows.toLocaleString("vi-VN")} · Test: {data.dataset.test_rows.toLocaleString("vi-VN")}).{" "}
        <strong>Lưu ý:</strong> Dự báo bỏ học khác với dự báo chưa đạt từng môn; thí nghiệm này hoàn toàn độc lập và không ghi đè mô hình môn học đang chạy.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead>
            <tr className="text-slate-500 border-b border-slate-100 dark:border-slate-800">
              <th className="py-2 pr-3">Thuật toán</th>
              <th className="py-2 pr-3">F1 CV (5-fold)</th>
              <th className="py-2 pr-3">Accuracy</th>
              <th className="py-2 pr-3">Precision</th>
              <th className="py-2 pr-3">Recall</th>
              <th className="py-2 pr-3">F1 Test</th>
              <th className="py-2">ROC-AUC</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {data.models.map((r) => (
              <tr key={r.name}>
                <td className="py-2 pr-3 font-semibold">
                  {r.is_selected ? "★ " : ""}
                  {r.name}
                </td>
                <td className="py-2 pr-3 font-bold text-brand-600">{(r.cv_f1_mean * 100).toFixed(2)}%</td>
                <td className="py-2 pr-3">{(r.accuracy * 100).toFixed(2)}%</td>
                <td className="py-2 pr-3">{(r.precision * 100).toFixed(2)}%</td>
                <td className="py-2 pr-3">{(r.recall * 100).toFixed(2)}%</td>
                <td className="py-2 pr-3">{(r.f1 * 100).toFixed(2)}%</td>
                <td className="py-2">{(r.roc_auc * 100).toFixed(2)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}

export default function AdminModelsPage() {
  const { showToast } = useToast();
  const [data, setData] = useState(null);
  const [picked, setPicked] = useState("");
  const [busy, setBusy] = useState(false);

  const load = async () => {
    const res = await apiFetch("/api/admin/models");
    setData(res);
    if (!picked) setPicked(res.active.best);
  };

  useEffect(() => {
    load().catch((e) => showToast(e.message, "error"));
  }, []);

  const retrain = async () => {
    setBusy(true);
    try {
      await apiFetch("/api/admin/models/retrain", { method: "POST" });
      showToast("Đã kích hoạt job huấn luyện lại trong nền! Vui lòng làm mới sau vài giây.", "success");
      setTimeout(() => load().catch(() => {}), 5000);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const activate = async (ver) => {
    try {
      await apiFetch(`/api/admin/models/${ver}/activate`, { method: "POST" });
      showToast(`Đã chuyển sang phiên bản ${ver}!`, "success");
      load();
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  if (!data) return <LoadingPage />;
  const act = data.active;
  const selectedRow = act.rows.find((r) => r.name === picked) || act.rows[0];
  const chartData = act.rows.map((r) => ({
    name: r.name,
    "F1 CV": +(r.cv * 100).toFixed(2),
    "F1 Test": +(r.f1 * 100).toFixed(2),
    Accuracy: +(r.accuracy * 100).toFixed(2),
    "ROC-AUC": +((r.roc_auc || 0) * 100).toFixed(2),
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-extrabold">Quản trị Mô hình AI & So sánh 4 phương pháp</h2>
          <p className="text-xs text-slate-500">
            Đang sử dụng: <strong>{act.best}</strong> · Phiên bản <code>{act.version}</code> · Chọn theo <strong>{act.selection_criterion}</strong>
          </p>
        </div>
        <button onClick={retrain} disabled={busy} className="btn-primary">
          <RefreshCw className={`w-4 h-4 ${busy ? "animate-spin" : ""}`} />
          Huấn luyện lại (Background Job)
        </button>
      </div>

      {/* Independent Higher-Ed UCI #697 Experiment */}
      <HigherEdExperiment />

      {/* Comparison Chart */}
      <div className="card p-6">
        <h3 className="text-sm font-bold mb-4">Biểu đồ so sánh 4 mô hình (%) — Tập dữ liệu UCI Student Performance (Math)</h3>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis domain={[0, 105]} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="F1 CV" fill="#4f46e5" radius={[6, 6, 0, 0]} />
              <Bar dataKey="F1 Test" fill="#10b981" radius={[6, 6, 0, 0]} />
              <Bar dataKey="Accuracy" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
              <Bar dataKey="ROC-AUC" fill="#f59e0b" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Metrics Table + Confusion Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 card p-5 overflow-x-auto">
          <h3 className="text-sm font-bold mb-3">Bảng chỉ số thực nghiệm (Train: {act.train} · Test: {act.test})</h3>
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-100 dark:border-slate-800">
                <th className="py-2 pr-3">Mô hình</th>
                <th className="py-2 pr-3">F1 CV</th>
                <th className="py-2 pr-3">Accuracy</th>
                <th className="py-2 pr-3">Precision</th>
                <th className="py-2 pr-3">Recall</th>
                <th className="py-2 pr-3">F1 Test</th>
                <th className="py-2 pr-3">ROC-AUC</th>
                <th className="py-2">Train/Infer</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {act.rows.map((r) => (
                <tr key={r.name} onClick={() => setPicked(r.name)} className={`cursor-pointer ${picked === r.name ? "bg-brand-50/70 dark:bg-brand-900/30" : ""}`}>
                  <td className="py-2.5 pr-3 font-semibold flex items-center gap-1">
                    {r.name}
                    {r.name === act.best && <Star className="w-3.5 h-3.5 text-amber-500 fill-amber-500" />}
                  </td>
                  <td className="py-2.5 pr-3 font-bold text-brand-600">{(r.cv * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-3">{(r.accuracy * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-3">{(r.precision * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-3">{(r.recall * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-3">{(r.f1 * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-3">{((r.roc_auc || 0) * 100).toFixed(2)}%</td>
                  <td className="py-2.5 text-slate-500">{r.train_time_ms} / {r.inference_time_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="lg:col-span-4 card p-5 space-y-3">
          <h3 className="text-sm font-bold">Ma trận nhầm lẫn: {selectedRow?.name}</h3>
          <table className="w-full text-center text-xs border-collapse">
            <thead>
              <tr className="text-slate-500">
                <th className="p-2"></th>
                <th className="p-2">Dự đoán đạt (0)</th>
                <th className="p-2">Nguy cơ (1)</th>
              </tr>
            </thead>
            <tbody>
              {selectedRow?.matrix?.map((row, i) => (
                <tr key={i}>
                  <td className="p-2 font-semibold text-left">{i === 0 ? "Thực tế đạt" : "Thực tế nguy cơ"}</td>
                  {row.map((val, j) => (
                    <td key={j} className={`p-4 font-extrabold text-base border border-slate-100 dark:border-slate-800 rounded-lg ${i === j ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300" : "bg-rose-50/50 text-rose-700 dark:bg-rose-950/30 dark:text-rose-300"}`}>
                      {val}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Model Versions & Dataset */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="card p-5 space-y-3">
          <h3 className="text-sm font-bold">Lịch sử phiên bản mô hình (Registry)</h3>
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {data.versions.map((v) => (
              <div key={v.version} className="p-3 rounded-xl border border-slate-100 dark:border-slate-800 flex items-center justify-between gap-2 text-xs">
                <div>
                  <p className="font-bold">{v.best} · <code>{v.version}</code></p>
                  <p className="text-slate-400">{formatDateTime(v.trained_at)}</p>
                </div>
                {v.is_active ? (
                  <span className="badge bg-emerald-50 text-emerald-700"><CheckCircle2 className="w-3.5 h-3.5" /> Đang dùng</span>
                ) : (
                  <button onClick={() => activate(v.version)} className="btn-secondary py-1 px-2.5 text-xs">Kích hoạt</button>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="card p-5 space-y-3">
          <h3 className="text-sm font-bold flex items-center gap-2"><Database className="w-4 h-4 text-brand-600" /> Nguồn dữ liệu huấn luyện</h3>
          {data.datasets.map((d) => (
            <div key={d.id} className="text-xs space-y-1.5 text-slate-600 dark:text-slate-300">
              <p className="font-bold text-sm text-slate-900 dark:text-white">{d.name}</p>
              <p>Giấy phép: <strong>{d.license}</strong> · {d.row_count} bản ghi · {d.feature_count} cột gốc</p>
              <p>{d.description}</p>
              <p className="text-amber-700 dark:text-amber-300"><strong>Hạn chế:</strong> {d.limitations}</p>
              <a href={d.source_url} target="_blank" rel="noreferrer" className="text-brand-600 font-semibold hover:underline">Xem nguồn UCI ↗</a>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
