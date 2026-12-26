"""A learner's first controlled comparison, independent of the demonstration dataset."""

from copy import deepcopy

from pydantic import BaseModel, ConfigDict, Field

import coaching
import core
import mentor
import research_skills
import study_review
from guidance import InputError, expresses_doubt


class Idea(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    baseline: str = Field(min_length=2, max_length=180)
    alternative: str = Field(min_length=2, max_length=180)
    reason: str = Field(min_length=8, max_length=450)
    first_try: str = Field(min_length=8, max_length=300)


def propose(rev):
    with core.connect() as db:
        s = core.state(db)
    core.require(
        active(s) and rev == s["rev"] and current(s["personal"]) == "compare",
        "Hãy yêu cầu lại từ việc hiện tại.",
    )
    detail = {
        "profile": s["personal"]["profile"],
        "request": (
            "Hướng dẫn người lần đầu nghiên cứu bằng tiếng Việt đời thường. "
            "Dùng đúng dữ liệu và thiết bị đã có. Tránh chữ viết tắt, tên công cụ và thuật ngữ. "
            "Không giả định người học có thể cài đặt, huấn luyện hay mua thêm thứ gì. "
            "baseline và alternative là hai cụm từ ngắn, chỉ khác một yếu tố. "
            "reason giải thích vì sao so sánh và giữ điều gì giống nhau. "
            "first_try là một việc cụ thể có thể làm ngay trên một trường hợp duy nhất, "
            "nêu cách quan sát sự khác biệt. Giữ đúng đối tượng nghiên cứu (máy hay người). "
            "reason và first_try mỗi phần đúng một câu dưới 25 từ, kết thúc bằng dấu chấm. "
            "Mỗi cách dưới 12 từ. Không bịa kết quả."
        ),
    }
    # Constrain the structure during decoding and check lengths after generation.
    # A hard character ceiling in the grammar can cut a sentence in mid-word.
    schema = Idea.model_json_schema()
    for field in schema["properties"].values():
        field.pop("maxLength", None)
    raw, stats = mentor.generate("scope_topic", detail, schema)
    try:
        idea = Idea.model_validate_json(raw)
    except ValueError as exc:
        raise ValueError("Gợi ý chưa đủ rõ. Bạn có thể tự nhập hoặc thử lại.") from exc
    core.require(
        all(line.endswith((".", "!", "?")) for line in (idea.reason, idea.first_try)),
        "Gợi ý bị ngắt. Bạn có thể tự nhập hoặc thử lại.",
    )
    core.require(
        " ".join(idea.baseline.casefold().split())
        != " ".join(idea.alternative.casefold().split()),
        "Hai cách được gợi ý đang trùng nhau.",
    )
    with core.connect() as db:
        core.require(core.state(db)["rev"] == rev, "Hồ sơ đã thay đổi. Hãy thử lại.")
    return {"idea": idea.model_dump(), "stats": stats}


# Keep a topic, an exercise and their decisions separate, even when both are open.
def active(s):
    return s.get("workspace") == "personal"


def initial():
    return {
        "version": 1,
        "answers": {},
        "events": [],
        "feedback": {},
        "samples": [],
        "open": {},
        "versions": [],
        "papers": [],
        "claims": [],
        "chat": [],
    }


def current(g):
    if g.get("summary"):
        return "report"
    if g.get("track") in coaching.TRACKS:
        return "focus"
    if "observation" in g:
        return "reflect"
    if "approved" in g:
        return "pilot"
    if "metric" in g["answers"]:
        return "review"
    if "baseline" in g["answers"]:
        return "metric"
    if "topic" in g["answers"]:
        return "compare"
    return "topic"


def suggestion(a):
    if "metric" not in a:
        return {}
    effect = "giảm" if a["direction"] == "less" else "tăng"
    return {
        "question": f"Với chủ đề “{a['topic']}”, dùng {a['alternative']} thay cho {a['baseline']} có làm {effect} {a['metric']} không?",
        "hypothesis": f"So với {a['baseline']}, {a['alternative']} sẽ làm {effect} {a['metric']}.",
        "check": f"Nếu {a['metric']} không {effect} khi giữ cùng điều kiện, dự đoán chưa được ủng hộ.",
    }


def describe(g):
    a = g["answers"]
    key = current(g)
    template = suggestion(a)
    prompts = {
        "report": (
            "Bạn đã lưu bản tiến độ",
            "Lần tới, hãy bắt đầu từ việc bạn vừa chọn.",
            g.get("summary", {}).get("next_step", ""),
            "Nếu có thông tin mới, hãy xem lại nhận định và giới hạn.",
        ),
        "topic": (
            "Điều gì khiến bạn tò mò?",
            "Kể một tình huống bạn muốn hiểu hoặc cải thiện. Mình sẽ cùng bạn biến nó thành một câu hỏi có thể kiểm tra.",
            "Nghĩ về lần gần nhất một công cụ làm bạn thất vọng. Nó làm gì và trong hoàn cảnh nào?",
            "Ví dụ · Tìm tài liệu trên lớp hay bỏ sót kết quả khi gõ sai một chữ.",
        ),
        "compare": (
            "Bạn muốn thử thay đổi điều gì?",
            f"Bạn đang tìm hiểu “{a.get('topic', '')}”. Ta cần giữ một cách cũ làm mốc để biết cách mới có giúp ích.",
            "Bắt đầu từ cách bạn đang làm. Sau đó chỉ thay đổi một điều và giữ nguyên phần còn lại.",
            "Ví dụ · So tìm chính xác từng chữ với tìm cho phép sai một ký tự, trên cùng danh sách tài liệu.",
        ),
        "metric": (
            "Bạn sẽ nhận ra sự khác biệt bằng cách nào?",
            f"So “{a.get('baseline', '')}” với “{a.get('alternative', '')}”. Chọn một thứ có thể đếm hoặc đo bằng công cụ bạn có.",
            "Thử với một trường hợp. Bạn có thể ghi lại số lỗi, thời gian hay số lần làm đúng không?",
            "Ví dụ · Đếm kết quả đúng trong năm vị trí đầu. Càng nhiều càng tốt. Dùng cùng câu hỏi và cùng kho tài liệu.",
        ),
        "review": (
            "Đây có phải điều bạn muốn kiểm tra?",
            "Mình ghép các ý của bạn thành một câu hỏi nháp. Bạn có thể sửa trước khi quyết định thử.",
            "Nếu cả hai cách đều cho kết quả như nhau, bạn còn giữ dự đoán ban đầu không?",
            template.get("check", ""),
        ),
        "pilot": (
            "Hãy thử trên một trường hợp trước",
            f"Dùng cả hai cách trên cùng một trường hợp. Ghi riêng {a.get('metric', '')} cho mỗi cách. Mục tiêu lúc này là kiểm tra khả năng đo.",
            "Ghi tên trường hợp, điều giữ nguyên, kết quả từng cách và điều bất ngờ. Nếu chưa thử, giữ việc này mở.",
            "Minh họa · Cùng một truy vấn gõ sai, cách cũ tìm đúng 1 trong 5 kết quả, cách mới tìm đúng 2. Một lần thử chưa đủ để kết luận.",
        ),
        "reflect": (
            "Điều gì có thể giải thích kết quả này?",
            "Chọn một trường hợp có thể làm cách mới kém hơn. Kiểm tra thêm một nguồn độc lập trước khi mở rộng.",
            "Mở Tài liệu, thêm một PDF bạn được phép dùng và kiểm một đoạn có liên quan. Ghi giới hạn riêng.",
            "Ví dụ · Tìm gần đúng có thể trả lại nhiều tài liệu không liên quan khi hai từ gần giống nhau.",
        ),
    }
    title, why, hint, example = coaching.focus(g) if key == "focus" else prompts[key]
    if key == "focus" and g.get("next_action") and not g.get("paused"):
        title = "Việc bạn đã chọn lần trước"
        hint = g["next_action"]
    work_id = "own-" + key
    work = {
        "key": key,
        "id": work_id,
        "title": title,
        "why": why,
        "hint": hint,
        "example": example,
        "source": "user",
        "status": "open"
        if work_id in g["open"]
        else "sample"
        if work_id in g["samples"]
        else "active",
    }
    return {
        **{k: v for k, v in g.items() if k != "chat"},
        "personal": True,
        "work": work,
        "suggestion": template,
        "feedback": g["feedback"].get(work_id, ""),
    }


def value(d, k, minimum=3, optional=False):
    v = d.get(k, "")
    if not isinstance(v, str) or len(v) > 1500:
        raise InputError(k, "Hãy viết tối đa 1.500 ký tự.")
    v = v.strip()
    if not optional and (len(v) < minimum or expresses_doubt(v)):
        raise InputError(
            k, "Hãy ghi một ý cụ thể hoặc chọn “Tôi đang vướng” để cùng gỡ."
        )
    return v


def locate_passage(db, g, d):
    paper = d.get("paper")
    core.require(paper in g["papers"], "Chọn PDF của đề tài này.")
    page = d.get("page")
    if type(page) is not int or not 1 <= page <= 300:
        raise InputError("page", "Nhập đúng số trang PDF.")
    row = db.execute(
        "select text from spans where paper=? and page=?", (paper, page)
    ).fetchone()
    quote = value(d, "quote", 15)
    if not row or quote not in row[0]:
        raise InputError(
            "quote", "Sao chép nguyên văn từ trang đã chọn rồi đối chiếu lại."
        )
    start = row[0].index(quote)
    return paper, page, quote, start


RELATIONS = {
    "supports": "Ủng hộ",
    "contradicts": "Trái với nhận định",
    "unclear": "Chưa đủ căn cứ",
    "pending": "Chưa đánh giá",
}


def cite(db, g, d):
    paper, page, quote, start = locate_passage(db, g, d)
    relation = d.get("relation", "pending")
    core.require(relation in RELATIONS, "Chọn mức hỗ trợ của đoạn trích.")
    comment = value(d, "comment", 8)
    alerts = research_skills.warnings(comment, quote)
    if relation == "supports" and research_skills.unsupported(comment, quote):
        raise InputError("comment", alerts[0] + " Hãy sửa hoặc chọn Chưa đủ căn cứ.")
    claim = {
        "paper": paper,
        "page": page,
        "quote": quote,
        "start": start,
        "end": start + len(quote),
        "comment": comment,
        "relation": relation,
        "limit": value(d, "limit", optional=True),
        "warnings": alerts,
        "at": core.now(),
        "origin": "user",
    }
    core.require(
        not any(
            all(c[k] == claim[k] for k in ("paper", "page", "quote", "comment"))
            for c in g["claims"]
        ),
        "Nhận xét này đã được lưu.",
    )
    g["claims"].append(claim)


def apply(db, g, d):
    key = current(g)
    a = g["answers"]
    event = d["event"]
    if event in ("cite", "progress", "synthesis", "record", "approve_plan", "answer"):
        g.pop("next_action", None)
    if event == "synthesis":
        core.require(
            g.get("profile") and not g.get("paused") and study_review.evidence(g),
            "Hãy ghi một quan sát hoặc kiểm tra nguồn trước.",
        )
        report = {k: value(d, k, 8) for k in ("finding", "limitation", "next_step")}
        study_review.reopen(g)
        g["summary"] = {**report, "at": core.now(), "origin": "user"}
        return ""
    if event == "continue_work":
        core.require(key == "report", "Chưa có bản tiến độ.")
        g["next_action"] = g["summary"]["next_step"]
        study_review.reopen(g)
        return ""
    if event in ("cite", "progress"):
        study_review.reopen(g)
    if event in (
        "choose",
        "reject_all",
        "reject_one",
        "pause",
        "resume",
        "budget",
        "progress",
    ):
        return coaching.update(g, d)
    if event == "cite":
        cite(db, g, d)
    elif event == "edit":
        target = d.get("target")
        core.require(
            d.get("confirmed") is True
            and target in ("topic", "compare", "metric", "review"),
            "Hãy xem ảnh hưởng trước khi sửa.",
        )
        review_keys = (
            "next_action",
            "measurement",
            "measurements",
            "summary",
            "summaries",
        )
        keys = (
            *review_keys,
            "progress",
            "track",
            "changes",
            "choice",
            "document",
            "papers",
            "answers",
            "profile",
            "approved",
            "observation",
            "claims",
            "open",
            "chat",
            "feedback",
            "samples",
        )
        g["versions"].append(
            {
                **deepcopy({k: g[k] for k in keys if k in g}),
                "at": core.now(),
                "target": target,
            }
        )
        keep = {
            "topic": (),
            "compare": ("topic",),
            "metric": ("topic", "baseline", "alternative"),
            "review": tuple(a),
        }
        g["answers"] = {k: a[k] for k in keep[target] if k in a}
        for k in ("approved", "observation", *review_keys):
            g.pop(k, None)
        if target == "topic":
            for k in (
                "profile",
                "track",
                "choice",
                "progress",
                "changes",
                "paused",
                "options",
                "declined",
                "document",
                "limits",
            ):
                g.pop(k, None)
            g["papers"] = []
            g["claims"] = []
            g["open"] = {}
        g.update(chat=[], feedback={}, samples=[])
    elif event == "answer" and key == "topic":
        note = value(d, "note", optional=True)
        if (
            len(note) < 5
            or expresses_doubt(note)
            or note.casefold() in ("chưa biết", "không biết", "chưa có đề tài")
        ):
            return "Chưa có đề tài cũng được. Hãy chọn một việc bạn làm hằng ngày, chẳng hạn tìm tài liệu. Có điều gì mất thời gian hoặc hay sai?"
        a["topic"] = note
        g["profile"] = {
            "goal": note,
            "time": value(d, "time", optional=True),
            "resources": value(d, "resources", optional=True),
        }
    elif event == "answer" and key == "compare":
        old, new = value(d, "baseline", 2), value(d, "alternative", 2)
        if " ".join(old.casefold().split()) == " ".join(new.casefold().split()):
            raise InputError(
                "alternative",
                "Hai cách đang giống nhau. Bạn sẽ thay đổi đúng một điều gì?",
            )
        a.update(baseline=old, alternative=new)
    elif event == "answer" and key == "metric":
        if d.get("direction") not in ("less", "more"):
            raise InputError("direction", "Chọn tăng hay giảm là tốt hơn.")
        a.update(
            metric=value(d, "metric"),
            direction=d["direction"],
            control=value(d, "control", 5),
        )
    elif event == "approve_plan" and key == "review":
        g["approved"] = {
            "question": value(d, "questionText", 8)
            if "questionText" in d
            else value(d, "question", 8),
            "counter": value(d, "counter", 8),
            "at": core.now(),
            "origin": "user",
        }
    elif event == "record" and key == "pilot":
        g["observation"] = {
            "text": value(d, "note", 12),
            "at": core.now(),
            "origin": "user",
        }
    else:
        raise ValueError("Việc đang làm đã thay đổi. Hãy mở lại hồ sơ.")
    return ""


def notes(g, books):
    a = g["answers"]
    w = describe(g)["work"]
    lines = ["# Sổ tay nghiên cứu cá nhân", a.get("topic", "Đang tìm chủ đề")]
    if g.get("document"):
        lines.extend(
            [
                "## Tài liệu người dùng gửi",
                g["document"]["name"],
                "SHA-256 " + g["document"]["sha256"],
            ]
        )
    if "profile" in g:
        lines.extend(filter(None, [g["profile"]["time"], g["profile"]["resources"]]))
    if g.get("choice"):
        lines.extend(["## Lý do gợi ý ban đầu", g["choice"]["why"]])
    if g.get("progress"):
        lines.extend(["## Ghi chép của bạn", *(v["text"] for v in g["progress"])])
    if "baseline" in a:
        lines.extend(["## So sánh", a["baseline"], a["alternative"]])
    if "metric" in a:
        lines.extend(
            [
                "## Giả thuyết đề xuất",
                suggestion(a)["hypothesis"],
                "Giữ nguyên · " + a["control"],
            ]
        )
    if "approved" in g:
        lines.extend(
            [
                "## Câu hỏi đã duyệt",
                g["approved"]["question"],
                "## Điều có thể bác bỏ",
                g["approved"]["counter"],
            ]
        )
    if "observation" in g:
        lines.extend(
            [
                "## Ghi chép thử do người dùng cung cấp",
                g["observation"]["text"],
                "Chưa đủ để kết luận.",
            ]
        )
    for c in g["claims"]:
        lines.extend(
            [
                f"## {books[c['paper']]['name']} · trang {c['page']} · SHA-256 {c['paper']}",
                "> " + c["quote"],
                "Nhận xét cá nhân · " + c["comment"],
                "Đánh giá của người đọc · "
                + RELATIONS.get(c.get("relation"), "Chưa đánh giá"),
                *(["Giới hạn · " + c["limit"]] if c.get("limit") else []),
                *c.get("warnings", []),
            ]
        )
    lines.extend(study_review.notes(g))
    if g["open"]:
        lines.extend(["## Điều còn vướng", *g["open"].values()])
    return "\n\n".join([*lines, "## Việc tiếp theo", w["title"], w["why"], w["hint"]])
