"""Browser roleplay using a private, synthetic audio research note."""

from playwright.sync_api import expect


def walkthrough(p, url, out, live, res):
    p.set_default_timeout(15000)
    loc = p.locator

    def snap(name, full=True):
        p.screenshot(
            path=out / (name + ".jpg"),
            type="jpeg",
            quality=90,
            full_page=full,
            animations="disabled",
        )
        print(name, flush=True)

    def state():
        return p.request.get(url + "/api/project").json()

    def op(name):
        return loc(f"[data-do={name}]:visible").first

    def click(name):
        op(name).click()

    def nav(k):
        loc(f"nav [data-arg={k}]").click()

    def stage(key):
        expect(loc("article")).to_have_attribute("data-paper", "guide-" + key)
        item = [key, state()["rev"]]
        for w, h in [(390, 844), (1366, 768)]:
            p.set_viewport_size({"width": w, "height": h})
            delta = p.evaluate("document.documentElement.scrollWidth-innerWidth")
            item.append(delta)
            assert delta <= 0, item
            if w == 390 and key in ("own-topic", "own-review"):
                snap(key + "-390")
        res["path"].append(item)
        if key.startswith("own-"):
            assert not any(
                v in loc("body").inner_text()
                for v in ["Text2SQL", "đơn B", "RQ2", "hoàn tiền"]
            )

    def fill(name, v):
        loc("#" + name).fill(v)

    def action(key):
        click("inquiry")
        stage("own-" + key)

    def talk(q):
        fill("say", q)
        loc("#say").press("Enter")
        expect(loc(".thread .answer").last).to_be_visible(timeout=230000)
        msg = state()["chat"][-1]
        res["chat"] = [{"message": msg}]
        assert not any(
            v in msg["text"] for v in ["đơn hàng", "Text2SQL", "RQ2", "hoàn tiền"]
        )
        snap("05-help", False)

    p.goto(url)
    stage("own-topic")
    expect(loc("#status")).to_contain_text("Thử kết nối" if live else "chưa kết nối")
    snap("01-start", False)
    loc("#manual > summary").press("Enter")
    stage("own-topic")
    fill("note", "Em chưa biết bắt đầu từ đâu")
    click("inquiry")
    expect(loc(".notice")).to_contain_text("Chưa có đề tài")
    snap("02-unknown")
    fill("note", "Nhận dạng tiếng nói trong phòng ồn")
    loc("#limits summary").click()
    fill("time", "Một tuần")
    fill("resources", "Laptop và 10 câu ghi âm")
    action("compare")
    if live:
        expect(loc("#idea .hint")).to_be_visible(timeout=240000)
        expect(loc("#status")).to_contain_text("đã trả lời")
        expect(loc("#idea .first-try")).to_contain_text("Thử ngay")
        snap("02-generated")
        loc("#idea button").click()
        res["suggestions"] = [
            loc("#baseline").input_value(),
            loc("#alternative").input_value(),
        ]
        assert all(res["suggestions"]) and len(set(res["suggestions"])) == 2
        assert "baseline" not in state()["guide"]["answers"]
    fill("baseline", "bản ghi âm gốc")
    fill("alternative", "bản ghi âm gốc")
    click("inquiry")
    expect(loc("#alternative + .inline-error")).to_be_visible()
    snap("03-same")
    fill("alternative", "bản đã lọc nhiễu")
    nav("back")
    stage("welcome")
    click("begin")
    stage("predict")
    fill("amount", "140")
    nav("back")
    stage("own-compare")
    expect(loc("#alternative")).to_have_value("bản đã lọc nhiễu")
    p.reload()
    stage("own-compare")
    expect(loc("#baseline")).to_have_value("bản ghi âm gốc")
    snap("04-resume")
    talk(
        "Em có một tuần. Đề xuất một cách kiểm tra hiệu quả lọc nhiễu khi chép lời được không?"
    )
    action("metric")
    fill("metric", "số từ chép sai")
    loc("#direction").select_option("less")
    fill("control", "Cùng 10 câu nói và cùng phần mềm chép lời")
    action("review")
    expect(loc("#questionText")).to_have_value(
        "Với chủ đề “Nhận dạng tiếng nói trong phòng ồn”, dùng bản đã lọc nhiễu thay cho bản ghi âm gốc có làm giảm số từ chép sai không?"
    )
    snap("06-draft")
    fill(
        "questionText",
        "Với cùng bản ghi trong phòng ồn, lọc nhiễu trước khi nhận dạng có làm giảm số từ chép sai không?",
    )
    fill(
        "counter",
        "Nếu lọc nhiễu vẫn chép sai bằng hoặc nhiều hơn bản gốc, dự đoán chưa đứng vững.",
    )
    action("pilot")
    snap("07-plan")
    if live:
        res["learner"] = state()["guide"]
        return
    nav("source")
    expect(loc("dialog")).not_to_contain_text("EvoSchema")
    pdf = p.context.browser.new_page()
    pdf.set_content(
        "<h1>Audio note - synthetic test only</h1><p>We compared speech recognition on a fixed set of short sentences. The same recordings were used for both conditions. This is a sample note, not a published study or a measured result.</p>"
    )
    pdf.pdf(path=out / "sample.pdf")
    pdf.close()
    loc("#pdf").set_input_files(out / "sample.pdf")
    click("upload")
    click("ownRead")
    expect(loc("#pageText")).to_contain_text("speech recognition")
    fill("quote", "Text that does not appear in the file")
    fill("comment", "Cần giữ cùng bản thu. Tài liệu thử không có kết quả đo.")
    click("ownCite")
    expect(loc(".inline-error")).to_be_visible()
    snap("08-wrong-source", False)
    fill("quote", "The same recordings were used for both conditions.")
    click("ownCite")
    expect(loc("#title")).to_contain_text("Sổ tay")
    expect(loc("#panel")).to_contain_text("Cần giữ cùng")
    snap("09-source", False)
    loc("#close").click()
    fill(
        "note",
        "Tình huống mô phỏng · Câu đầu tiên bị mất âm cuối sau khi lọc. Cần kiểm tra xem lỗi này có lặp lại không.",
    )
    action("reflect")
    snap("10-return")
    data = state()
    assert len(data["books"]) == 1 and len(data["guide"]["claims"]) == 1
    res["learner"] = data["guide"]
    exported = p.request.get(url + "/export/study").text()
    assert "Text2SQL" not in exported and "Cần giữ cùng" in exported
    (out / "notes.md").write_text(exported, encoding="utf8")
    nav("back")
    stage("predict")
    expect(loc("#amount")).to_have_value("140")
    assert len(state()["books"]) == 3 and not state()["chat"]
    nav("back")
    stage("own-reflect")
    nav("notes")
    loc("dialog [data-arg=metric]").click()
    snap("11-impact", False)
    click("confirmOwn")
    stage("own-metric")
    saved = state()["guide"]
    assert (
        len(saved["versions"]) == 1
        and "approved" not in saved
        and "observation" not in saved
    )
    assert saved["versions"][0]["observation"] == data["guide"]["observation"]
    backup = p.request.get(url + "/export/backup").body()
    nav("back")
    stage("predict")
    response = p.request.post(
        url + "/api/restore",
        headers={"X-Mentor": "1"},
        multipart={
            "file": {
                "name": "backup.zip",
                "mimeType": "application/zip",
                "buffer": backup,
            }
        },
    )
    assert response.ok, response.text()
    p.reload()
    stage("own-metric")
    assert state()["guide"] == saved
    res["restore_match"] = True
    snap("12-restored")
