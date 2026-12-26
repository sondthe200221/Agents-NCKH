"""Atlas research guidance. One task per turn, with local checks for factual claims."""

import re
from decimal import Decimal

# A role changes how Atlas helps, never which decisions the learner has approved.
ADVICE = {
    "mentor": (
        "Cùng tìm hiểu",
        "Giải thích trực tiếp điều đang vướng bằng ví dụ nhỏ. Dùng lại điều đã biết và chỉ hỏi một điều còn thiếu.",
        "Hãy nói điều bạn muốn làm nhưng chưa biết bắt đầu từ đâu.",
    ),
    "ideation": (
        "Tìm hướng",
        "Bắt đầu từ một tình huống quan sát được. Nêu một câu hỏi có thể kiểm tra với nguồn lực đang có. Chỉ nêu giả thuyết như một khả năng.",
        "Kể một việc gần đây có kết quả khác điều bạn mong đợi. Mình sẽ cùng bạn chọn một phần nhỏ để tìm hiểu.",
    ),
    "reading": (
        "Đọc hiểu",
        "Dùng đúng đoạn nguồn. Phân biệt điều tác giả nêu với diễn giải. Giải thích một ý bằng ví dụ nhỏ và chỉ ra điều đoạn trích chưa cho biết.",
        "Mở Tài liệu, chọn một câu trong PDF rồi bấm Giải thích đoạn này. Bắt đầu bằng điều tác giả thực sự đã thử.",
    ),
    "gap": (
        "Đối chiếu các bài",
        "So điều kiện đánh giá của hai bài đã đọc. Chỉ nêu một khoảng trống dự kiến trong phạm vi nguồn, kèm cách tìm bài phản bác.",
        "Chọn hai bài gần nhất. Đối chiếu dữ liệu và cách đo của mỗi bài trước khi nói còn thiếu nghiên cứu nào.",
    ),
    "design": (
        "Thiết kế phép thử",
        "Xác định cái thay đổi, cái giữ nguyên và cách đo. Đề xuất thử trên một trường hợp, kiểm rò rỉ dữ liệu nếu có chia tập.",
        "Lấy cùng một trường hợp và thay đổi đúng một yếu tố. Bạn sẽ đo điều gì ở cả hai lần?",
    ),
    "experiment": (
        "Theo dõi lần chạy",
        "Đọc ghi chép hoặc log. Nêu một điểm cần kiểm trước khi chạy lại. Không khẳng định đã chạy hoặc tự yêu cầu tài nguyên mới.",
        "Ghi phiên bản dữ liệu, cấu hình và một dòng kết quả của lần chạy. Điều gì khác với lần trước?",
    ),
    "results": (
        "Đọc kết quả",
        "Giữ đúng đơn vị. Bám vào ghi chép để chỉ ra điều kiện gây nhiễu và một cách so sánh công bằng. Không tự tính hay gán nguyên nhân từ một lần thử.",
        "So cùng một trường hợp và cùng đơn vị. Kiểm xem ngoài yếu tố muốn thử còn điều gì thay đổi giữa hai lần đo.",
    ),
    "verify": (
        "Kiểm tra bằng chứng",
        "Đối chiếu câu viết với đoạn nguồn. Nói rõ phần chưa được hỗ trợ. Không tự xác nhận trích dẫn.",
        "Mở đúng trang và so câu viết với đoạn gốc. Dữ liệu và điều kiện trong câu có khớp với đoạn trích không?",
    ),
    "writing": (
        "Soạn bản nháp",
        "Đưa ra một câu nháp từ ghi chép có thật và nêu giới hạn. Nếu thiếu bằng chứng, chỉ ra phần để trống.",
        "Ghi điều đã quan sát, giới hạn và việc tiếp theo. Bạn có thể dùng Viết bản tiến độ khi đã có ghi chép.",
    ),
    "review": (
        "Phản biện",
        "Chọn một nhận định yếu nhất, chỉ ra cách giải thích khác và phép kiểm có thể làm thay đổi nhận định.",
        "Thử tìm một trường hợp khiến nhận định của bạn sai. Cần thêm bằng chứng nào để phân biệt hai cách giải thích?",
    ),
}

TRIGGERS = (
    (
        "verify",
        ("trích dẫn", "kiểm nguồn", "kiểm chứng", "đối chiếu nguồn", "bằng chứng cho"),
    ),
    ("review", ("phản biện", "phản bác", "nhìn cách khác", "phản ví dụ", "điểm yếu")),
    (
        "gap",
        (
            "khoảng trống",
            "hai bài",
            "nghiên cứu liên quan",
            "tổng quan",
            "research gap",
        ),
    ),
    (
        "writing",
        (
            "bản tiến độ",
            "viết báo cáo",
            "soạn ",
            "viết bài",
            "dàn ý",
            "bản thảo",
            "viết đoạn",
        ),
    ),
    ("design", ("thiết kế", "đối chứng", "cách đo", "so sánh thế nào", "chia tập")),
    ("experiment", ("nhật ký chạy", "log chạy", "lỗi chạy", "cấu hình", "tái lập")),
    (
        "results",
        (
            "kết quả",
            "số liệu",
            "csv",
            "nhanh hơn",
            "giây",
            "thời gian chạy",
            "nguyên nhân",
            "chính xác",
            "kết luận",
            "tăng từ",
            "giảm từ",
        ),
    ),
    (
        "reading",
        ("đọc bài", "bài báo", "paper", "đoạn này", "tác giả", "giải thích đoạn"),
    ),
    (
        "ideation",
        ("gợi ý hướng", "chọn đề tài", "ý tưởng", "câu hỏi nghiên cứu", "giả thuyết"),
    ),
)


def route(q, g):
    lower = q.casefold()
    if recalling(lower):
        return "mentor"
    for key, words in TRIGGERS:
        if any(w in lower for w in words):
            return key
    if any(w in lower for w in ("là gì", "nghĩa là", "chưa hiểu")):
        return "mentor"
    return {"read": "reading", "results": "results"}.get(g.get("track"), "mentor")


def recalling(q):
    return any(
        w in q.casefold()
        for w in (
            "lần trước",
            "đến đâu rồi",
            "làm gì tiếp",
            "tiếp tục từ đâu",
            "đang làm gì",
            "nhắc lại tiến độ",
        )
    )


def numbers(text):
    return set(
        re.findall(
            r"(?<!\w)[+−-]?\d+(?:[.,]\d+)?%?", text.replace(" %", "%").replace(",", ".")
        )
    )


def unsupported(text, source):
    return sorted(numbers(text) - numbers(source))


def warnings(comment, quote):
    alerts = []
    missing = unsupported(comment, quote)
    if missing:
        alerts.append(
            "Đoạn trích không chứa số "
            + ", ".join(missing)
            + ". Hãy kiểm tra lại đơn vị và nguồn."
        )
    if re.search(
        r"\b(mọi|luôn luôn|tất cả|chắc chắn|chứng minh|nguyên nhân|gây ra)\b",
        comment,
        re.IGNORECASE,
    ):
        alerts.append(
            "Nhận xét có từ chỉ phạm vi rộng hoặc quan hệ nhân quả. Kiểm tra điều kiện thử trước khi khái quát."
        )
    return alerts


def recall(g, work):
    topic = g["answers"].get("topic")
    last = (
        (g.get("progress") or [{}])[-1].get("text")
        or g.get("observation", {}).get("text")
        or (g["claims"] or [{}])[-1].get("comment")
    )
    return " ".join(
        filter(
            None,
            [
                "Bạn đang tìm hiểu “" + topic + "”."
                if topic
                else "Bạn chưa chốt hướng nghiên cứu.",
                "Thời gian bạn đã nêu · " + g["profile"]["time"] + "."
                if g.get("profile", {}).get("time")
                else "",
                "Bạn đã ghi · " + last if last else "",
                "Việc tiếp theo · " + work["hint"],
            ],
        )
    )


def direct(key, q, g, work):
    if recalling(q):
        return recall(g, work)
    if key == "review" and g.get("progress") and "ghi chép gần nhất" in q.casefold():
        note = g["progress"][-1]["text"]
        condition = re.search(
            r"\bkhi\s+([^.!?\n]{3,95})(?:[.!?]|$)", note, re.IGNORECASE
        )
        if condition and g.get("track") == "observe":
            factor = condition[1].strip()
            return (
                f"Bạn ghi nhận hiện tượng khi {factor}. Việc hai điều xảy ra cùng lúc chưa cho biết nguyên nhân. "
                "Hãy thử lại trên cùng một trường hợp, chỉ thay đổi điều kiện vừa nêu. Hiện tượng còn xuất hiện không?"
            )
    if key == "gap" and len({c["paper"] for c in g["claims"]}) < 2:
        return "Mình chưa có ghi chép đã đối chiếu từ hai bài. Hãy mở Tài liệu và lưu một đoạn cho mỗi bài để so điều kiện thử. Chưa thể kết luận rằng chưa ai nghiên cứu vấn đề này."
    if (
        key in ("reading", "verify")
        and not (g["papers"] or g.get("document") or g["claims"])
        and not re.search("là gì|cách đọc", q, re.IGNORECASE)
    ):
        return ADVICE[key][2]
    if key != "results":
        return None
    notes = " ".join([q, *(p["text"] for p in g.get("progress", [])[-3:])]).casefold()
    different = re.search(
        r"\b(tờ giấy|tài liệu|bộ câu hỏi|tập kiểm thử|tập đánh giá|bộ ảnh|bản ghi|đoạn văn) khác nhau\b",
        notes,
    )
    if different and re.search(
        r"nguyên nhân|tốt hơn|do đâu|kết luận", q, re.IGNORECASE
    ):
        item = different[1]
        return (
            f"Hai nhóm dùng {item} khác nhau, nên chưa thể tách ảnh hưởng của đầu vào khỏi cách xử lý. "
            f"Hãy dùng cùng một {item} cho cả hai cách và ghi kết quả thành một cặp. Bạn còn giữ đầu vào gốc để thử không?"
            if "giữ bản gốc" not in notes
            else f"Hai nhóm dùng {item} khác nhau nên chưa thể kết luận nguyên nhân. Hãy lấy cùng một {item} từ bản gốc bạn còn giữ, thử cả hai cách và ghi kết quả thành một cặp."
        )
    if (
        re.search(r"điểm|chấm", q, re.IGNORECASE)
        and re.search(r"(?:nhóm|người|giám khảo) (?:chấm )?khác nhau(?: chấm)?", notes)
        and "chấm" in notes
    ):
        return "Khi mỗi bản do một nhóm hoặc người khác chấm, chênh lệch có thể do cách cho điểm. Hãy nhờ cùng người chấm cả hai bản theo cùng thang điểm, ẩn tên và đổi thứ tự. So điểm từng cặp trước khi kết luận."
    pair = re.search(
        r"\btừ\s+(\d+(?:[.,]\d+)?)\s*%\s*(?:lên|xuống|đến|sang)\s*(\d+(?:[.,]\d+)?)\s*%",
        q,
        re.IGNORECASE,
    )
    if pair:
        a, b = (Decimal(n.replace(",", ".")) for n in pair.groups())
        delta = b - a
        change = "tăng" if delta > 0 else "giảm" if delta < 0 else "chênh"
        result = f"Theo số bạn đưa, từ {a}% đến {b}% là {change} {abs(delta)} điểm phần trăm. "
        if re.search(
            r"(?:đổi|thêm|tăng|giảm|bổ sung) (?:cả )?(?:tập )?dữ liệu", notes
        ) and re.search(
            r"(?:tăng|giảm|đổi) (?:kích thước |số tham số của )?mô hình|đổi dữ liệu và mô hình",
            notes,
        ):
            return (
                result
                + "Cả dữ liệu và mô hình cùng thay đổi nên chưa tách được nguyên nhân. Hãy xem nhật ký có hai lần chạy dùng cùng dữ liệu và chỉ khác mô hình không. Nếu thiếu, ghi rõ chưa có đối chứng."
            )
        return (
            result
            + "Chênh lệch này chưa cho biết nguyên nhân. Hãy tìm hai lần chạy dùng cùng dữ liệu đánh giá và chỉ khác yếu tố bạn muốn kiểm."
        )
    if any(w in notes for w in ("bộ nhớ đệm", "cache", "dùng lại kết quả")) and any(
        w in notes for w in ("giây", "nhanh", "thời gian chạy")
    ):
        return "Lần chạy sau có thể dùng lại kết quả đã tính. Hãy dùng cùng bộ câu hỏi, đặt bộ nhớ đệm của cả hai bản về cùng trạng thái và đảo thứ tự chạy. Chỉ ghi thời gian từng lượt, chưa quy chênh lệch cho thuật toán."
    if re.search(r"\d\s*(?:mili )?giây", q, re.IGNORECASE) and not re.search(
        r"tổng|trung bình|mỗi (?:câu|lượt|lần)|trung vị", q, re.IGNORECASE
    ):
        return "Để so sánh công bằng, mình cần biết các số đo có cùng cách tính. Đây là tổng thời gian cho cả lượt hay thời gian trung bình mỗi trường hợp?"
    m = g.get("measurement")
    if m and "csv" in q.casefold():
        if m["origin"] != "user":
            return "CSV này được đánh dấu minh họa. Hãy dùng nó để tập đọc chênh lệch và nhập số liệu của bạn trước khi viết kết quả."
        return f"Trong {m['count']} cặp bạn gửi, chênh lệch trung bình sau trừ trước là {m['delta']:.6g} {m['unit']}. Kiểm lại mã {m['minimum']['id']} và {m['maximum']['id']} trong tệp gốc. Đây là mô tả, chưa xác định nguyên nhân."
    return None


def safe_reply(text, ctx):
    source = [
        ctx["question"],
        *(v["text"] for v in ctx["recent_notes"]),
        *(c["quote"] for c in ctx["claims"]),
        *(h["quote"] for h in ctx["sources"]),
    ]
    if ctx.get("proposal_uploaded_by_user"):
        source.append(ctx["proposal_uploaded_by_user"]["excerpt"])
    if ctx.get("observation"):
        source.append(ctx["observation"]["text"])
    material = " ".join(source)

    # A value in a ratio is not a measured duration or a repeat count.
    def quantities(s):
        return set(
            re.findall(
                r"(?<!\w)(\d+(?:[.,]\d+)?)\s*(lần|giây|phút|giờ|ms|lượt)\b",
                s.casefold().replace(",", "."),
            )
        )

    return (
        quantities(text) <= quantities(material)
        and not unsupported(text, material)
        and not re.search(
            r"(chắc chắn là do|chứng minh rằng|là thủ phạm|đã xác minh nguồn)",
            text,
            re.IGNORECASE,
        )
    )
