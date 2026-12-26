# Version-Aware Text2SQL

## Câu hỏi

Bộ đưa tri thức đồ thị vào Attention [2] có giúp generator khai thác Schema và Business Rules tốt hơn so với không dùng KG và so với KG-trong-prompt, ở cùng backbone và cấu hình sinh không?

Với cùng mô hình, thêm đồ thị vào Attention sẽ tăng độ đúng SQL so với chỉ đưa đồ thị vào prompt.

## Bằng chứng

### EvoSchema · tr. 1 · cc09ea7f718297d229762339edd3112883c8a58070f76e0adc25e0de9a643d28

> especially in the LLM era. To address the challenges posed by schema evolution, we present EvoSchema, a comprehensive benchmark designed to assess and enhance the robustness of text-to-SQL systems under real-world schema changes. EvoSchema introduces a novel schema evolution taxonomy, encompassing ten perturbation types across column- level and table-level modifications, systematically simulating the dynamic nature of database schemas. Through EvoSchema, we con- duct an in-depth evaluation spanning different open-source and closed-source

Bài này chưa đủ để kết luận về tác động của Attention.

### BIRD · tr. 6 · 5cdc69d8a7fbd9013efa221aeb9f8f917d43b9790d02a173635455e69403e28c

> queries in the BIRD dataset and other cross- domain text-to-SQL benchmarks. and valid efficiency score (VES) to evaluate text-to-SQL parsers confronted with large real-world database values. Execution Accuracy (EX) EX is defined as the proportion of examples in the evaluation set for which the executed results of both the predicted and ground-truth SQLs are identical, relative to the overall number of SQLs [37]. Considering the result set as Vn executed by the nth ground-truth SQL Yn, and the result set ˆVn executed by the predicted

Bài này chưa đủ để kết luận về tác động của Attention.

### XiYan-SQL · tr. 1 · 53738bfcb2320102fbe038d2202817648fb560ac324a305b5df0bcee3d5f17c1

> Gao, Yu Li, Bolin Ding, Jingren Zhou, Fellow, IEEE Abstract—To leverage the advantages of LLM in addressing challenges in the Text-to-SQL task, we present XiYan-SQL, an innovative framework effectively generating and utilizing multiple SQL candidates. It consists of three components: 1) a Schema Filter module filtering and obtaining multiple relevant schemas; 2) a multi-generator ensemble approach generating multiple high- quality and diverse SQL queries; 3) a selection model with a candidate reorganization strategy implemented

Bài này chưa đủ để kết luận về tác động của Attention.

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