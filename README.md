# Atlas · Trợ lý nghiên cứu

Atlas mở bằng cuộc trao đổi về mối quan tâm nghiên cứu của người dùng. Bạn có thể gửi đề xuất, bàn về cách chọn đề tài và lưu một câu hỏi nhỏ để kiểm tra. Version-Aware Text2SQL là kịch bản mẫu để thử các công cụ chuyên sâu. Xem [trạng thái kiểm chứng](docs/verification.md) trước khi dùng.

## Mở trên máy hiện tại

- [Mo-huong-dan.cmd](Mo-huong-dan.cmd) mở phần hướng dẫn và phiếu đọc soạn sẵn. Có thể thao tác khi chưa có model.
- [Mo-Atlas.cmd](Mo-Atlas.cmd) mở cùng giao diện và khởi động combo 1 nếu có đủ tệp. Bạn có thể thử bài toán ngay trong lúc chờ. Khi thấy “LocalAI · Thử kết nối”, bấm để gửi một yêu cầu ngắn. Chỉ “LocalAI đã trả lời” mới xác nhận đã nhận nội dung. Nếu kết nối lỗi, bạn vẫn có gợi ý soạn sẵn. Bấm lại nút để thử lại. Atlas lập chỉ mục 56 trang khi cần.
- Giao diện chạy ở [127.0.0.1 cổng 18772](http://127.0.0.1:18772). Chỉ mở một cửa sổ chạy máy chủ. Dùng Ctrl+C tại cửa sổ đó để dừng.
- Hai phần model khoảng 23,4 GB. Kiểm tra tệp đã có trong runtime trước khi cân nhắc tải lại.

## Đi qua demo

Nếu llama-server đã nạp đúng `mentor-qwen`, trình khởi động dùng lại model và nối lại LocalAI. Nó chỉ thay tiến trình chiếm cổng 18080 khi xác định đúng tệp LocalAI trong runtime của dự án. Trước khi báo nối xong, Atlas gửi một câu hỏi ngắn và kiểm tra nội dung trả lời. Khi model chưa chạy, quy trình kiểm mã SHA-256 rồi nạp model vẫn được giữ.

### Lần đầu làm nghiên cứu

Ở **Đề tài của tôi**, kể điều bạn muốn tìm hiểu hoặc chọn **Gửi đề xuất** (DOCX, PDF có chữ, TXT, tối đa 8 MB). Nếu chưa có ý tưởng, thử **Tôi chưa có đề tài**. Atlas đọc tối đa 12.000 ký tự trích xuất. Kiểm tra phần đã đọc trước khi tin gợi ý. Khi không có model, Atlas dùng hướng dẫn có sẵn.

- Chưa biết chọn đề tài? Bấm **Tôi chưa có đề tài**. Kể một việc từng cho kết quả khác mong đợi. Atlas gợi ý hai hướng, lý do và một việc thử. Bạn có thể ghi lý do bỏ hướng hoặc **Chọn và chỉnh sửa** câu hỏi, cách bắt đầu, thời gian và dữ liệu trước khi lưu.
- Đang đọc bài? Chọn **Tôi muốn đọc bài báo** hoặc mở **Tài liệu**. Thêm PDF có chữ, mở trang, bôi đen một đoạn và chọn **Dùng đoạn đã bôi đen** rồi **Giải thích đoạn này**. Khi model chưa sẵn sàng, bạn vẫn có câu hỏi gợi mở. Ghi nhận xét, mức độ ủng hộ và giới hạn theo cách hiểu của bạn. Từ sổ tay, bạn có thể tìm hướng khi chưa chốt chủ đề. [Xem ví dụ](docs/evidence/atlas-research-2026-12-14/offline/03-notes.jpg).
- Muốn so sánh hai cách, hãy chọn điều sẽ thay đổi, cách đo và điều giữ nguyên. Tự duyệt câu hỏi và nêu điều có thể khiến bạn đổi ý trước khi thử.
- Hỏi ngay dưới việc đang làm, chẳng hạn “Độ chính xác từ 80% lên 85% thì kết luận được gì?”. Sau khi lưu ghi chép, chọn **Thử nhìn cách khác** để tìm điều cần kiểm thêm. Khi quay lại, hỏi “Lần trước em làm đến đâu rồi?”.
- **Kiểm tra CSV** nhận ba cột theo thứ tự mã riêng, số trước và số sau của cùng trường hợp. Dùng cùng đơn vị, dấu chấm thập phân, UTF-8, dấu phẩy hoặc chấm phẩy, tối đa 10.000 cặp và 1 MB. Giữ tệp gốc để đối chiếu. Chọn đúng nguồn, vì mặc định là minh họa.
- Sau khi có ghi chép, đoạn đã đối chiếu, lần thử hoặc CSV của bạn, chọn **Viết bản tiến độ**. Ghi điều thấy được, giới hạn và việc lần tới. Tải Markdown hoặc mở **Sổ tay của tôi**. **Tiếp tục nghiên cứu** giữ bản trước và nhắc lại việc đã chọn. [Xem bản xuất thử](docs/evidence/atlas-p0-2026-12-14/verified-live/report.md).

Atlas hiện quản lý một đề tài cá nhân cùng các phiên bản trước. Chọn **Thử ví dụ mẫu** khi muốn thử riêng Text2SQL. Mỗi bên có lịch sử trao đổi và sổ tay riêng.

### Tập với báo cáo mẫu

Chọn **Thử ví dụ mẫu**. Atlas dùng [báo cáo đề xuất gốc](../De_xuat_Version_Aware_Text2SQL_chuan_hoa_ten_chuc_nang.docx) làm mẫu. Bản này tập trung vào câu hỏi thứ hai (RQ2) về dùng lại lời giải cũ khi quy tắc thay đổi.

- Đoán cửa hàng giữ lại bao nhiêu, so với hai cách tính bằng SQLite, thử một tình huống khác rồi tự giải thích. “Tôi đang vướng” giữ câu hỏi. “Cho tôi xem mẫu” không xác nhận đã làm. Bạn có thể cho Atlas biết cách giải thích nào hữu ích.
- Sửa câu hỏi, giả thuyết và chọn cách đo. Mở **Sổ tay của tôi** để tải phần đã làm. Bạn có thể dừng ở đây. Lần mở sau, Atlas chọn tiếp việc còn dở. Trong **Còn vướng**, ghi lời giải thích sau khi làm rõ.
- **Tài liệu** mở đề xuất và PDF. Chọn bài, đối chiếu đoạn được gợi ý với trang gốc, nêu điều đã thử và điều còn thiếu. Có thể ưu tiên bài khác. Nếu chưa hiểu, ghi câu hỏi trên phiếu. Bấm tìm kiếm mới gửi từ khóa tới Crossref hoặc OpenAlex. Hãy kiểm tra quyền sử dụng trước khi thêm PDF có lớp văn bản.
- Đặt cạnh nhau những gì từng bài đã thử. Viết điều gì có thể bác bỏ dự đoán. Duyệt thiết kế để lưu một phiên bản. Với minh họa, có thể để các việc chuyên sâu lại sau, xem bảng và mở mã **demo2**. Điểm minh họa không đi vào kết luận.
- Để làm với dữ liệu của mình, mở sổ tay, xem lại thiết kế và tác động trước khi sửa. Giải quyết các câu hỏi mở, chọn thí nghiệm do bạn thực hiện, thay dữ liệu mẫu và mã SHA-256 của tập truy vấn. Xác nhận từng việc sau khi kiểm tra, tải cấu hình, điền mã commit và train_ids. [Quy ước đánh giá](docs/architecture.md) mô tả gói JSON, CSV và nhật ký. Atlas không tự chạy nghiên cứu quy mô lớn.
- Xem một trường hợp sai, phân tích cả kết quả âm và giới hạn. Xuất dàn ý, lưu bản sao trong **Nhật ký và sao lưu**. Chỉ phục hồi từ ZIP tin cậy của chính dự án. ZIP không chứa môi trường Python, model hoặc DOCX gốc.

Nháp văn bản được lưu cục bộ trên cùng trình duyệt và địa chỉ truy cập. Bản sao ZIP không chứa nháp này. Ô xác nhận và tệp đính kèm cần chọn lại. Chỉ bấm xác nhận khi đã tự kiểm tra. Atlas không tự chấm mức hiểu của bạn.

Hỏi trợ lý không chuyển bước. Mặc định nhận câu trả lời ngắn, có thể chọn giải thích chi tiết hoặc bấm dừng. Khi model chưa trả lời được, Atlas ghi rõ phần hướng dẫn có sẵn. Các đoạn tìm theo từ khóa cần được đọc và kiểm tra trước khi trích dẫn.

[Kết quả thử demo và giới hạn](docs/companion-status.md) · [Kịch bản quan sát người mới](docs/novice-study.md)

## Cài lại khi đổi máy

Giữ cấu trúc thư mục cha chứa đề xuất, sổ tay, outputs, setup_runtime.py và repo này. Dùng Python 3.12 và uv. Từ thư mục cha có thể tạo môi trường và tải lại PDF bằng các lệnh dự kiến sau.

```powershell
uv venv --cache-dir .uv-cache --python 3.12 .venv
uv pip install --cache-dir .uv-cache --system-certs -r research-mentor-demo/requirements.txt
.\.venv\Scripts\python.exe research-mentor-demo/get_papers.py
```

[Tài liệu kiến trúc](docs/architecture.md) · [Quy tắc coding agents](AGENTS.md) · [Kế hoạch triển khai](../outputs/ke-hoach-xay-dung-demo-tro-ly-nghien-cuu.md) · [Thiết kế LocalAI](../outputs/ke-hoach-hoan-chinh-demo-tro-ly-nghien-cuu-localai.md)
