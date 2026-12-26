import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import papers
from domain import ROOT, TASKS, draft, proposal
from guidance import InputError, expresses_doubt, open_items, validate_protocol

DATA = Path(os.environ.get("MENTOR_DATA", ROOT / "data"))
DATA.mkdir(exist_ok=True, parents=True)
lock = threading.RLock()


def now():
    return datetime.now(UTC).isoformat()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def initial(doc=None):
    if doc is None:
        import inquiry

        return {
            "stage": 0,
            "rev": 0,
            "done": False,
            "doc": None,
            "fields": {},
            "selected": [],
            "read": {},
            "evidence": {},
            "tasks": [],
            "protocols": [],
            "runs": [],
            "history": [],
            "chat": [],
            "queries": [],
            "invalid": [],
            "submissions": [],
            "workspace": "personal",
            "personal": inquiry.initial(),
        }
    return {
        "stage": 0,
        "rev": 0,
        "done": False,
        "doc": doc,
        "fields": {
            "profile": "Thực hiện cá nhân · Text2SQL Mức 1 · RTX 3050 6 GB · ngân sách cloud 0 đồng",
            "rq": doc["questions"][1][2],
            "hypothesis": "So với giữ toàn bộ lịch sử, lọc theo phụ thuộc giảm tỷ lệ dùng bộ nhớ lỗi thời ở R2 và giữ lại nhiều episode đúng hơn cách bỏ toàn bộ lịch sử cũ.",
            "gap": "Khi chỉ thay đổi cách tính doanh thu, bảng và cột vẫn tồn tại. Liệu lọc theo phụ thuộc quy tắc có nhận ra SQL cũ đã sai nghĩa?",
            "counter": "Cần tìm thêm công trình kiểm tra thay đổi ngữ nghĩa nghiệp vụ. Nếu chạy lại SQL với phản ví dụ đạt hiệu quả tương đương, lợi ích riêng của đồ thị cần được xem xét lại.",
            "plan": draft(),
        },
        "selected": [],
        "read": {},
        "evidence": {},
        "tasks": [],
        "protocols": [],
        "runs": [],
        "history": [],
        "chat": [],
        "queries": [],
        "invalid": [],
        "submissions": [],
    }


def init():
    with connect() as db:
        db.executescript("""
        create table if not exists project(id integer primary key, body text);
        create table if not exists papers(id text primary key,body text);
        create virtual table if not exists spans using fts5(paper unindexed,page unindexed,text);
        create table if not exists jobs(id text primary key,body text);
        """)
        if not db.execute("select id from project").fetchone():
            save(db, initial())
        else:
            s = state(db)
            if (
                s.get("workspace") is None
                and s.get("stage") == 0
                and not s.get("study")
                and not s.get("personal")
            ):
                import uuid

                (
                    DATA / ("before-onboarding-" + uuid.uuid4().hex + ".sqlite")
                ).write_bytes(db.serialize())
                import inquiry

                s["personal"] = inquiry.initial()
                s["workspace"] = "personal"
                save(db, s)


def attach_template(db, s):
    if s["doc"] is not None:
        return
    try:
        sample = initial(proposal())
    except (FileNotFoundError, StopIteration, IndexError) as exc:
        raise ValueError("Chưa mở được ví dụ. Hãy kiểm tra tệp đề xuất mẫu. Đề tài của bạn vẫn được giữ.") from exc
    for name in papers.papers:
        p = ROOT / "library" / (name + ".pdf")
        if p.exists() and p.stat().st_size:
            key = papers.index(db, p, name)
            sample["selected"].append(key)
    personal = s.get("personal")
    revision = s["rev"]
    s.update(sample)
    s["rev"] = revision
    if personal is not None:
        s["personal"] = personal


@contextmanager
def connect():
    with lock:
        db = sqlite3.connect(DATA / "mentor.sqlite", timeout=20)
        try:
            with db:
                yield db
        finally:
            db.close()


def state(db):
    return json.loads(db.execute("select body from project where id=1").fetchone()[0])


def save(db, s):
    s["rev"] += 1
    db.execute("insert or replace into project values(1,?)", (json.dumps(s),))


def catalog(db):
    return {k: json.loads(v) for k, v in db.execute("select id,body from papers")}


def log(s, action, detail):
    s["history"].append(
        {"stage": s["stage"], "action": action, "at": now(), "detail": detail}
    )


def revise(s, n):
    require(0 <= n <= s["stage"], "Chưa đến bước này.")
    log(
        s,
        "needs_revision",
        {
            "target": n,
            "study": deepcopy(s.get("study", {})),
            "fields": deepcopy(s["fields"]),
            "selected": s["selected"],
            "read": s["read"],
            "tasks": s["tasks"],
            "evidence": s["evidence"],
            "open_reads": s.get("open_reads", {}),
            "pending_tasks": s.get("pending_tasks", {}),
        },
    )
    s.update(stage=n, done=False, invalid=list(range(n, 9)))
    if n == 0 and "study" in s:
        s["study"]["editing_profile"] = True
    if n <= 6:
        s["tasks"] = []
        s["pending_tasks"] = {}
    if n <= 7:
        s["fields"].pop("conclusion", None)
    if n <= 3:
        s.update(read={}, evidence={}, open_reads={})


def advance(db, s, data):
    n = s["stage"]
    require(not s["done"], "Đã duyệt dàn ý.")
    f = s["fields"]

    def field(k):
        v = data.get(k)
        if not isinstance(v, str) or not 8 <= len(v.strip()) <= 5000:
            label = {
                "profile": "Phạm vi nghiên cứu",
                "rq": "Câu hỏi",
                "hypothesis": "Giả thuyết",
                "gap": "Khoảng trống",
                "counter": "Phản chứng",
                "conclusion": "Diễn giải",
            }[k]
            raise InputError(k, label + " cần từ 8 đến 5.000 ký tự.")
        f[k] = v.strip()

    if n == 0:
        field("profile")
    if n == 1:
        field("rq")
        field("hypothesis")
        require(data.get("measurable") is True, "Hãy kiểm tra đối chứng và chỉ số đo.")
    if n == 2:
        ids = list(dict.fromkeys(data.get("selected", [])))
        require(
            3 <= len(ids) <= 5 and set(ids) <= catalog(db).keys(),
            "Chọn 3 đến 5 PDF toàn văn.",
        )
        s["selected"] = ids
    if n == 3:
        handled = set(s["read"]).intersection(s["evidence"]) | set(
            s.get("open_reads", {})
        )
        require(
            handled == set(s["selected"]),
            "Mỗi bài cần một đoạn đã đối chiếu hoặc một câu hỏi còn mở.",
        )
    if n == 4:
        field("gap")
        field("counter")
    if n == 5:
        spec = validate_protocol(s, data)
        f["plan"] = spec
        s["protocols"].append(
            {
                "version": len(s["protocols"]) + 1,
                "spec": spec,
                "at": now(),
                "rq": f["rq"],
                "gap": f["gap"],
                "sources": s["evidence"],
            }
        )
    if n == 6:
        require(len(s["tasks"]) == len(TASKS), "Còn việc chưa kiểm tra.")
        require(
            s["runs"] and s["runs"][-1]["version"] == len(s["protocols"]),
            "Nộp kết quả của đúng phiên bản.",
        )
    if n == 7:
        if s["runs"][-1]["origin"] != "illustrative":
            field("conclusion")
        else:
            f["conclusion"] = (
                "Chỉ kiểm tra luồng nhập và tính chỉ số. Chưa có kết luận thực nghiệm."
            )
    log(s, "accepted", data)
    if n in s["invalid"]:
        s["invalid"].remove(n)
    if n == 8:
        s["done"] = True
    else:
        s["stage"] += 1


def record_read(db, s, d):
    k = d["id"]
    require(s["stage"] == 3 and k in s["selected"], "Chỉ xác nhận bài đã chọn tại G3.")
    if not 5 <= len(d["comment"].strip()) <= 5000:
        raise InputError("comment", "Ghi nhận xét hoặc câu hỏi từ 5 đến 5.000 ký tự.")
    pending = s.setdefault("open_reads", {})
    if d.get("status") == "stuck":
        pending[k] = d["comment"].strip()
        log(s, "question", {"id": k, "comment": pending[k]})
        return
    require(d.get("status", "checked") == "checked", "Chọn trạng thái đối chiếu.")
    if pending.get(k) == d["comment"].strip() or expresses_doubt(d["comment"]):
        raise InputError(
            "comment",
            "Hãy lưu điều còn vướng hoặc viết nhận xét cụ thể sau khi đối chiếu.",
        )
    relation = d.get("relation", "unclear")
    require(relation in ("support", "counter", "unclear"), "Chọn quan hệ với câu hỏi.")
    item = db.execute(
        "select text from spans where paper=? and page=?", (k, int(d["page"]))
    ).fetchone()
    q = d["quote"].strip()
    require(
        item and 15 <= len(q) <= 1200 and q in item[0],
        "Cần trích nguyên văn từ đúng trang, tối thiểu 15 ký tự.",
    )
    start = item[0].index(q)
    pending.pop(k, None)
    previous = s["evidence"].get(k)
    extra = (
        []
        if not previous
        else [
            *previous.get("extra", []),
            {key: v for key, v in previous.items() if key != "extra"},
        ]
    )
    extra = [e for e in extra if (e["page"], e["quote"]) != (int(d["page"]), q)]
    s["read"][k] = d["comment"]
    s["evidence"][k] = papers.span(
        int(d["page"]), item[0], start, start + len(q), "Người dùng", d["comment"]
    )
    s["evidence"][k].update(relation=relation, extra=extra)
    log(s, "review", d)


def report(s, books):
    f = s["fields"]
    lines = [
        "# Version-Aware Text2SQL",
        "Đề xuất · " + s["doc"]["file"] + " · SHA-256 " + s["doc"]["hash"],
        "Bản làm việc · các phần chưa duyệt có thể còn nội dung mẫu."
        if s["stage"] < 8
        else "Dàn ý · kiểm lại nguồn trước khi sử dụng.",
        "## Câu hỏi",
        f["rq"],
        f["hypothesis"],
        "## Bằng chứng",
    ]
    for k, primary in s["evidence"].items():
        for e in [primary, *primary.get("extra", [])]:
            lines.extend(
                [
                    f"### {books[k]['name']} · tr. {e['page']} · {k}",
                    "> " + e["quote"],
                    {
                        "support": "Ủng hộ",
                        "counter": "Phản bác",
                        "unclear": "Chưa rõ",
                    }.get(e.get("relation"), "Nhận xét")
                    + " · "
                    + e["vi"],
                ]
            )
    pending = open_items(s, books)
    if pending:
        lines.extend(["## Câu hỏi còn mở", *pending])
    lines += [
        "## Khoảng trống ứng viên",
        f["gap"],
        f["counter"],
        "## Thiết kế",
        json.dumps(f["plan"], ensure_ascii=False, indent=2),
    ]
    if s["stage"] == 8:
        run = s["runs"][-1]
        if run["origin"] == "user_upload":
            lines += [
                "## Kết quả do người dùng cung cấp",
                json.dumps(run, ensure_ascii=False, indent=2),
            ]
        lines += [
            "## Diễn giải",
            f["conclusion"],
            "## Giới hạn",
            "Phạm vi tập bài đã chọn, phiên bản dữ liệu, phản ví dụ và độ bất định.",
        ]
    return "\n\n".join(lines)
