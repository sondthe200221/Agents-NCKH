"""Read-only help with a passage chosen by the learner from the local library."""

import httpx
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

import core
import inquiry
import mentor
import research_skills

router = APIRouter()


class Passage(BaseModel):
    rev: int
    paper: str
    page: int = Field(strict=True, ge=1, le=300)
    quote: str = Field(max_length=1500)
    comment: str = Field(default="", max_length=1500)


class Explanation(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    explanation: str = Field(min_length=10, max_length=650)
    limit: str = Field(min_length=6, max_length=400)
    question: str = Field(min_length=8, max_length=350)


def draft(quote, topic):
    if mentor.ready():
        try:
            raw, stats = mentor.generate(
                "read_paper_vi",
                {
                    "request": "Chỉ dựa vào đoạn trích. Viết tiếng Việt dễ hiểu. explanation diễn giải điều tác giả nêu trong một hoặc hai câu. limit nêu một điều chưa biết từ đoạn này. question hỏi người học một chi tiết cần tìm trong bài. Không bổ sung số liệu, không kết luận ngoài đoạn, không đưa ra quyết định thay người đọc.",
                    "topic": topic,
                    "passage": quote,
                },
                Explanation.model_json_schema(),
            )
            parsed = Explanation.model_validate_json(raw).model_dump()
            if not research_skills.unsupported(
                " ".join(parsed.values()), quote
            ) and parsed["question"].endswith("?"):
                return {**parsed, "model": stats["model"]}
        except (
            ValueError,
            TypeError,
            RuntimeError,
            KeyError,
            IndexError,
            httpx.HTTPError,
        ):
            pass
    return {
        "model": None,
        "explanation": "Hãy tìm đối tượng được nghiên cứu và điều tác giả làm với nó trong câu đã chọn.",
        "limit": "Chỉ đối chiếu được chữ trong đoạn. Chưa có bản diễn giải đủ tin cậy.",
        "question": "Đoạn này mô tả cách thử hay đã nêu kết quả? Hãy tìm chỗ cho biết điều kiện thử.",
    }


@router.post("/api/reading")
def read_passage(request: Passage):
    with core.connect() as db:
        s = core.state(db)
        core.require(
            inquiry.active(s) and s["rev"] == request.rev,
            "Hồ sơ đã đổi. Mở lại trang tài liệu.",
        )
        g = s["personal"]
        paper, page, quote, start = inquiry.locate_passage(db, g, request.model_dump())
    result = draft(quote, g["answers"].get("topic", ""))
    with core.connect() as db:
        core.require(
            core.state(db)["rev"] == request.rev,
            "Hồ sơ đã đổi trong khi đọc. Mở lại tài liệu.",
        )
    return {
        **result,
        "quote": quote,
        "paper": paper,
        "page": page,
        "start": start,
        "warnings": research_skills.warnings(request.comment, quote),
    }
