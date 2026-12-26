"""Research decisions require explicit user input, even after a model reply."""

import json

import pytest
from fastapi.testclient import TestClient

import app
import conversation
import core
import mentor


@pytest.fixture
def learner(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "DATA", tmp_path)
    monkeypatch.setattr(app, "DATA", tmp_path)
    monkeypatch.setattr(mentor, "ready", lambda: False)
    with TestClient(app.app, headers={"X-Mentor": "1"}) as client:
        yield client


def state(c):
    return c.get("/api/project").json()


def discuss(c, text, rev=None):
    return c.post(
        "/api/directions",
        json={"rev": state(c)["rev"] if rev is None else rev, "q": text},
    )


def act(c, event, code=200, **values):
    r = c.post(
        "/api/action",
        json={
            "rev": state(c)["rev"],
            "op": "guide",
            "data": {"event": event, **values},
        },
    )
    assert r.status_code == code, r.text
    return state(c)["guide"]


def test_pick_edit_resume_change_budget_and_show_impact(learner, monkeypatch):
    c = learner
    rev = state(c)["rev"]
    r = discuss(c, "Tôi muốn tìm hiểu lỗi nhận dạng chữ viết tay")
    assert r.is_success, r.text
    g = state(c)["guide"]
    assert len(g["options"]) == 2 and not g["answers"]
    assert discuss(c, "tab cũ", rev).status_code == 422
    act(c, "choose", 422, index=3, note="Nhận dạng chữ")
    act(c, "reject_one", index=1)
    act(c, "choose", 422, index=1, note="Nhận dạng chữ")
    g = act(
        c,
        "choose",
        index=0,
        note="Mô tả lỗi với chữ số viết tay",
        time="Một tuần",
        resources="20 ảnh mẫu",
        track="observe",
    )
    assert g["work"]["key"] == "focus" and not g.get("approved")
    assert "chữ số" in g["answers"]["topic"]
    act(c, "progress", 422, note="Chưa làm được")
    g = act(c, "progress", note="Ảnh thứ hai bị đọc nhầm số 6 thành 8.")
    assert "6 thành 8" in c.get("/export/study").text
    act(c, "pause")
    core.init()
    assert state(c)["guide"]["paused"]
    act(c, "resume")
    g = act(c, "budget", time="15 phút", resources="20 ảnh mẫu", pace="short")
    assert "15 phút" in g["work"]["why"] and "Một tuần" in str(g["changes"])

    async def tokens(body):
        assert "15 phút" in str(body) and "6 thành 8" in str(body)
        yield "Mình cùng kiểm tra lại một ảnh nhé."

    monkeypatch.setattr(conversation, "tokens", tokens)
    for i in range(4):
        assert c.post(
            "/api/chat", json={"rev": state(c)["rev"], "q": f"Giải thích thêm {i}"}
        ).is_success
    assert state(c)["guide"]["work"] == g["work"]
    g = act(c, "edit", target="topic", confirmed=True)
    assert not g.get("progress") and g["versions"][-1]["progress"]
    assert not g.get("options")


def test_rejected_options_never_become_decisions(learner):
    c = learner
    assert discuss(c, "Chưa có đề tài").is_success
    g = act(c, "reject_all")
    assert not g.get("options") and not g["answers"] and g["feedback"]
    act(c, "choose", 422, index=0, note="Tôi thử lại")
    assert discuss(c, "Tôi có bảng kết quả CSV, muốn kiểm tra số liệu").is_success
    g = state(c)["guide"]
    assert g["options"][0]["track"] == "results"
    g = act(c, "choose", index=0, note=g["options"][0]["title"], track="results")
    assert "cột" in str(g["work"]).lower() and not g["answers"].get("baseline")


def test_uploaded_excerpt_and_model_are_not_authority(learner, monkeypatch):
    c = learner
    file = ("paper.txt", ("Đề tài học máy. " * 950).encode())
    result = c.post(
        "/api/idea-file", data={"rev": state(c)["rev"]}, files={"file": file}
    )
    assert result.is_success
    assert state(c)["guide"]["document"]["truncated"]
    monkeypatch.setattr(mentor, "ready", lambda: True)

    def generate(skill, detail, schema):
        assert "Đề tài học máy" in str(detail)
        return json.dumps(
            {
                "summary": "Đây là đề xuất học máy.",
                "options": [
                    {
                        "title": "Nhìn lỗi phân lớp",
                        "why": "Có thể thử ngay",
                        "step": "Xem một hàng bị sai",
                        "track": "observe",
                    }
                ]
                * 2,
            }
        ), {"model": "fake"}

    monkeypatch.setattr(mentor, "generate", generate)
    assert discuss(c, "Tôi nên bắt đầu thế nào?").is_success
    data = state(c)
    assert not data["chat"][-1]["stats"]["model"]
    assert len({o["title"] for o in data["guide"]["options"]}) == 2
    assert not data["guide"]["answers"]


def test_ignore_outdated_model(learner, monkeypatch):
    c = learner
    monkeypatch.setattr(mentor, "ready", lambda: True)

    def generate(*args):
        with core.connect() as db:
            core.save(db, core.state(db))
        return "{}", {}

    monkeypatch.setattr(mentor, "generate", generate)
    assert discuss(c, "Xử lý ngôn ngữ").status_code == 422
    assert not state(c)["chat"]


def test_model_route_names_are_not_suggested_as_actions(learner, monkeypatch):
    monkeypatch.setattr(mentor, "ready", lambda: True)

    def response(*args):
        options = [
            {"title": t, "track": k, "why": "Có dữ liệu sẵn", "step": k}
            for t, k in [("Xem một lỗi", "observe"), ("So sánh kết quả", "compare")]
        ]
        return json.dumps({"summary": "Chọn một phương án.", "options": options}), {
            "model": "stub"
        }

    monkeypatch.setattr(mentor, "generate", response)
    assert discuss(learner, "Nghiên cứu lỗi dịch máy").is_success
    assert all(o["step"] != o["track"] for o in state(learner)["guide"]["options"])


def test_extract_constraints_only_from_user_and_cancel_changed_focus(learner):
    c = learner
    assert discuss(c, "Em có một tuần và 10 bản thu. Muốn tìm hiểu lỗi.").is_success
    g = state(c)["guide"]
    assert g["limits"] == {"time": "một tuần", "resources": "10 bản thu"}
    g = act(
        c,
        "choose",
        index=0,
        note="Ghi lại lỗi khi dịch văn bản",
        track="observe",
        **g["limits"],
    )
    assert "thu" not in g["work"]["hint"]
    assert "10 bản thu" in c.get("/export/study").text


def test_blank_project_backup_and_missing_example(tmp_path, monkeypatch, learner):
    import domain

    monkeypatch.setattr(domain, "PROPOSAL", tmp_path / "missing.docx")
    c = learner
    initial = state(c)
    act(c, "template", 422)
    assert state(c) == initial
    archive = c.get("/export/backup").content
    assert c.post("/api/restore", files={"file": ("study.zip", archive)}).is_success
    assert state(c)["guide"] == initial["guide"]


def start_notes(c):
    discuss(c, "Tôi muốn tìm hiểu lỗi nhận dạng chữ viết tay")
    act(c, "choose", index=0, note="Lỗi đọc chữ viết tay", track="observe")


def paired(c, content, origin="user", rev=None):
    return c.post(
        "/api/paired",
        data={
            "rev": state(c)["rev"] if rev is None else rev,
            "unit": "lỗi",
            "origin": origin,
        },
        files={"file": ("ketqua.csv", content.encode())},
    )


def test_learner_report_reopens_with_new_evidence(learner):
    c = learner
    start_notes(c)
    summary = {
        "finding": "Ảnh thứ nhất bị đọc sai số 6.",
        "limitation": "Mới thử một ảnh duy nhất.",
        "next_step": "Thử ảnh chụp từ góc khác.",
    }
    act(c, "synthesis", 422, **summary)
    act(c, "progress", note="Số 6 bị đọc thành 8 trong lần đầu.")
    act(c, "synthesis", 422, **{**summary, "limitation": " "})
    g = act(c, "synthesis", **summary)
    assert g["work"]["key"] == "report" and g["work"]["hint"] == summary["next_step"]
    assert all(v in c.get("/export/report").text for v in summary.values())
    g = act(c, "continue_work")
    assert g["work"]["hint"] == summary["next_step"]
    assert (
        g["work"]["key"] == "focus"
        and g["summaries"][-1]["finding"] == summary["finding"]
    )
    act(c, "synthesis", **summary)
    g = act(c, "progress", note="Thử thêm ảnh khác không có lỗi.")
    assert g["work"]["hint"] != summary["next_step"]
    assert "summary" not in g and len(g["summaries"]) == 2
    assert summary["finding"] not in c.get("/export/report").text


def test_measures_scope_validation_and_revisions(learner):
    c = learner
    header = "mã;cũ;mới\n"
    valid = header + "a;3;2\nb;4;1\n"
    assert paired(c, valid).status_code == 422
    start_notes(c)
    rev = state(c)["rev"]
    for rows in ("", "a;1;", "a;1;NaN", "a;1;inf", "a;1;2\na;2;3", ";2;3", "a;1;2;4"):
        assert paired(c, header + rows).status_code == 422
    assert state(c)["rev"] == rev
    assert paired(c, valid, "illustrative").status_code == 200
    assert "a;3;2" not in c.get("/export/report").text
    assert "minh họa" in c.get("/export/report").text.lower()
    assert paired(c, valid, rev=rev).status_code == 422
    assert paired(c, valid).status_code == 200
    g = state(c)["guide"]
    assert g["measurement"]["delta"] == -2 and g["measurement"]["count"] == 2
    assert g["measurement"]["minimum"]["id"] == "b"
    assert g["measurement"]["sha256"] in c.get("/export/report").text
    assert paired(c, header + "a;1;4\nb;6;1\n").status_code == 200
    result = state(c)["guide"]["measurement"]
    assert (
        result["delta"] == -1
        and result["maximum"]["delta"] == 3
        and result["minimum"]["delta"] == -5
    )
    g = act(c, "edit", target="topic", confirmed=True)
    assert not g.get("measurement") and g["versions"][-1]["measurement"]["count"] == 2


def test_word_rows_stay_by_their_paragraph_when_renamed(learner):
    from io import BytesIO

    from docx import Document

    doc = Document()
    doc.add_paragraph("Đề xuất nhận dạng chữ")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Nhóm"
    table.cell(0, 1).text = "Số ảnh"
    table.cell(1, 0).text = "Bộ thử"
    table.cell(1, 1).text = "35"
    doc.add_paragraph("Phụ lục dài. " * 1100)
    stream = BytesIO()
    doc.save(stream)
    versions = []
    for name in ("chu-viet.docx", "doi-ten.docx"):
        r = learner.post(
            "/api/idea-file",
            data={"rev": state(learner)["rev"]},
            files={"file": (name, stream.getvalue())},
        )
        assert r.is_success
        g = state(learner)["guide"]
        assert not g["answers"]
        versions.append(g["document"]["excerpt"])
    assert versions[0] == versions[1]
    assert "[Bảng 1, hàng 2] Bộ thử | 35" in versions[0][:4500]
    assert versions[0].index("Bộ thử") < versions[0].index("Phụ lục")
