"""Drive a real browser on a disposable instance. No network model requests."""

import json
import os
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
output = Path(os.environ.get("ATLAS_EVIDENCE", root / "docs/evidence"))
output.mkdir(exist_ok=True, parents=True)


def start():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config("app:app", host="127.0.0.1", port=port, log_level="error")
    )
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    for _ in range(400):
        if server.started:
            return server, t, f"http://127.0.0.1:{port}"
        time.sleep(0.1)
    raise RuntimeError("Startup timeout")


def drive():
    import mentor

    mentor.URL = "http://127.0.0.1:1/v1"
    server, t, url = start()
    errors = []
    observations = []
    with sync_playwright() as api:
        browser = api.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-crash-reporter", "--disable-breakpad"],
        )
        p = browser.new_page(viewport={"width": 1440, "height": 960})
        p.set_default_timeout(6000)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "response",
            lambda r: (
                errors.append(str(r.status) + " " + r.url)
                if r.status >= 400 and "favicon" not in r.url
                else None
            ),
        )

        def click(k):
            p.locator('[data-do="' + k + '"]:visible').first.click()

        def stage(n):
            expect(p.locator("nav .active")).to_have_attribute("data-arg", str(n))
            states = p.request.get(url + "/api/project").json()
            assert states["stage"] == n
            for w, h in [(390, 844), (1440, 960)]:
                p.set_viewport_size({"width": w, "height": h})
                overflow = p.evaluate("document.documentElement.scrollWidth-innerWidth")
                assert overflow <= 0, (n, w, overflow)
                if w > 400 or n in [0, 3, 7]:
                    p.screenshot(path=output / f"G{n}-{w}.png", full_page=True)
            observations.append(
                {
                    "stage": n,
                    "rev": states["rev"],
                    "title": p.locator("h1").inner_text(),
                    "cards": len(states["tasks"]),
                    "sources": len(states["evidence"]),
                }
            )
            print(observations[-1], flush=True)

        try:
            p.goto(url + "?classic=1")
            stage(0)
            click("approve")
            stage(1)
            p.locator("#measurable").check()
            click("approve")
            stage(2)
            click("approve")
            stage(3)
            comments = {
                "BIRD": "Bộ dữ liệu trải trên 37 lĩnh vực. Cần chọn DB có bằng chứng nghiệp vụ phù hợp.",
                "EvoSchema": "Mười kiểu biến đổi lược đồ giúp thiết kế R1. Cần kiểm tra thay đổi quy tắc riêng ở R2.",
                "XiYan-SQL": "Tách sinh và chọn SQL để có thể cố định tập ứng viên khi so sánh bộ lọc.",
            }
            for i in range(len(comments)):
                p.locator("[data-do=reader]").nth(i).click()
                p.locator("#comment").fill(comments[p.locator("#title").inner_text()])
                click("review")
                expect(p.locator("dialog")).not_to_be_visible()
            click("approve")
            stage(4)
            click("approve")
            stage(5)
            click("approve")
            stage(6)
            for i in range(10):
                expect(p.locator("article")).to_contain_text(f"Công việc {i + 1} / 10")
                if i == 2:
                    p.locator("#chat").click()
                    p.locator("#question").fill("Giải thích snapshot R0")
                    click("ask")
                    expect(p.locator(".answer")).to_contain_text(
                        "Chưa nhận được phản hồi LocalAI"
                    )
                    p.locator("#close").click()
                    server.should_exit = True
                    t.join(5)
                    assert not t.is_alive()
                    server, t, url = start()
                    p.goto(url + "?classic=1")
                    expect(p.locator("article")).to_contain_text("Công việc 3 / 10")
                p.locator("#note").fill(f"Diễn tập minh họa thẻ {i + 1}")
                click("task")
            click("fixture")
            click("approve")
            stage(7)
            expect(p.locator("tbody tr")).to_have_count(7)
            click("approve")
            stage(8)
            click("approve")
            expect(p.locator("article")).to_contain_text("Đã duyệt toàn bộ")
            r = p.request.get(url + "/export/report")
            assert (
                r.ok
                and "demo-v1" not in r.text()
                and "Chưa có kết luận thực nghiệm" in r.text()
            )
            (output / "outline.md").write_bytes(r.body())
            result = p.request.get(url + "/api/project").json()
            assert result["done"] and result["runs"][0]["origin"] == "illustrative"
            assert not errors, errors
            (output / "browser.json").write_text(
                json.dumps(
                    {
                        "browser": browser.version,
                        "steps": observations,
                        "viewports": [390, 1440],
                        "errors": errors,
                        "restart_task": 3,
                        "run": result["runs"][0],
                        "approved": result["done"],
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf8",
            )
        except Exception:
            p.screenshot(path=output / "failure.png", full_page=True)
            print(errors, p.locator("body").inner_text()[-650:])
            raise
        finally:
            browser.close()
            server.should_exit = True
            t.join(5)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=root.parent) as data:
        os.environ["MENTOR_DATA"] = data
        drive()
