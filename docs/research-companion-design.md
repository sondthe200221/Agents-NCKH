# Atlas như trợ lý đồng hành nghiên cứu

[Kế hoạch triển khai ngày 14/12/2026](../../outputs/ke-hoach-xay-dung-demo-tro-ly-nghien-cuu.md) quy định các chức năng ưu tiên, mô-đun cần sửa và bảy ca nghiệm thu. [Biên bản hiện trạng](companion-status.md) ghi những gì đã được thử.

Xem [hành trình đã thử](companion-status.md) để phân biệt phạm vi có thể dùng hôm nay và các chức năng dự kiến dưới đây. [Đánh giá quoc-studio](quoc-studio-assessment.md) dành cho quy trình phát triển Atlas.

## Ý tưởng sản phẩm

Người dùng mở Atlas ở bất kỳ thời điểm nào của một công trình nghiên cứu. Họ có thể chưa biết đề tài, có một quan sát, có bản đề xuất, đang đọc tài liệu, đang thử nghiệm hoặc đang viết báo cáo. Atlas hỏi để hiểu mục tiêu, điều kiện và việc đã làm. Sau đó Atlas đề nghị một việc vừa sức, giải thích lý do, hỗ trợ thực hiện, xem lại đầu ra và ghi điều còn chưa rõ. Khi người dùng quay lại, cuộc trao đổi tiếp tục từ hồ sơ của chính họ.

Text2SQL là một kịch bản kiểm thử có tài liệu, nguồn và dữ liệu minh họa. Nó không xác định cấu trúc hồ sơ nghiên cứu chung.

## Cách vận hành cần đạt

1. **Tiếp nhận.** Trò chuyện tự do hoặc nhận đề xuất, bài báo, ghi chú và hiện vật. Atlas tóm tắt điều hiểu được, đánh dấu chỗ chưa chắc và hỏi lại. Người dùng xác nhận trước khi nội dung trở thành quyết định của hồ sơ.
2. **Định hướng đề tài.** Nếu chưa có đề tài, Atlas gợi các hướng dựa trên điều người dùng quan tâm, thời gian, dữ liệu và thiết bị. Mỗi hướng có câu hỏi nhỏ, điều có thể thử và lý do chọn. Người dùng chọn hoặc sửa.
3. **Chọn việc tiếp theo.** Bộ điều phối đọc hồ sơ, nguồn đã kiểm, việc còn mở và câu hỏi đang vướng. Nó đưa ra một việc cụ thể với đầu ra mong đợi và điều kiện kiểm, rồi thay đổi ưu tiên theo kết quả người dùng vừa báo.
4. **Hỗ trợ trong công việc.** Các công cụ đọc và đối chiếu nguồn, tạo bảng nhận định, thiết kế phép kiểm, xem dữ liệu và kết quả, và soạn dàn ý được gọi khi cần. Atlas phân biệt nguyên văn nguồn, suy luận của mô hình, dữ liệu minh họa và quyết định của người dùng.
5. **Phản hồi và tiếp tục.** Người dùng có thể nói không hiểu, phản bác, đổi hướng hoặc dừng. Atlas lưu sản phẩm, bản trước, giới hạn và câu hỏi chưa giải quyết. Lần mở sau bắt đầu bằng một tóm tắt ngắn và việc phù hợp nhất.

Không có danh sách bước cố định bắt người mới đi qua. Các ràng buộc khoa học vẫn được kiểm khi một quyết định cần bằng chứng hoặc phép đo.

## Kiến trúc

~~~mermaid
flowchart LR
    U[Người nghiên cứu] <--> C[Cuộc trò chuyện và bàn làm việc]
    C <--> O[Điều phối việc tiếp theo]
    O <--> S[(Hồ sơ nghiên cứu, lịch sử, điều còn mở)]
    O <--> T[Công cụ tìm và đọc nguồn, thiết kế, phân tích, viết]
    O <--> M[Model cục bộ]
    T <--> E[(Nguồn và hiện vật có xuất xứ)]
    O --> V[Người dùng xem và duyệt quyết định]
    V --> S
    X[Kịch bản thử Text2SQL] --> T
~~~

## Tình trạng mã ngày 14/12/2026

Hồ sơ mới mở ở đề tài cá nhân, có ô trò chuyện và nơi gửi DOCX, PDF có chữ hoặc TXT. Tài liệu gửi được đưa vào ngữ cảnh hỏi đáp và bản sao. Atlas đã hỗ trợ tạo một phép so sánh đầu tiên, ghi nguồn PDF, lưu sổ tay và quay lại. Kịch bản Text2SQL được nạp khi người dùng chọn ví dụ.

Các phần còn thiếu để đạt đúng ý tưởng gồm trò chuyện nhiều lượt có tóm tắt được người dùng xác nhận, lựa chọn giữa nhiều hướng nghiên cứu, điều phối công việc xuyên suốt các giai đoạn, công cụ nghiên cứu chung cho nhiều đề tài và kiểm thử quan sát với người mới. Không xem việc gửi tệp và nhận một câu trả lời là bằng chứng trợ lý đã đồng hành trọn quá trình.
