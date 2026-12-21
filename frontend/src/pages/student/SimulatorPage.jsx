import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  BookmarkPlus,
  BrainCircuit,
  Info,
  RotateCcw,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch, formatDateTime, STUDYTIME_LABELS } from "../../services/api";
import { RiskBadge } from "../../components/ui/Components";
import { useToast } from "../../contexts/ToastContext";

const DEFAULT_BASE = { g1: 5.5, g2: 4.5, grade_scale: "SCALE_10", studytime: 1, failures: 1, absences: 6 };

export default function SimulatorPage() {
  const { showToast } = useToast();
  const [subjectName, setSubjectName] = useState("Giải tích 1");
  const [baseline, setBaseline] = useState(DEFAULT_BASE);
  const [simulated, setSimulated] = useState({ ...DEFAULT_BASE, studytime: 3, absences: 1, g2: 6.5 });
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [scenarios, setScenarios] = useState([]);
  const [saveName, setSaveName] = useState("");
  const debounceRef = useRef(null);

  const loadInitial = async () => {
    try {
      const [hist, sc] = await Promise.all([
        apiFetch("/api/assessments/history"),
        apiFetch("/api/ai/scenarios"),
      ]);
      setScenarios(sc);
      if (hist.length > 0) {
        const h = hist[0];
        const b = {
          g1: h.g1,
          g2: h.g2,
          grade_scale: h.grade_scale || "SCALE_10",
          studytime: h.studytime || 2,
          failures: h.failures || 0,
          absences: h.absences || 0,
        };
        setSubjectName(h.subject_name || "Giải tích 1");
        setBaseline(b);
        setSimulated({ ...b, studytime: Math.min(4, b.studytime + 1), absences: Math.max(0, b.absences - 2) });
      }
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadInitial();
  }, []);

  // Debounced real ML inference via POST /api/ai/simulate
  useEffect(() => {
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      setBusy(true);
      try {
        const res = await apiFetch("/api/ai/simulate", {
          method: "POST",
          body: { subject_name: subjectName, baseline, simulated },
        });
        setResult(res);
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        setBusy(false);
      }
    }, 350);
    return () => clearTimeout(debounceRef.current);
  }, [baseline, simulated, subjectName]);

  const applyPreset = (type) => {
    if (type === "keep") setSimulated({ ...baseline });
    if (type === "study") setSimulated({ ...baseline, studytime: 4, absences: 0 });
    if (type === "midterm") setSimulated({ ...baseline, g2: Math.min(10, +(Number(baseline.g2) + 2).toFixed(1)), studytime: Math.min(4, baseline.studytime + 1) });
    if (type === "intensive") setSimulated({ ...baseline, g1: Math.min(10, +(Number(baseline.g1) + 1.5).toFixed(1)), g2: Math.min(10, +(Number(baseline.g2) + 2.5).toFixed(1)), studytime: 4, absences: 0 });
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!saveName.trim()) return;
    try {
      await apiFetch("/api/ai/scenarios", {
        method: "POST",
        body: { name: saveName.trim(), subject_name: subjectName, baseline, simulated },
      });
      showToast("Đã lưu kịch bản mô phỏng!", "success");
      setSaveName("");
      setScenarios(await apiFetch("/api/ai/scenarios"));
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  const chartData = result
    ? [
        { name: "Hiện tại", risk: result.baseline.risk_score, color: "#64748b" },
        { name: "Kịch bản giả định", risk: result.simulated.risk_score, color: result.delta_risk < 0 ? "#10b981" : result.delta_risk > 0 ? "#f43f5e" : "#4f46e5" },
      ]
    : [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="card p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="badge bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300">
              <SlidersHorizontal className="w-3.5 h-3.5" /> AI What-If Simulator
            </span>
          </div>
          <h2 className="text-xl font-extrabold">Mô phỏng cải thiện học tập</h2>
          <p className="text-xs text-slate-500">
            Thử điều chỉnh các yếu tố đầu vào để xem mô hình Học máy dự đoán thế nào. Thao tác mô phỏng <strong>không ghi đè</strong> điểm thực tế của bạn.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => applyPreset("keep")} className="btn-secondary py-2 text-xs">Duy trì hiện tại</button>
          <button onClick={() => applyPreset("study")} className="btn-secondary py-2 text-xs">Tăng tự học</button>
          <button onClick={() => applyPreset("midterm")} className="btn-secondary py-2 text-xs">Cải thiện điểm Đợt 2</button>
          <button onClick={() => applyPreset("intensive")} className="btn-primary py-2 text-xs"><Sparkles className="w-3.5 h-3.5" /> Ôn thi tích cực</button>
        </div>
      </div>

      {/* 2-Column Simulator */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Controls */}
        <div className="lg:col-span-5 space-y-4">
          <div className="card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-emerald-700 dark:text-emerald-300">
                1. Yếu tố thực tế có thể cải thiện
              </h3>
              <button onClick={() => setSimulated({ ...baseline })} className="text-xs text-brand-600 hover:underline flex items-center gap-1 font-semibold">
                <RotateCcw className="w-3.5 h-3.5" /> Khôi phục gốc
              </button>
            </div>

            <div className="space-y-2">
              <div className="flex justify-between text-xs font-semibold">
                <span>Thời gian tự học hàng tuần</span>
                <span className="text-brand-600">{STUDYTIME_LABELS[simulated.studytime]}</span>
              </div>
              <input
                type="range" min={1} max={4} step={1}
                value={simulated.studytime}
                onChange={(e) => setSimulated({ ...simulated, studytime: Number(e.target.value) })}
                className="w-full accent-brand-600"
              />
            </div>

            <div className="space-y-2">
              <div className="flex justify-between text-xs font-semibold">
                <span>Số buổi nghỉ học</span>
                <span className="text-brand-600">{simulated.absences} buổi (gốc: {baseline.absences})</span>
              </div>
              <div className="flex items-center gap-3">
                <input
                  type="range" min={0} max={30} step={1}
                  value={Math.min(30, simulated.absences)}
                  onChange={(e) => setSimulated({ ...simulated, absences: Number(e.target.value) })}
                  className="flex-1 accent-brand-600"
                />
                <input
                  type="number" min={0} className="input-field py-1.5 w-20 text-xs"
                  value={simulated.absences}
                  onChange={(e) => setSimulated({ ...simulated, absences: Math.max(0, Number(e.target.value || 0)) })}
                />
              </div>
            </div>
          </div>

          <div className="card p-5 space-y-4">
            <div>
              <h3 className="text-sm font-bold text-amber-700 dark:text-amber-300">
                2. Kịch bản giả định (Khám phá mô hình)
              </h3>
              <p className="text-[11px] text-slate-500 mt-0.5">
                Các biến quá khứ chỉ dùng để so sánh giả định, không ngụ ý có thể thay đổi lịch sử đã xảy ra.
              </p>
            </div>

            <div className="space-y-2">
              <div className="flex justify-between text-xs font-semibold">
                <span>Điểm đợt 1 giả định (thang 10)</span>
                <span className="text-brand-600">{simulated.g1} (gốc: {baseline.g1})</span>
              </div>
              <div className="flex items-center gap-3">
                <input
                  type="range" min={0} max={10} step={0.5}
                  value={simulated.g1}
                  onChange={(e) => setSimulated({ ...simulated, g1: Number(e.target.value) })}
                  className="flex-1 accent-brand-600"
                />
                <input
                  type="number" min={0} max={10} step={0.5} className="input-field py-1.5 w-20 text-xs"
                  value={simulated.g1}
                  onChange={(e) => setSimulated({ ...simulated, g1: Math.min(10, Math.max(0, Number(e.target.value || 0))) })}
                />
              </div>
            </div>

            <div className="space-y-2">
              <div className="flex justify-between text-xs font-semibold">
                <span>Điểm đợt 2 / giữa kỳ giả định (thang 10)</span>
                <span className="text-brand-600">{simulated.g2} (gốc: {baseline.g2})</span>
              </div>
              <div className="flex items-center gap-3">
                <input
                  type="range" min={0} max={10} step={0.5}
                  value={simulated.g2}
                  onChange={(e) => setSimulated({ ...simulated, g2: Number(e.target.value) })}
                  className="flex-1 accent-brand-600"
                />
                <input
                  type="number" min={0} max={10} step={0.5} className="input-field py-1.5 w-20 text-xs"
                  value={simulated.g2}
                  onChange={(e) => setSimulated({ ...simulated, g2: Math.min(10, Math.max(0, Number(e.target.value || 0))) })}
                />
              </div>
            </div>

            <div className="space-y-2">
              <div className="flex justify-between text-xs font-semibold">
                <span>Số lần chưa đạt giả định (≥ 0)</span>
                <span className="text-brand-600">{simulated.failures} lần (gốc: {baseline.failures})</span>
              </div>
              <input
                type="number" min={0} step={1} className="input-field py-1.5 text-xs"
                value={simulated.failures}
                onChange={(e) => setSimulated({ ...simulated, failures: Math.max(0, Number(e.target.value || 0)) })}
              />
            </div>
          </div>

          <form onSubmit={handleSave} className="card p-4 flex gap-2">
            <input
              className="input-field py-2 text-xs"
              placeholder="Đặt tên để lưu kịch bản này..."
              value={saveName}
              onChange={(e) => setSaveName(e.target.value)}
            />
            <button type="submit" className="btn-primary py-2 text-xs shrink-0">
              <BookmarkPlus className="w-4 h-4" /> Lưu
            </button>
          </form>
        </div>

        {/* Right Live Model Output */}
        <div className="lg:col-span-7 space-y-4">
          {result && (
            <div className="card p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-base font-extrabold flex items-center gap-2">
                  <BrainCircuit className="w-5 h-5 text-brand-600" />
                  Kết quả dự đoán trực tiếp từ mô hình
                </h3>
                {busy && <span className="text-xs text-brand-600 animate-pulse font-semibold">Đang tính toán...</span>}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
                  <p className="text-xs text-slate-500">Rủi ro hiện tại</p>
                  <p className="text-2xl font-extrabold mt-1">{result.baseline.risk_score}%</p>
                  <div className="mt-2"><RiskBadge level={result.baseline.risk_level} /></div>
                </div>
                <div className="p-4 rounded-xl bg-brand-50/70 dark:bg-brand-950/40 border border-brand-200/70 dark:border-brand-800">
                  <p className="text-xs text-brand-700 dark:text-brand-300 font-semibold">Rủi ro giả định</p>
                  <p className="text-2xl font-extrabold text-brand-700 dark:text-brand-300 mt-1">{result.simulated.risk_score}%</p>
                  <div className="mt-2"><RiskBadge level={result.simulated.risk_level} /></div>
                </div>
                <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
                  <p className="text-xs text-slate-500">Chênh lệch</p>
                  <p className={`text-2xl font-extrabold mt-1 flex items-center gap-1 ${result.delta_risk < 0 ? "text-emerald-600" : result.delta_risk > 0 ? "text-rose-600" : "text-slate-600"}`}>
                    {result.delta_risk < 0 ? <TrendingDown className="w-5 h-5" /> : result.delta_risk > 0 ? <TrendingUp className="w-5 h-5" /> : null}
                    {result.delta_risk > 0 ? `+${result.delta_risk}%` : `${result.delta_risk}%`}
                  </p>
                  <p className="text-[11px] text-slate-500 mt-1">
                    {result.delta_risk < 0 ? "Giảm nguy cơ theo mô hình" : result.delta_risk > 0 ? "Tăng nguy cơ theo mô hình" : "Không đổi vùng dự đoán"}
                  </p>
                </div>
              </div>

              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} layout="vertical" margin={{ left: 20, right: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
                    <YAxis type="category" dataKey="name" width={125} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="risk" name="Chỉ số rủi ro (%)" radius={[0, 8, 8, 0]} barSize={32}>
                      {chartData.map((entry, idx) => <Cell key={idx} fill={entry.color} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {result.same_region_note && (
                <div className="p-3.5 rounded-xl bg-brand-50/70 dark:bg-brand-950/30 border border-brand-200 dark:border-brand-800 text-xs text-brand-800 dark:text-brand-200 flex gap-2">
                  <Info className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{result.same_region_note}</span>
                </div>
              )}

              {result.simulated.warnings?.length > 0 && (
                <div className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-xs text-amber-800 dark:text-amber-200 space-y-1">
                  {result.simulated.warnings.map((w, i) => (
                    <p key={i} className="flex gap-2"><AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" /><span>{w}</span></p>
                  ))}
                </div>
              )}

              <p className="text-[11px] text-slate-400 flex items-start gap-1.5">
                <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                <span>{result.disclaimer}</span>
              </p>
            </div>
          )}

          {scenarios.length > 0 && (
            <div className="card p-5 space-y-3">
              <h4 className="text-sm font-bold">Kịch bản đã lưu ({scenarios.length})</h4>
              <div className="space-y-2">
                {scenarios.map((s) => (
                  <div key={s.id} className="p-3 rounded-xl border border-slate-100 dark:border-slate-800 flex items-center justify-between gap-2 text-xs">
                    <div>
                      <p className="font-bold">{s.name}</p>
                      <p className="text-slate-500">
                        {s.baseline_risk}% → <strong>{s.simulated_risk}%</strong> ({s.delta_risk > 0 ? `+${s.delta_risk}%` : `${s.delta_risk}%`}) · {formatDateTime(s.created_at)}
                      </p>
                    </div>
                    <button
                      onClick={async () => {
                        await apiFetch(`/api/ai/scenarios/${s.id}`, { method: "DELETE" });
                        setScenarios(scenarios.filter((x) => x.id !== s.id));
                      }}
                      className="p-1.5 text-rose-500 hover:bg-rose-50 rounded-lg"
                      title="Xóa kịch bản"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
