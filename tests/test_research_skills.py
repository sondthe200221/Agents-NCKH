"""Personal research help should guide without deciding or inventing support."""

import json

import pytest
from fastapi.testclient import TestClient

import app
import conversation
import core
import mentor
import study_review


@pytest.fixture
def student(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "DATA", tmp_path)
    monkeypatch.setattr(app, "DATA", tmp_path)
    monkeypatch.setattr(mentor, "ready", lambda: False)
    monkeypatch.setattr(mentor, "URL", "http://127.0.0.1:1/v1")
    with TestClient(app.app, headers={"X-Mentor": "1"}) as c:
        yield c


def project(c):
    return c.get("/api/project").json()


def post(c, path, **data):
    return c.post("/api/" + path, json={"rev": project(c)["rev"], **data})


def act(c, event, **values):
    return post(c, "action", op="guide", data={"event": event, **values})


def test_clarify_then_choices_then_resume(student):
    c = student
    assert post(c, "directions", q="Em chưa có đề tài", clarify=True).is_success
    p = project(c)
    assert p["chat"][-1]["stats"]["skill"] == "mentor" and not p["guide"].get("options")
    assert not p["guide"]["answers"]
    assert post(
        c,
        "directions",
        q="Em hay gặp lỗi nhận dạng giọng nói, có 10 bản thu và một tuần",
    ).is_success
    g = project(c)["guide"]
    assert len(g["options"]) == 2 and all(
        o["question"].endswith("?") and o["risk"] for o in g["options"]
    )
    assert not g["answers"]
    assert act(
        c,
        "choose",
        note="Phân loại lỗi nhận dạng giọng nói",
        track="observe",
        index=0,
        time="một tuần",
        resources="10 bản thu",
    ).is_success
    assert act(c, "progress", note="Bản thứ nhất chép sai tên An.").is_success
    assert post(c, "chat", q="Lần trước em làm đến đâu rồi?").is_success
    r = project(c)["chat"][-1]
    assert (
        r["stats"]["skill"] == "mentor"
        and "tên An" in r["text"]
        and "một tuần" in r["text"]
    )
    assert not r["stats"]["model"]


QUOTE = "Both systems were tested on the same ten recordings in a quiet room."


def paper(c):
    with core.connect() as db:
        s = core.state(db)
        s["personal"]["papers"] = ["paper1"]
        db.execute(
            "insert into papers values(?,?)",
            (
                "paper1",
                json.dumps({"name": "Synthetic paper", "id": "paper1", "count": 2}),
            ),
        )
        db.execute(
            "insert into spans values(?,?,?)",
            ("paper1", 2, QUOTE + " No noisy recordings were included."),
        )
        core.save(db, s)
    return {"paper": "paper1", "page": 2, "quote": QUOTE}


def test_source_preview_does_not_certify_an_inference(student, monkeypatch):
    c = student
    source = paper(c)
    rev = project(c)["rev"]
    for invalid in (
        {"paper": "foreign"},
        {"page": 1},
        {"quote": "Invented text that is not present"},
    ):
        assert post(c, "reading", **{**source, **invalid}).status_code == 422
    view = post(
        c, "reading", **source, comment="Độ chính xác đạt 95% ở mọi môi trường."
    )
    assert view.is_success, view.text
    data = view.json()
    assert data["quote"] == QUOTE and data["warnings"] and "95" in str(data["warnings"])
    assert not data["model"] and project(c)["rev"] == rev
    assert not project(c)["guide"]["claims"]
    assert (
        act(
            c, "cite", **source, comment="Đạt 95% theo bài", relation="supports"
        ).status_code
        == 422
    )
    assert act(
        c,
        "cite",
        **source,
        comment="Không có bằng chứng cho phòng ồn.",
        relation="unclear",
        limit="Chỉ thử trong phòng yên tĩnh.",
    ).is_success
    assert "Chỉ thử trong phòng yên tĩnh" in c.get("/export/study").text
    assert project(c)["guide"]["claims"][0]["relation"] == "unclear"
    assert post(c, "reading", rev=rev, **source).status_code == 422


def test_bad_draft_is_filtered_and_stale_is_rejected(student, monkeypatch):
    c = student
    source = paper(c)
    monkeypatch.setattr(mentor, "ready", lambda: True)

    def fake(*args):
        return json.dumps(
            {
                "explanation": "Đã đạt 99% trong mọi trường hợp.",
                "limit": "Chưa biết.",
                "question": "Bạn nghĩ sao?",
            }
        ), {"model": "test"}

    monkeypatch.setattr(mentor, "generate", fake)
    data = post(c, "reading", **source).json()
    assert "99" not in str(data) and not data["model"]

    def changed(*args):
        with core.connect() as db:
            core.save(db, core.state(db))
        return fake()

    monkeypatch.setattr(mentor, "generate", changed)
    assert post(c, "reading", **source).status_code == 422


@pytest.mark.parametrize(
    "question,role",
    [
        ("Hai bài có khoảng trống nghiên cứu nào?", "gap"),
        ("Em nên thiết kế thí nghiệm thế nào?", "design"),
        ("Giúp em kiểm tra nhật ký chạy", "experiment"),
        ("Phản biện bản thảo của em", "review"),
        ("Đọc bài báo này giúp em", "reading"),
        ("Kiểm tra trích dẫn giúp em", "verify"),
        ("Viết bản tiến độ từ ghi chép", "writing"),
        ("Phân tích kết quả này", "results"),
        ("Gợi ý hướng nghiên cứu", "ideation"),
    ],
)
def test_route_one_task(student, monkeypatch, question, role):
    async def answer(body):
        yield "Hãy kiểm tra chi tiết trong tài liệu trước."

    monkeypatch.setattr(conversation, "tokens", answer)
    assert post(student, "chat", q=question).is_success
    assert project(student)["chat"][-1]["stats"]["skill"] == role


def test_result_advice_is_grounded_before_streaming(student, monkeypatch):
    c = student

    async def unsafe(body):
        yield "Kết quả đạt 97% trên toàn bộ dữ liệu."

    monkeypatch.setattr(conversation, "tokens", unsafe)
    r = post(c, "chat", q="Phân tích kết quả, lần này em đo được trung bình 2 giây.")
    assert "97%" not in r.text and project(c)["chat"][-1]["stats"]["filtered"]
    r = post(
        c,
        "chat",
        q="Độ chính xác tăng từ 80% lên 85% sau khi đổi dữ liệu và mô hình. Vì sao?",
    )
    assert "5 điểm phần trăm" in project(c)["chat"][-1]["text"] and "97%" not in r.text


def test_paper_data_is_not_a_learner_resource(student):
    c = student
    q = "Gợi ý hai hướng từ ghi chép"
    assert post(c, "directions", q=q, from_notes=True).status_code == 422
    src = paper(c)
    assert act(
        c,
        "cite",
        **src,
        comment="Bài dùng 10 bản thu trong phòng yên tĩnh.",
        relation="unclear",
        limit="Chưa biết khi ồn",
    ).is_success
    assert post(c, "directions", q=q, from_notes=True).is_success
    g = project(c)["guide"]
    assert not g.get("limits", {}).get("resources")
    assert all(
        o["title"].endswith("?") and "ghi chép" not in o["title"] for o in g["options"]
    )
    assert project(c)["chat"][-1]["references"][0]["quote"] == QUOTE
    assert act(c, "reject_all", reason="Em chỉ muốn đọc bài").is_success
    with core.connect() as db:
        assert (
            core.state(db)["personal"]["declined"][-1]["reason"]
            == "Em chỉ muốn đọc bài"
        )


def test_illustration_alone_cannot_be_report_evidence():
    assert not study_review.evidence(
        {"claims": [], "measurement": {"origin": "illustrative"}}
    )


def test_time_comparison_asks_for_missing_unit_of_analysis(student):
    assert post(
        student,
        "chat",
        q="Em thấy bản mới mất 5 giây thay vì 8 giây. Nhanh hơn được chưa?",
    ).is_success
    msg = project(student)["chat"][-1]
    assert (
        "tổng" in msg["text"] and "trung bình" in msg["text"] and msg["stats"]["local"]
    )


def test_observation_is_not_a_causal_claim(student):
    c = student
    assert post(c, "directions", q="Lỗi nhận dạng của máy khi chụp ảnh").is_success
    assert act(
        c, "choose", index=0, note="Lỗi khi chụp ảnh", track="observe"
    ).is_success
    assert act(c, "progress", note="Máy đọc sai biển số khi ánh sáng yếu.").is_success
    assert post(
        c, "chat", q="Thử nhìn cách khác về ghi chép gần nhất của tôi."
    ).is_success
    msg = project(c)["chat"][-1]
    assert (
        "ánh sáng yếu" in msg["text"]
        and "nguyên nhân" in msg["text"]
        and msg["stats"]["local"]
    )


def test_gap_requires_two_distinct_sources_even_after_two_notes(student):
    c = student
    src = paper(c)
    for comment in ("Dùng cùng bản ghi.", "Chỉ có phòng yên tĩnh."):
        assert act(c, "cite", **src, comment=comment).is_success
    assert post(c, "chat", q="Cho em khoảng trống nghiên cứu").is_success
    msg = project(c)["chat"][-1]
    assert (
        "hai bài" in msg["text"]
        and msg["stats"]["local"]
        and len(msg["references"]) == 1
    )


@pytest.mark.parametrize(
    "observation,question,expected",
    [
        (
            "Hai người chấm khác nhau, mỗi người xem một bản.",
            "Bản A 4 điểm, bản B 3 điểm. Kết luận A tốt hơn chưa?",
            "cùng thang",
        ),
        (
            "Em thêm dữ liệu huấn luyện cùng lúc và còn nhật ký.",
            "Em tăng kích thước mô hình, kết quả từ 72% lên 76%.",
            "nhật ký",
        ),
    ],
)
def test_changed_conditions_in_notes(student, observation, question, expected):
    assert post(student, "directions", q="Phân tích kết quả").is_success
    assert act(
        student, "choose", index=0, note="Kiểm tra kết quả", track="results"
    ).is_success
    assert act(student, "progress", note=observation).is_success
    assert post(student, "chat", q=question).is_success
    msg = project(student)["chat"][-1]
    assert expected in msg["text"] and msg["stats"]["local"]


def test_denominator_does_not_authorize_a_repeat_count():
    import research_skills

    ctx = {
        "question": "Sai 8/20 và 2/20",
        "recent_notes": [],
        "claims": [],
        "sources": [],
    }
    assert not research_skills.safe_reply("Thử mỗi thiết bị 20 lần.", ctx)
    assert research_skills.safe_reply("Bạn ghi sai 8/20.", ctx)


def test_compare_same_items_before_assigning_cause(student):
    c = student
    assert post(c, "directions", q="Phân tích kết quả").is_success
    assert act(
        c, "choose", index=0, note="So sánh thiết bị", track="results"
    ).is_success
    assert act(
        c, "progress", note="Hai lần thử dùng các tài liệu khác nhau."
    ).is_success
    assert post(c, "chat", q="Sai 8/20 và 2/20. Máy ảnh là nguyên nhân?").is_success
    answer = project(c)["chat"][-1]
    assert "cùng một tài liệu" in answer["text"] and "20 lần" not in answer["text"]
