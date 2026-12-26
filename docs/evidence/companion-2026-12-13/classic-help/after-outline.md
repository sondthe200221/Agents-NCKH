# Version-Aware Text2SQL

Đề xuất · De_xuat_Version_Aware_Text2SQL_chuan_hoa_ten_chuc_nang.docx · SHA-256 e64d2bbb76f471d66c17a5e9bcfbf4777ee4e5a4febde3133b21bcb11c83b45f

Dàn ý · kiểm lại nguồn trước khi sử dụng.

## Câu hỏi

So với giữ toàn bộ lịch sử, bỏ toàn bộ lịch sử cũ, chỉ giữ revision mới nhất, lọc theo sự tồn tại schema anchor và chạy lại SQL cũ, phân tích dependencies cải thiện Memory Validity Accuracy, Stale-Memory Use Rate và Valid-Memory Retention như thế nào?

Bản nháp chưa xác nhận về đơn hoàn tiền.

## Bằng chứng

## Câu hỏi còn mở

EvoSchema · Em chưa hiểu bài này.

BIRD · Em chưa hiểu bài này.

XiYan-SQL · Em chưa hiểu bài này.

Kiểm tra dữ liệu · Em chưa làm được.

Chọn cơ sở dữ liệu · Em chưa làm được.

Lưu mốc R0 · Em chưa làm được.

Định nghĩa quy tắc · Em chưa làm được.

Tạo ba biến thể · Em chưa làm được.

Ghi kinh nghiệm · Em chưa làm được.

Kiểm tra bộ đánh giá · Em chưa làm được.

Cố định tập ứng viên · Em chưa làm được.

Chạy đối chứng · Em chưa làm được.

Kiểm toán kết quả · Em chưa làm được.

## Khoảng trống ứng viên

Khi chỉ thay đổi cách tính doanh thu, bảng và cột vẫn tồn tại. Liệu lọc theo phụ thuộc quy tắc có nhận ra SQL cũ đã sai nghĩa?

Cần tìm thêm công trình kiểm tra thay đổi ngữ nghĩa nghiệp vụ. Nếu chạy lại SQL với phản ví dụ đạt hiệu quả tương đương, lợi ích riêng của đồ thị cần được xem xét lại.

## Thiết kế

{
  "dataset": "BIRD · pilot minh họa v1",
  "split": "dev",
  "revision": "R2",
  "seed": 42,
  "evaluator": "gold-revision-v1",
  "pool": "65c97f0acfd3dc1e7eeb16f749a00593b263aed6ede1544afafb09de9857f3f5",
  "scripts": "R0 gốc · R1 đổi cột · R2 đổi quy tắc · R3 đổi cả hai. Lưu script riêng từ R0.",
  "rules": "Mẫu minh họa gồm trạng thái đơn, hoàn tiền, giảm giá, thuế và phí giao hàng.",
  "resources": "CPU cho SQLite, một luồng sinh SQL, batch 1. Đo 10 câu rồi dự toán RAM, VRAM, đĩa và thời gian.",
  "stop": "Dừng khi có giao ID, thiếu gold hoặc khác hash. Không dùng dịch vụ trả phí.",
  "mode": "illustrative"
}

## Diễn giải

Chỉ kiểm tra luồng nhập và tính chỉ số. Chưa có kết luận thực nghiệm.

## Giới hạn

Phạm vi tập bài đã chọn, phiên bản dữ liệu, phản ví dụ và độ bất định.