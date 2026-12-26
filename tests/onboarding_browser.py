"""Capture the first-run research desk on an isolated local project."""

import hashlib
import json
import os
import sys
import tempfile
from io import BytesIO

from browser_acceptance import root, start
from docx import Document
from playwright.sync_api import expect, sync_playwright


def main():
    live = "--live" in sys.argv
    original = "--proposal" in sys.argv
    verify_rows = "--anchor" in sys.argv
    renamed = "--rename" in sys.argv
    out = (
        root
        / "docs/evidence/atlas-p0-2026-12-14"
        / (
            ("anchor-live" if live else "anchor-guided")
            if verify_rows
            else "rows-renamed"
            if renamed
            else "rows-original"
            if original
            else "upload-live"
            if live
            else "upload-offline"
        )
    )
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as folder:
        os.environ["MENTOR_DATA"] = folder
        import mentor

        if not live:
            mentor.URL = "http://127.0.0.1:1/v1"
        server, thread, url = start()
        result = {"errors": [], "steps": [], "passed": False}
        try:
            with sync_playwright() as engine:
                browser = engine.chromium.launch(
                    channel="chrome",
                    headless=True,
                    args=["--disable-breakpad", "--disable-crash-reporter"],
                )
                page = browser.new_page(viewport={"width": 1366, "height": 768})
                page.on("pageerror", lambda err: result["errors"].append(str(err)))
                try:
                    page.goto(url)
                    expect(page.locator("#main")).to_contain_text("Hôm nay bạn muốn")
                    expect(page.locator("#saved")).not_to_contain_text(
                        "Không đọc được nháp"
                    )
                    assert page.request.get(url + "/api/project").json()["doc"] is None
                    page.screenshot(path=out / "01-new.jpg", type="jpeg", quality=90)
                    result["steps"].append("fresh")
                    page.set_viewport_size({"width": 390, "height": 844})
                    assert (
                        page.evaluate("document.documentElement.scrollWidth-innerWidth")
                        <= 0
                    )
                    page.screenshot(path=out / "02-mobile.jpg", type="jpeg", quality=90)
                    result["steps"].append("mobile")
                    proposal = Document()
                    proposal.add_paragraph(
                        "Tôi muốn tìm hiểu vì sao phần mềm nhận dạng tiếng nói sai trong phòng ồn. "
                        "Tôi có mười câu ghi âm và một tuần để thử."
                    )
                    stream = BytesIO()
                    proposal.save(stream)
                    sample = out / "proposal.docx"
                    sample.write_bytes(stream.getvalue())
                    if original:
                        sample = (
                            root.parent
                            / "De_xuat_Version_Aware_Text2SQL_chuan_hoa_ten_chuc_nang.docx"
                        )
                    upload = (
                        {
                            "name": "de-xuat-khac.docx",
                            "mimeType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            "buffer": sample.read_bytes(),
                        }
                        if renamed
                        else sample
                    )
                    page.locator("#proposalFile").set_input_files(upload)
                    expect(page.locator(".path-option")).to_have_count(
                        2, timeout=230000
                    )
                    first = page.request.get(url + "/api/project").json()
                    assert not first["doc"] and not first["guide"]["answers"]
                    result["digest"] = hashlib.sha256(sample.read_bytes()).hexdigest()
                    assert first["guide"]["document"]["sha256"] == result["digest"]
                    if original:
                        excerpt = first["guide"]["document"]["excerpt"]
                        word = Document(sample)
                        assert word.paragraphs[0].text in excerpt
                        assert word.tables[0].cell(0, 0).text in excerpt[:4500]
                        assert "[Bảng 4, hàng 2]" in excerpt
                        result["excerpt_sha"] = hashlib.sha256(
                            excerpt.encode()
                        ).hexdigest()
                        result["filename"] = first["guide"]["document"]["name"]
                        page.locator(".extract summary").click()
                        expect(page.locator(".extract blockquote")).to_contain_text(
                            "[Bảng 1, hàng 1]"
                        )
                        page.screenshot(
                            path=out / "03-rows.jpg", type="jpeg", quality=90
                        )
                        page.locator(".extract summary").click()
                    result["first"] = first["chat"][-1]
                    assert bool(result["first"]["stats"]["model"]) == live
                    assert (
                        page.evaluate("document.documentElement.scrollWidth-innerWidth")
                        <= 0
                    )
                    expect(page.locator("#main")).to_contain_text("Đề xuất đã gửi")
                    page.screenshot(
                        path=out / "03-upload.jpg",
                        full_page=True,
                        type="jpeg",
                        quality=90,
                    )
                    result["steps"].append("uploaded")
                    page.locator("#say").fill(
                        "RQ1 trong bảng hỏi gì? Tôi có nên bắt đầu từ đây không?"
                        if verify_rows
                        else "Tôi chưa biết nên chọn câu hỏi nghiên cứu nào"
                    )
                    page.locator("#say").press("Enter")
                    expect(page.locator(".thread .answer")).to_have_count(
                        2, timeout=230000
                    )
                    latest = page.request.get(url + "/api/project").json()["chat"][-1]
                    assert (latest["stats"]["model"] == "mentor-qwen") == live
                    if not live:
                        assert "Chưa nhận được phản hồi LocalAI" in latest["text"]
                    page.screenshot(
                        path=out / "04-discuss.jpg",
                        full_page=True,
                        type="jpeg",
                        quality=90,
                    )
                    if verify_rows:
                        quote = (
                            page.locator(".thread .reply")
                            .last.locator(".verified-row")
                            .first
                        )
                        expect(quote).to_contain_text(word.tables[3].cell(1, 2).text)
                        if not live:
                            answer = page.locator(".thread .answer").last
                            expect(answer).not_to_contain_text("thất vọng")
                            expect(answer).to_contain_text("dữ liệu")
                        quote.scroll_into_view_if_needed()
                        page.screenshot(
                            path=out / "04-source.jpg", type="jpeg", quality=90
                        )
                        page.locator("#chat").click()
                        expect(
                            page.locator("dialog .verified-row").first
                        ).to_contain_text("RQ1")
                        page.locator("#close").click()
                        result["steps"].append("source_checked")
                    result["steps"].append("discussion")
                    result["reply"] = latest
                    page.set_viewport_size({"width": 1366, "height": 768})
                    page.locator('nav [data-arg="back"]').click()
                    expect(page.locator("#main")).to_contain_text(
                        "Ví dụ từ đề xuất Text2SQL"
                    )
                    page.screenshot(
                        path=out / "05-example.jpg", type="jpeg", quality=90
                    )
                    result["steps"].append("example_selected")
                    page.locator('nav [data-arg="back"]').click()
                    expect(page.locator("#main")).to_contain_text("Đề xuất đã gửi")
                    result["steps"].append("personal_restored")
                    assert not result["errors"]
                    result["passed"] = True
                finally:
                    (out / "trace.json").write_text(
                        json.dumps(result, ensure_ascii=False, indent=2),
                        encoding="utf8",
                    )
                    browser.close()
        finally:
            server.should_exit = True
            thread.join(5)


if __name__ == "__main__":
    main()
