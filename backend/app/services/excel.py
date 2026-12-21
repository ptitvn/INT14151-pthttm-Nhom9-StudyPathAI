"""Excel/CSV import & safe export utilities."""

import csv
import io
import zipfile
from typing import Any
import openpyxl
from fastapi import HTTPException
from app.core.config import settings
from app.core.security import sanitize_csv_cell


def read_excel_rows(raw: bytes, max_rows: int = 200) -> list[dict[str, Any]]:
    if len(raw) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(400, "Tệp vượt quá dung lượng cho phép (tối đa 5MB).")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            total_uncompressed = sum(i.file_size for i in z.infolist())
            if total_uncompressed > 25_000_000:
                raise HTTPException(400, "Tệp Excel giải nén quá lớn.")
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        ws = wb.active
        all_rows = list(ws.iter_rows(max_row=max_rows + 1, values_only=True))
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Không thể đọc tệp Excel. Vui lòng dùng định dạng .xlsx hợp lệ.")

    if len(all_rows) < 2:
        raise HTTPException(400, "Tệp Excel cần có dòng tiêu đề và ít nhất 1 dòng dữ liệu.")

    headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(all_rows[0])]
    records = []
    for row in all_rows[1:]:
        if not any(cell is not None and str(cell).strip() != "" for cell in row):
            continue
        records.append({headers[i]: row[i] if i < len(row) else None for i in range(len(headers))})
    return records


def read_csv_rows(raw: bytes, max_rows: int = 200) -> list[dict[str, Any]]:
    if len(raw) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(400, "Tệp vượt quá dung lượng cho phép (tối đa 5MB).")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(400, "Tệp CSV cần mã hóa UTF-8.")
    reader = csv.DictReader(io.StringIO(text))
    rows = []
    for i, r in enumerate(reader):
        if i >= max_rows:
            break
        rows.append({(k or "").strip(): v for k, v in r.items()})
    return rows


def build_csv_bytes(headers: list[str], rows: list[list[Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([sanitize_csv_cell(v) for v in row])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")
