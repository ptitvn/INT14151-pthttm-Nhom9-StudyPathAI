import React, { useState as state, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  GraduationCap,
  ChartNoAxesCombined,
  ArrowRight,
  LogOut,
  BookOpen,
  Users,
  Settings,
  Download,
  Activity,
  Flag,
  CalendarDays,
  CheckCircle2,
  History,
  Upload,
  ChevronRight,
  ClipboardPen,
  LayoutDashboard,
  Target,
} from "lucide-react";
const roles = { student: "Sinh viên", advisor: "Cố vấn", admin: "Quản trị" };
const topics = ["Hàm số", "Đạo hàm", "Xác suất", "Hình học"];
const time = ["Dưới 2 giờ", "2 đến dưới 5 giờ", "5 đến 10 giờ", "Trên 10 giờ"];
const initial = { g1: 6, g2: 7, studytime: 2, failures: 0, topic: "Đạo hàm" };
const date = (d) =>
  new Date(d).toLocaleString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
const level = (r) =>
  r >= 50 ? "Cần hỗ trợ" : r >= 25 ? "Theo dõi" : "Ổn định";
async function api(url, method = "GET", body) {
  let res = await fetch("/api/" + url, {
    method,
    headers: {
      "X-Study": "1",
      "Content-Type":
        body instanceof File ? "application/octet-stream" : "application/json",
    },
    body: body instanceof File ? body : JSON.stringify(body),
  });
  let data = await res.json();
  if (!res.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Kiểm tra dữ liệu nhập và độ dài mật khẩu.",
    );
  return data;
}
function Brand() {
  return (
    <strong className="brand">
      <GraduationCap size={32} />
      StudyPath <em>AI</em>
    </strong>
  );
}
function Login({ refresh, act, demo }) {
  const [reg, set] = state(false);
  const login = async (f) => {
    if (reg && f.name) await api("register", "POST", f);
    await api("login", "POST", f);
    await refresh();
  };
  return (
    <div className="welcome">
      <section className="cover">
        <Brand />
        <div>
          <small>HỆ THỐNG HỖ TRỢ HỌC TẬP</small>
          <h1>
            Biết mình ở đâu.
            <br />
            <span>Biết bước tiếp theo.</span>
          </h1>
          <p>
            Đánh giá kết quả môn Toán, nhận lộ trình 4 tuần và cùng cố vấn theo
            dõi tiến độ.
          </p>
        </div>
        <img src="/hill.svg" alt="" />
      </section>
      <section className="entry">
        <div>
          <h2>{reg ? "Tạo tài khoản sinh viên" : "Chào bạn trở lại"}</h2>
          <p>
            {reg
              ? "Dùng tên đăng nhập riêng cho bản thử nghiệm."
              : "Đăng nhập để mở không gian học tập của bạn."}
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              act(() => login(Object.fromEntries(new FormData(e.target))));
            }}
          >
            {reg && (
              <label>
                Họ và tên
                <input name="name" minLength="2" required />
              </label>
            )}
            <label>
              Tên đăng nhập
              <input
                required
                name="login"
                pattern="[A-Za-z0-9_.]{2,32}"
                placeholder="Ví dụ: dong"
              />
            </label>
            <label>
              Mật khẩu
              <input
                required
                name="password"
                minLength="8"
                type="password"
                placeholder="Ít nhất 8 ký tự"
              />
            </label>
            <button>
              {reg ? "Đăng ký" : "Đăng nhập"} <ArrowRight />
            </button>
          </form>
          <button className="link" onClick={() => set(!reg)}>
            {reg ? "Quay lại đăng nhập" : "Chưa có tài khoản? Đăng ký"}
          </button>
          {demo && (
            <>
              <div className="split">TRẢI NGHIỆM NHANH</div>
              <div className="row">
                {[
                  [BookOpen, "dong", "Sinh viên"],
                  [Users, "gv", "Cố vấn"],
                  [Settings, "admin", "Quản trị"],
                ].map(([Icon, l, n]) => (
                  <button
                    key={l}
                    className="white demo"
                    onClick={() =>
                      act(() => login({ login: l, password: "Study@123" }))
                    }
                  >
                    <Icon />
                    {n}
                  </button>
                ))}
              </div>
            </>
          )}
          <footer>
            Minh họa với dữ liệu UCI • Không nhập thông tin nhạy cảm.
          </footer>
        </div>
      </section>
    </div>
  );
}
function Input({ act, refresh, go, latest }) {
  const [p, set] = state(latest?.profile || initial);
  return (
    <section className="panel">
      <div className="bar">
        <h3>Thông tin môn Toán</h3>
        <a href="/mau.xlsx">Tải mẫu Excel</a>
      </div>
      <p>
        Nhập điểm theo thang 10, bước 0,5. Điểm được quy đổi sang thang 20 của
        bộ dữ liệu.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          act(async () => {
            await api("analyze", "POST", p);
            await refresh();
            go(0);
          }, "Đã tạo lộ trình mới");
        }}
      >
        <div className="fields">
          {[
            ["g1", "Điểm đợt 1"],
            ["g2", "Điểm đợt 2"],
            ["studytime", "Tự học mỗi tuần", time],
            ["failures", "Số lần chưa đạt trước đây", [0, 1, 2, 3]],
            ["topic", "Chủ đề muốn ôn", topics],
          ].map(([k, n, opts]) => (
            <label key={k}>
              {n}
              {opts ? (
                <select
                  value={p[k]}
                  onChange={(e) =>
                    set({
                      ...p,
                      [k]: k === "topic" ? e.target.value : +e.target.value,
                    })
                  }
                >
                  {opts.map((o, i) => (
                    <option key={o} value={k === "studytime" ? i + 1 : o}>
                      {o}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  required
                  min={0}
                  max={10}
                  step=".5"
                  value={p[k]}
                  onChange={(e) => set({ ...p, [k]: e.target.value })}
                />
              )}
            </label>
          ))}
          <label>
            Hoặc nhập từ Excel
            <input
              type="file"
              accept=".xlsx"
              onChange={(e) => {
                const file = e.target.files[0];
                if (file)
                  act(
                    async () => set(await api("import", "POST", file)),
                    "Đã đọc dòng thứ hai",
                  );
              }}
            />
          </label>
        </div>
        <div className="row">
          <button
            type="button"
            className="white"
            onClick={() =>
              set({ ...initial, g1: 5, g2: 3, studytime: 1, failures: 1 })
            }
          >
            Thử hồ sơ cần hỗ trợ
          </button>
          <button>
            Phân tích & lập lộ trình <ArrowRight />
          </button>
        </div>
      </form>
    </section>
  );
}
function Quiz({ item }) {
  const [pick, set] = state(null);
  return (
    <div className="quiz">
      <h3>Tự kiểm tra</h3>
      <p>{item[0]}</p>
      <div className="row">
        {item[1].map((ans, i) => (
          <button
            className={pick === i ? "" : "white"}
            key={i}
            onClick={() => set(i)}
          >
            {ans}
          </button>
        ))}
      </div>
      {pick !== null && (
        <p>
          {pick === item[2] ? "Chính xác! " : "Thử lại nhé. "}
          {item[3]}
        </p>
      )}
    </div>
  );
}
function Plan({ r, student, act, refresh }) {
  const [week, W] = state(0);
  return (
    <div className="columns">
      <section className="panel">
        <div className="bar">
          <h3>Lộ trình 4 tuần</h3>
          <b>{r.done.length}/4 hoàn thành</b>
        </div>
        <progress value={r.done.length} max={4} />
        {r.plan.map((t, i) => (
          <label
            className={"task " + (r.done.includes(i) ? "done" : "")}
            key={i}
          >
            <input
              type="checkbox"
              checked={r.done.includes(i)}
              disabled={!student}
              onChange={(e) =>
                act(async () => {
                  await api(
                    "progress/" +
                      r.id +
                      "/" +
                      i +
                      "?checked=" +
                      e.target.checked,
                    "PUT",
                  );
                  await refresh();
                })
              }
            />
            <div>
              <b>
                Tuần {i + 1} ·{" "}
                {["Củng cố", "Luyện tập", "Vận dụng", "Đánh giá"][i]}
              </b>
              <p>{t}</p>
            </div>
          </label>
        ))}
        {student && <Quiz key={r.id} item={r.exercise} />}
      </section>
      <div>
        <section className="panel">
          <h3>{student ? "Kết quả phân tích" : r.name}</h3>
          <p>
            {date(r.created)} · {r.profile.topic}
          </p>
          <div
            className={"gauge " + (r.risk >= 50 ? "hot" : "")}
            style={{ "--p": r.risk + "%" }}
          >
            <strong>{r.risk}%</strong>
          </div>
          <center>
            <b>{level(r.risk)}</b>
            <p>Điểm rủi ro chưa đạt môn</p>
          </center>
          <p>
            Đợt 1 → đợt 2{" "}
            <b>
              {r.profile.g1} → {r.profile.g2}
            </b>{" "}
            / 10
            <br />
            Tự học {time[r.profile.studytime - 1].toLowerCase()}/tuần ·{" "}
            {r.profile.failures} lần chưa đạt
          </p>
          <p>
            Mức hiện tại theo điểm đợt 2 ·{" "}
            <b>
              {r.profile.g2 >= 8
                ? "Nâng cao"
                : r.profile.g2 >= 5
                  ? "Cơ bản"
                  : "Cần củng cố"}
            </b>
          </p>
          <small>Phiên bản {r.version}</small>
        </section>
        <section className="panel">
          <h3>Ghi chú của cố vấn</h3>
          {student ? (
            <p>{r.note || "Chưa có nhận xét cho lần đánh giá này."}</p>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const f = Object.fromEntries(new FormData(e.target));
                act(async () => {
                  await api("feedback/" + r.id, "PUT", f);
                  await refresh();
                }, "Đã lưu tư vấn");
              }}
            >
              <textarea
                maxLength={450}
                name="note"
                defaultValue={r.note}
                placeholder="Nhập nhận xét"
              />
              <select
                name="week"
                value={week}
                onChange={(e) => W(+e.target.value)}
              >
                {r.plan.map((_, i) => (
                  <option value={i} key={i}>
                    Sửa tuần {i + 1}
                  </option>
                ))}
              </select>
              <textarea
                name="task"
                key={week}
                maxLength="180"
                placeholder={r.plan[week]}
              />
              <button>Lưu tư vấn</button>
            </form>
          )}
        </section>
      </div>
    </div>
  );
}
function Models({ report: r }) {
  const [name, set] = state(r.best),
    m = r.rows.find((a) => a.name === name);
  return (
    <>
      <section className="panel">
        <div className="bar">
          <h3>So sánh 4 mô hình</h3>
          <b>
            {r.train} huấn luyện · {r.test} kiểm thử
          </b>
        </div>
        <p>
          Chọn {r.best} theo F1 trung bình của 5 lượt kiểm định chéo trên tập
          huấn luyện. Các cột còn lại đo trên tập kiểm thử riêng.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Mô hình",
                  "F1 CV",
                  "Accuracy",
                  "Precision",
                  "Recall",
                  "F1 test",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {r.rows.map((a) => (
                <tr key={a.name} className={a.name === name ? "picked" : ""}>
                  <td>
                    <button className="link" onClick={() => set(a.name)}>
                      {a.name}
                      {a.name === r.best ? " ★" : ""}
                    </button>
                  </td>
                  {["cv", "accuracy", "precision", "recall", "f1"].map((k) => (
                    <td key={k}>{(a[k] * 100).toFixed(1)}%</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <div className="fields">
        <section className="panel">
          <h3>Ma trận nhầm lẫn</h3>
          <p>{name} · Chọn tên mô hình để thay đổi.</p>
          <table>
            <thead>
              <tr>
                <th>Thực tế</th>
                <th>Dự đoán đạt</th>
                <th>Chưa đạt</th>
              </tr>
            </thead>
            <tbody>
              {m.matrix.map((v, i) => (
                <tr key={i}>
                  <td>{i ? "Chưa đạt" : "Đạt"}</td>
                  {v.map((x, j) => (
                    <td key={j} className={i === j ? "picked" : ""}>
                      {x}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <section className="panel">
          <h3>Giới hạn của mô hình</h3>
          <p>
            395 học sinh môn Toán tại Bồ Đào Nha. Nhãn 1 là điểm cuối kỳ dưới
            10/20. Mô hình dùng điểm hai đợt đầu, mức tự học và số lần chưa đạt.
          </p>
          <p>
            Điểm rủi ro chưa hiệu chuẩn. Chủ đề do người dùng chọn. Lộ trình do
            quy tắc tạo và cố vấn có thể điều chỉnh.
          </p>
          <a href="https://doi.org/10.24432/C5TG7T">
            UCI Student Performance ↗
          </a>
        </section>
      </div>
    </>
  );
}
function App() {
  const [d, D] = state(null),
    [page, P] = state(0),
    [id, ID] = state(null),
    [msg, M] = state(""),
    [search, Q] = state(""),
    [filter, F] = state(false),
    [demo, B] = state(false),
    [busy, L] = state(false);
  const refresh = async () => D(await api("home"));
  const go = (i) => {
    P(i);
    ID(null);
    Q("");
    F(false);
    window.scrollTo(0, 0);
  };
  const act = async (fn, ok) => {
    if (busy) return;
    L(true);
    try {
      await fn();
      if (ok) M(ok);
    } catch (e) {
      M(e.message);
      if (e.message.includes("đăng nhập lại")) D(null);
    } finally {
      L(false);
    }
  };
  useEffect(() => {
    fetch("/health")
      .then((x) => x.json())
      .then((x) => B(x.demo));
    refresh().catch(() => {});
  }, []);
  useEffect(() => {
    const t = setTimeout(() => M(""), 3600);
    return () => clearTimeout(t);
  }, [msg]);
  const toast = (
    <>
      {msg && <div role="status">{msg}</div>}
      {busy && <div className="wait" />}
    </>
  );
  if (!d)
    return (
      <>
        <Login {...{ act, refresh, demo }} />
        {toast}
      </>
    );
  const { user: u, history: h, report } = d,
    s = u.role === "student",
    admin = u.role === "admin";
  const nav = s
    ? [
        [LayoutDashboard, "Tổng quan"],
        [ClipboardPen, "Đánh giá mới"],
        [History, "Lịch sử"],
        [Activity, "Mô hình AI"],
      ]
    : [
        [Users, "Lớp học"],
        [History, "Lịch sử"],
        [Activity, "Mô hình AI"],
        ...(admin ? [[Settings, "Hệ thống"]] : []),
      ];
  const title = nav[page]?.[1],
    a = h[0],
    r = h.find((x) => x.id === id);
  const all =
    title === "Lớp học"
      ? h.filter((x, i) => i === h.findIndex((y) => x.login === y.login))
      : h;
  const list = all.filter(
    (x) =>
      (x.name + " " + x.login).toLowerCase().includes(search.toLowerCase()) &&
      (!filter || x.risk >= 50),
  );
  return (
    <>
      <header>
        <Brand />
        <nav>
          {nav.map(([Icon, n], i) => (
            <button
              key={n}
              className={i === page ? "active" : ""}
              onClick={() => go(i)}
            >
              <Icon />
              {n}
            </button>
          ))}
        </nav>
        <div className="row">
          <div className="who">
            {u.name}
            <small>{roles[u.role]}</small>
          </div>
          <button
            className="white"
            aria-label="Đăng xuất"
            onClick={() =>
              act(async () => {
                await api("logout", "POST");
                go(0);
                D(null);
              })
            }
          >
            <LogOut />
          </button>
        </div>
      </header>
      <main>
        {r ? (
          <>
            <button className="link" onClick={() => ID(null)}>
              ← Quay lại {title.toLowerCase()}
            </button>
            <Plan {...{ r, student: s, act, refresh }} />
          </>
        ) : (
          <>
            {page === 0 ? (
              <div className="hero">
                <div>
                  <small>
                    TOÁN HỌC &nbsp; / &nbsp; {roles[u.role].toUpperCase()}
                  </small>
                  <h2>
                    {s
                      ? "Chào " + u.name.split(" ").at(-1) + ", cùng học nhé!"
                      : "Theo dõi lớp học"}
                  </h2>
                  <p>
                    {s
                      ? a
                        ? "Bạn đã hoàn thành " +
                          a.done.length +
                          " trong 4 tuần ôn tập " +
                          a.profile.topic.toLowerCase() +
                          "."
                        : "Nhập điểm để nhận kế hoạch học tập đầu tiên."
                      : all.length +
                        " người đã đánh giá · " +
                        all.filter((x) => x.risk >= 50).length +
                        " người cần hỗ trợ"}
                  </p>
                  {s ? (
                    <button onClick={() => go(1)}>
                      Đánh giá mới <ArrowRight />
                    </button>
                  ) : (
                    <button onClick={() => act(refresh, "Đã cập nhật")}>
                      Cập nhật danh sách
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <h2>{title}</h2>
            )}
            {page === 0 && s && a && (
              <Plan {...{ r: a, student: s, act, refresh }} />
            )}
            {title === "Đánh giá mới" && (
              <Input {...{ act, refresh, go, latest: a }} />
            )}
            {(title === "Lịch sử" || title === "Lớp học") && (
              <>
                {title === "Lịch sử" && s && h.length > 0 && (
                  <section className="panel">
                    <h3>Điểm đợt 2 qua các lần nhập</h3>
                    <div className="chart">
                      {h
                        .slice(0, 10)
                        .reverse()
                        .map((x) => (
                          <button
                            key={x.id}
                            title={date(x.created)}
                            onClick={() => ID(x.id)}
                            style={{ height: 24 + x.profile.g2 * 10 }}
                          >
                            {x.profile.g2}
                          </button>
                        ))}
                    </div>
                  </section>
                )}
                <section className="panel">
                  <div className="bar">
                    <h3>{list.length} kết quả</h3>
                    <a href="/api/export">
                      <Download /> Xuất lịch sử CSV
                    </a>
                  </div>
                  {!s && (
                    <div className="row filters">
                      <input
                        placeholder="Tìm theo tên hoặc tài khoản"
                        value={search}
                        onChange={(e) => Q(e.target.value)}
                      />
                      <button
                        className={filter ? "" : "white"}
                        onClick={() => F(!filter)}
                      >
                        Cần hỗ trợ
                      </button>
                    </div>
                  )}
                  {list.map((x) => (
                    <button
                      className="record"
                      key={x.id}
                      onClick={() => {
                        ID(x.id);
                        window.scrollTo(0, 0);
                      }}
                    >
                      <div>
                        {s ? x.profile.topic : x.name}
                        <small>
                          {date(x.created)} · {x.login}
                        </small>
                      </div>
                      <span>{x.profile.g2}/10</span>
                      <em className={x.risk >= 50 ? "bad" : ""}>
                        {level(x.risk)} · {x.risk}%
                      </em>
                      <ChevronRight />
                    </button>
                  ))}
                  {!list.length && <p>Chưa có kết quả phù hợp.</p>}
                </section>
              </>
            )}
            {title === "Mô hình AI" && <Models report={report} />}
            {title === "Hệ thống" && (
              <section className="panel">
                <h3>
                  {report.best} · {report.version}
                </h3>
                <p>Kho mô hình · {d.versions.join(", ")}</p>
                <a href="/metrics">Chỉ số Prometheus ↗</a>
                <h3>Tài khoản ({d.accounts.length})</h3>
                {d.accounts.map((x) => (
                  <p className="bar" key={x.login}>
                    {x.name} ({x.login}) <b>{roles[x.role]}</b>
                    {x.role !== "admin" && (
                      <button
                        className="white"
                        onClick={() => {
                          if (
                            confirm(
                              "Đổi vai trò của " +
                                x.login +
                                " và đăng xuất tài khoản này?",
                            )
                          )
                            act(async () => {
                              await api(
                                "role/" +
                                  x.login +
                                  "?role=" +
                                  (x.role === "student"
                                    ? "advisor"
                                    : "student"),
                                "PUT",
                              );
                              await refresh();
                            });
                        }}
                      >
                        Đổi vai trò
                      </button>
                    )}
                  </p>
                ))}
              </section>
            )}
          </>
        )}
        <footer>
          StudyPath AI · Dữ liệu UCI THPT Bồ Đào Nha · Chỉ dùng để minh họa,
          chưa kiểm chứng tại PTIT.
        </footer>
      </main>
      {toast}
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
