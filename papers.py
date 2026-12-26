import json
import re

from pypdf import PdfReader

from domain import sha
from get_papers import papers

# Notes are curated for these exact PDF editions, never inferred from a filename.
EDITIONS = {
    "BIRD": "5cdc69d8a7fbd9013efa221aeb9f8f917d43b9790d02a173635455e69403e28c",
    "EvoSchema": "cc09ea7f718297d229762339edd3112883c8a58070f76e0adc25e0de9a643d28",
    "XiYan-SQL": "53738bfcb2320102fbe038d2202817648fb560ac324a305b5df0bcee3d5f17c1",
}
NOTES = {
    "BIRD": (
        "Dữ liệu và phép đo",
        "Dùng để chọn cơ sở dữ liệu và thiết kế đánh giá. Kiểm tra từng quy tắc nghiệp vụ bằng phản ví dụ vì hai truy vấn có thể cho cùng kết quả trên một snapshot.",
        [
            (
                1,
                "12,751",
                "Quy mô",
                "Bản công bố mô tả 12.751 cặp văn bản và SQL trên 95 cơ sở dữ liệu thuộc 37 lĩnh vực.",
            ),
            (
                1,
                "dirty and noisy",
                "Vấn đề",
                "Giá trị nhiễu, tri thức bên ngoài và hiệu suất truy vấn đều ảnh hưởng tới bài toán.",
            ),
            (
                4,
                "Full schema names",
                "Gán nhãn",
                "Tên đầy đủ giúp người gán nhãn hiểu tên bảng và cột viết tắt.",
            ),
            (
                4,
                "Value description",
                "Gán nhãn",
                "Mô tả giá trị là phần thứ hai trong hồ sơ cơ sở dữ liệu.",
            ),
            (
                6,
                "executed results",
                "Đánh giá",
                "EX đếm tỷ lệ truy vấn có kết quả thực thi khớp với SQL chuẩn.",
            ),
            (
                6,
                "efficiency of valid",
                "Đánh giá",
                "VES xét hiệu suất của truy vấn hợp lệ. Cần đọc cùng EX để hiểu cả độ đúng và chi phí.",
            ),
            (
                7,
                "w/o knowledge",
                "Đối chứng",
                "Bảng 2 tách bộ phát triển và kiểm thử, mỗi bộ có điều kiện có và thiếu tri thức.",
            ),
            (
                10,
                "Wrong Schema Linking",
                "Phân tích lỗi",
                "Trong phân loại lỗi ChatGPT của bài, chọn sai bảng hoặc cột chiếm 41,6%. Đây là tỷ lệ trong nhóm lỗi được phân tích.",
            ),
        ],
    ),
    "EvoSchema": (
        "Thay đổi lược đồ",
        "Dùng để dựng R1 và phần schema của R3. Cần kiểm tra riêng tình huống R2 khi quy tắc đổi nhưng tên bảng và cột giữ nguyên.",
        [
            (
                1,
                "ten perturbation",
                "Thiết kế",
                "Tác giả hệ thống hóa mười kiểu biến đổi ở cấp cột và bảng.",
            ),
            (
                3,
                "unperturbed example",
                "Dữ liệu",
                "Hình 2 bắt đầu từ một ví dụ BIRD nguyên gốc để minh họa các biến đổi.",
            ),
            (
                6,
                "keep the gold",
                "Phương pháp",
                "Khi thêm hoặc bớt thành phần không ảnh hưởng tới câu hỏi đang xét, có thể giữ nguyên SQL chuẩn.",
            ),
            (
                6,
                "For renaming",
                "Phương pháp",
                "Khi đổi tên cần rà soát và sửa những tham chiếu tương ứng trong SQL chuẩn.",
            ),
            (
                9,
                "merging the original",
                "Đối chứng",
                "Bảng 3 so sánh huấn luyện trên dữ liệu gốc với huấn luyện có thêm các biến thể.",
            ),
            (
                9,
                "no gold SQL",
                "Giới hạn",
                "Có trường hợp xóa bảng liên quan khiến không còn SQL chuẩn để tính chỉ số.",
            ),
            (
                10,
                "24 points",
                "Kết quả",
                "Với phép tách cột, mức tăng EX cao nhất tác giả quan sát được là 24 điểm. Đây là giá trị cực đại trong so sánh này.",
            ),
            (
                12,
                "performance drop on the table-level",
                "Giới hạn",
                "Bỏ biến đổi cấp bảng khỏi huấn luyện có thể làm giảm hiệu quả trên chính nhóm biến đổi cấp bảng.",
            ),
        ],
    ),
    "XiYan-SQL": (
        "Sinh và chọn SQL",
        "Cố định tập ứng viên khi so sánh bộ lọc lịch sử. Theo dõi riêng trường hợp không có ứng viên đúng để tránh quy lỗi cho bộ chọn.",
        [
            (
                1,
                "Schema Filter",
                "Kiến trúc",
                "Hệ thống lọc schema, sinh nhiều SQL rồi tổ chức lại danh sách để chọn một truy vấn.",
            ),
            (2, "Spider", "Dữ liệu", "Bài đánh giá trên cả BIRD và Spider."),
            (
                4,
                "cosine similarity",
                "Truy hồi",
                "Độ tương đồng cosine kết hợp ngưỡng được dùng để tinh lọc giá trị truy hồi.",
            ),
            (
                6,
                "groupby",
                "Thuật toán 3",
                "Ứng viên được chia nhóm theo kết quả thực thi. Nếu chỉ có một nhóm, thuật toán dùng truy vấn ngắn nhất.",
            ),
            (
                6,
                "Inter-group",
                "Thuật toán 3",
                "Nhóm đông hơn được ưu tiên trước, sau đó ứng viên trong nhóm được sắp theo thứ tự bộ sinh.",
            ),
            (
                8,
                "72.10",
                "Tháo thành phần",
                "Trên BIRD dev, bỏ lọc schema làm EX giảm từ 73,34 xuống 72,10.",
            ),
            (
                8,
                "70.21",
                "Đối chứng",
                "Trong bảng III, chỉ bỏ phiếu đa số đạt EX 70,21, thấp hơn 3,13 điểm so với hệ đầy đủ.",
            ),
            (
                12,
                "APPLE M4",
                "Tài nguyên",
                "Độ trễ thực thi SQL trong bảng XII được đo trên Apple M4 Pro RAM 48 GB. Cần đo lại trên máy đích.",
            ),
        ],
    ),
}


def extract(file):
    book = PdfReader(file)
    if book.is_encrypted or len(book.pages) > 300:
        raise ValueError("Chọn PDF không khóa, tối đa 300 trang.")
    pages = []
    for i, p in enumerate(book.pages, 1):
        try:
            text = " ".join((p.extract_text() or "").split())
        except (ValueError, KeyError, TypeError, IndexError, UnicodeError):
            text = ""
        pages.append(
            {
                "page": i,
                "text": text,
                "review": len(text) < 100
                or bool(
                    re.search(r"(?i)\b(table|fig\.|figure|equation)\s|[∑Σ�]", text)
                ),
            }
        )
    if not any(len(x["text"]) >= 100 for x in pages):
        raise ValueError("Không thấy lớp văn bản. Cần OCR trước khi đọc.")
    if (
        len(pages) == 1
        and re.search(r"(?i)\babstract\b|tóm tắt", pages[0]["text"])
        and not re.search(
            r"(?i)\b(methods?|introduction|results|references)\b|phương pháp|tài liệu tham khảo",
            pages[0]["text"],
        )
    ):
        raise ValueError("Có vẻ đây chỉ là bản tóm tắt. Cần kiểm tra và nộp toàn văn.")
    return pages


def index(db, path, name):
    key = sha(path.read_bytes())
    if db.execute("select 1 from papers where id=?", (key,)).fetchone():
        return key
    pages = extract(path)
    edition = next((k for k, v in EDITIONS.items() if key == v), None)
    role, use, rows = NOTES.get(
        edition,
        ("Tài liệu mới", "Hãy đối chiếu từng trang trước khi chấp nhận diễn giải.", []),
    )
    notes = []
    for n, anchor, section, vi in rows:
        text = pages[n - 1]["text"]
        match = re.search(re.escape(anchor), text, re.IGNORECASE)
        if not match:
            continue
        # Keep the condition and comparison in view, including split PDF lines.
        start = max(0, match.start() - 290)
        end = min(len(text), match.end() + 225)
        if start:
            start = text.rfind(" ", 0, start) + 1
        if end < len(text):
            end = text.find(" ", end)
            if end == -1:
                end = len(text)
        notes.append(span(n, text, start, end, section, vi))
    info = {
        "id": key,
        "name": edition or name,
        "role": role,
        "use": use,
        "url": papers.get(edition, ""),
        "count": len(pages),
        "notes": notes,
        "flagged": [p["page"] for p in pages if p["review"]],
        "processed": sum(bool(p["text"]) for p in pages),
        "chars": sum(len(p["text"]) for p in pages),
    }
    db.execute("insert into papers values(?,?)", (key, json.dumps(info)))
    db.executemany(
        "insert into spans values(?,?,?)", [(key, p["page"], p["text"]) for p in pages]
    )
    return key


def span(page, text, start, end, section, vi):
    return {
        "page": page,
        "start": start,
        "end": min(end, len(text)),
        "quote": text[start:end],
        "section": section,
        "vi": vi,
    }


def search(db, q, ids):
    terms = sorted(set(re.findall(r"\w{3,}", q)))[:12]
    if not terms or not ids:
        return []
    args = [" OR ".join('"' + x + '"' for x in terms), *ids]
    sql = (
        "select paper,page,snippet(spans,2,'','', ' … ',40) from spans where spans match ? and paper in ("
        + ",".join("?" for _ in ids)
        + ") order by rank limit 5"
    )
    return [
        {"id": k, "page": n, "quote": quote} for k, n, quote in db.execute(sql, args)
    ]
