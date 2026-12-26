"""Exercise the default mentor desk on an isolated project with the actual proposal."""

import argparse
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path

from browser_acceptance import root, start
from playwright.sync_api import expect, sync_playwright


def test_session(p, url, out, live, res):
    loc = p.locator
    p.set_default_timeout(10000)

    def state():
        return p.request.get(url + "/api/project").json()

    def button(k):
        return loc(f'[data-do="{k}"]:visible').first

    def click(k):
        button(k).click()

    def snap(name, full=True):
        print(name, flush=True)
        p.screenshot(
            path=out / (name + ".jpg"),
            quality=90,
            full_page=full,
            animations="disabled",
        )

    def check(k):
        expect(loc("article")).to_have_attribute(
            "data-paper", "guide-" + k, timeout=18000
        )
        data = state()
        assert data["guide"]["work"]["id"] == k
        record = [k, loc("h1").inner_text(), data["rev"]]
        for w, h in [(390, 844), (1366, 768)]:
            p.set_viewport_size({"width": w, "height": h})
            overflow = p.evaluate("document.documentElement.scrollWidth-innerWidth")
            record.append(overflow)
            assert overflow <= 0, record
            if w == 390 and k in ["welcome", "transfer", "design", "results"]:
                snap(k + "-390")
        res["path"].append(record)

    def submit(value):
        loc("#amount").fill(str(value))
        loc("#amount").press("Enter")

    def talk(q, idx):
        before = len(state()["chat"])
        clock = time.monotonic()
        loc("#say").fill(q)
        loc("#say").press("Enter")
        expect(loc("dialog section")).to_have_count(before + 1, timeout=210000)
        msg = state()["chat"][-1]
        res.setdefault("chat", []).append(
            {"seconds": round(time.monotonic() - clock, 2), "message": msg}
        )
        if idx == "proposal":
            source = loc("dialog section").last.locator("details").first
            source.locator("summary").click()
            expect(source).to_contain_text("Knowledge Graph có version")
            snap("source-table", False)
            source.locator("summary").click()
        snap("chat-" + idx, False)
        print(msg["stats"], msg["text"][:300], flush=True)
        loc("#close").click()
        return msg

    p.goto(url)
    check("own-topic")
    loc('nav [data-arg="back"]').click()
    check("welcome")
    proposal = p.request.get(url + "/proposal")
    res["document"] = state()["doc"]
    assert hashlib.sha256(proposal.body()).hexdigest() == res["document"]["hash"]
    if live:
        expect(loc("#status")).to_contain_text("Thử kết nối", timeout=20000)
        loc("#status").click()
        expect(loc("#status")).to_contain_text("đã trả lời", timeout=190000)
        snap("connected", False)
        click("begin")
        check("predict")
        hint = talk(
            "Em chưa học SQL. Vì sao không cộng đơn đã hoàn tiền? Cho em một gợi ý ngắn.",
            "first",
        )
        assert "100" not in hint["text"]
        submit(100)
        check("transfer")
        reply = talk(
            "Vì sao câu SQL cũ vẫn chạy khi quy tắc của cửa hàng đã thay đổi?", "next"
        )
        assert "75" not in reply["text"]
        assert "A 100" not in reply["text"] and "đơn A" not in reply["text"]
        response = talk(
            "Theo đề xuất Text2SQL, có cần Knowledge Graph ở Mức 1 không? Phần nào là tùy chọn?",
            "proposal",
        )
        assert response["proposal_hash"] == res["document"]["hash"]
        loc("#say").fill(
            "Hãy giải thích chi tiết về cách kiểm tra nhiều quy tắc trên SQLite."
        )
        with p.expect_response(lambda r: r.url.endswith("/api/chat")):
            loc("#say").press("Enter")
        click("stop")
        expect(loc("#reply")).to_contain_text("Đã dừng")
        snap("stopped", False)
        assert len(state()["chat"]) == 3
        return
    expect(loc("#status")).to_contain_text("chưa kết nối")
    snap("01-welcome", False)
    loc("nav [data-arg=source]").click()
    loc("dialog summary").first.click()
    expect(loc("dialog")).to_contain_text(res["document"]["questions"][1][2])
    snap("02-proposal", False)
    loc("#close").click()
    button("personalize").press("Enter")
    loc("#goal").fill("Em muốn biết khi nào được dùng lại SQL trong đề xuất Text2SQL.")
    loc("#time").fill("Hai tuần")
    loc("#resources").fill("Laptop, SQLite")
    snap("03-profile")
    loc("#preferences button").click()
    check("predict")
    submit(140)
    expect(loc(".notice")).to_contain_text("140")
    snap("04-mistake")
    click("guideHelp")
    loc("#obstacle").fill("Hoàn tiền có phải là cửa hàng không nhận khoản này?")
    click("saveHelp")
    expect(loc("nav [data-arg=help]")).to_contain_text("1")
    click("guideSample")
    click("useful")
    expect(loc("article")).to_contain_text("Đã ghi nhớ")
    snap("04-hint")
    submit(100)
    check("transfer")
    loc("#amount").fill("95")
    p.reload()
    check("transfer")
    expect(loc("#amount")).to_have_value("95")
    snap("05-resume")
    submit(95)
    expect(loc(".notice")).to_contain_text("95")
    submit(75)
    check("explain")
    loc("#reason").select_option("column")
    loc("#note").fill("Có lẽ cột số tiền đã đổi tên rồi.")
    click("submitGuide")
    expect(loc(".notice")).to_contain_text("amount")
    snap("06-rethink")
    loc("#reason").select_option("rule")
    loc("#note").fill(
        "Cột số tiền vẫn còn nên SQL vẫn chạy. Cách cũ tính cả đơn hoàn tiền nên thừa 40."
    )
    click("submitGuide")
    check("question")
    loc("#measure").select_option("speed")
    click("submitGuide")
    expect(loc(".inline-error")).to_be_visible()
    snap("07-measure")
    loc("#measure").select_option("reuse")
    click("submitGuide")
    check("library")
    loc("nav [data-arg=help]").click()
    loc("#clear-predict").fill("Đơn đã hoàn tiền không đóng góp vào doanh thu.")
    click("resolve")
    expect(loc("nav [data-arg=help]")).to_contain_text("0")
    snap("08-library")
    click("approve")
    notes = {
        "BIRD": "Tôi sẽ kiểm tra kết quả thực thi trên cùng dữ liệu. Chưa thấy bằng chứng quy tắc thay đổi qua thời gian trong đoạn này.",
        "EvoSchema": "Đổi lược đồ giúp kiểm tra khả năng thích nghi. Tôi cần tách riêng trường hợp quy tắc đổi mà cột giữ nguyên.",
        "XiYan-SQL": "Việc chọn giữa các truy vấn gợi ý giữ cùng tập ứng viên khi so sánh. Đoạn này chưa cho thấy cách xử lý đơn hoàn tiền.",
    }
    expect(button("readFocus")).to_be_visible()
    loc("article summary").first.click()
    loc("[data-do=priority]").first.click()
    expect(loc("article h2").first).to_contain_text("BIRD")
    p.reload()
    expect(loc("article h2").first).to_contain_text("BIRD")
    for i in range(3):
        expect(button("readFocus")).to_be_visible()
        k = state()["guide"]["work"]["id"]
        check(k)
        snap(f"09-reading-{i}")
        click("readFocus")
        expect(loc(".reading mark")).to_be_visible()
        assert loc("mark").inner_text() == loc("#quote").input_value()
        name = loc("#title").inner_text()
        snap(name, False)
        loc("#comment").fill(notes[name])
        if i == 0:
            original = loc("#quote").input_value()
            loc("#quote").fill(
                "This fabricated sentence must never count as evidence for the project."
            )
            click("review")
            expect(loc(".inline-error:visible,#toast:visible")).to_be_visible()
            snap("10-invalid-quote", False)
            loc("#quote").fill(original)
        click("review")
        expect(loc("dialog")).not_to_be_visible()
    check("matrix")
    click("approve")
    check("gap")
    loc("#gap").fill(
        "Ba đoạn đã xem chưa chứng minh có cách loại đúng SQL cũ khi chỉ quy tắc hoàn tiền thay đổi. Cần tìm thêm trước khi tuyên bố tính mới."
    )
    loc("#counter").fill(
        "Nếu tỷ lệ dùng sai không thấp hơn cách giữ tất cả, hoặc phải bỏ hết truy vấn hợp lệ, giải pháp chưa thuyết phục."
    )
    snap("11-evidence")
    click("approve")
    check("design")
    loc("#compatible").check()
    snap("12-design")
    click("approve")
    for i in range(3):
        check(f"task-1-{i}")
        if i == 2:
            msg = talk("Snapshot R0 là gì?", "offline")
            assert "bản sao" in msg["text"]
            loc("#note").fill("Em chưa biết cách kiểm tra bản sao R0.")
            click("stuck")
            expect(loc("#help .notice")).to_be_visible()
            snap("13-stuck")
            click("defer")
        else:
            click("preview")
    check("submit")
    click("fixture")
    check("results")
    click("approve")
    expect(loc("#caseId")).to_be_visible()
    loc("#caseId").fill("demo2")
    loc("[data-do=episode]").last.click()
    expect(loc("#panel .card")).to_have_count(6)
    snap("14-episode", False)
    loc("#close").click()
    snap("15-results")
    click("approve")
    check("outline")
    click("approve")
    check("done")
    p.reload()
    check("done")
    snap("16-outline")
    loc("nav [data-arg=notes]").click()
    snap("17-notebook", False)
    for item in ["study", "report"]:
        r = p.request.get(url + "/export/" + item)
        assert r.ok
        (out / (item + ".md")).write_bytes(r.body())
    data = state()
    assert (
        len(data["evidence"]) == 3 and len(data["pending_tasks"]) == 10 and data["done"]
    )
    assert sum(t["status"] == "deferred" for t in data["tasks"]) == 8
    assert "demo-v1" not in (out / "report.md").read_text(encoding="utf8")
    for key in ["guide", "evidence", "pending_tasks", "history", "protocols"]:
        res[key] = data[key]

    loc("dialog [data-do=stage][data-arg='5']").click()
    loc("dialog summary").last.click()
    snap("18-impact", False)
    click("revise")
    check("design")
    assert len(state()["evidence"]) == 3
    loc("#compatible").check()
    loc("#mode").select_option("user_upload")
    click("approve")
    expect(loc("#dataset + .inline-error")).to_be_visible()
    snap("19-blocked")
    upload = out / "synthetic"
    upload.mkdir(exist_ok=True)
    pool = upload / "pool.jsonl"
    pool.write_bytes(
        b'{"question_id":"q1","candidate_id":"only","sql":"SELECT SUM(amount) FROM orders"}'
    )
    digest = hashlib.sha256(pool.read_bytes()).hexdigest()
    loc("#poolFile").set_input_files(pool)
    expect(loc("#pool")).to_have_value(digest)
    loc("#dataset").fill("TEST ONLY · orders v2 · dữ liệu tự tạo")
    loc("#rules").fill(
        "BR01 · kiểm thử nhập tệp · không tính đơn đã hoàn trong bảng orders."
    )
    loc("#scripts").fill(
        "Kiểm thử giao diện với dữ liệu tổng hợp R2, giữ nguyên tên cột."
    )
    loc("#evaluator").fill("synthetic-qa-v1")
    click("approve")
    for i in range(10):
        check(f"task-2-{i}")
        assert loc("[data-do=defer]").count() == 0
        loc("#note").fill(
            f"QA {i + 1} · tự kiểm luồng bằng ca tổng hợp, không phải kết quả khoa học."
        )
        click("task")
    check("submit")
    cfg = p.request.get(url + "/export/protocol").json()
    cfg.update(code_commit="abcdef0", train_ids=["train-test-only"])
    csv = "baseline,id,gold,prediction,used\n" + "".join(
        f"{name},q1,STALE,STALE,0\n" for name in cfg["baselines"]
    )
    for field, file, content in [
        ("results", "results.csv", csv),
        (
            "log",
            "log.txt",
            "Synthetic QA only. Placeholder revision abcdef0. No scientific run.",
        ),
        ("config", "config.json", json.dumps(cfg, ensure_ascii=False, indent=2)),
        (
            "config",
            "invalid.json",
            json.dumps(dict(cfg, spec=dict(cfg["spec"], pool="0" * 64))),
        ),
    ]:
        path = upload / file
        path.write_text(content, encoding="utf8")
        loc("#" + field).set_input_files(path)
    click("run")
    expect(loc("#toast")).to_contain_text("pool")
    snap("20-mismatch")
    assert len(state()["runs"]) == 1
    loc("#config").set_input_files(upload / "config.json")
    click("run")
    check("results")
    run = state()["runs"][-1]
    assert run["origin"] == "user_upload" and run["version"] == 2
    assert run["hashes"] == [
        hashlib.sha256((upload / file).read_bytes()).hexdigest()
        for file in ["config.json", "results.csv", "log.txt"]
    ]
    res["upload"] = run
    click("approve")
    loc("#conclusion").fill(
        "Chỉ là kiểm thử nhập tệp. Cả sáu phương pháp có cùng nhãn trên một dòng tổng hợp. Không có bằng chứng về cải thiện và chưa đo trên dữ liệu thực."
    )
    click("approve")
    check("outline")
    snap("21-synthetic")
    report = p.request.get(url + "/export/report").text()
    assert "user_upload" in report and "demo-v1" not in report and digest in report
    (upload / "outline.md").write_text(report, encoding="utf8")
    click("approve")
    check("done")
    assert len(state()["protocols"]) == 2
    res["preserved_versions"] = [r["origin"] for r in state()["runs"]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--own", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as folder:
        os.environ["MENTOR_DATA"] = folder
        import mentor

        if not args.live:
            mentor.URL = "http://127.0.0.1:1/v1"
        server, thread, url = start()
        try:
            with sync_playwright() as api:
                browser = api.chromium.launch(
                    channel="chrome",
                    headless=True,
                    args=["--disable-breakpad", "--disable-crash-reporter"],
                )
                p = browser.new_page(viewport={"width": 1366, "height": 768})
                res = {
                    "chrome": browser.version,
                    "errors": [],
                    "http": [],
                    "path": [],
                    "passed": False,
                }
                p.on("pageerror", lambda e: res["errors"].append(str(e)))
                p.on(
                    "response",
                    lambda r: res["http"].append(
                        [r.request.method, r.url.replace(url, ""), r.status]
                    ),
                )
                try:
                    if args.own:
                        from inquiry_browser import walkthrough

                        walkthrough(p, url, out, args.live, res)
                    else:
                        test_session(p, url, out, args.live, res)
                    assert not res["errors"], res["errors"]
                    if args.live:
                        assert all(
                            m["message"]["stats"].get("model") for m in res["chat"]
                        )
                    res["passed"] = True
                except Exception:
                    print(p.locator("body").inner_text()[-550:], res["errors"])
                    raise
                finally:
                    (out / "trace.json").write_text(
                        json.dumps(res, ensure_ascii=False, indent=2), encoding="utf8"
                    )
                    browser.close()
        finally:
            server.should_exit = True
            thread.join(5)


if __name__ == "__main__":
    main()
