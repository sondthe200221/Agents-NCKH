"""Reproduce the novice path in Chrome. Use a fresh local profile and evidence directory."""

import hashlib
import json
import os
import tempfile
from pathlib import Path

from browser_acceptance import root, start
from playwright.sync_api import expect, sync_playwright


def walkthrough(p, url, out):
    loc = p.locator
    p.set_default_timeout(15000)
    res = {
        "errors": [],
        "screens": [],
        "stages": [],
        "chrome": p.context.browser.version,
    }
    p.on("pageerror", lambda e: res["errors"].append(str(e)))

    def snap(name, full=False):
        p.screenshot(
            path=out / (name + ".jpg"),
            type="jpeg",
            quality=91,
            full_page=full,
            animations="disabled",
        )
        res["screens"].append(name)
        print(name, flush=True)

    def mobile(yes=True):
        p.set_viewport_size(
            {"width": 390, "height": 844} if yes else {"width": 1366, "height": 768}
        )

    def click(op):
        p.locator("[data-do=" + op + "]:visible").first.click()

    def stage(i):
        expect(p.locator("nav .active")).to_have_attribute(
            "data-arg", str(i), timeout=20000
        )
        res["stages"].append(
            [
                i,
                txt("h1"),
                p.evaluate("document.documentElement.scrollWidth-innerWidth"),
            ]
        )

    def go(i):
        click("approve")
        stage(i)

    def fail(op, key):
        with p.expect_response(lambda r: r.request.method == "POST") as got:
            click(op)
        expect(loc("#toast")).to_be_visible()
        res[key] = [got.value.status, txt("#toast")]
        print(key, res[key], flush=True)
        snap(key)

    def txt(s):
        return loc(s).inner_text()

    def fill(s, v):
        loc(s).fill(v)

    def task(i):
        expect(loc("article")).to_contain_text("Công việc " + str(i) + " / 10")

    p.goto(url + "?classic=1")
    stage(0)
    expect(loc("#status")).to_contain_text("chưa kết nối", timeout=20000)
    fill("#profile", "Em mới học SELECT, có 2 tuần và chỉ dùng SQLite trên máy.")
    snap("01-start", True)
    go(1)
    fill("#hypothesis", "Bản nháp chưa xác nhận về đơn hoàn tiền.")
    p.reload()
    stage(1)
    res["restored"] = loc("#hypothesis").input_value()
    assert res["restored"] == "Bản nháp chưa xác nhận về đơn hoàn tiền.", res[
        "restored"
    ]

    snap("02-draft", True)
    click("custom")
    fill("#rq", "Lọc theo quy tắc có giảm dùng sai không?")
    click("rq")
    assert loc("#hypothesis").input_value() == res["restored"]
    click("custom")
    assert loc("#rq").input_value().startswith("Lọc theo")
    click("rq")
    loc("article summary").nth(3).click()
    expect(loc("article details").nth(3)).to_contain_text("Chưa có bộ đánh giá")
    snap("03-rq", True)
    loc("#measurable").check()
    go(2)
    go(3)
    for i in range(3):
        loc("[data-do=reader]").nth(i).click()
        if txt("#title") == "BIRD":
            fill("#page", "1")
            click("page")
            expect(loc(".reading")).to_be_visible()
            snap("04-one")
            loc("dialog summary").nth(4).click()
            loc("dialog details").nth(4).locator("[data-do=pick]").click()
            expect(loc("#pageText h3")).to_contain_text("tr. 6")
            expect(loc(".reading mark")).to_be_visible()
            res["page"] = [
                loc("#page").input_value(),
                txt("#pageText h3"),
                txt("mark") == loc("#quote").input_value(),
            ]
            assert res["page"][0] == "6" and res["page"][2]
            snap("05-six")
            # Dispatch all three picks in one task before any network response can arrive.
            with p.expect_response(lambda response: response.url.endswith("/6")):
                loc("dialog details [data-do=pick]").evaluate_all(
                    "buttons=>[0,4,2].forEach(i=>buttons[i].click())"
                )
            expect(loc("#pageText h3")).to_contain_text("tr. 4")
            expect(loc(".reading mark")).to_be_visible()
            assert txt("mark") == loc(
                "#quote"
            ).input_value() and "Full schema names" in txt("mark")
            res["rapid_pick"] = txt("#pageText h3")
            snap("05-fast")
        fill("#comment", "Em chưa hiểu bài này.")
        click("openRead")
        expect(loc("#readingHelp .hint")).to_be_visible()
        if i == 0:
            snap("06-open")
            click("review")
            expect(loc(".inline-error")).to_contain_text("nhận xét")
        loc("#close").click()
    assert res["page"][0] == "6"
    go(4)
    snap("07-matrix", True)
    go(5)
    fill("#pool", "sai")
    click("approve")
    expect(loc("#pool + .inline-error")).to_contain_text("64")
    assert loc("#pool").evaluate("el=>document.activeElement===el")
    snap("08-hash")
    datafile = b'{"question_id":"q1","candidate_id":"c1","sql":"SELECT SUM(total) FROM orders"}'
    loc("#poolFile").set_input_files(
        {"name": "pool.jsonl", "mimeType": "application/json", "buffer": datafile}
    )
    res["sha256"] = hashlib.sha256(datafile).hexdigest()
    expect(loc("#pool")).to_have_value(res["sha256"])
    snap("09-calculated")
    loc("#mode").select_option("user_upload")
    fail("approve", "10-blocked")
    loc("#mode").select_option("illustrative")
    go(6)
    for i in range(1, 11):
        task(i)
        fill("#note", "Em chưa làm được.")
        if i == 3:
            p.reload()
            task(3)
            expect(loc("#note")).to_have_value("Em chưa làm được.")
            mobile()
            snap("11-mobile", True)
            mobile(False)
            loc("#chat").click()
            fill("#question", "Snapshot R0 là gì?")
            click("ask")
            expect(loc(".answer")).to_contain_text("bản sao")
            snap("12-offline")
            loc("#close").click()
        click("stuck")
        expect(loc("#help .notice")).to_be_visible()
        task(i)
        if i == 1:
            snap("13-stuck", True)
            click("task")
            expect(loc(".inline-error")).to_contain_text("đầu ra")
        click("preview")
    click("fixture")
    loc("table").wait_for()
    go(7)
    snap("14-results", True)
    fill("#caseId", "demo2")
    loc("[data-do=episode]").last.click()
    expect(loc("#panel .card")).to_have_count(6)
    snap("15-case")
    loc("#close").click()
    go(8)
    click("approve")
    expect(loc("article")).to_contain_text("Đã xem hết lộ trình")
    snap("16-finish", True)

    def state():
        return p.request.get(url + "/api/project").json()

    end = state()
    res["summary"] = [
        len(end["open_reads"]),
        len(end["evidence"]),
        len(end["pending_tasks"]),
        end["done"],
    ]
    assert res["summary"] == [3, 0, 10, True]
    loc('nav [data-arg="6"]').click()
    loc("#panel summary").nth(2).click()
    expect(loc("#panel")).to_contain_text("Em chưa làm được.")
    snap("17-look")
    loc("#close").click()
    assert end == state()
    res["preview_unchanged"] = True
    with p.expect_download() as d:
        loc('article a[href="/export/report"]').click()
    d.value.save_as(out / "after-outline.md")
    report = (out / "after-outline.md").read_text(encoding="utf8")
    assert (
        "Em chưa" not in report.split("## Câu hỏi còn mở")[0]
        and report.count("Em chưa làm được.") == 10
    )
    assert not res["errors"]

    res["finished"] = True
    (out / "after.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main():
    out = (
        Path(os.environ["ATLAS_EVIDENCE"])
        if "ATLAS_EVIDENCE" in os.environ
        else Path(tempfile.mkdtemp(prefix="guided-", dir=root / "docs/evidence"))
    )
    out.mkdir(parents=True, exist_ok=True)
    print(out, flush=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        os.environ["MENTOR_DATA"] = tmp
        import mentor

        mentor.URL = "http://127.0.0.1:1/v1"
        server, thread, url = start()
        try:
            with sync_playwright() as api:
                browser = api.chromium.launch(
                    channel="chrome",
                    headless=True,
                    args=["--disable-crash-reporter", "--disable-breakpad"],
                )
                try:
                    p = browser.new_page(viewport={"width": 1366, "height": 768})
                    walkthrough(p, url, out)
                finally:
                    browser.close()
        finally:
            server.should_exit = True
            thread.join(8)


if __name__ == "__main__":
    main()
