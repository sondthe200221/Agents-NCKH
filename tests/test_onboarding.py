"""A new learner starts from their own interest and can attach a proposal."""

from io import BytesIO

import docx
from fastapi.testclient import TestClient

import app
import conversation
import core
import domain


def client_at(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "DATA", tmp_path)
    monkeypatch.setattr(app, "DATA", tmp_path)
    core.init()
    return TestClient(app.app, headers={"X-Mentor": "1"})


def test_fresh_project_starts_with_the_learner(tmp_path, monkeypatch):
    monkeypatch.setattr(domain, "PROPOSAL", tmp_path / "absent.docx")
    c = client_at(tmp_path, monkeypatch)
    state = c.get("/api/project").json()
    assert state["guide"]["personal"] is True
    assert state["guide"]["work"]["key"] == "topic"
    assert state["doc"] is None
    assert not state["books"]


def test_uploaded_proposal_is_kept_in_personal_context(tmp_path, monkeypatch):
    c = client_at(tmp_path, monkeypatch)
    d = docx.Document()
    d.add_paragraph("Tôi muốn tìm hiểu nhận dạng tiếng nói trong phòng ồn.")
    body = BytesIO()
    d.save(body)
    rev = c.get("/api/project").json()["rev"]
    r = c.post(
        "/api/idea-file",
        data={"rev": str(rev)},
        files={
            "file": (
                "de-xuat.docx",
                body.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert r.status_code == 200, r.text
    guide = c.get("/api/project").json()["guide"]
    assert guide["document"]["name"] == "de-xuat.docx"
    assert "nhận dạng tiếng nói" in guide["document"]["excerpt"]
    assert guide["work"]["key"] == "topic"
    assert (
        c.post(
            "/api/idea-file",
            data={"rev": str(rev)},
            files={"file": ("bad.txt", b"test", "text/plain")},
        ).status_code
        == 422
    )
    backup = c.get("/export/backup")
    assert backup.status_code == 200
    restored = c.post("/api/restore", files={"file": ("backup.zip", backup.content)})
    assert restored.status_code == 200, restored.text
    assert (
        c.get("/api/project").json()["guide"]["document"]["sha256"]
        == guide["document"]["sha256"]
    )


def test_discussion_uses_uploaded_proposal(tmp_path, monkeypatch):
    c = client_at(tmp_path, monkeypatch)
    text = b"I want to study errors in speech recognition in a noisy room. I have ten recordings."
    rev = c.get("/api/project").json()["rev"]
    result = c.post(
        "/api/idea-file",
        data={"rev": str(rev)},
        files={"file": ("research.txt", text, "text/plain")},
    )
    assert result.is_success

    async def answer(body):
        assert "speech recognition" in str(body)
        assert "Text2SQL" not in str(body)
        yield "Bạn muốn tìm hiểu lỗi nào thường gặp nhất trong mười bản ghi?"

    monkeypatch.setattr(conversation, "tokens", answer)
    current = c.get("/api/project").json()
    response = c.post(
        "/api/chat",
        json={"rev": current["rev"], "q": "Giúp tôi chọn một câu hỏi nhỏ"},
    )
    assert response.is_success, response.text
    assert "mười bản ghi" in c.get("/api/project").json()["chat"][-1]["text"]


def test_existing_unstarted_example_opens_personal_with_backup(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "DATA", tmp_path)
    monkeypatch.setattr(app, "DATA", tmp_path)
    core.init()
    with core.connect() as db:
        s = core.initial(core.proposal())
        s["chat"] = [{"q": "Ví dụ cũ", "text": "Giữ lại", "stage": 0}]
        s["rev"] = 10
        core.save(db, s)
    core.init()
    with core.connect() as db:
        result = core.state(db)
    assert result["workspace"] == "personal"
    assert result["chat"][0]["text"] == "Giữ lại"
    assert len(list(tmp_path.glob("before-onboarding-*.sqlite"))) == 1
