# Version-Aware Text2SQL

Đề xuất · De_xuat_Version_Aware_Text2SQL_chuan_hoa_ten_chuc_nang.docx · SHA-256 e64d2bbb76f471d66c17a5e9bcfbf4777ee4e5a4febde3133b21bcb11c83b45f

Dàn ý · kiểm lại nguồn trước khi sử dụng.

## Câu hỏi

Kiểm tra thay đổi quy tắc trước khi dùng lại SQL có giúp giảm số lần dùng sai mà vẫn giữ được các câu còn đúng không?

So với dùng lại mọi câu SQL, kiểm tra quy tắc sẽ giảm tỷ lệ dùng sai khi điều kiện tính doanh thu đổi.

## Bằng chứng

### BIRD · tr. 6 · 5cdc69d8a7fbd9013efa221aeb9f8f917d43b9790d02a173635455e69403e28c

> queries in the BIRD dataset and other cross- domain text-to-SQL benchmarks. and valid efficiency score (VES) to evaluate text-to-SQL parsers confronted with large real-world database values. Execution Accuracy (EX) EX is defined as the proportion of examples in the evaluation set for which the executed results of both the predicted and ground-truth SQLs are identical, relative to the overall number of SQLs [37]. Considering the result set as Vn executed by the nth ground-truth SQL Yn, and the result set ˆVn executed by the predicted

Chưa rõ · Tôi sẽ kiểm tra kết quả thực thi trên cùng dữ liệu. Chưa thấy bằng chứng quy tắc thay đổi qua thời gian trong đoạn này.

### EvoSchema · tr. 1 · cc09ea7f718297d229762339edd3112883c8a58070f76e0adc25e0de9a643d28

> especially in the LLM era. To address the challenges posed by schema evolution, we present EvoSchema, a comprehensive benchmark designed to assess and enhance the robustness of text-to-SQL systems under real-world schema changes. EvoSchema introduces a novel schema evolution taxonomy, encompassing ten perturbation types across column- level and table-level modifications, systematically simulating the dynamic nature of database schemas. Through EvoSchema, we con- duct an in-depth evaluation spanning different open-source and closed-source

Chưa rõ · Đổi lược đồ giúp kiểm tra khả năng thích nghi. Tôi cần tách riêng trường hợp quy tắc đổi mà cột giữ nguyên.

### XiYan-SQL · tr. 1 · 53738bfcb2320102fbe038d2202817648fb560ac324a305b5df0bcee3d5f17c1

> Gao, Yu Li, Bolin Ding, Jingren Zhou, Fellow, IEEE Abstract—To leverage the advantages of LLM in addressing challenges in the Text-to-SQL task, we present XiYan-SQL, an innovative framework effectively generating and utilizing multiple SQL candidates. It consists of three components: 1) a Schema Filter module filtering and obtaining multiple relevant schemas; 2) a multi-generator ensemble approach generating multiple high- quality and diverse SQL queries; 3) a selection model with a candidate reorganization strategy implemented

Chưa rõ · Việc chọn giữa các truy vấn gợi ý giữ cùng tập ứng viên khi so sánh. Đoạn này chưa cho thấy cách xử lý đơn hoàn tiền.

## Câu hỏi còn mở

Kiểm tra dữ liệu · Chỉ xem mẫu.

Chọn cơ sở dữ liệu · Chỉ xem mẫu.

Lưu mốc R0 · Em chưa biết cách kiểm tra bản sao R0.

Định nghĩa quy tắc · Để sau · chưa tự kiểm tra.

Tạo ba biến thể · Để sau · chưa tự kiểm tra.

Ghi kinh nghiệm · Để sau · chưa tự kiểm tra.

Kiểm tra bộ đánh giá · Để sau · chưa tự kiểm tra.

Cố định tập ứng viên · Để sau · chưa tự kiểm tra.

Chạy đối chứng · Để sau · chưa tự kiểm tra.

Kiểm toán kết quả · Để sau · chưa tự kiểm tra.

## Khoảng trống ứng viên

Ba đoạn đã xem chưa chứng minh có cách loại đúng SQL cũ khi chỉ quy tắc hoàn tiền thay đổi. Cần tìm thêm trước khi tuyên bố tính mới.

Nếu tỷ lệ dùng sai không thấp hơn cách giữ tất cả, hoặc phải bỏ hết truy vấn hợp lệ, giải pháp chưa thuyết phục.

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
  "resources": "Laptop, SQLite · Hai tuần · Thử bộ nhỏ trước khi mở rộng.",
  "stop": "Dừng khi có giao ID, thiếu gold hoặc khác hash. Không dùng dịch vụ trả phí.",
  "mode": "illustrative"
}

## Diễn giải

Chỉ kiểm tra luồng nhập và tính chỉ số. Chưa có kết luận thực nghiệm.

## Giới hạn

Phạm vi tập bài đã chọn, phiên bản dữ liệu, phản ví dụ và độ bất định.