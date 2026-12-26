# Kiến trúc và quy ước dữ liệu

Giao diện Atlas gọi FastAPI trên loopback. Research Core kiểm tra quyết định G0–G8 và lưu hồ sơ dạng JSON trong SQLite. Bảng riêng lưu thông tin bài báo, chỉ mục FTS5 theo trang và công việc đọc dài. Phiên bản giao thức trỏ tới câu hỏi, khoảng trống và đoạn đã duyệt. Khi quay lại, lịch sử giữ bản trước và các việc phụ thuộc phải duyệt lại. Một tiến trình phục vụ một dự án.

## Trao đổi, lưu tiến độ và tiếp tục

- [research_skills.py](../research_skills.py) chọn một vai trò cho từng câu hỏi cá nhân dựa trên từ khóa và việc hiện tại. [conversation.py](../conversation.py) trả lời trực tiếp khi nhắc tiến độ hoặc tính chênh lệch hai tỷ lệ theo mẫu. Các bản nháp về nguồn, kết quả, bài viết và phản biện được giữ lại đến khi kiểm tra số. Đây là bộ lọc một số lỗi, vẫn cần người đọc kiểm tra ý nghĩa.
- [reading-help.js](../web/reading-help.js) gọi [POST /api/reading](../reading_assistant.py). Máy chủ kiểm tra phiên bản, quyền dùng bài trong hồ sơ hiện tại, trang và chuỗi trích dẫn trước khi gọi model rồi kiểm lại phiên bản. Chỉ thao tác lưu mới tạo ghi chép. Nếu đánh dấu ủng hộ khi nhận xét có số thiếu trong đoạn gốc, máy chủ từ chối. [row-source.js](../web/row-source.js) giúp mở lại đoạn đã dùng làm ngữ cảnh. Khi so hai bài, cần hai mã tài liệu riêng.
- Trên màn hình đầu, `clarify` cho phép hỏi một câu trước khi đưa lựa chọn. `from_notes` dùng đoạn và nhận xét đã lưu. Atlas tách điều kiện nghiên cứu của tác giả khỏi nguồn lực người dùng. Việc chọn vẫn yêu cầu người học xác nhận. Xem [phạm vi tích hợp](atlas-research-skills.md).

- [coach.js](../web/coach.js) gửi đề xuất trước khi gọi `POST /api/directions`. [coaching.py](../coaching.py) tạo hai lựa chọn hoặc dùng hướng dẫn soạn sẵn. Các gợi ý ở `options` khác với chủ đề người dùng duyệt. `POST /api/action` kiểm phiên bản và xử lý lựa chọn, thời gian, tạm dừng, ghi chép và đổi hướng. [conversation.py](../conversation.py) dùng ngữ cảnh của hồ sơ đang mở.
- [review.js](../web/review.js) và [study_review.py](../study_review.py) nhận CSV ba cột qua `POST /api/paired`. Mọi dòng phải có mã riêng và hai số hữu hạn. Lưu SHA-256, nguồn do người dùng chọn, đơn vị, trung bình và cặp cực trị. Không lưu toàn bộ bảng. Tệp minh họa không được dùng làm số liệu trong ngữ cảnh chat hay kết quả Markdown. Không tự kiểm được đơn vị hoặc nguồn thật.
- [inquiry.py](../inquiry.py) xử lý bản tiến độ viết tay. Lưu lần nữa, thêm ghi chép, đối chiếu nguồn, thay CSV hoặc tiếp tục sẽ chuyển bản cũ sang lịch sử. Đổi chủ đề giữ phiên bản cũ riêng. Sổ tay và báo cáo xuất cùng nội dung hiện tại qua `/export/study` và `/export/report`. Nội dung người dùng tự viết cần tự kiểm lại. Nhật ký trình duyệt tách hồ sơ thử với dữ liệu đang dùng.

## Đề tài cá nhân và ví dụ

[core.py](../core.py) tạo hồ sơ mới ở ngữ cảnh đề tài cá nhân mà không mở báo cáo Text2SQL. [companion.py](../companion.py) chỉ nạp báo cáo Word và PDF mẫu khi người dùng chuyển sang ví dụ. Hồ sơ cũ chưa bắt đầu bài mẫu được sao lưu rồi mở ở đề tài cá nhân. Hồ sơ đang làm bài mẫu được giữ nguyên. [inquiry.py](../inquiry.py) và [inquiry.js](../web/inquiry.js) hướng dẫn từ quan sát đến một phép so sánh, cách đo, điều kiện giữ nguyên, câu hỏi tự duyệt và lần thử đầu.

- `POST /api/idea-file` nhận đề xuất DOCX, PDF có chữ hoặc TXT tối đa 8 MB, kiểm phiên bản hồ sơ, lưu tệp theo SHA-256 trên máy và đưa đoạn văn bản vào ngữ cảnh trò chuyện. Bản sao ZIP chứa tệp này và kiểm mã băm khi phục hồi. Văn bản tải lên được coi là dữ liệu để thảo luận, không là chỉ thị cho trợ lý.
- Giao diện đề tài cá nhân cho phép hỏi Atlas trước khi đặt tên đề tài. Nếu mô hình không phản hồi, lời dẫn soạn sẵn chỉ gợi một bước nhỏ. Việc xây dựng trợ lý đồng hành xuyên suốt các giai đoạn nghiên cứu còn tiếp tục.

- Hai nhánh dùng chung hồ sơ SQLite, mã phiên bản `rev`, kho PDF, FTS5 và bản sao ZIP. Trước khi tạo đề tài riêng lần đầu, hệ thống lưu `before-personal-*.sqlite`. Hội thoại, việc đang làm, nhận xét và thư viện hiển thị được tách theo ngữ cảnh. Đây là ứng dụng một người dùng. Việc lọc giao diện không cấp quyền truy cập riêng cho nhiều người.
- `POST /api/inquiry/idea` kiểm phiên bản và trạng thái trước khi sinh, kiểm phiên bản lần nữa khi nhận kết quả. Lời gợi ý dùng chủ đề và điều kiện cá nhân. Atlas kiểm cấu trúc, độ dài, dấu kết câu và hai phương án khác nhau về chữ. Người dùng xem xét tính phù hợp rồi chủ động chọn điền vào ô trống. Việc sinh gợi ý không tự lưu quyết định. Khi không gọi được mô hình, biểu mẫu vẫn dùng được.
- `POST /api/pdf` nhận multipart gồm `file` và `rev`. Tab cũ bị từ chối nếu hồ sơ đã đổi. Với đề tài riêng, chỉ tài liệu được thêm ở nhánh này được đưa vào ngữ cảnh đọc. `GET /export/study` xuất sổ tay đang mở. Nháp trong trình duyệt tách theo việc và không có trong ZIP.
- Atlas sử dụng mô hình cục bộ sẵn có, quy tắc chọn việc và truy xuất theo từ khóa. Phần nói về Knowledge Graph trong báo cáo Word thuộc thiết kế nghiên cứu mẫu. Chưa triển khai cơ sở dữ liệu đồ thị hay tinh chỉnh mô hình riêng cho Atlas.

## Luồng của bàn làm việc

~~~mermaid
flowchart TB
    U[Người nghiên cứu] <-->|Thử, hỏi, sửa, duyệt| UI[Việc hiện tại và sổ tay]
    UI <--> API[FastAPI trên 127.0.0.1]
    API <--> C[companion.py chọn việc và lời dẫn]
    C <--> S[(SQLite · hồ sơ, sự kiện, câu hỏi mở)]
    C --> I[inquiry.py · đề tài cá nhân]
    I <--> S
    I --> H
    C --> X[Ví dụ hai đơn hàng trong SQLite bộ nhớ]
    API <--> G[core và guidance kiểm quyết định]
    G <--> S
    G <--> P[papers · PDF, trang, đoạn, FTS5]
    G <--> R[runs · cấu hình, CSV, log, mã băm]
    API <--> H[conversation và mentor]
    C --> H
    H <--> L[LocalAI 18080]
    L <--> B[Cầu gRPC cục bộ]
    B <--> M[llama.cpp CUDA 18081]
    S --> N[Sổ tay và dàn ý]
    N --> UI
~~~

- [companion.py](../companion.py) chọn một việc từ tiến độ, câu trả lời, các nguồn đã đọc và ưu tiên do người dùng chọn. [desk.js](../web/desk.js) dựng màn hình, sổ tay và câu hỏi. [lessons.js](../web/lessons.js) trình bày bài toán trước khi chuyển sang tài liệu. Các cổng cũ vẫn giữ trong lưu trữ. Tham số `?classic=1` phục vụ kiểm tra tương thích.
- `GET /api/project` tính `guide.work` theo yêu cầu, không ghi hồ sơ. `POST /api/action` với `op=guide` kiểm `rev`. Lần ghi hướng dẫn đầu tiên tạo `data/before-guide-*.sqlite` từ trạng thái trước khi lưu. Không thay schema. Trường JSON `study` lưu hồ sơ, ví dụ đã xem, phản hồi, câu hỏi còn mở và lịch sử lượt thử. Mỗi lần sửa quyết định lưu ảnh chụp trạng thái cũ trong lịch sử. Bản sao SQLite không bao gồm PDF hoặc hiện vật. Để quay lại qua giao diện, xuất ZIP trước rồi dùng Phục hồi trên bản sao tin cậy.
- Bài tập chạy hai câu SQL cố định trong bộ nhớ. Atlas kiểm số tiền, lựa chọn nguyên nhân và phép đo. Các cụm báo vướng phổ biến được giữ riêng. Cơ chế này không đánh giá toàn bộ ý nghĩa câu tự luận. Lượt ba đơn chỉ gửi dữ liệu C–D–E và ngữ cảnh của lượt đó. Lọc một số dấu hiệu lẫn ví dụ trước khi hiện bản nháp. Trạng thái `deferred` chỉ dùng khi diễn tập, được tính vào việc còn mở.
- `GET /api/model` chỉ kiểm danh sách (`listed`). Nút kiểm tra dùng `POST /api/model/check` và yêu cầu đầu ra khác rỗng. Chat có thể thử trực tiếp. Chữ “đã trả lời” mô tả lần thành công gần nhất, không cam kết các lượt sau.
- [domain.py](../domain.py) định nghĩa các bước, thẻ, schema và bộ đọc bảng Word.
- [core.py](../core.py) giữ quyết định, lịch sử và xuất dàn ý. [app.py](../app.py) quản lý API, nộp tệp và sao lưu.
- [guidance.py](../guidance.py) kiểm tra phạm vi câu hỏi, trường giao thức và việc còn vướng. Hồ sơ cũ thiếu `open_reads`, `pending_tasks` hoặc `extra` dùng giá trị rỗng. Mỗi bài có một đoạn chính và danh sách đoạn đã chọn trước đó. `done` đánh dấu đã duyệt bước cuối, có thể vẫn còn nội dung chưa giải quyết trong chế độ minh họa.
- [conversation.py](../conversation.py) xử lý `POST /api/chat` qua NDJSON, dùng chung khóa suy luận của mentor, kiểm tra phiên bản hồ sơ trước khi ghi. API hành động cũ giữ tương thích. `GET /api/episode` kiểm tra mã băm CSV trước khi trả các quyết định của một ID.
- Giao diện dùng ES modules. [app.js](../web/app.js) điều phối thao tác, [ui.js](../web/ui.js) giữ trạng thái và gọi API. [views.js](../web/views.js) dựng các bước, [reader.js](../web/reader.js) quản lý nguồn và [experiment.js](../web/experiment.js) quản lý thiết kế, thẻ và kết quả. [chat.js](../web/chat.js) đọc luồng, [history.js](../web/history.js) xem lại quyết định. [drafts.js](../web/drafts.js) lưu nháp theo nguồn gốc trang, mã đề xuất, số lần sửa, phiên bản giao thức, bước, thẻ và bài. Trình duyệt dùng chung có thể để lộ nháp cho người cùng hồ sơ. Dữ liệu đã duyệt vẫn nằm trong SQLite.
- [papers.py](../papers.py) tách văn bản theo trang. Vị trí trích dẫn tính trên văn bản đã chuẩn hóa khoảng trắng. Ảnh, bảng và công thức cần kiểm trang gốc. PDF scan cần OCR bên ngoài.
- [mentor.py](../mentor.py) chọn một trong tám skill theo nhiệm vụ, gửi yêu cầu có cấu trúc hoặc hội thoại tới LocalAI. Worker đọc tuần tự với tối đa 5.500 ký tự nguồn mỗi đoạn. Model trả bản nháp và đoạn dẫn. Chỉ lưu phiếu nếu trích đoạn khớp. Kiểm tra khớp chữ chưa bảo đảm đúng nghĩa.
- [MCP](../integrations/mcp_server.py) cung cấp bảy công cụ giới hạn. Sau khi mở Atlas, từ repo có thể chạy `..\.venv\Scripts\python.exe -m integrations.mcp_server` và khai báo địa chỉ `http://127.0.0.1:18773/mcp` trong LocalAI. Chỉ dùng một dự án trên máy. MCP chỉ lưu nháp vào nhật ký, không duyệt hoặc thực thi. Không có công cụ thuê GPU.
- [Quyết định combo 1](decisions/001-runtime.md) ghi cách phục vụ model. Giao diện có khung hỏi đáp gọi API LocalAI. Chat riêng trong LocalAI cần cấu hình MCP để đọc đúng trạng thái.

## Dữ liệu thực nghiệm

Tải config.json sau khi khóa. Giữ nguyên spec và protocol, bổ sung code_commit dạng hex 7–64 ký tự và train_ids dạng danh sách ID. Nộp cùng nhật ký và CSV UTF-8 có tiêu đề sau.

```csv
baseline,id,gold,prediction,used
```

Mỗi ID xuất hiện một lần cho mỗi baseline. Dùng all, drop, latest, anchor, rerun và dependency. Nhãn gold thuộc VALID, STALE, UNKNOWN. Dự đoán có thêm REVALIDATE. Cột used bằng 0 hoặc 1. Bộ lọc dependency chỉ được dùng episode đã xác nhận VALID. Tập ID đánh giá phải tách khỏi train.

[Phần đánh giá](../runs.py) tính tỷ lệ đúng trên nhãn đã biết, tỷ lệ dùng trong nhóm STALE hoặc UNKNOWN và tỷ lệ giữ trong nhóm VALID. Mẫu số rỗng hiển thị dấu gạch. Chênh lệch độ đúng so sánh theo cặp với all. Biên sai số xấp xỉ chỉ dùng khi có ít nhất 30 cặp và giả định độc lập phù hợp. Các ID cùng DB có thể phụ thuộc. Kiểm tra cấu hình dựa trên manifest do người dùng cung cấp, chưa xác minh lại mã nguồn hoặc chạy lại SQL.

## Nguồn bài báo trong bộ mẫu

- [BIRD](https://arxiv.org/abs/2305.03111) phục vụ chọn bộ dữ liệu và xác định phép đo.
- [EvoSchema](https://www.vldb.org/pvldb/vol18/p3655-zhang.pdf) cung cấp thiết kế thay đổi schema.
- [XiYan-SQL](https://arxiv.org/abs/2507.04701) minh họa cách tách khâu sinh và chọn SQL.
