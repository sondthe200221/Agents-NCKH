"""Cases observed during the December UX walkthrough."""

import pytest
from fastapi.testclient import TestClient

import app
import core
import runs
from domain import draft


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "DATA", tmp_path)
    monkeypatch.setattr(app, "DATA", tmp_path)
    with core.connect() as db:
        db.executescript(
            "create table project(id primary key,body);create virtual table spans using fts5(paper unindexed,page unindexed,text);create table papers(id primary key,body);"
        )
        db.execute(
            "insert into spans values('a',1,'Đoạn nguyên văn thứ nhất và đoạn nguyên văn thứ hai.')"
        )
        s = core.initial(core.proposal())
        s.update(stage=3, selected=["a"])
        core.save(db, s)
    return s


def test_other_question_cannot_lock_memory_protocol(project):
    project["stage"] = 5
    project["fields"]["rq"] = project["doc"]["questions"][3][2]
    with pytest.raises(ValueError, match="RQ2"):
        core.advance(None, project, {"plan": draft()})


def test_open_question_is_not_an_evidence_claim(project):
    note = {
        "id": "a",
        "page": 1,
        "quote": "Đoạn nguyên văn thứ nhất",
        "comment": "Em chưa hiểu bài này.",
        "status": "stuck",
    }
    with core.connect() as db:
        core.record_read(db, project, note)
        assert "a" not in project["evidence"]
        assert "a" not in project["read"]
        core.advance(db, project, {})
    report = core.report(project, {"a": {"name": "A"}})
    assert "Em chưa hiểu" in report.split("## Câu hỏi còn mở")[1]
    project.update(stage=5)
    with pytest.raises(ValueError, match="đối chiếu"):
        core.advance(
            None,
            project,
            {
                "plan": dict(
                    draft(),
                    mode="user_upload",
                    pool="2" * 64,
                    rules="Quy tắc riêng",
                    dataset="SQL mẫu",
                )
            },
        )


def test_multiple_sources_and_resolution(project):
    note = {
        "id": "a",
        "page": 1,
        "quote": "Đoạn nguyên văn thứ nhất",
        "comment": "Chưa rõ giới hạn",
        "status": "stuck",
    }
    with core.connect() as db:
        core.record_read(db, project, note)
        core.record_read(
            db, project, dict(note, status="checked", comment="Chỉ thử đổi cột")
        )
        core.record_read(
            db,
            project,
            dict(
                note,
                status="checked",
                comment="Đối chứng riêng",
                quote="đoạn nguyên văn thứ hai",
                relation="counter",
            ),
        )
    report = core.report(project, {"a": {"name": "A"}})
    assert "Chỉ thử đổi cột" in report and "Đối chứng riêng" in report
    assert "Chưa rõ giới hạn" not in report


def test_user_run_cannot_skip_unfinished_task(project):
    project.update(stage=6, protocols=[{"spec": dict(draft(), mode="user_upload")}])
    with core.connect() as db:
        core.save(db, project)
    c = TestClient(app.app, headers={"X-Mentor": "1"})
    r = c.post(
        "/api/action",
        json={
            "op": "task",
            "rev": project["rev"],
            "data": {"status": "stuck", "note": "Em chưa làm được"},
        },
    )
    assert r.is_success
    with core.connect() as db:
        s = core.state(db)
        assert not s["tasks"]
        assert "chưa làm" in s["pending_tasks"]["0"]


def test_hash_message_names_field(project):
    project.update(stage=5)
    with pytest.raises(ValueError, match="SHA-256") as exc:
        core.advance(None, project, {"plan": dict(draft(), pool="chua-biet")})
    assert "pydantic" not in str(exc.value)


def test_offline_chat_gives_explanation(project, monkeypatch):
    import httpx

    import conversation

    async def offline(body):
        raise httpx.ConnectError("offline")
        yield

    monkeypatch.setattr(conversation, "tokens", offline)
    c = TestClient(app.app, headers={"X-Mentor": "1"})
    r = c.post("/api/chat", json={"q": "Snapshot R0 là gì?", "rev": project["rev"]})
    assert r.is_success
    with core.connect() as db:
        msg = core.state(db)["chat"][-1]
    assert "bản" in msg["text"] and "R0" in msg["text"] and not msg["stats"]["model"]


def test_inspect_episode(project):
    protocol = {"version": 1, "spec": draft()}
    project.update(stage=6, tasks=[{}] * 10, protocols=[protocol])
    app.add_run(project, runs.fixture(protocol), True)
    with core.connect() as db:
        core.save(db, project)
    r = TestClient(app.app).get("/api/episode", params={"id": "demo2"})
    assert r.is_success
    assert r.json()["all"] == ["STALE", "VALID", 1]
    assert r.json()["dependency"] == ["STALE", "STALE", 0]


def test_chat_bounds_output_and_keeps_stage(project, monkeypatch):
    import conversation

    async def reply(body):
        assert "giữ nguyên bảng và cột" in body["messages"][0]["content"]
        yield "Đơn đã hoàn. "
        yield "Tên cột giữ nguyên. Tổng cũ sai. Phần thừa."

    monkeypatch.setattr(conversation, "tokens", reply)
    c = TestClient(app.app, headers={"X-Mentor": "1"})
    r = c.post("/api/chat", json={"q": "Vì sao?", "rev": project["rev"]})
    assert r.is_success
    with core.connect() as db:
        s = core.state(db)
    assert s["stage"] == 3
    assert s["chat"][-1]["text"] == "Đơn đã hoàn. Tên cột giữ nguyên. Tổng cũ sai."


def test_cannot_check_same_question_as_evidence(project):
    note = {
        "id": "a",
        "page": 1,
        "quote": "Đoạn nguyên văn thứ nhất",
        "comment": "Em chưa hiểu bài này.",
    }
    with core.connect() as db:
        core.record_read(db, project, dict(note, status="stuck"))
        with pytest.raises(ValueError, match="nhận xét"):
            core.record_read(db, project, dict(note, status="checked"))


def test_stuck_text_must_change_to_resolve(project):
    import guidance

    project.update(stage=6, protocols=[{"spec": draft()}])
    note = {"note": "Không biết cách làm"}
    guidance.record_task(project, dict(note, status="stuck"), "t")
    with pytest.raises(ValueError, match="đầu ra"):
        guidance.record_task(project, dict(note, status="checked"), "t")
    guidance.record_task(project, dict(note, status="viewed", preview=True), "t")
    assert len(project["tasks"]) == 1 and project["pending_tasks"]["0"] == note["note"]
