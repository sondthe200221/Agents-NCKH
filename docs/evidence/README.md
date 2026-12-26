# Bằng chứng nghiệm thu Atlas

Phiên thử riêng dùng [đề xuất gốc](../../../De_xuat_Version_Aware_Text2SQL_chuan_hoa_ten_chuc_nang.docx) và SQLite tạm. Các lượt xác nhận trong phiên này do kịch bản kiểm thử thực hiện. Chúng không thể hiện sự đồng ý của người nghiên cứu.

## Giao diện

| Bước | Bằng chứng | Hành vi đã quan sát |
| --- | --- | --- |
| G0 | [Máy tính](G0-1440.png) · [Màn hình hẹp](G0-390.png) | Nạp được DOCX, nhận diện 5 câu hỏi |
| G1 | [Câu hỏi](G1-1440.png) | Chọn RQ2 và ghi giả thuyết |
| G2 | [Tài liệu](G2-1440.png) | Chọn ba PDF trong thư viện |
| G3 | [Phiếu đọc](G3-1440.png) · [Màn hình hẹp](G3-390.png) | Ghi một trích đoạn và nhận xét kiểm thử cho mỗi bài |
| G4 | [Ma trận](G4-1440.png) | Có ba nguồn và phản chứng ứng viên |
| G5 | [Giao thức](G5-1440.png) | Khóa phiên bản 1 ở chế độ minh họa |
| G6 | [Thẻ công việc](G6-1440.png) | Ghi mười thẻ. Sau câu hỏi phụ và khởi động lại máy chủ, tiếp tục tại thẻ 3 |
| G7 | [Bảng chỉ số](G7-1440.png) · [Màn hình hẹp](G7-390.png) | Hiển thị sáu phương pháp trên năm episode minh họa |
| G8 | [Duyệt](G8-1440.png) · [Dàn ý xuất từ ứng dụng](outline.md) | Không đưa các điểm minh họa vào kết luận |

[Biên bản Chrome](browser.json) ghi trạng thái, lỗi trang và kết quả mẫu. Kịch bản thao tác trên Chrome máy tính và kiểm tra độ rộng 390 px, 1.440 px ở từng bước. Chưa chạy trên điện thoại vật lý. Phiên này chủ động ngắt kết nối model để kiểm tra chế độ hướng dẫn.

## Kiểm tra dịch vụ

- [Kết quả ban đầu](initial.xml) và [kết quả sau bổ sung kiểm thử](results.xml) ghi tên, thời lượng và trạng thái từng ca. Gói thử cho nhánh nhập tệp cũng dùng dữ liệu nhân tạo trong thư mục tạm.
- [Đối chiếu PDF](sources.json) ghi SHA-256, số trang, số token và vị trí từng ghi chú. Từ khóa được kiểm tra lại bằng PDFium sau khi chuẩn hóa khoảng trắng, ngắt từ và dấu câu. Kiểm tra này không đánh giá tính mới hoặc sự chính xác của suy luận khoa học.
- [Crossref](Crossref.json) và [OpenAlex](OpenAlex.json) chứa phản hồi đã chuẩn hóa từ cùng truy vấn. Chỉ dùng làm bằng chứng kết nối và tìm metadata.
- [Bản ghi MCP](mcp.json) dùng client MCP trực tiếp qua HTTP. Kiểm tra từ chối nộp sớm, từ chối thao tác ngoài danh sách và lưu nháp đúng bước.
- [Kiểm tra LocalAI](localai.json) dùng LocalAI thật, máy chủ trả văn bản cố định ở đầu bên kia. Thời gian phản hồi trong tệp chỉ áp dụng cho phép thử truyền dữ liệu.
