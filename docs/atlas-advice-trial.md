# Thử hướng dẫn kiểm tra kết quả trên model của Atlas

Ngày 14/12/2026 · [Đánh giá skill](atlas-research-skills.md) · [8 câu trả lời đầu](evidence/atlas-skill-eval-2026-12-14/comparison.json) · [6 câu trả lời bổ sung](evidence/atlas-skill-eval-2026-12-14/guided.json).

**Nhận định.** Cách hỏi ngắn có thể nhắc đúng yếu tố bị bỏ sót. Ghép nhiều yêu cầu vào một lượt chưa cho thấy tốt hơn. Có câu bị cắt giữa chừng, tự suy diễn loại phép đo và nhận định quá chắc. Cần tách phép tính và giới hạn suy luận khỏi phần diễn đạt.

## Cách thử

Dùng bốn tình huống giả lập. Gọi [personal_context](../conversation.py) với hồ sơ thử tự tạo trong bộ nhớ, sau đó POST đến LocalAI trên máy, model mentor-qwen, temperature 0,15, giới hạn 180 token, tắt thinking và nhận câu trả lời một lần để ghi lại lý do dừng. Hai tệp JSON ghi câu hỏi, ngữ cảnh, chỉ dẫn, thời gian và phản hồi nguyên văn. Không ghi vào hồ sơ người dùng. Đây là phép thử cách soạn hướng dẫn, chưa đo tác dụng của bộ skill nguyên bản hay giao diện.

- Vòng đầu giữ nguyên câu hỏi và ngữ cảnh trong mỗi ca. So chỉ dẫn hiện tại (current), thêm yêu cầu xét giả thuyết cạnh tranh (hypothesis), xét điều kiện gây nhiễu (causal) và ghép cả hai (combined). Đảo thứ tự ở ca thứ hai.
- Sau khi xem hai ca đầu, rút gọn hướng dẫn (guided). Thử lại hai ca đó và thêm hai ca mới có đối chiếu với bản hiện tại. Tổng cộng 14 lượt, một lần cho mỗi tổ hợp đã thử. Không đặt seed. Đây là quan sát định tính của cùng người thực hiện, chưa có đánh giá mù hay người học độc lập.
- Đối chiếu với tiêu chí định trước trong trường criterion. Kiểm thêm câu có kết thúc, giữ đúng dữ kiện, nhận ra điều kiện gây nhiễu, đề xuất phép kiểm khả thi và tránh quy nguyên nhân quá mức.

## Từng tình huống

| Tình huống | Nhận xét từ câu trả lời thực tế | Quyết định cho Atlas |
|---|---|---|
| Ảnh chụp sai 8/20, bản quét sai 2/20 trên hai nhóm giấy khác nhau | current và causal đều đề nghị thử trên cùng tờ giấy. hypothesis quy lỗi quá sớm. combined dùng lại tỷ lệ 20 mẫu cho phép thử một tờ, khẳng định nguyên nhân và bị cắt. guided có bước thử hợp lý nhưng còn hỏi lại việc đã có điều kiện làm. | Dùng cách ngắn. Một tờ chỉ là thử quy trình. Không chuyển tỷ lệ sang mẫu khác. |
| Bộ tìm kiếm cũ 8 giây, mới 5 giây, có thể dùng lại kết quả | current nhắc bộ nhớ đệm rồi hỏi lại điều đã ghi. causal chú ý biến động máy nhưng bỏ qua chi tiết này. hypothesis có phần kiểm soát bộ nhớ đệm nhưng bị cắt. combined đổi bộ câu hỏi và khẳng định quá sớm. guided tự gọi số đo là trung bình và chỉ đề nghị đổi điều kiện một bên. | Chưa bản nào đáp ứng trọn vẹn. Cần lưu định nghĩa phép đo, dùng cùng bộ câu hỏi, cùng điều kiện bộ nhớ đệm và đảo thứ tự. |
| Hai nhóm chấm hai bản dịch | current nhận ra nhóm chấm khác nhau nhưng chỉ gợi so một câu. guided đề nghị cùng nhóm chấm cả hai bản nhưng tự thêm nhóm thứ ba. | Tận dụng hai nhóm sẵn có, chấm chéo theo cùng tiêu chí và ẩn danh bản dịch. |
| Độ chính xác từ 80% lên 85%, đổi cả mô hình và dữ liệu | Cả hai nhận ra hai thay đổi và đề nghị xem log. guided viết “5%” trong khi mức chênh tuyệt đối là 5 điểm phần trăm. Chưa ai chỉ rõ cách tìm lượt chạy chỉ đổi một yếu tố. | Tính bằng mã. Tìm cặp lượt chạy giữ nguyên dữ liệu hoặc kích thước. Nếu chưa có, chỉ mô tả thay đổi chung. |

## Dấu vết theo lượt

| Ca | Cách hướng dẫn | Số cụm tách bằng khoảng trắng | Giây | Lý do dừng |
|---|---|---:|---:|---|
| 1 | current | 132 | 10.3 | stop |
| 1 | hypothesis | 143 | 9.95 | stop |
| 1 | causal | 103 | 7.14 | stop |
| 1 | combined | 144 | 10.12 | length |
| 2 | combined | 134 | 8.55 | stop |
| 2 | causal | 117 | 7.58 | stop |
| 2 | hypothesis | 144 | 9.27 | length |
| 2 | current | 108 | 7.39 | stop |
| 1 | guided | 54 | 4.83 | stop |
| 2 | guided | 77 | 4.52 | stop |
| 3 | current | 77 | 6.28 | stop |
| 3 | guided | 83 | 5.14 | stop |
| 4 | guided | 76 | 5.7 | stop |
| 4 | current | 98 | 5.91 | stop |

Hai lượt kết thúc vì chạm giới hạn. Thời gian bao gồm thời gian gọi dịch vụ. Không thể suy ra tốc độ điển hình hay chọn skill thắng cuộc từ các số này. Đầu ra văn bản và JSON là bằng chứng phù hợp với phép thử trực tiếp model. Chưa có màn hình ứng dụng nào thay đổi.
