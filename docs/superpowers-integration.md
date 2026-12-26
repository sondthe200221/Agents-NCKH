# Ba skill lập trình cho Atlas

Chỉ dùng cho agent xây ứng dụng. Sổ tay [agent-playbook.md](agent-playbook.md) vẫn là chuẩn; [AGENTS.md](../AGENTS.md#skill-hỗ-trợ-agent-lập-trình) chỉ dẫn khi chọn từng skill. Không thay đổi skill nghiên cứu hoặc runtime của Atlas.

## Nguồn và phạm vi cài

- Nguồn: [obra/superpowers](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195), v7.1.0, commit `522986dabe61efd8bee711a6ffe30df679cf6195`, ngày commit 12/12/2026 UTC; tích hợp ngày 13/12/2026 theo giờ Việt Nam.
- Giấy phép: MIT, Copyright (c) 2025 Jesse Vincent. Giữ nguyên [LICENSE.superpowers](../.agents/skills/LICENSE.superpowers), áp dụng cho ba thư mục skill và tài liệu kèm theo.
- Vị trí: `research-mentor-demo/.agents/skills/<tên-skill>/SKILL.md`. [Tài liệu Codex về skill cục bộ](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) mô tả quét từ CWD lên root repo; không quét xuống repo con khi CWD ở thư mục cha.
- Dùng trình `skill-installer` đi kèm Codex với `--repo obra/superpowers --ref 522986dabe61efd8bee711a6ffe30df679cf6195 --path skills/systematic-debugging skills/verification-before-completion skills/test-driven-development --dest "E:\SonDo\Agent NCKH\research-mentor-demo\.agents\skills" --method download`. Trình cài chỉ sao chép ba thư mục chọn; không ghi đè thư mục skill đã tồn tại. Không chạy lại trực tiếp trên bản đã tích hợp vì có điều chỉnh cục bộ.
- Không cài skill khác, plugin, hook, bootstrap, symlink hoặc cấu hình toàn cục. Không tạo phụ thuộc vào toàn bộ Superpowers.

## Tài liệu đã đọc trước cài

| Skill | Tệp nguồn và phụ thuộc cùng thư mục |
| --- | --- |
| [systematic-debugging](../.agents/skills/systematic-debugging/SKILL.md) | [root-cause-tracing.md](../.agents/skills/systematic-debugging/root-cause-tracing.md), [defense-in-depth.md](../.agents/skills/systematic-debugging/defense-in-depth.md), [condition-based-waiting.md](../.agents/skills/systematic-debugging/condition-based-waiting.md), [condition-based-waiting-example.ts](../.agents/skills/systematic-debugging/condition-based-waiting-example.ts), [find-polluter.sh](../.agents/skills/systematic-debugging/find-polluter.sh) |
| [verification-before-completion](../.agents/skills/verification-before-completion/SKILL.md) | Không có tệp phụ trợ trong thư mục nguồn |
| [test-driven-development](../.agents/skills/test-driven-development/SKILL.md) | [writing-good-tests.md](../.agents/skills/test-driven-development/writing-good-tests.md) |

Đã đọc cả LICENSE và metadata phiên bản của nguồn. [Bảng hash trước điều chỉnh](evidence/superpowers-source-2026-12-13.json) lưu SHA-256 và Git blob SHA-1 của cả chín tệp tải về để đối chiếu commit. Đây là bản tích hợp có điều chỉnh, không phải bản nguồn nguyên vẹn.

## Điều chỉnh cục bộ

1. Thêm ghi chú phạm vi và liên kết đến sổ tay/tài liệu này ở đầu cả ba `SKILL.md`. Giữ mô tả chọn skill và cơ chế chọn tự động mặc định; không cần `agents/openai.yaml` để khám phá skill.
2. Đổi hai tên `superpowers:...` trong systematic-debugging sang liên kết tương đối tới hai skill đã cài. Đổi các tên tệp phụ trợ trong văn bản thành link cục bộ để dễ kiểm chứng.
3. TDD giữ chu trình RED → GREEN → REFACTOR và kiểm tra cả bộ test khi đổi mã ứng dụng. Thay yêu cầu xóa mã bằng bảo toàn mã có sẵn, chỉ điều chỉnh phần công việc thuộc nhiệm vụ. Làm rõ ngoại lệ tài liệu/cấu hình/thử nghiệm theo cổng phê duyệt của sổ tay; bỏ nghĩa tự động xin duyệt lại mọi ngoại lệ nhỏ. Checklist tập trung hành vi thay vì ép một test cho mọi hàm.
4. `writing-good-tests.md` đổi tham chiếu `superpowers:writing-skills` sang phần eval trong sổ tay và ghi rõ chưa đánh giá hành vi agent. Không cài skill thứ tư.
5. Ghi chú môi trường ở tài liệu tracing/waiting: `find-polluter.sh` dùng Bash, find và npm, che lỗi test bằng `|| true`; kết quả của nó không chứng minh test đạt. Ví dụ TypeScript nhập `~/threads/...` của dự án nguồn, không có trong Atlas. Hai tệp `.sh` và `.ts` được giữ nguyên như mẫu tham khảo; không chạy hoặc thêm dependency để chạy chúng.
6. Các con số test/tốc độ và ví dụ lịch sử trong nguồn thuộc tác giả, không phải bằng chứng Atlas. Không suy ra giấy phép, quyền xóa dữ liệu, quyền tạo subagent hoặc quyền commit từ ví dụ.

## Kiểm chứng và giới hạn

Xem [nhật ký chính](verification.md) và [kết quả kiểm tra cấu trúc](evidence/superpowers-check-2026-12-13.json). Việc kiểm tra frontmatter, số lượng skill, hash và đường dẫn chứng minh gói được đặt đúng chỗ; không chứng minh chất lượng quyết định của agent trên mọi nhiệm vụ. Chưa chạy eval hành vi/pressure test hoặc xác nhận giao diện chọn skill trong một phiên Codex mới. Khi mở lượt tiếp theo trong repo, có thể gọi `$systematic-debugging`, `$verification-before-completion` hoặc `$test-driven-development`; nếu chưa xuất hiện, khởi động lại Codex trong repo.
