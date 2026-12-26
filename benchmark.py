"""Optional P0 measurement after explicit launch. Only public prompts."""

import json
import subprocess
import threading
import time

import httpx
import psutil

from launch import R
from mentor import MODEL

prompts = [
    "Giải thích bằng tiếng Việt vì sao kết quả SQL khớp một snapshot có thể sai quy tắc nghiệp vụ.",
    "Đề xuất một phản ví dụ cho quy tắc hoàn tiền khi tính doanh thu.",
    "Giải thích sự khác nhau giữa UNKNOWN và STALE trong bộ nhớ theo phiên bản.",
    "Nêu một cách phát hiện rò rỉ train vào dev khi có nhiều revision.",
    "Thiết kế đối chứng để kiểm tra riêng tác dụng của bộ lọc lịch sử.",
]


def sample(done, values):
    while not done.wait(0.5):
        v = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            text=True,
        ).splitlines()[0]
        values.append((int(v), psutil.virtual_memory().used))


def measure(port, q):
    done = threading.Event()
    values = []
    thread = threading.Thread(target=sample, args=(done, values))
    thread.start()
    try:
        start = time.monotonic()
        payload = {
            "model": MODEL,
            "messages": [{"role": "user", "content": q}],
            "temperature": 0,
            "max_tokens": 256,
            "chat_template_kwargs": {"enable_thinking": False},
            "cache_prompt": False,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        answer = ""
        info = {}
        with (
            httpx.Client(trust_env=False, timeout=300) as c,
            c.stream(
                "POST", f"http://127.0.0.1:{port}/v1/chat/completions", json=payload
            ) as r,
        ):
            r.raise_for_status()
            for line in r.iter_lines():
                if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                    continue
                d = json.loads(line[5:])
                for key in ["usage", "timings", "model"]:
                    if d.get(key):
                        info[key] = d[key]
                for row in d.get("choices", []):
                    delta = row.get("delta") or {}
                    if delta.get("content"):
                        info.setdefault("ttft_s", time.monotonic() - start)
                        answer += delta["content"]
        return dict(
            **info,
            prompt=q,
            answer=answer,
            port=port,
            elapsed=time.monotonic() - start,
            peak_vram_mib=max((a for a, b in values), default=None),
            peak_system_ram_bytes=max((b for a, b in values), default=None),
            args=json.loads((R / "flags.json").read_text()),
        )
    finally:
        done.set()
        thread.join()


if __name__ == "__main__":
    with (R / "benchmark.jsonl").open("a", encoding="utf8") as f:
        for q in prompts:
            for p in [18081, 18080]:
                print(json.dumps(measure(p, q), ensure_ascii=False), file=f, flush=True)
