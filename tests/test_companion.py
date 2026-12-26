"""Acceptance cases for Atlas as a first research mentor."""

import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

import app
import conversation
import core


@pytest.fixture
def desk(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "DATA", tmp_path)
    monkeypatch.setattr(app, "DATA", tmp_path)
    with core.connect() as db:
        db.executescript(
            "create table project(id primary key,body);create table jobs(id,body);create table papers(id,body); create virtual table spans using fts5(paper,page,text);"
        )
        core.save(db, core.initial(core.proposal()))
    return TestClient(app.app, headers={"X-Mentor": "1"})


def read(c):
    return c.get("/api/project").json()


def do(c, event, status=200, **data):
    r = c.post(
        "/api/action",
        json={"op": "guide", "rev": read(c)["rev"], "data": {"event": event, **data}},
    )
    assert r.status_code == status, r.text
    return read(c)["guide"]


def test_first_session_and_transfer(desk):
    c = desk
    assert read(c)["guide"]["work"]["key"] == "welcome"
    do(
        c,
        "start",
        goal="Tìm hiểu SQL",
        level="new",
        time="Hai tuần",
        resources="SQLite",
    )
    do(c, "explain", 422, note="Đoán bừa rồi đi tiếp")
    assert do(c, "predict", amount=140)["work"]["key"] == "predict"
    assert do(c, "help", note="Vì sao không lấy cả hai?")["open"]
    g = do(c, "predict", amount=100)
    assert g["trial"]["totals"] == [140, 100] and g["work"]["key"] == "transfer"
    assert do(c, "transfer", amount=100)["work"]["key"] == "transfer"
    assert do(c, "transfer", amount=75)["work"]["key"] == "explain"
    do(c, "explain", 422, note="?", reason="rule")
    assert (
        do(c, "explain", note="Cột đổi tên làm sai kết quả.", reason="column")["work"][
            "key"
        ]
        == "explain"
    )
    g = do(
        c,
        "explain",
        note="Truy vấn vẫn cộng tiền đơn đã hoàn vì quy tắc đã thay đổi.",
        reason="rule",
    )
    assert g["work"]["key"] == "question" and g["open"]
    assert read(c)["stage"] == 0 and not read(c)["runs"]
    do(c, "resolve", key="predict", note="Em đã thử loại B vì tiền được trả lại.")
    do(
        c,
        "commit",
        422,
        rq="Câu hỏi nào có ích?",
        hypothesis="Giảm lỗi khi lọc",
        measure="speed",
    )
    g = do(
        c,
        "commit",
        rq=read(c)["doc"]["questions"][1][2],
        hypothesis="Lọc theo quy tắc giảm dùng sai",
        measure="reuse",
    )
    assert g["work"]["key"] == "library" and not g["open"]
    assert read(c)["stage"] == 2 and "Hai tuần" in read(c)["fields"]["profile"]
    assert "Hai tuần" in c.get("/export/study").text


def test_legacy_is_read_only_and_backed_up(desk):
    before = read(desk)
    assert read(desk)["rev"] == before["rev"]
    do(desk, "start", level="sql")
    p = next(core.DATA.glob("before-guide-*.sqlite"))
    with sqlite3.connect(p) as db:
        s = core.state(db)
        assert "study" not in s and s["rev"] == before["rev"]
    assert do(desk, "sample")["work"]["key"] == "predict"
    assert not read(desk)["guide"].get("trial")
    saved = desk.get("/export/backup").content
    do(desk, "predict", amount=100)
    assert desk.post("/api/restore", files={"file": ("backup.zip", saved)}).is_success
    assert read(desk)["guide"]["work"]["key"] == "predict"


def test_guide_context_does_not_approve(desk, monkeypatch):
    do(desk, "start", level="new", goal="Hiểu thay đổi nghiệp vụ")
    do(desk, "help", note="Chưa biết cách tính")

    async def model(body):
        ctx = json.loads(body["messages"][1]["content"])
        assert ctx["guide"]["work"]["key"] == "predict"
        assert ctx["guide"]["open"]["predict"] == "Chưa biết cách tính"
        yield "Hãy nhìn đơn B."

    monkeypatch.setattr(conversation, "tokens", model)
    s = read(desk)
    r = desk.post("/api/chat", json={"rev": s["rev"], "q": "Tôi chưa biết bắt đầu"})
    assert r.is_success and read(desk)["guide"]["open"] == s["guide"]["open"]
    assert read(desk)["stage"] == 0


def test_doubts_are_not_answers(desk):
    do(desk, "start", level="new")
    a = do(desk, "predict", amount=140)
    b = do(desk, "predict", amount=140)
    assert a["feedback"] != b["feedback"]
    do(desk, "predict", amount=100)
    do(desk, "transfer", amount=75)
    g = do(desk, "explain", reason="rule", note="Em vẫn chưa hiểu gì cả.")
    assert g["work"]["key"] == "explain" and "explanation" not in g
    assert g["open"]["explain"] in desk.get("/export/study").text


def test_doubts_follow_report_and_block_real_plan(desk):
    from domain import draft

    do(desk, "help", note="Khi nào dùng lại SQL?")
    with core.connect() as db:
        s = core.state(db)
        s.update(stage=5, selected=[])
        assert "Khi nào dùng lại SQL?" in core.report(s, {})
        with pytest.raises(ValueError, match="còn mở"):
            core.advance(
                db,
                s,
                {
                    "plan": dict(
                        draft(),
                        mode="user_upload",
                        pool="c" * 64,
                        rules="Loại các đơn bị hoàn",
                        dataset="Dữ liệu đồ án",
                    )
                },
            )


def test_uncertain_comment_cannot_become_source(desk):
    with core.connect() as db:
        s = core.state(db)
        s.update(stage=3, selected=["a"])
        quote = "Đoạn nguyên văn đã chọn."
        db.execute("insert into spans values('a',1,?)", (quote,))
        with pytest.raises(ValueError, match="nhận xét"):
            core.record_read(
                db,
                s,
                {
                    "id": "a",
                    "page": 1,
                    "quote": quote,
                    "comment": "Em chưa hiểu bài này.",
                },
            )
        assert not s["evidence"]


def test_revisit_profile_keeps_old_decision(desk):
    do(desk, "start", level="new", time="Một tuần")
    do(desk, "predict", amount=100)
    do(desk, "transfer", amount=75)
    do(desk, "explain", reason="rule", note="Doanh thu tính thừa đơn hoàn tiền.")
    do(
        desk,
        "commit",
        measure="reuse",
        rq="Kiểm tra điều kiện lọc thế nào?",
        hypothesis="Giảm dùng sai sau khi lọc",
    )
    with core.connect() as db:
        s = core.state(db)
        core.revise(s, 0)
        core.save(db, s)
    g = read(desk)["guide"]
    assert g["work"]["key"] == "welcome"
    assert do(desk, "start", level="sql", time="Một tháng")["work"]["key"] == "question"
    assert read(desk)["history"][-1]["detail"]["study"]["profile"]["time"] == "Một tuần"


def test_probe_requires_a_generated_reply(desk, monkeypatch):
    import httpx

    import mentor

    monkeypatch.setattr(mentor, "ready", lambda: True)
    assert not desk.get("/api/model").json()["online"]

    def failure(*args, **kwargs):
        raise httpx.ConnectError("bridge")

    monkeypatch.setattr(httpx.Client, "post", failure)
    result = desk.request("POST", "/api/model/check").json()
    assert not result["online"] and result["listed"]


def test_read_priority_and_return(desk):
    with core.connect() as db:
        s = core.state(db)
        s.update(stage=3, selected=["a", "b"])
        core.save(db, s)
    do(desk, "prioritize", 422, paper="unknown")
    assert do(desk, "prioritize", paper="b")["work"]["focus"] == "b"
    assert read(desk)["guide"]["work"]["focus"] == "b"
    assert not read(desk)["evidence"]


def test_defer_does_not_certify_tasks(desk):
    from domain import draft

    with core.connect() as db:
        s = core.state(db)
        s.update(
            stage=6,
            protocols=[{"version": 1, "spec": dict(draft(), mode="user_upload")}],
        )
        core.save(db, s)
    do(desk, "defer", 422)
    with core.connect() as db:
        s = core.state(db)
        assert not s["tasks"]
        s["protocols"][0]["spec"] = draft()
        core.save(db, s)
    assert do(desk, "defer")["work"]["key"] == "submit"
    assert len(read(desk)["pending_tasks"]) == 10
    assert all(t["status"] == "deferred" for t in read(desk)["tasks"])


def test_profile_migration_reversible(desk):
    from hashlib import sha256

    with core.connect() as db:
        s = core.state(db)
        s.update(
            stage=4,
            history=[{"action": "accepted"}],
            open_reads={},
            tasks=[],
            chat=[{"q": "trước đây"}],
        )
        core.save(db, s)
    # Compare the committed database, including its final SQLite change counter.
    with core.connect() as db:
        before = sha256(db.serialize()).hexdigest()
        original = core.state(db)
    for _ in range(2):
        do(desk, "sample")
    copies = list(core.DATA.glob("before-guide-*.sqlite"))
    assert len(copies) == 1 and sha256(copies[0].read_bytes()).hexdigest() == before
    with sqlite3.connect(copies[0]) as db:
        assert core.state(db) == original
    assert read(desk)["stage"] == 4 and read(desk)["history"] == original["history"]


def test_transfer_context_isolated_and_wrong_order_blocked(desk, monkeypatch):
    do(desk, "start", level="new")
    do(desk, "predict", amount=100)
    with core.connect() as db:
        s = core.state(db)
        s["chat"].append({"q": "Đơn B", "text": "Đơn A", "work": "Cũ"})
        core.save(db, s)

    async def model(body):
        ctx = json.loads(body["messages"][1]["content"])
        assert ctx["orders"] == [["C", 50, False], ["D", 20, True], ["E", 25, False]]
        assert not ctx["history"] and not ctx["guide"]["attempts"]
        yield "Cộng A 100, C 50 và E 25."

    monkeypatch.setattr(conversation, "tokens", model)
    r = desk.post("/api/chat", json={"rev": read(desk)["rev"], "q": "Giờ thử thế nào?"})
    assert r.is_success
    msg = read(desk)["chat"][-1]
    assert "A 100" not in msg["text"] and "C" in msg["text"] and "D" in msg["text"]
    assert msg["stats"]["filtered"] and msg["stats"]["model"]
    assert read(desk)["guide"]["work"]["key"] == "transfer"


def test_learner_prefers_example_without_assuming_success(desk):
    do(desk, "start", level="new")
    do(desk, "help", note="Em chưa hiểu hoàn tiền là gì.")
    do(desk, "sample")
    g = do(desk, "useful")
    assert g["work"]["key"] == "predict" and "predict" in g["open"]
    assert g["profile"]["helpful"] == "example"
    do(desk, "predict", amount=100)
    g = do(desk, "help", note="Ở lượt này tính thế nào?")
    assert g["feedback"] == g["work"]["example"]
    do(desk, "help", note="Có cách nào khác không?")
    g = read(desk)["guide"]
    assert g["feedback"] == g["work"]["hint"]
    assert "Ở lượt này" in g["open"]["transfer"]


@pytest.mark.parametrize(("first", "answer"), [(True, "100"), (False, "75")])
def test_hint_never_streams_the_target_before_prediction(
    desk, monkeypatch, first, answer
):
    do(desk, "start", level="new")
    if not first:
        do(desk, "predict", amount=100)

    async def model(body):
        yield "Thử gạch bỏ đơn đã hoàn tiền. "
        yield "Vậy đáp số là " + answer + "."

    monkeypatch.setattr(conversation, "tokens", model)
    r = desk.post("/api/chat", json={"rev": read(desk)["rev"], "q": "Gợi ý cho em."})
    assert r.is_success and answer not in r.text
    msg = read(desk)["chat"][-1]
    assert msg["text"].startswith("Thử gạch") and msg["stats"]["trimmed"]


def test_asks_about_proposal_before_learning_sql(desk, monkeypatch):
    import httpx

    async def disconnected(body):
        ctx = json.loads(body["messages"][1]["content"])
        assert "Knowledge Memory" in ctx["proposal"]["summary"]
        assert "Attention" in ctx["proposal"]["rq4"]
        raise httpx.ConnectError("offline")
        yield ""

    monkeypatch.setattr(conversation, "tokens", disconnected)
    r = desk.post(
        "/api/chat",
        json={"rev": read(desk)["rev"], "q": "Đề xuất có cần Knowledge Graph không?"},
    )
    assert r.is_success
    current = read(desk)
    msg = current["chat"][-1]
    assert msg["proposal_hash"] == current["doc"]["hash"]
    assert "Mức 1" in msg["text"] and "Mức 3" in msg["text"]
    assert current["guide"]["work"]["key"] == "welcome"


def test_word_table_contributes_actual_versioned_claim(desk, monkeypatch):
    import proposal_context

    doc = read(desk)["doc"]
    rows = proposal_context.find_rows(
        doc["hash"], "Theo đề xuất Text2SQL, có cần Knowledge Graph ở Mức 1 không?"
    )
    assert any("Knowledge Graph có version" in row["quote"] for row in rows)
    assert proposal_context.find_rows("0" * 64, "Knowledge Graph") == []

    async def model(body):
        ctx = json.loads(body["messages"][1]["content"])
        assert "orders" not in ctx and ctx["proposal"]["rows"] == rows
        yield "Xem nội dung trong bảng."

    monkeypatch.setattr(conversation, "tokens", model)
    desk.post(
        "/api/chat",
        json={
            "rev": read(desk)["rev"],
            "q": "Theo đề xuất Text2SQL, có cần Knowledge Graph ở Mức 1 không?",
        },
    )
    assert read(desk)["chat"][-1]["proposal_rows"] == rows
