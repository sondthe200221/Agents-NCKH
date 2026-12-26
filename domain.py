import hashlib
from pathlib import Path
from typing import Literal

import docx
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent
PROPOSAL = ROOT.parent / "De_xuat_Version_Aware_Text2SQL_chuan_hoa_ten_chuc_nang.docx"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def proposal():
    d = docx.Document(PROPOSAL)
    rows = [
        [c.text.strip() for c in r.cells]
        for t in d.tables
        for r in t.rows
        if r.cells[0].text.strip().startswith("RQ")
    ]
    return {
        "file": PROPOSAL.name,
        "hash": sha(PROPOSAL.read_bytes()),
        "questions": rows,
        "summary": next(
            p.text
            for p in d.paragraphs
            if "Knowledge Memory" in p.text and "Mức 1" in p.text
        ),
        "references": [p.text for p in d.paragraphs if p.text.startswith("[")],
    }


STAGES = [
    (
        "Hồ sơ đề tài",
        "Xác định phạm vi",
        "Đọc lại mục tiêu trong đề xuất. Ghi rõ kinh nghiệm, thời hạn, dữ liệu được phép dùng và giới hạn máy.",
    ),
    (
        "Câu hỏi nghiên cứu",
        "Chọn câu hỏi và giả thuyết",
        "RQ2 so sánh khả năng giữ ký ức đúng và loại ký ức lỗi thời. Chốt đối tượng đối chứng và đại lượng cần đo.",
    ),
    (
        "Tìm tài liệu",
        "Chọn bài cần đọc",
        "Ưu tiên nguồn dữ liệu, thay đổi schema và cách chọn SQL. Kiểm tra phiên bản từng bài trước khi đọc.",
    ),
    (
        "Đọc bài báo",
        "Đối chiếu với toàn văn",
        "Mở từng phiếu, kiểm tra phương pháp, bảng số liệu và giới hạn. Ghi lại điều cần phản biện.",
    ),
    (
        "Khoảng trống",
        "Đối chiếu bằng chứng",
        "Kiểm tra phản chứng trước khi đề xuất đóng góp. Phạm vi hiện chỉ bao gồm các bài đã đọc.",
    ),
    (
        "Thiết kế thí nghiệm",
        "Khóa giao thức",
        "Chốt trước cách tạo revision, baseline, tập ứng viên, đánh giá và ngưỡng dừng.",
    ),
    (
        "Thực nghiệm",
        "Thực hiện từng công việc",
        "Làm trên môi trường đã kiểm tra. Ghi đường dẫn hoặc mô tả đầu ra, rồi tự kiểm tra từng việc.",
    ),
    (
        "Đánh giá",
        "Kiểm tra kết quả",
        "Đối chiếu cấu hình và từng episode. Chỉ so sánh khi các điều kiện chạy trùng khớp.",
    ),
    (
        "Báo cáo",
        "Duyệt dàn ý",
        "Kiểm tra từng nguồn, giới hạn và kết quả âm trước khi xuất báo cáo.",
    ),
]
TASKS = [
    (
        "Kiểm tra dữ liệu",
        "BIRD và EvoSchema",
        "Kiểm tra giấy phép, phiên bản và quyền sử dụng. Ghi SHA-256 của bản tải cùng nguồn.",
        "manifest.json",
        "Mở lại đúng phiên bản từ manifest.",
        "CPU, dung lượng bản nén và giải nén",
    ),
    (
        "Chọn cơ sở dữ liệu",
        "Danh sách DB hợp lệ",
        "Chọn một DB có nghiệp vụ tính tổng. Tách ID train và đánh giá trước khi xem nhãn.",
        "split.csv",
        "Giao hai tập ID phải rỗng.",
        "CPU, RAM và dung lượng một DB",
    ),
    (
        "Lưu mốc R0",
        "DB gốc",
        "Sao chép snapshot, xuất tên bảng, khóa và cột từ catalog. Ghi hash trước khi sửa.",
        "R0.sql và catalog.json",
        "Khôi phục được R0 và kiểm số dòng.",
        "SQL engine, chỗ trống cho 4 snapshot",
    ),
    (
        "Định nghĩa quy tắc",
        "Evidence của BIRD",
        "Viết 5–8 quy tắc có ID, nguồn, thời điểm và SQL thực thi. Ví dụ tách doanh thu đã hoàn tiền khỏi đơn hoàn tất.",
        "rules.json",
        "Mỗi quy tắc có ca đúng và phản ví dụ.",
        "CPU, SQL engine và thời gian rà soát",
    ),
    (
        "Tạo ba biến thể",
        "Snapshot R0 và rules",
        "Tạo độc lập R1 đổi schema, R2 đổi rule, R3 đổi cả hai. Lưu migration và gold SQL theo revision.",
        "R1–R3 và diff",
        "R2 giữ nguyên schema. Mỗi biến thể dựng lại được từ R0.",
        "CPU, bộ nhớ đĩa và thời gian mỗi migration",
    ),
    (
        "Ghi kinh nghiệm",
        "Câu hỏi train ở R0",
        "Lưu SQL, kết quả xác minh và phụ thuộc bảng, cột, quy tắc. Giữ nhãn gốc khi đánh giá lại.",
        "episodes.jsonl",
        "Kiểm thủ công các phụ thuộc trên một mẫu.",
        "Một model sinh SQL, batch 1, đo token và VRAM trên pilot",
    ),
    (
        "Kiểm tra bộ đánh giá",
        "Gold SQL theo revision",
        "Chạy đối chiếu trên snapshot cô lập và dữ liệu phản ví dụ. Giữ UNKNOWN khi thiếu đáp án. REVALIDATE chỉ dùng sau khi xác minh lại.",
        "evaluator và log",
        "SQL chạy được nhưng sai doanh thu phải bị loại.",
        "CPU, giới hạn thời gian SQL, phiên bản engine",
    ),
    (
        "Cố định tập ứng viên",
        "Câu hỏi đánh giá",
        "Mở lại tệp ứng viên đã tạo trước khi khóa. Đối chiếu mã SHA-256 và ID theo từng câu hỏi. Nếu khác, sửa giao thức trước khi xem điểm.",
        "pool.jsonl",
        "Cùng pool cho mọi baseline và không lộ gold.",
        "Đo token, thời gian, RAM và VRAM trên 10 câu trước khi mở rộng",
    ),
    (
        "Chạy đối chứng",
        "Pool và evaluator đã khóa",
        "Chạy từng baseline trên cùng revision và seed. Ghi nhãn thật, dự đoán, quyết định dùng và thời gian theo episode.",
        "results.csv và run.log",
        "Mỗi baseline có cùng tập ID và nhãn tham chiếu.",
        "CPU, RAM, dung lượng log và thời gian mỗi baseline",
    ),
    (
        "Kiểm toán kết quả",
        "CSV, log và cấu hình",
        "Kiểm hash, ID, seed, split và phiên bản evaluator. Tách lỗi do schema, rule và tương tác.",
        "config.json và ghi chú lỗi",
        "Ghi số UNKNOWN và kiểm tra cả kết quả âm.",
        "CPU, RAM cho CSV và dung lượng lưu bản gốc",
    ),
]
BASES = ["all", "drop", "latest", "anchor", "rerun", "dependency"]


class Spec(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    dataset: str = Field(min_length=3)
    split: str = Field(min_length=2)
    revision: Literal["R1", "R2", "R3"]
    seed: int
    evaluator: str = Field(min_length=2)
    pool: str = Field(pattern="^[0-9a-f]{64}$")
    scripts: str = Field(min_length=10)
    rules: str = Field(min_length=10)
    resources: str = Field(min_length=10)
    stop: str = Field(min_length=5)
    mode: Literal["illustrative", "user_upload"]


def draft():
    return {
        "dataset": "BIRD · pilot minh họa v1",
        "split": "dev",
        "revision": "R2",
        "seed": 42,
        "evaluator": "gold-revision-v1",
        "pool": sha(b"demo-pool-v1"),
        "scripts": "R0 gốc · R1 đổi cột · R2 đổi quy tắc · R3 đổi cả hai. Lưu script riêng từ R0.",
        "rules": "Mẫu minh họa gồm trạng thái đơn, hoàn tiền, giảm giá, thuế và phí giao hàng.",
        "resources": "CPU cho SQLite, một luồng sinh SQL, batch 1. Đo 10 câu rồi dự toán RAM, VRAM, đĩa và thời gian.",
        "stop": "Dừng khi có giao ID, thiếu gold hoặc khác hash. Không dùng dịch vụ trả phí.",
        "mode": "illustrative",
    }


METRICS = "Độ đúng = số dự đoán đúng nhãn / số trường hợp có nhãn khác UNKNOWN · tỷ lệ dùng STALE/UNKNOWN trên tổng STALE/UNKNOWN · tỷ lệ giữ VALID trên tổng VALID"
EPISODE = "ID, SQL, revision nguồn, dependencies, outcome và tham chiếu xác minh tại revision đích"
