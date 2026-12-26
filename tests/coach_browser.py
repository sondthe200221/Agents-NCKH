"""Run a first research conversation on an isolated project, then resume it."""

import json
import os
import sys
import tempfile

from browser_acceptance import root, start
from playwright.sync_api import expect, sync_playwright


def main():
    live = "--live" in sys.argv
    out = root / "docs/evidence/atlas-p0-2026-12-14" / sys.argv[1]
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
                snap("01-home")
                expect(button("explore")).to_be_visible()
                assert not project()["doc"]
                p.set_viewport_size({"width": 390, "height": 844})
                snap("02-mobile")
                if not live:
                    button("explore").press("Enter")
                    expect(loc(".thread .answer")).to_contain_text("Gần đây")
                    expect(loc(".path-option")).to_have_count(0)
                    send("Tôi gặp lỗi tìm kiếm bài báo")
                    expect(loc(".path-option")).to_have_count(2)
                    button("reject_all").click()
                    expect(loc(".path-option")).to_have_count(0)
                p.set_viewport_size({"width": 1366, "height": 768})
                send(
                    "Em có một tuần và 10 bản thu. Em muốn tìm hiểu vì sao máy chép sai tên riêng trong phòng ồn."
                )
                expect(loc(".path-option")).to_have_count(2, timeout=240000)
                d = project()
                assert (
                    bool(d["chat"][-1]["stats"]["model"]) == live
                    and not d["guide"]["answers"]
                )
                trace["advice"] = d["chat"][-1]
                snap("03-choices")
                button("reject_one").click()
                expect(loc(".path-option")).to_have_count(1)
                button("pick").click()
                expect(loc("#picked")).to_have_value(d["guide"]["options"][1]["title"])
                loc("#picked").fill("Mô tả lỗi chép tên riêng trong phòng ồn")
                loc("#route").select_option("observe")
                expect(loc("#available")).to_have_value("một tuần")
                expect(loc("#assets")).to_have_value("10 bản thu")
                loc("#available").fill("Một tuần")
                loc("#assets").fill("10 bản ghi")
                snap("04-review")
                button("choose").click()
                expect(loc("#journal")).to_be_visible()
                loc("#journal").fill("Trong bản ghi đầu, tên An bị chép thành Anh.")
                send("Em nên kiểm tra lại tên riêng bằng cách nào?")
                expect(loc(".thread .answer").last).to_be_visible(timeout=240000)
                expect(loc("#say")).to_have_value("", timeout=230000)
                expect(loc("#journal")).to_have_value(
                    "Trong bản ghi đầu, tên An bị chép thành Anh."
                )
                button("progress").click()
                expect(loc("#latest")).to_contain_text("tên An")
                button("budget").click()
                loc("#available").fill("15 phút")
                loc("#pace").select_option("short")
                button("saveBudget").click()
                expect(loc(".purpose")).to_contain_text("15 phút")
                button("pause").click()
                expect(button("resume")).to_be_visible()
                p.close()
                p = browser.new_page(viewport={"width": 390, "height": 844})
                p.on("pageerror", lambda err: trace["errors"].append(str(err)))
                loc = p.locator
                p.goto(url)
                expect(button("resume")).to_be_visible()
                snap("05-resume")
                button("resume").click()
                expect(loc("#journal")).to_be_editable()
                expect(loc("#latest")).to_contain_text("tên An")
                expect(loc(".purpose")).to_contain_text("15 phút")
                p.set_viewport_size({"width": 1366, "height": 768})
                snap("06-task")
                loc('nav [data-arg="notes"]').click()
                expect(loc("dialog")).to_contain_text("tên An")
                expect(loc("#close")).to_be_visible()
                snap("07-notes")
                loc("#close").click()
                button("paired").click()

                def csvfile(rows):
                    loc("#tableFile").set_input_files(
                        {
                            "name": "mau.csv",
                            "mimeType": "text/csv",
                            "buffer": ("ma,cu,moi\n" + rows).encode(),
                        }
                    )

                csvfile("A,3,2\nA,4,1")
                loc("#unit").fill("lỗi")
                button("compute").click()
                expect(loc("#toast")).to_contain_text("trùng")
                snap("08-invalid")
                csvfile("A,3,2\nB,4,1")
                button("compute").click()
                expect(loc("#measures")).to_contain_text("-2")
                expect(loc("#measures")).to_contain_text("Minh họa")
                snap("09-compare")
                button("report").click()
                loc("#finding").fill("Trong ghi chép đầu tiên, máy đã chép sai tên An.")
                loc("#limitation").fill("Một câu chưa đại diện cho các giọng nói.")
                loc("#next_step").fill("Nghe lại câu thứ hai trong phòng yên tĩnh.")
                button("synthesis").click()
                expect(button("continue_work")).to_be_visible()
                p.reload()
                expect(loc("#main")).to_contain_text("Nghe lại câu thứ hai")
                snap("10-report")
                p.set_viewport_size({"width": 390, "height": 844})
                snap("11-phone")
                report = p.request.get(url + "/export/report").text()
                assert (
                    "Nghe lại câu thứ hai" in report
                    and "CSV minh họa" in report
                    and "Chênh lệch trung bình" not in report
                )
                (out / "report.md").write_text(report, encoding="utf8")
                button("continue_work").click()
                expect(loc("#latest")).to_contain_text("tên An")
                expect(loc(".focus-card")).to_contain_text("Nghe lại câu thứ hai")
                snap("12-continue")
                assert project()["guide"]["summaries"][-1]["finding"] in report
                data = project()
                trace["work"] = data["guide"]["work"]
                trace["chat"] = data["chat"]
                exported = p.request.get(url + "/export/study").text()
                assert (
                    "tên An" in exported
                    and "15 phút" in exported
                    and "Text2SQL" not in exported
                )
                (out / "notes.md").write_text(exported, encoding="utf8")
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
