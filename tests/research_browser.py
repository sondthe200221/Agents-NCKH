"""Run a passage-to-question journey on an isolated project, then resume it."""

import json
import os
import sys
import tempfile

from browser_acceptance import root, start
from playwright.sync_api import expect, sync_playwright


def main():
    live = "--live" in sys.argv
    out = root / "docs/evidence/atlas-research-2026-12-14" / sys.argv[1]
    out.mkdir(parents=True, exist_ok=True)
    trace = {"passed": False, "errors": [], "widths": []}
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        os.environ["MENTOR_DATA"] = tmp
        import mentor

        if not live:
            mentor.URL = "http://127.0.0.1:1/v1"
        server, t, url = start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    channel="chrome",
                    headless=True,
                    args=["--disable-breakpad", "--disable-crash-reporter"],
                )
                p = browser.new_page(viewport={"width": 1366, "height": 768})
                p.on("pageerror", lambda err: trace["errors"].append(str(err)))
                loc = p.locator
                p.set_default_timeout(8000)

                def snap(name):
                    w = p.evaluate("document.documentElement.scrollWidth-innerWidth")
                    trace["widths"].append([name, p.viewport_size["width"], w])
                    p.screenshot(
                        path=out / (name + ".jpg"),
                        type="jpeg",
                        quality=92,
                        full_page=True,
                        animations="disabled",
                    )
                    assert w <= 0
                    print(name, flush=True)

                def project():
                    return p.request.get(url + "/api/project").json()

                def button(k):
                    return loc(f'[data-do="{k}"]:visible').first

                def send(q):
                    loc("#say").fill(q)
                    loc("#say").press("Enter")

                p.goto(url)
                expect(loc("#status")).to_contain_text(
                    "Thử kết nối" if live else "chưa kết nối"
                )
                button("starter").click()
                pdf = browser.new_page()
                pdf.set_content(
                    '<p style="font:16px Arial">Both systems were tested on the same ten recordings in a quiet room.</p><p>No noisy recordings were included.</p>'
                )
                pdf.pdf(path=out / "sample.pdf")
                pdf.close()
                loc("#pdf").set_input_files(out / "sample.pdf")
                button("upload").click()
                button("ownRead").click()
                expect(loc("#pageText .reading")).to_contain_text("Both systems")
                button("firstSentence").click()
                quote = loc("#quote").input_value()
                assert "quiet room" in quote
                loc("#comment").fill("Tác giả đạt 95% trong mọi môi trường.")
                loc("#relation").select_option("supports")
                button("explain").click()
                insight = loc("#insight .source-guide")
                expect(insight).to_contain_text("95%", timeout=240000)
                trace["explanation"] = insight.inner_text()
                snap("01-reading")
                button("ownCite").click()
                expect(loc(".inline-error").last).to_be_visible()
                assert not project()["guide"]["claims"]
                snap("02-blocked")
                comment = "Cùng bản thu chỉ được thử trong phòng yên tĩnh."
                limit = "Cần thử thêm trong môi trường ồn."
                loc("#comment").fill(comment)
                loc("#limit").fill(limit)
                loc("#relation").select_option("unclear")
                button("ownCite").click()
                expect(loc('dialog [data-do="fromNotes"]')).to_be_visible()
                snap("03-notes")
                loc('dialog [data-do="fromNotes"]').click()
                expect(loc(".path-option")).to_have_count(2, timeout=240000)
                trace["directions"] = project()["chat"][-1]
                expect(loc(".saved-sources")).to_have_count(1)
                assert all(
                    o["title"].endswith("?") for o in project()["guide"]["options"]
                )
                loc(".saved-sources summary").click()
                expect(loc(".saved-sources blockquote")).to_contain_text(quote)
                snap("04-directions")
                button("pick").click()
                loc("#picked").fill("Kiểm tra lỗi nhận dạng giọng nói khi có tiếng ồn")
                loc("#route").select_option("observe")
                loc("#available").fill("15 phút")
                expect(loc("#assets")).to_have_value("")
                loc("#assets").fill("10 bản ghi")
                button("choose").click()
                loc("#journal").fill("Tên An được chép thành Anh khi có tiếng ồn.")
                button("progress").click()
                expect(button("perspective")).to_be_visible()
                button("perspective").click()
                expect(loc("#say")).to_have_value("", timeout=240000)
                expect(loc(".thread .reply").last).to_contain_text(
                    "Phản biện", timeout=240000
                )
                expect(loc(".thread .answer").last).to_contain_text("nguyên nhân")
                snap("05-review")
                send("Lần trước em làm đến đâu rồi?")
                expect(loc(".thread .answer").last).to_contain_text("Tên An")
                expect(loc("#say")).to_have_value("")
                snap("05-recall")
                p.set_viewport_size({"width": 390, "height": 844})
                send(
                    "Độ chính xác tăng từ 80% lên 85% sau khi đổi dữ liệu và mô hình. Vì sao?"
                )
                expect(loc(".thread .answer").last).to_contain_text("5 điểm phần trăm")
                snap("06-mobile")
                p.reload()
                expect(loc(".thread .answer").last).to_contain_text("5 điểm phần trăm")
                trace["chat"] = project()["chat"]
                exported = p.request.get(url + "/export/study").text()
                (out / "notes.md").write_text(exported, encoding="utf8")
                assert all(
                    item in exported
                    for item in (quote, comment, limit, "Chưa đủ căn cứ")
                )
                assert "95%" not in exported and "Text2SQL" not in exported
                assert ("Cách hiểu gợi ý" if live else "Gợi ý tự đọc") in trace[
                    "explanation"
                ]
                assert bool(trace["directions"]["stats"]["model"]) == live
                assert not trace["errors"]
                trace["passed"] = True
                browser.close()
        finally:
            (out / "trace.json").write_text(
                json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf8"
            )
            server.should_exit = True
            t.join(5)


if __name__ == "__main__":
    main()
