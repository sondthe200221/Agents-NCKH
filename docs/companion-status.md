# Atlas · Phạm vi demo và biên bản đóng vai người dùng

## Bản có thể thử ngày 14/12/2026

[Trao đổi đầu tiên](evidence/atlas-p0-2026-12-14/verified-live/01-home.jpg) → [cân nhắc hai hướng](evidence/atlas-p0-2026-12-14/verified-live/03-choices.jpg) → [mở lại việc đang làm](evidence/atlas-p0-2026-12-14/verified-live/05-resume.jpg) → [kiểm tra CSV](evidence/atlas-p0-2026-12-14/verified-live/09-compare.jpg) → [lưu bản tiến độ](evidence/atlas-p0-2026-12-14/verified-live/10-report.jpg) → [làm tiếp đúng việc đã hẹn](evidence/atlas-p0-2026-12-14/verified-live/12-continue.jpg). Xem [hướng dẫn](../README.md) và [nhật ký](verification.md).

Đã thử bằng Chrome với dữ liệu riêng, gồm nhánh có và không có model. Có thể từ chối gợi ý, sửa trước khi lưu và tiếp tục qua phiên mới. Text2SQL chỉ xuất hiện khi chọn ví dụ hoặc tự đưa nội dung đó vào. Đây là kết quả thử theo kịch bản. Chưa có người nghiên cứu lần đầu độc lập đánh giá tính dễ hiểu. Các ghi nhận bên dưới mô tả bản trước.

## Sau khi đổi màn hình đầu ngày 14/12/2026

Hồ sơ mới mở vào đề tài cá nhân. Đã thử gửi một đề xuất DOCX ngắn và hỏi về tài liệu đó trong Chrome. Xem [ảnh màn hình đầu](evidence/research-onboarding-2026-12-14/live/01-new.jpg), [câu trả lời](evidence/research-onboarding-2026-12-14/live/04-discuss.jpg) và [nhật ký](verification.md). Tiêu chí của [kế hoạch tiếp theo](../../outputs/ke-hoach-xay-dung-demo-tro-ly-nghien-cuu.md) còn chờ triển khai và kiểm tra, gồm cả khả năng đưa quyết định từ chat vào sổ tay, chọn việc theo tình huống và tiếp tục qua nhiều phiên.

## Lượt thử ngày 14/12/2026 trước khi đổi màn hình đầu

[Xem 24 ảnh và hai kịch bản](evidence/atlas-topic-2026-12-14/index.html) · [Nhật ký](verification.md) · [Cách thử với người mới](novice-study.md)

- Từ màn hình đầu, “Nói về đề tài của tôi” mở một phép so sánh cá nhân. Có thể gõ trực tiếp câu hỏi, nhờ mô hình đề xuất một việc nhỏ, tự chỉnh và duyệt. Ví dụ hai đơn hàng có lối vào riêng.
- Đã đóng vai người mới với đề xuất Word và với nhận dạng tiếng nói. Kiểm tra nháp, câu hỏi, nguồn và khôi phục ở hai ngữ cảnh. PDF cá nhân và số đo trong gói tải thử là dữ liệu tổng hợp. Chưa thực hiện thí nghiệm nhận dạng tiếng nói.
- Gợi ý đầu từng dùng thuật ngữ khó và có lần đứt câu. Sau sửa, gợi ý ngắn hơn trong ca đã xem. Nghe hai bản thu chỉ giúp thăm dò. Để đo khả năng chép lời của phần mềm, người thử đã tự chọn số từ sai và giữ nguyên phần mềm cùng câu nói.
- Chưa chứng minh người mới tự làm được. Đề tài cá nhân dừng ở lần thử đầu và ghi nhận xét. Thư viện mẫu, quy trình đánh giá chi tiết và dàn ý chuyên biệt vẫn gắn với Text2SQL. Cùng một hồ sơ SQLite lưu cả hai nhánh. Việc đóng gói vẫn cần báo cáo mẫu.

## Biên bản trước ngày cập nhật

Ngày 13/12/2026 · [Kế hoạch](../../outputs/ke-hoach-xay-dung-demo-tro-ly-nghien-cuu.md) · [Xem ảnh theo tình huống](evidence/companion-2026-12-13/index.html) · [Nhật ký kiểm tra](verification.md)

## Phạm vi sản phẩm

Atlas là trợ lý nghiên cứu. [Đề xuất Version-Aware Text2SQL](../../De_xuat_Version_Aware_Text2SQL_chuan_hoa_ten_chuc_nang.docx) là ca chạy thử. Bản demo hiện còn gắn với đề xuất đó ở bộ đọc DOCX, lời dẫn, bài SQL, ba bài mẫu và phép đo RQ2. Chưa thể dùng kết quả này để nói rằng Atlas hướng dẫn được mọi đề tài.

**Quyết định kiến trúc ở giai đoạn demo.** Dùng SQLite cho trạng thái, lịch sử, nhận định và nguồn. Dùng FTS5 theo trang PDF, tra cứu từ khóa trong bảng Word, quy tắc chọn việc và model cục bộ. Hiện chưa có đồ thị tri thức dùng chung, chưa huấn luyện lại model. Chỉ nên thử thêm đồ thị khi câu hỏi xuyên nhiều tài liệu, chẳng hạn “nếu nguồn này sai thì kết luận nào cần xem lại?”, thường xuyên mất liên kết và cách truy vấn hiện có không đáp ứng. Đo trên cùng tập câu hỏi, so nguồn đúng, số quan hệ bỏ sót và thời gian trả lời. Chỉ cân nhắc tinh chỉnh nếu lỗi hướng dẫn còn lặp trên nhiều đề tài với nguồn đã chọn đúng. Tách đề tài dùng để đánh giá khỏi ví dụ huấn luyện.

## Ca thử

Người đóng vai là agent với hồ sơ “chưa học SQL, hai tuần, laptop và SQLite”. Nhu cầu là biết lúc nào có thể dùng lại một câu SQL cũ trong báo cáo đề xuất. Lời nhập do agent soạn. Thao tác được phát lại bằng Chrome thật. Không có thời gian tự học hoặc phát ngôn của người tham gia thật.

| Lát cắt | Việc đã thử và bằng chứng | Điều chưa chứng minh |
| --- | --- | --- |
| 0 · Điểm xuất phát | Người dùng phản ánh “tôi thử dùng theo pipeline như này mà không hiểu gì cả”. [Trang cũ](evidence/ux-2026-12-13/01-home.jpg) liệt kê cổng trước khi cho trải nghiệm. [Trang mới](evidence/companion-2026-12-13/Atlas.jpg) có hai đường vào và một ví dụ cụ thể. | Chưa đo chênh lệch thời gian làm quen. |
| 1 · Bắt đầu | Nhập 140, [nhận gợi ý về đơn B](evidence/companion-2026-12-13/journey/04-mistake.jpg), thử lại 100. Đổi dữ liệu, gõ 95, tải lại, sửa 75. Chọn sai nguyên nhân rồi giải thích vì sao SQL vẫn chạy. [Sổ tay xuất ra](evidence/companion-2026-12-13/journey/study.md). | Tự luận được kiểm bằng dấu hiệu đơn giản và lựa chọn có cấu trúc. Không tự chấm độ hiểu. |
| 2 · Chọn việc | Ghi điều chưa hiểu, đánh dấu kiểu ví dụ hữu ích, ưu tiên BIRD, tải lại, xem [tác động khi sửa](evidence/companion-2026-12-13/journey/18-impact.jpg). Bản 2 giữ lại các nguồn và lịch sử bản 1. | Gợi ý có quy tắc, thứ tự chuyên sâu vẫn theo mẫu. Nháp tại trình duyệt tách khỏi ZIP. |
| 3 · Hỏi Atlas | [Transcript model](evidence/companion-2026-12-13/mentor-checked/trace.json) có hai lượt kèm bài toán và một câu hỏi về tài liệu. Đã thử dừng, [mất kết nối](evidence/companion-2026-12-13/journey/chat-offline.jpg) và [xem lại nguồn](evidence/companion-2026-12-13/mentor-checked/source-table.jpg). | Thời gian dao động. Câu trả lời cuối nhận đúng hàng Word nhưng câu kết về toàn bộ phạm vi tùy chọn vượt quá các hàng đã đọc. Cần người nghiên cứu đối chiếu. |
| 4 · Nguồn | Đọc BIRD trang 6, EvoSchema trang 1, XiYan-SQL trang 1. [Thử trích sai](evidence/companion-2026-12-13/journey/10-invalid-quote.jpg) bị từ chối. [Kiểm nguồn](evidence/companion-2026-12-13/sources.json) đối chiếu 24 đoạn trên ba PDF. | Khớp chữ chưa xác nhận nội dung suy luận. Chưa chạy lại tác vụ model đọc toàn bộ 56 trang. |
| 5 · Thiết kế | Chọn tốc độ bị nhắc sửa. Dùng tỷ lệ dùng sai, đồng thời xem tỷ lệ giữ đúng. Nếu lọc không giảm dùng sai hoặc loại cả câu hợp lệ, cần xét lại giả thuyết. Kiểm hai việc ở chế độ xem mẫu, để sau tám việc, giữ cả mười ở trạng thái chưa tự kiểm. | Có thể nhập mã băm bằng tay. So cấu hình với bản khóa chưa xác thực nguồn gốc mã chạy. |
| 6 · Kết quả | [Mở demo2](evidence/companion-2026-12-13/journey/14-episode.jpg), xem [dàn ý không có điểm mẫu](evidence/companion-2026-12-13/journey/report.md). Quay lại thiết kế, [chặn sai mã](evidence/companion-2026-12-13/journey/20-mismatch.jpg), nộp lại [gói tổng hợp](evidence/companion-2026-12-13/journey/synthetic/config.json), giữ hai nguồn dữ liệu. | Mã abcdef0 là giá trị giả cho kiểm thử. Nhánh user_upload dùng dữ liệu tổng hợp một ID, không phải thí nghiệm thực. |
| 7 · Người mới | [Kịch bản quan sát](novice-study.md) đã chuẩn bị. Agent đã đóng vai người dùng theo yêu cầu. | Chưa có người tham gia thật. Chưa đạt điều kiện quan sát độc lập trong kế hoạch. |

## Nếu cần quay lại

Chỉ xem quyết định trong sổ tay chưa ghi thay đổi. Trước khi chỉnh hồ sơ thật, tải bản sao ZIP. Có thể phục hồi từ ZIP của chính dự án. Dùng đường dẫn [giao diện tương thích](http://127.0.0.1:18772/?classic=1) để đối chiếu giao diện cũ. Không dùng hai tab để duyệt song song. Lần đầu có thao tác hướng dẫn, SQLite tạo ảnh trước khi lưu. Không thay cơ sở dữ liệu đang mở bằng tay.
