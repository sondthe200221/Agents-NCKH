# Version-Aware Text2SQL

Đề xuất · De_xuat_Version_Aware_Text2SQL_chuan_hoa_ten_chuc_nang.docx · SHA-256 e64d2bbb76f471d66c17a5e9bcfbf4777ee4e5a4febde3133b21bcb11c83b45f

Dàn ý · kiểm lại nguồn trước khi sử dụng.

## Câu hỏi

So với giữ toàn bộ lịch sử, bỏ toàn bộ lịch sử cũ, chỉ giữ revision mới nhất, lọc theo sự tồn tại schema anchor và chạy lại SQL cũ, phân tích dependencies cải thiện Memory Validity Accuracy, Stale-Memory Use Rate và Valid-Memory Retention như thế nào?

So với giữ toàn bộ lịch sử, lọc theo phụ thuộc giảm tỷ lệ dùng bộ nhớ lỗi thời ở R2 và giữ lại nhiều episode đúng hơn cách bỏ toàn bộ lịch sử cũ.

## Bằng chứng

### EvoSchema · tr. 1 · cc09ea7f718297d229762339edd3112883c8a58070f76e0adc25e0de9a643d28

> especially in the LLM era. To address the challenges posed by schema evolution, we present EvoSchema, a comprehensive benchmark designed to assess and enhance the robustness of text-to-SQL systems under real-world schema changes. EvoSchema introduces a novel schema evolution taxonomy, encompassing ten perturbation types across column- level and table-level modifications, systematically simulating the dynamic nature of database schemas. Through EvoSchema, we con- duct an in-depth evaluation spanning different open-source and closed-source

Chưa rõ · Mười kiểu biến đổi lược đồ giúp thiết kế R1. Cần kiểm tra thay đổi quy tắc riêng ở R2.

### BIRD · tr. 1 · 5cdc69d8a7fbd9013efa221aeb9f8f917d43b9790d02a173635455e69403e28c

> prevalent benchmarks, i.e., Spider, and WikiSQL, focus on database schema with few rows of database values leaving the gap between academic study and real-world applications. To mitigate this gap, we present BIRD, a BIg bench for laRge-scale Database grounded in text-to-SQL tasks, containing 12,751 text-to- SQL pairs and 95 databases with a total size of 33.4 GB, spanning 37 professional domains. Our emphasis on database values highlights the new challenges of dirty and noisy database values, external knowledge grounding

Chưa rõ · Bộ dữ liệu trải trên 37 lĩnh vực. Cần chọn DB có bằng chứng nghiệp vụ phù hợp.

### XiYan-SQL · tr. 1 · 53738bfcb2320102fbe038d2202817648fb560ac324a305b5df0bcee3d5f17c1

> Gao, Yu Li, Bolin Ding, Jingren Zhou, Fellow, IEEE Abstract—To leverage the advantages of LLM in addressing challenges in the Text-to-SQL task, we present XiYan-SQL, an innovative framework effectively generating and utilizing multiple SQL candidates. It consists of three components: 1) a Schema Filter module filtering and obtaining multiple relevant schemas; 2) a multi-generator ensemble approach generating multiple high- quality and diverse SQL queries; 3) a selection model with a candidate reorganization strategy implemented

Chưa rõ · Tách sinh và chọn SQL để có thể cố định tập ứng viên khi so sánh bộ lọc.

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
  "pool": "867d8447816812af06620ae269fbadcd4b403bd81f5fae47c9c98cc15af2ea87",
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