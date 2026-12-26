"""Actual LocalAI executable with a deterministic loopback upstream, no LLM."""

import http.server
import json
import sys
import tempfile
import threading
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import launch
import mentor
from integrations import loopback


class Upstream(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(
            json.dumps(
                {
                    "object": "list",
                    "data": [
                        {
                            "id": mentor.MODEL,
                            "object": "model",
                            "owned_by": "fixture",
                            "created": 1,
                        }
                    ],
                }
            ).encode()
        )

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert data["model"] == mentor.MODEL and data["stream"]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for s in ["Xin chào ", "Atlas"]:
            d = {
                "id": "chatcmpl-1",
                "created": 1,
                "model": mentor.MODEL,
                "object": "chat.completion.chunk",
                "choices": [
                    {
                        "index": 0,
                        "delta": {"role": "assistant", "content": s},
                        "finish_reason": None,
                    }
                ],
            }
            self.wfile.write(("data: " + json.dumps(d) + "\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


def test():
    with tempfile.TemporaryDirectory(dir=launch.R) as tmp:
        root = Path(tmp)
        upstream = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
        threading.Thread(target=upstream.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:18789"
        mentor.URL = base + "/v1"
        args = launch.localai_args(
            launch.R / "local-ai-v5.2.0-windows-amd64.exe", root, 18789
        )
        bridge, options = loopback.start(upstream.server_port, mentor.MODEL)
        la = launch.spawn(
            args + options + ["--log-level=debug"], root, "proxy-test.log"
        )
        try:
            with httpx.Client(trust_env=False, timeout=15) as c:
                launch.wait_url(c, base + "/readyz", la, 40)
                payload = {
                    "kind": "openai",
                    "name": "Atlas",
                    "url": f"http://127.0.0.1:{upstream.server_port}/v1",
                    "models": [{"id": mentor.MODEL}],
                }
                r = c.post(base + "/api/remotes", json=payload)
                print(r.status_code, r.text[:430], flush=True)
                r.raise_for_status()
                print(c.get(mentor.URL + "/models").text[:300])
                assert mentor.ready()
                answer, stats = mentor.generate("coach_task", {"question": "test"})
                assert answer == "Xin chào Atlas", answer
                result = {
                    "LocalAI": "5.2.0",
                    "upstream": "fixture, no AI inference",
                    "remote": r.status_code,
                    "stream_received": answer,
                    "stats": stats,
                }
                (ROOT / "docs/evidence/localai.json").write_text(
                    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
                )
                print(result)
        finally:
            launch.stop()
            la.wait(timeout=8)
            bridge.stop(0).wait()
            upstream.shutdown()
            upstream.server_close()


if __name__ == "__main__":
    test()
