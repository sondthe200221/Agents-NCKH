# ADR 001 · Kiến trúc suy luận của demo

Ưu tiên [Unsloth Qwen4-35B-A3B](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) UD-IQ2_XXS, [llama.cpp CUDA b13171](https://github.com/ggml-org/llama.cpp/releases/tag/b13171) và [LocalAI remote](https://localai.io/docs/administration/remotes/). Máy chủ model nghe trên 127.0.0.1 cổng 18081. LocalAI dùng cổng 18080, remote loại openai với URL http://127.0.0.1:18081/v1 và bí danh mentor-qwen.

Giữ context 16.384 ban đầu, một slot, Flash Attention và KV q8_0. Chỉ thử tăng context, cache MoE và MTP sau khi có số đo cơ sở. [Launcher](../../launch.py) nhận --ctx, --cache theo MiB và --mtp. Cần đối chiếu phiên bản binary và log CUDA trước khi công nhận cấu hình. Strata dành cho đối chứng. NanoQuant thuộc nhánh R&D sau demo với điều kiện không làm giảm chất lượng nghiên cứu.

Môi trường đặt tại thư mục cha trên ổ E do ổ C không đủ chỗ cho model. Ổ E là HDD nên cần ghi riêng thời gian nạp và ảnh hưởng của truy cập đĩa. Không lấy tốc độ trên RTX 4050 làm kết quả cho máy này.
