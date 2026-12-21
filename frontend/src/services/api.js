/**
 * StudyPath AI API helper (cookie auth + X-Study CSRF header).
 */
export async function apiFetch(path, options = {}) {
  const { method = "GET", body, raw = false } = options;
  const headers = {
    "X-Study": "1",
    ...(options.headers || {}),
  };

  let finalBody = body;
  if (body instanceof FormData) {
    // Let browser set multipart boundary
  } else if (body instanceof Blob || body instanceof File) {
    headers["Content-Type"] = "application/octet-stream";
  } else if (body !== undefined && body !== null) {
    headers["Content-Type"] = "application/json";
    finalBody = JSON.stringify(body);
  }

  const res = await fetch(path.startsWith("/") ? path : `/api/${path}`, {
    method,
    headers,
    body: method === "GET" || method === "HEAD" ? undefined : finalBody,
    credentials: "same-origin",
  });

  if (raw) return res;

  let data = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!res.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg || "Dữ liệu không hợp lệ").join("; ")
      : typeof detail === "string"
        ? detail
        : `Đã xảy ra lỗi (HTTP ${res.status}).`;
    const err = new Error(message);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const ROLE_LABELS = {
  STUDENT: "Sinh viên",
  LECTURER: "Giảng viên",
  ADVISOR: "Cố vấn học tập",
  ADMIN: "Quản trị viên",
};

export const STUDYTIME_LABELS = {
  1: "Dưới 2 giờ/tuần",
  2: "2–5 giờ/tuần",
  3: "5–10 giờ/tuần",
  4: "Trên 10 giờ/tuần",
};

export const SCALE_LABELS = {
  SCALE_4: "Thang điểm 4",
  SCALE_10: "Thang điểm 10",
  SCALE_20: "Thang điểm 20",
  SCALE_100: "Thang điểm 100",
  LETTER: "Thang điểm chữ",
  CUSTOM: "Tùy chỉnh",
};

export const STATUS_LABELS = {
  IN_PROGRESS: "Đang học",
  COMPLETED: "Hoàn thành",
  FAILED: "Chưa đạt",
  WITHDRAWN: "Đã rút",
  ARCHIVED: "Lưu trữ",
};

export const DIFFICULTY_LABELS = {
  EASY: "Dễ",
  MEDIUM: "Trung bình",
  HARD: "Khó",
};

export function formatDate(iso) {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleDateString("vi-VN", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

export function formatDateTime(iso) {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString("vi-VN", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

export function homePathByRole(role) {
  switch (role) {
    case "ADMIN":
      return "/admin";
    case "LECTURER":
      return "/lecturer";
    case "ADVISOR":
      return "/advisor";
    default:
      return "/student/dashboard";
  }
}
