"""Small paired measurements and learner-authored progress reports."""

import csv
import hashlib
import io
import math
from statistics import fmean

from fastapi import APIRouter, Form, UploadFile

import core

router = APIRouter()


def reopen(g):
    if "summary" in g:
        g.setdefault("summaries", []).append(g.pop("summary"))


def evidence(g):
    return bool(
        g.get("progress")
        or g["claims"]
        or g.get("observation")
        or (g.get("measurement") or {}).get("origin") == "user"
    )


def measure(raw, unit, origin):
    core.require(0 < len(raw) <= 1000000, "Chọn CSV có nội dung, tối đa 1 MB.")
    core.require(
        origin in ("user", "illustrative") and 1 <= len(unit.strip()) <= 60,
        "Chọn nguồn và ghi đơn vị chung.",
    )
    try:
        data = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Hãy lưu lại CSV dưới dạng UTF-8.") from exc
    rows = csv.reader(
        io.StringIO(data),
        delimiter=";" if ";" in data.partition("\n")[0] else ",",
        strict=True,
    )
    labels = [s.strip() for s in next(rows, [])]
    core.require(
        len(labels) == 3
        and len(set(labels)) == 3
        and all(0 < len(x) <= 80 for x in labels),
        "Cần ba tên cột khác nhau cho mã, cách cũ và cách mới.",
    )
    seen = set()
    points = []
    for i, row in enumerate(rows, 2):
        core.require(i <= 10001, "Tối đa 10.000 cặp.")
        core.require(
            len(row) == 3
            and 0 < len(row[0].strip()) <= 100
            and row[0].strip() not in seen,
            f"Dòng {i} cần đúng ba ô và mã riêng, không được trùng.",
        )
        key = row[0].strip()
        seen.add(key)
        try:
            a, b = map(float, row[1:])
            if not all(map(math.isfinite, [a, b, b - a])):
                raise ValueError
        except ValueError as exc:
            raise ValueError(
                f"Dòng {i} cần hai số hữu hạn. Dùng dấu chấm thập phân."
            ) from exc
        points.append({"id": key, "a": a, "b": b, "delta": b - a})
    core.require(points, "Cần ít nhất một cặp số.")

    def change(p):
        return p["delta"]

    try:
        means = {k: fmean(p[k] for p in points) for k in ("a", "b", "delta")}
    except OverflowError as exc:
        raise ValueError("Số quá lớn để tính trung bình.") from exc
    return {
        **means,
        "labels": labels,
        "unit": unit.strip(),
        "count": len(points),
        "minimum": min(points, key=change),
        "maximum": max(points, key=change),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "origin": origin,
        "at": core.now(),
    }


@router.post("/api/paired")
def paired(
    file: UploadFile,
    rev: int = Form(...),
    unit: str = Form(...),
    origin: str = Form(...),
):
    core.require((file.filename or "").lower().endswith(".csv"), "Chọn tệp .csv.")
    result = measure(file.file.read(1000001), unit, origin)
    with core.connect() as db:
        s = core.state(db)
        core.require(
            s["workspace"] == "personal" and s["rev"] == rev,
            "Hồ sơ đã đổi, hãy tải lại.",
        )
        g = s["personal"]
        core.require(
            g.get("profile") and not g.get("paused"),
            "Hãy chọn hoặc tiếp tục đề tài trước.",
        )
        reopen(g)
        g.pop("next_action", None)
        if "measurement" in g:
            g.setdefault("measurements", []).append(g["measurement"])
        g["measurement"] = result
        core.save(db, s)
        return {"rev": s["rev"]}


def notes(g):
    lines = []
    if m := g.get("measurement"):
        if m["origin"] == "illustrative":
            lines.append("CSV minh họa đã được loại khỏi kết quả.")
        else:
            _, before, after = m["labels"]
            lines.extend(
                [
                    "## CSV do người dùng cung cấp · thống kê mô tả",
                    f"{m['count']} cặp ({m['unit']}). Trung bình {before} = {m['a']:.6g}, {after} = {m['b']:.6g}. Chênh lệch trung bình (sau − trước) = {m['delta']:.6g}.",
                    f"Nhỏ nhất {m['minimum']['delta']:.6g} ({m['minimum']['id']}), lớn nhất {m['maximum']['delta']:.6g} ({m['maximum']['id']}). Chưa kiểm định.",
                    "SHA-256 " + m["sha256"],
                ]
            )
    if r := g.get("summary"):
        lines.extend(
            [
                "## Bản tiến độ do bạn viết · chưa phải kết luận nghiên cứu",
                r["finding"],
                "Giới hạn · " + r["limitation"],
            ]
        )
    return lines
