import csv
import io
import json
import re
import sqlite3
import uuid
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path

import docx
import httpx
from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pypdf import PdfReader
from pypdf.errors import PdfReadError

import coaching
import companion
import conversation
import core
import guidance
import inquiry
import mentor
import papers
import reading_assistant
import runs
import study_review
from core import DATA, catalog, connect, require, save, state
from domain import BASES, EPISODE, METRICS, PROPOSAL, ROOT, STAGES, TASKS, sha


@asynccontextmanager
async def lifespan(app):
    core.init()
    with connect() as db:
        for k, v in db.execute("select id,body from jobs").fetchall():
            j = json.loads(v)
            if j["status"] == "running":
                j.update(status="error", error="Đã ngắt. Có thể đọc tiếp.")
                mentor.put_job(db, k, j)
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
app.include_router(conversation.router)
app.include_router(coaching.router)
app.include_router(reading_assistant.router)
app.include_router(study_review.router)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method == "POST" and (
        request.headers.get("x-mentor") != "1"
        or request.headers.get("origin", str(request.base_url).rstrip("/"))
        != str(request.base_url).rstrip("/")
    ):
        return JSONResponse(
            {"detail": "Chỉ cho phép thao tác tại giao diện cục bộ."}, 403
        )
    if int(request.headers.get("content-length", "0")) > 85_000_000:
        return JSONResponse({"detail": "Tệp quá lớn."}, 413)
    return await call_next(request)


@app.exception_handler(ValueError)
@app.exception_handler(csv.Error)
@app.exception_handler(PdfReadError)
@app.exception_handler(KeyError)
@app.exception_handler(TypeError)
async def invalid(request, e):
    return JSONResponse(
        {"detail": str(e)[:350], "field": getattr(e, "field", None)}, 422
    )


@app.exception_handler(httpx.HTTPError)
async def remote_error(request, e):
    return JSONResponse(
        {
            "detail": "Nguồn dữ liệu chưa phản hồi. Thử nguồn khác hoặc dùng thư viện tại máy."
        },
        503,
    )


@app.get("/")
def home():
    return FileResponse(ROOT / "web/index.html")


app.mount("/web", StaticFiles(directory=ROOT / "web"), name="web")


@app.get("/api/project")
def project():
    with connect() as db:
        s = state(db)
        s.update(
            guide=companion.describe(s),
            books=catalog(db),
            jobs={k: json.loads(v) for k, v in db.execute("select id,body from jobs")},
            stages=STAGES,
            todo=TASKS,
            bases=BASES,
            metrics=METRICS,
            episode=EPISODE,
        )
        if inquiry.active(s):
            own = s["personal"]
            s["chat"] = own["chat"]
            s["books"] = {k: v for k, v in s["books"].items() if k in own["papers"]}
            s["history"] = []
        else:
            for key in s.get("personal", {}).get("private_papers", []):
                s["books"].pop(key, None)
        s["has_personal"] = "personal" in s
        s.pop("personal", None)
        return s


@app.get("/api/model")
def health():
    return {"listed": mentor.ready(), "online": False, "model": mentor.MODEL}


@app.post("/api/model/check")
def check_reply():
    result = health()
    if not result["listed"]:
        return result
    if not mentor.single.acquire(blocking=False):
        return {**result, "busy": True}
    try:
        with httpx.Client(trust_env=False) as client:
            mentor.verify_reply(client)
        result["online"] = True
    except (
        RuntimeError,
        httpx.HTTPError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
    ):
        pass
    finally:
        mentor.single.release()
    return result


class IdeaRequest(BaseModel):
    rev: int


@app.post("/api/inquiry/idea")
def suggestion(request: IdeaRequest):
    return inquiry.propose(request.rev)


@app.post("/api/idea-file")
def idea_file(file: UploadFile, rev: int = Form(...)):
    name = Path(file.filename or "").name
    suffix = Path(name).suffix.lower()
    require(suffix in (".docx", ".pdf", ".txt"), "Chọn DOCX, PDF hoặc TXT.")
    data = file.file.read(8_000_001)
    require(0 < len(data) <= 8_000_000, "Tệp cần nhỏ hơn 8 MB.")
    try:
        if suffix == ".docx":
            with zipfile.ZipFile(io.BytesIO(data)) as pack:
                require(
                    sum(f.file_size for f in pack.infolist()) <= 40000000
                    and "word/document.xml" in pack.namelist(),
                    "Tệp Word quá lớn hoặc sai định dạng.",
                )
            document = docx.Document(io.BytesIO(data))
            parts = []
            table_number = 0
            for block in document.iter_inner_content():
                if isinstance(block, docx.table.Table):
                    table_number += 1
                    for row_number, row in enumerate(block.rows, 1):
                        cells = " | ".join(c.text for c in row.cells)
                        parts.append(
                            f"[Bảng {table_number}, hàng {row_number}] {cells}"
                        )
                else:
                    parts.append(block.text)
            content = "\n".join(parts)
        elif suffix == ".pdf":
            reader = PdfReader(io.BytesIO(data))
            require(len(reader.pages) <= 100, "PDF cần tối đa 100 trang.")
            content = "\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            content = data.decode("utf-8-sig")
    except (UnicodeError, zipfile.BadZipFile, PdfReadError, KeyError) as exc:
        raise ValueError(
            "Không đọc được chữ trong tệp. Hãy thử DOCX, PDF có lớp chữ hoặc TXT UTF-8."
        ) from exc
    content = content.strip()
    require(len(content) >= 30, "Tệp chưa có đủ chữ để thảo luận.")
    with connect() as db:
        s = state(db)
        require(inquiry.active(s), "Mở đề tài của bạn trước khi gửi tệp.")
        require(rev == s["rev"], "Hồ sơ đã đổi. Hãy tải lại trang.")
        digest = sha(data)
        path = DATA / (digest + ".proposal")
        if not path.exists():
            path.write_bytes(data)
        s["personal"].pop("options", None)
        s["personal"].pop("limits", None)
        s["personal"].pop("declined", None)
        s["personal"]["document"] = {
            "name": name[:160],
            "sha256": digest,
            "type": suffix,
            "excerpt": content[:12000],
            "truncated": len(content) > 12000,
            "at": core.now(),
        }
        save(db, s)
        return {"name": name, "sha256": digest, "rev": s["rev"]}


@app.post("/api/draft")
def propose():
    with connect() as db:
        require(not inquiry.active(state(db)), "Dùng gợi ý của đề tài hiện tại.")
    require(
        mentor.ready(),
        "LocalAI chưa kết nối. Bạn vẫn có thể sử dụng phiếu hướng dẫn và nhập nội dung thủ công.",
    )
    return mentor.propose()


@app.get("/proposal")
def proposal_doc():
    return FileResponse(PROPOSAL, filename=PROPOSAL.name)


def pdfpath(k):
    require(re.fullmatch("[0-9a-f]{64}", k), "ID không hợp lệ.")
    name = next((n for n, v in papers.EDITIONS.items() if v == k), None)
    p = ROOT / "library" / (name + ".pdf") if name else DATA / (k + ".pdf")
    if not p.exists():
        p = DATA / (k + ".pdf")
    require(p.exists() and sha(p.read_bytes()) == k, "Tệp PDF đã thay đổi.")
    return p


@app.get("/pdf/{k}")
def pdf(k: str):
    return FileResponse(pdfpath(k), media_type="application/pdf")


@app.get("/api/page/{key}/{page}")
def page(key: str, page: int):
    with connect() as db:
        r = db.execute(
            "select text from spans where paper=? and page=?", (key, page)
        ).fetchone()
        require(r, "Không có trang này.")
        return {"text": r[0]}


@app.post("/api/pdf")
def upload(file: UploadFile, rev: int = Form(...)):
    data = file.file.read(40000001)
    require(data.startswith(b"%PDF") and len(data) <= 40000000, "Cần PDF tối đa 40 MB.")
    with connect() as db:
        project = state(db)
        require(rev == project["rev"], "Trạng thái đã đổi. Tải lại trước khi tiếp tục.")
        personal = inquiry.active(project)
        require(personal or project["stage"] == 2, "Nhập PDF khi chọn tài liệu.")
        path = DATA / (sha(data) + ".pdf")
        new = not path.exists()
        if new:
            path.write_bytes(data)
        try:
            existing = db.execute(
                "select 1 from papers where id=?", (sha(data),)
            ).fetchone()
            key = papers.index(db, path, Path(file.filename or "PDF").stem)
            if personal and not existing:
                project["personal"].setdefault("private_papers", []).append(key)
            elif not personal and key in project.get("personal", {}).get(
                "private_papers", []
            ):
                project["personal"]["private_papers"].remove(key)
                save(db, project)
            if personal and key not in project["personal"]["papers"]:
                project["personal"]["papers"].append(key)
                save(db, project)
            return {"id": key}
        except (PdfReadError, ValueError):
            if new:
                path.unlink(missing_ok=True)
            raise


class Action(BaseModel):
    rev: int
    op: str
    data: dict = Field(default_factory=dict)


@app.post("/api/action")
def action(a: Action):
    d = a.data
    with connect() as db:
        require(
            a.op == "guide" or not inquiry.active(state(db)),
            "Hãy trở lại ví dụ trước khi sửa tiến độ mẫu.",
        )
    if a.op == "ask":
        mentor.ask(d["q"])
        return {"ok": True}
    if a.op == "search":
        result = mentor.metadata(d["q"], d["provider"])
    with connect() as db:
        s = state(db)
        require(a.rev == s["rev"], "Trạng thái đã đổi. Tải lại trước khi tiếp tục.")
        if a.op == "guide":
            companion.handle(db, s, d)
        elif a.op == "approve":
            core.advance(db, s, d)
        elif a.op == "revise":
            core.revise(s, int(d["stage"]))
        elif a.op == "review":
            core.record_read(db, s, d)
        elif a.op == "search":
            s["queries"].append(result)
        elif a.op == "read":
            mentor.start(db, d["id"])
        elif a.op == "task":
            guidance.record_task(s, d, core.now())
            core.log(s, "task", d)
        elif a.op == "fixture":
            require(s["stage"] == 6, "Chưa đến bước nộp kết quả.")
            add_run(s, runs.fixture(s["protocols"][-1]), True)
        else:
            raise HTTPException(403, "Thao tác ngoài phạm vi demo.")
        save(db, s)
    return {"ok": True}


def add_run(s, files, example):
    require(
        s["stage"] == 6 and len(s["tasks"]) == len(TASKS), "Hoàn thành thẻ việc trước."
    )
    require(example or not s.get("pending_tasks"), "Còn thẻ chưa tự kiểm tra.")
    run = runs.review(s["protocols"][-1], files, example)
    for key, b in zip(run["hashes"], files):
        (DATA / (key + ".artifact")).write_bytes(b)
    run["at"] = core.now()
    s["runs"].append(run)
    core.log(s, "run", run["hashes"])


@app.get("/api/episode")
def episode(id: str):
    with connect() as db:
        s = state(db)
        require(
            s["stage"] >= 6
            and s["runs"]
            and s["runs"][-1]["version"] == len(s["protocols"]),
            "Chưa có kết quả.",
        )
        digest = s["runs"][-1]["hashes"][1]
        require(re.fullmatch("[a-f0-9]{64}", digest), "Mã tệp không hợp lệ.")
        data = (DATA / (digest + ".artifact")).read_bytes()
    require(sha(data) == digest, "Nội dung tệp đã thay đổi.")
    rows = {
        r["baseline"].strip(): [
            r["gold"].strip(),
            r["prediction"].strip(),
            int(r["used"]),
        ]
        for r in csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
        if r["id"].strip() == id
    }
    require(rows, "Không tìm thấy ID này.")
    return rows


@app.post("/api/run")
def add(config: UploadFile, results: UploadFile, log: UploadFile):
    with connect() as db:
        s = state(db)
        add_run(s, [f.file.read() for f in (config, results, log)], False)
        save(db, s)
    return {"ok": True}


def download(data, name):
    return Response(
        data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": "attachment; filename=" + name},
    )


@app.get("/export/{kind}")
def export(kind: str):
    with connect() as db:
        s = state(db)
        if inquiry.active(s) and kind in ("study", "report"):
            return download(
                companion.study_notes(s, catalog(db)).encode(), "my-study.md"
            )
        if kind == "protocol":
            require(s["protocols"] and s["stage"] >= 6, "Chưa khóa giao thức.")
            spec = {
                "protocol": s["protocols"][-1]["version"],
                "spec": s["protocols"][-1]["spec"],
                "code_commit": "",
                "train_ids": [],
                "baselines": BASES,
                "metrics": METRICS,
                "episode": EPISODE,
            }
            return download(
                json.dumps(spec, ensure_ascii=False, indent=2).encode(), "config.json"
            )
        if kind == "study":
            return download(
                companion.study_notes(s, catalog(db)).encode(), "atlas-notes.md"
            )
        if kind == "report":
            if s["stage"] < 2:
                return download(
                    companion.study_notes(s, catalog(db)).encode(), "study.md"
                )
            return download(core.report(s, catalog(db)).encode(), "outline.md")
        require(kind == "backup", "Loại tệp chưa hỗ trợ.")
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("mentor.sqlite", db.serialize())
            document = s.get("personal", {}).get("document")
            if document:
                path = DATA / (document["sha256"] + ".proposal")
                require(
                    path.exists() and sha(path.read_bytes()) == document["sha256"],
                    "Tệp đề xuất đã thay đổi.",
                )
                z.write(path, path.name)
            for k in catalog(db):
                z.write(pdfpath(k), k + ".pdf")
            for p in DATA.glob("*.artifact"):
                z.write(p, p.name)
        return download(buffer.getvalue(), "mentor-backup.zip")


@app.post("/api/restore")
def restore(file: UploadFile):
    # Read the original database in memory. Rebuild indexes from hash-checked PDFs.
    with connect() as db:
        require(
            not any(
                json.loads(v)["status"] == "running"
                for (v,) in db.execute("select body from jobs")
            ),
            "Chờ đọc xong PDF.",
        )
        with zipfile.ZipFile(file.file) as z:
            require(
                sum(i.file_size for i in z.infolist()) < 250000000, "Bản sao quá lớn."
            )
            old = sqlite3.connect(":memory:")
            old.deserialize(z.read("mentor.sqlite"))
            old.execute("pragma trusted_schema=off")
            old.execute("pragma query_only=on")
            s = state(old)
            require(0 <= s["stage"] <= 8, "Hồ sơ không hợp lệ.")
            document = s.get("personal", {}).get("document")
            if document:
                key = document["sha256"] + ".proposal"
                require(
                    re.fullmatch(r"[a-f0-9]{64}\.proposal", key)
                    and sha(z.read(key)) == document["sha256"],
                    "Sai hash tệp đề xuất.",
                )
            books = catalog(old)
            for k in books:
                require(sha(z.read(k + ".pdf")) == k, "Sai hash PDF.")
            (DATA / ("before-" + uuid.uuid4().hex + ".sqlite")).write_bytes(
                db.serialize()
            )
            for t in ["papers", "spans", "jobs"]:
                db.execute("delete from " + t)
            for k, v in old.execute("select id,body from jobs"):
                job = json.loads(v)
                require(
                    k in books and 0 <= job["completed"] <= books[k]["count"],
                    "Tiến độ đọc không hợp lệ.",
                )
                if job["status"] == "running":
                    job.update(
                        status="error", error="Khôi phục từ bản sao. Có thể đọc tiếp."
                    )
                mentor.put_job(db, k, job)
            for k, b in books.items():
                p = DATA / (k + ".pdf")
                p.write_bytes(z.read(k + ".pdf"))
                papers.index(db, p, b["name"])
                for note in b["notes"]:
                    row = db.execute(
                        "select text from spans where paper=? and page=?",
                        (k, note["page"]),
                    ).fetchone()
                    require(
                        row and row[0][note["start"] : note["end"]] == note["quote"],
                        "Trích dẫn không hợp lệ.",
                    )
                db.execute("update papers set body=? where id=?", (json.dumps(b), k))
            for name in z.namelist():
                if document and name == document["sha256"] + ".proposal":
                    (DATA / name).write_bytes(z.read(name))
                if re.fullmatch(r"[a-f0-9]{64}\.artifact", name):
                    data = z.read(name)
                    require(sha(data) == name[:64], "Sai hash tệp.")
                    (DATA / name).write_bytes(data)
            old.close()
            save(db, s)
    return {"ok": True}
