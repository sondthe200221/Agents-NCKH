"""Choose one observable task from the learner's work and project decisions."""

import sqlite3
import uuid

import core
import inquiry
from domain import TASKS
from guidance import InputError, expresses_doubt, open_items

ORDERS = {
    "predict": [["A", 100, False], ["B", 40, True]],
    "transfer": [["C", 50, False], ["D", 20, True], ["E", 25, False]],
}
LEVELS = {
    "new": "Chưa học SQL",
    "sql": "Đã biết đọc SQL",
    "advanced": "Đã tự viết truy vấn",
}
# Prompt, purpose, a small hint, then a worked example. Examples never approve work.
WORK = {
    "welcome": (
        "Bạn muốn bắt đầu từ đâu?",
        "Kể cho mình điều bạn đang tò mò. Nếu chưa có ý tưởng, mình sẽ cùng bạn thử một ví dụ nhỏ.",
        "Bạn chưa cần có câu hỏi nghiên cứu. Thử kể một việc hay gặp lỗi, hoặc chọn ví dụ có sẵn.",
        "SQL là cách hỏi dữ liệu. Ví dụ, ta có thể hỏi cửa hàng hôm nay thu được bao nhiêu tiền.",
    ),
    "predict": (
        "Cửa hàng thực thu bao nhiêu?",
        "Trước khi đọc mã, hãy tự tính đáp án để có một mốc kiểm tra độc lập.",
        "Hãy nhìn đơn B. Cửa hàng đã trả tiền lại cho khách thì còn giữ khoản đó không?",
        "Tạm che đơn B. Chỉ còn đơn A trị giá 100. Giờ bạn hãy tự nhập số tiền cửa hàng giữ lại.",
    ),
    "transfer": (
        "Vì sao hai phép tính cho hai kết quả?",
        "Cả hai truy vấn đều chạy trên cùng một bảng. Thử đổi số tiền để kiểm tra xem cách tính nào còn đúng.",
        "Cộng tất cả sẽ tính cả khoản đã hoàn. Hãy cộng riêng những khoản khách không nhận lại.",
        "Ở ví dụ đầu, 140 trừ 40 còn 100. Với bộ đơn mới, gạch bỏ khoản đã trả lại rồi cộng hai khoản còn lại.",
    ),
    "explain": (
        "Bạn sẽ giải thích lỗi này thế nào?",
        "Nói lại bằng lời của bạn giúp phân biệt lỗi câu lệnh và lỗi do quy tắc tính tiền.",
        "Tên cột vẫn như cũ. Điều gì đã đổi khi cửa hàng loại đơn hoàn tiền?",
        "Ví dụ, câu lệnh cộng mọi đơn vẫn chạy nhưng tính cả khoản cửa hàng đã trả lại. Hãy thử giải thích bằng chính ví dụ vừa làm.",
    ),
    "question": (
        "Làm sao biết khi nào nên dùng lại SQL cũ?",
        "Đây là ý chính của RQ2 trong đề xuất. Mình cần so hai cách trên cùng dữ liệu và nói rõ thế nào là sai.",
        "Giữ mọi SQL cũ là cách so sánh ban đầu. Cách thứ hai kiểm tra quy tắc liên quan trước khi dùng lại.",
        "Nếu kiểm tra quy tắc vẫn dùng sai nhiều như giữ tất cả, ta chưa chứng minh được lợi ích dự đoán.",
    ),
    "library": (
        "Mình nên đọc gì trước?",
        "Mỗi bài giúp trả lời một phần khác nhau. Hãy chọn từ ba đến năm bài có toàn văn.",
        "BIRD cho ta biết cách đo kết quả SQL. EvoSchema giúp phân biệt thay đổi cấu trúc. XiYan-SQL gợi ý cách chọn câu SQL.",
        "Giữ ba bài gợi ý để bắt đầu. Mình sẽ cùng bạn đọc một đoạn trước.",
    ),
    "read": (
        "Cùng kiểm tra một đoạn gốc",
        "Ta cần biết tác giả đã thử gì trước khi suy ra điều còn thiếu.",
        "Đọc câu được tô sáng, rồi mở PDF để kiểm tra bảng hoặc công thức xung quanh.",
        "Ghi riêng điều tác giả thực sự đo và trường hợp bạn vẫn cần kiểm tra. Nếu chưa rõ, hãy lưu câu hỏi.",
    ),
    "matrix": (
        "Các bài đã trả lời đến đâu?",
        "Đã có ghi chú cho mỗi bài. Cùng đối chiếu trước khi rút ra nhận định.",
        "Có thể quay lại bất kỳ đoạn nào để bổ sung phản chứng.",
        "Nếu chỉ báo vướng, đoạn đó vẫn chưa có bằng chứng.",
    ),
    "gap": (
        "Điều gì vẫn cần kiểm tra?",
        "Đặt các đoạn cạnh nhau để tìm điều còn thiếu trong phạm vi đã đọc.",
        "Tìm một bài có đổi quy tắc mà vẫn giữ tên cột. Nếu có, thu hẹp câu hỏi.",
        "Chưa thấy trong ba bài chỉ là lý do tìm thêm tài liệu. Hãy ghi điều gì có thể khiến bạn đổi ý.",
    ),
    "design": (
        "Mình sẽ kiểm tra giả thuyết thế nào?",
        "Chốt trước cách so sánh để tránh đổi tiêu chí sau khi biết điểm.",
        "Nếu đang học, hãy diễn tập trước. Với dữ liệu thật, phải giải quyết các câu hỏi về nguồn và thay dữ liệu mẫu.",
        "Dùng cùng câu hỏi và cùng danh sách SQL cho mọi phương pháp. Chỉ thay cách chọn lịch sử.",
    ),
    "submit": (
        "Cùng kiểm tra đầu ra",
        "Mình cần đủ dữ liệu để tính lại điểm và xem từng lỗi.",
        "Xem nguồn gốc của bộ kết quả. Dữ liệu mẫu chỉ dùng tập đọc bảng.",
        "Kiểm tra mã phiên bản, danh sách ID và tệp nhật ký trước khi nộp.",
    ),
    "results": (
        "Hãy kiểm tra một quyết định sai",
        "Điểm tổng hợp chưa cho biết phương pháp đã dùng nhầm câu SQL nào.",
        "Chọn một mã trong cột cuối. So nhãn đúng với dự đoán và quyết định dùng lại.",
        "Nếu nhãn đúng là STALE mà phương pháp vẫn dùng, đó là một lần dùng lại thông tin đã lỗi thời.",
    ),
    "outline": (
        "Điều gì có đủ bằng chứng để viết?",
        "Rà nguồn, điều chưa rõ và giới hạn trước khi duyệt dàn ý.",
        "Mở lại một trích đoạn và kiểm tra lời diễn giải của mình.",
        "Một ví dụ giúp minh họa cách kiểm tra. Chỉ báo cáo điểm thực nghiệm khi đã có dữ liệu thật.",
    ),
    "done": (
        "Bạn đã có bản dàn ý",
        "Hãy giữ bản sao và xem lại các câu hỏi còn mở trước buổi tiếp theo.",
        "Mở sổ tay để rà lại sản phẩm và quyết định.",
        "Nếu mới diễn tập, bước tiếp là chuẩn bị bộ dữ liệu thật và xem lại thiết kế.",
    ),
}


def reading_queue(s, g):
    queue = [
        k
        for k in s["selected"]
        if k not in s["evidence"] and k not in s.get("open_reads", {})
    ]
    return sorted(queue, key=lambda k: k != g.get("priority"))


def work_key(s, g):
    n = s["stage"]
    if s["done"]:
        return "done"
    if n == 0:
        if not g.get("profile") or g.get("editing_profile"):
            return "welcome"
        if not g.get("trial"):
            return "predict"
        if not g.get("transfer"):
            return "transfer"
        if not g.get("explanation"):
            return "explain"
        return "question"
    if n == 3:
        return "read" if reading_queue(s, g) else "matrix"
    if n == 6:
        if len(s["tasks"]) < len(TASKS):
            return "task"
        return (
            "results"
            if s["runs"] and s["runs"][-1]["version"] == len(s["protocols"])
            else "submit"
        )
    return {
        1: "question",
        2: "library",
        4: "gap",
        5: "design",
        7: "results",
        8: "outline",
    }[n]


def describe(s):
    if inquiry.active(s):
        return inquiry.describe(s["personal"])
    g = s.get("study", {})
    key = work_key(s, g)
    ident = key
    focus = None
    if key == "task":
        i = len(s["tasks"])
        title, _inputs, how, output, check, _ = TASKS[i]
        ident = f"task-{len(s['protocols'])}-{i}"
        reason = f"Ta cần {output} để kiểm tra lại công việc này."
        hint, example = how, check
    else:
        title, reason, hint, example = WORK[key]
    if key == "read":
        focus = reading_queue(s, g)[0]
        ident = "read-" + focus
    work = {
        "key": key,
        "id": ident,
        "title": title,
        "why": reason,
        "hint": hint,
        "example": example,
        "focus": focus,
        "orders": ORDERS.get(key),
        "status": "open"
        if ident in g.get("open", {})
        or (key == "task" and str(len(s["tasks"])) in s.get("pending_tasks", {}))
        else "sample"
        if ident in g.get("samples", [])
        else "active",
        "source": focus or s["doc"]["hash"],
    }
    return {
        **g,
        "open": g.get("open", {}),
        "work": work,
        "feedback": g.get("feedback", {}).get(ident, ""),
        "samples": g.get("samples", []),
    }


def trial(orders):
    statements = [
        "SELECT SUM(amount) FROM orders",
        "SELECT SUM(amount) FROM orders WHERE refunded = 0",
    ]
    db = sqlite3.connect(":memory:")
    try:
        db.execute("create table orders(amount integer, refunded integer)")
        db.executemany("insert into orders values(?,?)", orders)
        return {
            "totals": [db.execute(sql).fetchone()[0] for sql in statements],
            "sql": statements,
            "origin": "illustrative",
        }
    finally:
        db.close()


def clean(d, k, minimum=1):
    value = d.get(k, "")
    if not isinstance(value, str) or not minimum <= len(value.strip()) <= 1500:
        raise InputError(k, f"Hãy viết từ {minimum} đến 1.500 ký tự.")
    return value.strip()


def handle(db, s, d):
    event = d.get("event")
    if event in ("personal", "template"):
        if event == "template" and s["doc"] is None:
            core.attach_template(db, s)
        if event == "personal" and "personal" not in s:
            path = core.DATA / f"before-personal-{uuid.uuid4().hex}.sqlite"
            path.write_bytes(db.serialize())
            s["personal"] = inquiry.initial()
        s["workspace"] = event
        return
    personal = inquiry.active(s)
    first = not personal and "study" not in s
    g = (
        s["personal"]
        if personal
        else s.setdefault(
            "study",
            {"version": 1, "open": {}, "events": [], "samples": [], "feedback": {}},
        )
    )
    w = describe(s)["work"]
    key, ident = w["key"], w["id"]
    e = d.get("event")
    msg = ""
    if personal and e not in ("sample", "useful", "help", "resolve"):
        msg = inquiry.apply(db, g, d)
    elif e == "start" and key == "welcome":
        level = d.get("level")
        g.pop("editing_profile", None)
        core.require(level in LEVELS, "Chọn mức quen thuộc với SQL.")
        g["profile"] = {
            **g.get("profile", {}),
            "level": level,
            **{
                k: clean(d, k) if d.get(k) else default
                for k, default in [
                    ("goal", "Tìm hiểu đề xuất Text2SQL"),
                    ("time", "Chưa rõ thời hạn"),
                    ("resources", "Máy cá nhân"),
                ]
            },
        }
    elif e == "prioritize" and key == "read":
        core.require(
            d.get("paper") in reading_queue(s, g),
            "Hãy chọn bài khác trong danh sách đang đọc.",
        )
        g["priority"] = d["paper"]
    elif e == "defer" and key == "task":
        core.require(
            s["protocols"][-1]["spec"]["mode"] == "illustrative",
            "Chỉ có thể để sau khi đang diễn tập.",
        )
        pending = s.setdefault("pending_tasks", {})
        for index in range(len(s["tasks"]), len(TASKS)):
            note = pending.setdefault(str(index), "Để sau · chưa tự kiểm tra.")
            s["tasks"].append(
                {
                    "status": "deferred",
                    "note": note,
                    "at": core.now(),
                    "version": len(s["protocols"]),
                }
            )
        core.log(s, "deferred", {"from": ident, "version": len(s["protocols"])})
    elif e == "sample":
        if ident not in g["samples"]:
            g["samples"].append(ident)
        msg = w["example"]
    elif e == "useful" and g.get("profile"):
        previous = g["feedback"].get(ident)
        core.require(previous in (w["hint"], w["example"]), "Chọn một gợi ý trước.")
        g["profile"]["helpful"] = "example" if previous == w["example"] else "hint"
    elif e == "help":
        note = clean(d, "note")
        previous = g["open"].get(ident, "").splitlines()
        if note not in previous:
            previous.append(note)
        g["open"][ident] = "\n".join(previous)
        last = g["feedback"].get(ident)
        prefer_example = g.get("profile", {}).get("helpful") == "example"
        msg = (
            w["example"]
            if last == w["hint"] or (prefer_example and last != w["example"])
            else w["hint"]
        )
    elif e == "resolve":
        item = clean(d, "key")
        core.require(item in g["open"], "Câu hỏi này đã thay đổi.")
        note = clean(d, "note", 8)
        core.require(
            not expresses_doubt(note) and note != g["open"][item],
            "Hãy ghi điều bạn vừa làm rõ.",
        )
        del g["open"][item]
        g["feedback"].pop(item, None)
    elif e in ("predict", "transfer") and key == e:
        value = d.get("amount")
        if type(value) is not int or value < 0:
            raise InputError("amount", "Nhập một số tiền nguyên, từ 0 trở lên.")
        result = trial([(value, refunded) for _, value, refunded in ORDERS[e]])
        if value != result["totals"][1]:
            msg = (
                f"Bạn tính được {value}. "
                + (
                    "Bạn đã cộng cả khoản hoàn trả. "
                    if value == result["totals"][0]
                    else ""
                )
                + (
                    w["example"]
                    if any(a["event"] == e and a["reply"] for a in g["events"])
                    else w["hint"]
                )
            )
        else:
            g["trial" if e == "predict" else "transfer"] = result
    elif e == "explain" and key == e:
        note = clean(d, "note", 12)
        if expresses_doubt(note):
            g["open"][ident] = "\n".join(
                dict.fromkeys([*g["open"].get(ident, "").splitlines(), note])
            )
            msg = (
                "Mình đã lưu chỗ vướng. "
                + w["example"]
                + " Hãy thử giải thích lại bằng lời của bạn."
            )
        elif d.get("reason") != "rule":
            msg = "Xem lại hai câu SQL. Cả hai đều tìm được cột amount. Điều kiện nào làm một đơn bị loại?"
        else:
            g["explanation"] = note
    elif e == "commit" and key == "question":
        if d.get("measure") != "reuse":
            raise InputError(
                "measure",
                "Tốc độ không cho biết ta có dùng sai ký ức cũ. Chọn phép đo liên quan đến việc dùng lại.",
            )
        rq = clean(d, "rq", 8)
        if any(
            q[0] != "RQ2" and q[2].casefold() == rq.casefold()
            for q in s["doc"]["questions"]
        ):
            raise InputError(
                "rq", "Hướng này chưa có bộ đánh giá. Chọn câu hỏi cùng phạm vi RQ2."
            )
        if s["stage"] == 0:
            p = g["profile"]
            profile = " · ".join(
                [p["goal"], LEVELS[p["level"]], p["time"], p["resources"]]
            )
            core.advance(db, s, {"profile": profile})
        core.advance(
            db,
            s,
            {"rq": rq, "hypothesis": clean(d, "hypothesis", 8), "measurable": True},
        )
        g["measure"] = "Tỷ lệ dùng nhầm lịch sử lỗi thời hoặc chưa rõ"
    else:
        raise ValueError("Việc hiện tại đã đổi. Hãy tải lại để tiếp tục.")
    if msg:
        g["feedback"][ident] = msg
    g["events"].append(
        {
            "work": ident,
            "title": w["title"],
            "reason": w["why"],
            "origin": "user",
            "related": d.get("key") if e == "resolve" else ident,
            "at": core.now(),
            "event": e,
            "answer": str(d.get("note", d.get("amount", d.get("paper", ""))))[:1500],
            "reply": msg,
            "next": inquiry.current(g) if personal else work_key(s, g),
            "choice": {
                k: d[k] for k in ("reason", "measure") if isinstance(d.get(k), str)
            },
        }
    )
    if first:
        path = core.DATA / f"before-guide-{uuid.uuid4().hex}.sqlite"
        path.write_bytes(db.serialize())


def study_notes(s, books):
    if inquiry.active(s):
        return inquiry.notes(s["personal"], books)
    g = describe(s)
    p = g.get("profile", {})
    lines = [
        "# Sổ tay nghiên cứu · Version-Aware Text2SQL",
        s["doc"]["file"],
        "SHA-256 · " + s["doc"]["hash"],
    ]
    if p:
        lines.extend([p["goal"], LEVELS[p["level"]], p["time"], p["resources"]])
    if g.get("trial"):
        lines.extend(
            [
                "## Bài tập minh họa · không dùng làm kết luận",
                "Cùng hai đơn, tổng cũ là 140. Sau khi loại đơn hoàn tiền còn 100.",
                *(
                    ["Thử lại · Tổng ba đơn là 95, loại đơn D còn 75."]
                    if g.get("transfer")
                    else []
                ),
                g.get("explanation", "Chưa tự diễn giải."),
            ]
        )
    if s["stage"] >= 2:
        lines.extend(["## Đã chọn", s["fields"]["rq"], s["fields"]["hypothesis"]])
    lines += [
        *(
            ["Cách đo · " + g["measure"]]
            if s["stage"] >= 2 and g.get("measure")
            else []
        ),
        "## Còn mở",
        *open_items(s, books),
        "## Việc tiếp theo",
        g["work"]["title"],
        g["work"]["why"],
    ]
    return "\n\n".join(lines)
