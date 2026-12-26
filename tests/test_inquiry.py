"""A research interest must not inherit the built-in exercise or its history."""

import json

import pytest
from fastapi.testclient import TestClient

import app
import conversation
import core


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "DATA", tmp_path)
    monkeypatch.setattr(app, "DATA", tmp_path)
    with core.connect() as db:
        db.executescript(
            "create table project(id primary key,body);create table papers(id primary key,body);create table jobs(id,body);create virtual table spans using fts5(paper,page,text);"
        )
        s = core.initial(core.proposal())
        s["chat"] = [{"q": "Chuyện đơn B", "text": "Hoàn tiền", "stage": 0}]
        core.save(db, s)
    return TestClient(app.app, headers={"X-Mentor": "1"})


def read(c):
    return c.get("/api/project").json()


def send(c, event, status=200, **values):
    r = c.post(
        "/api/action",
        json={"rev": read(c)["rev"], "op": "guide", "data": {"event": event, **values}},
    )
    assert r.status_code == status, r.text
    return read(c)["guide"]


def start(c):
    send(c, "personal")
    return send(
        c,
        "answer",
        note="Nhận dạng tiếng nói trong phòng ồn",
        time="Một tuần",
        resources="Laptop",
    )


def test_support_unknown_and_keep_template_state(client):
    c = client
    send(c, "start", level="new")
    before = read(c)
    assert send(c, "personal")["work"]["key"] == "topic"
    g = send(c, "answer", note="Em chưa biết bắt đầu từ đâu")
    assert g["work"]["key"] == "topic" and g["feedback"] and not g["answers"]
    send(c, "predict", 422, amount=100)
    g = send(c, "help", note="Em cần ví dụ chọn chủ đề.")
    assert g["open"]
    assert not read(c)["chat"]
    assert (
        c.post(
            "/api/action",
            json={
                "op": "approve",
                "rev": read(c)["rev"],
                "data": {"profile": "Không bỏ qua"},
            },
        ).status_code
        == 422
    )
    assert send(c, "template") == before["guide"]
    assert read(c)["chat"] == before["chat"] and send(c, "personal")["open"]


def test_plan_review_and_revisit(client):
    c = client
    assert start(c)["work"]["key"] == "compare"
    send(c, "answer", 422, baseline="như cũ", alternative=" NHƯ CŨ ")
    g = send(c, "answer", baseline="bản thu gốc", alternative="bản đã lọc nhiễu")
    assert g["work"]["key"] == "metric"
    send(c, "approve_plan", 422)
    g = send(
        c,
        "answer",
        metric="số từ chép sai",
        direction="less",
        control="Cùng 10 câu nói, cùng phần mềm",
    )
    assert g["work"]["key"] == "review" and "số từ" in g["suggestion"]["question"]
    assert "approved" not in g
    send(c, "approve_plan", 422, question="Điều gì xảy ra?")
    g = send(
        c,
        "approve_plan",
        question=g["suggestion"]["question"],
        counter="Số từ sai không giảm sau khi lọc nhiễu.",
    )
    assert g["approved"] and g["work"]["key"] == "pilot" and read(c)["stage"] == 0
    send(c, "record", 422, note="Chưa làm được")
    send(c, "record", note="Tệp thử có ba đoạn bị méo tiếng. Cần kiểm tra thiết bị.")
    notes = c.get("/export/study").text
    assert "ba đoạn" in notes and "Laptop" in notes and "Text2SQL" not in notes
    assert c.get("/export/report").text == notes
    send(c, "edit", 422, target="metric")
    g = send(c, "edit", target="metric", confirmed=True)
    assert (
        g["work"]["key"] == "metric"
        and "approved" not in g
        and g["versions"][-1]["approved"]
    )
    assert "ba đoạn" in g["versions"][-1]["observation"]["text"]
    assert "ba đoạn" not in c.get("/export/study").text


def test_context_isolated_even_for_same_keywords(client, monkeypatch):
    c = client
    start(c)

    async def model(body):
        text = json.dumps(body, ensure_ascii=False)
        for word in ("RQ2", "Text2SQL", "Hoàn tiền", "đơn B", "refunded", "doanh thu"):
            assert word not in text
        assert "phòng ồn" in text
        yield "Thử cùng một đoạn ghi âm."

    monkeypatch.setattr(conversation, "tokens", model)
    r = c.post("/api/chat", json={"rev": read(c)["rev"], "q": "Đề xuất cách so sánh?"})
    assert r.is_success
    assert len(read(c)["chat"]) == 1 and read(c)["chat"][0]["text"].startswith(
        "Thử cùng"
    )
    assert send(c, "template")["work"]["key"] == "welcome"
    assert len(read(c)["chat"]) == 1 and read(c)["chat"][0]["q"] == "Chuyện đơn B"


def test_unverified_quote_never_saved(client):
    c = client
    start(c)
    with core.connect() as db:
        quote = "A short excerpt used for checking citations."
        db.execute("insert into spans values('p',2,?)", (quote,))
        db.execute("insert into papers values('p',?)", (json.dumps({"name": "Demo"}),))
        s = core.state(db)
        s["personal"]["papers"] = ["p"]
        core.save(db, s)
    entry = {
        "paper": "p",
        "page": 2,
        "quote": quote,
        "comment": "Đây là một đoạn thử trích dẫn.",
    }
    send(c, "cite", 422, **dict(entry, page=1))
    send(c, "cite", 422, **dict(entry, comment="Em chưa hiểu"))
    assert not read(c)["guide"]["claims"]
    assert send(c, "cite", **entry)["claims"][0]["start"] == 0
    assert quote in c.get("/export/study").text


def test_welcome_is_neutral_for_a_new_topic(client, monkeypatch):
    async def model(body):
        text = json.dumps(body, ensure_ascii=False)
        assert (
            "doanh thu" not in text and "orders" not in text and "Text2SQL" not in text
        )
        yield "Bạn muốn thử cách lọc nhiễu nào?"

    monkeypatch.setattr(conversation, "tokens", model)
    r = client.post(
        "/api/chat",
        json={
            "rev": read(client)["rev"],
            "q": "Đề xuất cách tìm hiểu nhận dạng tiếng nói",
        },
    )
    assert r.is_success
    assert read(client)["chat"][-1]["text"].startswith("Bạn muốn")


def test_suggestion_is_checked_and_does_not_approve(client, monkeypatch):
    import mentor

    start(client)
    original = read(client)
    sample = {
        "baseline": "Bản ghi ban đầu",
        "alternative": "Bản đã lọc nhiễu",
        "reason": "So sánh trên cùng một bản thu.",
    }

    def generate(skill, context, schema):
        assert "phòng ồn" in str(context) and "SQL" not in str(context)
        return json.dumps(sample), {"model": "stub"}

    monkeypatch.setattr(mentor, "generate", generate)

    def ask():
        return client.post("/api/inquiry/idea", json={"rev": original["rev"]})

    assert ask().status_code == 422
    sample["first_try"] = "Chép cùng một câu trước và sau khi lọc, rồi đếm số từ sai."
    assert ask().json()["idea"] == sample
    assert read(client) == original
    complete = sample["first_try"]
    sample["first_try"] = "Hãy kiểm tra lại từ đầu để xem trong每种"
    assert ask().status_code == 422
    sample["first_try"] = complete
    sample["alternative"] = sample["baseline"]
    assert ask().status_code == 422
    assert read(client) == original
    send(client, "template")
    assert ask().status_code == 422


def test_stale_upload_cannot_enter_another_workspace(client):
    rev = read(client)["rev"]
    start(client)
    result = client.post(
        "/api/pdf",
        data={"rev": str(rev)},
        files={"file": ("old-tab.pdf", b"%PDF", "application/pdf")},
    )
    assert result.status_code == 422 and "Trạng thái đã đổi" in result.text
    assert not list(core.DATA.glob("*.pdf"))
