"""Rules for the guided Text2SQL workflow, independent of HTTP and rendering."""

from pydantic import ValidationError

from domain import TASKS, Spec, draft

FIELD_ERRORS = {
    "pool": "Chọn tệp tập ứng viên để tính SHA-256 hoặc nhập đúng 64 ký tự 0–9, a–f.",
    "dataset": "Nhập tên và phiên bản dữ liệu (ít nhất 3 ký tự).",
    "split": "Ghi tên tập đánh giá (ít nhất 2 ký tự).",
    "revision": "Chọn một phiên bản từ R1 đến R3.",
    "seed": "Seed phải là số nguyên.",
    "evaluator": "Ghi phiên bản bộ đánh giá (ít nhất 2 ký tự).",
    "scripts": "Mô tả cách tạo từng phiên bản (ít nhất 10 ký tự).",
    "rules": "Ghi quy tắc và nguồn (ít nhất 10 ký tự).",
    "resources": "Mô tả tài nguyên và thời gian (ít nhất 10 ký tự).",
    "stop": "Ghi điều kiện dừng (ít nhất 5 ký tự).",
    "mode": "Chọn loại kết quả.",
}


class InputError(ValueError):
    def __init__(self, field, message):
        self.field = field
        super().__init__(message)


def validate_protocol(s, data):
    rq = " ".join(s["fields"]["rq"].split()).casefold()
    matched = next(
        (
            q[0]
            for q in s["doc"]["questions"]
            if " ".join(q[2].split()).casefold() == rq
        ),
        None,
    )
    if matched != "RQ2" and (matched or not data.get("compatible") is True):
        raise InputError(
            "compatible",
            "Giao thức này dành cho RQ2. Chọn RQ2 hoặc xác nhận câu hỏi tự viết cũng so sánh các cách lọc lịch sử bằng cùng ba chỉ số.",
        )
    try:
        plan = Spec.model_validate(data["plan"]).model_dump()
    except ValidationError as exc:
        key = exc.errors()[0]["loc"][0]
        raise InputError(
            key, FIELD_ERRORS.get(key, "Kiểm tra lại trường này.")
        ) from exc
    if plan["mode"] == "user_upload":
        if s.get("study", {}).get("open"):
            raise ValueError(
                "Hãy xem lại các câu hỏi còn mở trong Còn vướng trước khi khóa thí nghiệm thật."
            )
        if s.get("open_reads") or set(s["selected"]) - s["evidence"].keys():
            raise ValueError(
                "Cần đối chiếu từng bài và giải quyết câu hỏi còn mở trước khi làm thật."
            )
        sample = draft()
        for key, label in [
            ("dataset", "tên và phiên bản dữ liệu"),
            ("rules", "quy tắc nghiệp vụ"),
            ("pool", "SHA-256 của tập ứng viên"),
        ]:
            if plan[key] == sample[key]:
                raise InputError(
                    key, f"Hãy thay {label} minh họa bằng giá trị thực của bạn."
                )
    return plan


def expresses_doubt(note):
    words = " ".join(note.lower().split())
    return len(words) < 90 and any(
        x in words
        for x in (
            "chưa hiểu",
            "không hiểu",
            "chưa biết",
            "không biết",
            "chưa làm được",
            "không làm được",
            "chưa rõ cách",
        )
    )


def record_task(s, data, timestamp):
    if s["stage"] != 6 or len(s["tasks"]) >= len(TASKS):
        raise ValueError("Không có thẻ đang mở.")
    note = data.get("note", "").strip()
    status = data.get("status", "checked")
    if status not in ("checked", "stuck", "viewed") or not 5 <= len(note) <= 5000:
        raise InputError(
            "note", "Ghi đầu ra hoặc chỗ bạn đang vướng, từ 5 đến 5.000 ký tự."
        )
    index = str(len(s["tasks"]))
    pending = s.setdefault("pending_tasks", {})
    if status != "checked":
        pending[index] = note
        if s["protocols"][-1]["spec"]["mode"] != "illustrative" or not data.get(
            "preview"
        ):
            return
    else:
        if pending.get(index) == note or expresses_doubt(note):
            raise InputError(
                "note", "Ghi đầu ra đã kiểm tra để giải quyết chỗ còn vướng."
            )
        pending.pop(index, None)
    s["tasks"].append(
        {
            "note": note,
            "at": timestamp,
            "version": len(s["protocols"]),
            "status": status,
        }
    )


def open_items(s, books):
    items = [f"{books[k]['name']} · {q}" for k, q in s.get("open_reads", {}).items()]
    items.extend(
        f"{TASKS[int(i)][0]} · {q}" for i, q in s.get("pending_tasks", {}).items()
    )
    items.extend(s.get("study", {}).get("open", {}).values())
    return items
