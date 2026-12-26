import { s, esc, btn, field, text, link, card, source } from "./ui.js";
import { readingList } from "./reader.js";

function money(rows) {
  return (
    '<div class="bills">' +
    rows
      .map(
        ([name, value, returned]) =>
          `<div class="order ${returned ? "refund" : ""}"><span class="letter">${name}</span><span>Đơn ${name}<small>${returned ? "Đã hoàn tiền" : "Đã thanh toán"}</small></span><strong>${value}</strong></div>`,
      )
      .join("") +
    "</div>"
  );
}
const predict = () =>
  '<div class="amount">' +
  field("amount", "Số tiền bạn dự đoán", "", "number") +
  btn("Kiểm tra cùng Atlas →", "submitGuide", "", false) +
  "</div>";
const select = (id, label, options) =>
  `<label>${label}<select id="${id}">${options.map(([value, item]) => `<option value="${value}">${item}</option>`).join("")}</select></label>`;

function welcome() {
  return `<div class="own-start">${btn(s.has_personal ? "Tiếp tục đề tài của tôi →" : "Nói về đề tài của tôi →", "workspace", "personal", false)}<small>Một quan sát của bạn là đủ. Chưa cần viết đề cương.</small></div><div class="intro"><div class="intro-text"><span class="eyebrow">Ví dụ từ đề xuất Text2SQL</span>
 <h2>Một đơn hàng đã hoàn tiền. Cửa hàng còn thu được bao nhiêu?</h2>
 <p>Máy tính có thể cộng đúng hai số mà vẫn báo sai doanh thu. Mình sẽ cùng bạn tìm nguyên nhân.</p></div>
 ${money([
   ["A", 100, false],
   ["B", 40, true],
 ])}</div>
 <div class="start-actions">${btn("Thử với hai đơn hàng →", "begin", "new", true)}${btn("Tùy chỉnh ví dụ", "personalize")}</div>
 <div id="preferences" hidden>${field("goal", "Bạn muốn hiểu điều gì trong đề xuất mẫu?")}
 ${select("level", "Bạn đã dùng SQL chưa?", [
   ["new", "Tôi chưa học SQL"],
   ["sql", "Tôi biết đọc SQL"],
   ["advanced", "Tôi đã tự viết truy vấn"],
 ])}
 <div class="grid">${field("time", "Bạn có bao nhiêu thời gian?")}${field("resources", "Bạn có máy hoặc dữ liệu nào?")}</div>
 <small>Mình sẽ dùng điều kiện của bạn để hướng dẫn trên đề xuất Text2SQL. Bản thử này hỗ trợ hướng nghiên cứu về dùng lại truy vấn.</small>
 ${btn("Lưu và cùng thử →", "begin", "", false)}</div>
 <p class="caption">Bạn chưa cần biết lập trình. Có thể hỏi mình bằng lời của bạn ở bất cứ lúc nào.</p>`;
}
function compare(g) {
  return (
    '<div class="comparison">' +
    g.trial.sql
      .map(
        (sql, i) =>
          `<div><small>${i ? "Chỉ tính đơn chưa hoàn" : "Cộng mọi đơn"}</small><strong>${g.trial.totals[i]}</strong><code>${esc(sql)}</code></div>`,
      )
      .join("") +
    "</div>"
  );
}
function lesson(g, key) {
  switch (key) {
    case "welcome":
      return welcome();
    case "predict":
      return card(
        `<h2>Chỉ tính số tiền cửa hàng giữ lại</h2><p>Đơn A đã thanh toán. Với đơn B, cửa hàng đã trả lại toàn bộ tiền cho khách.</p>${money(g.work.orders)}${predict()}<small>Nhập dự đoán để chạy hai cách tính trên dữ liệu minh họa.</small>`,
      );
    case "transfer":
      return (
        card(
          "<h2>Bạn tính đúng 100. Hãy so hai cách tính trên cùng dữ liệu.</h2><small>Minh họa trên SQLite · SUM là phép cộng, amount là số tiền.</small>" +
            compare(g) +
            "<p>Điều kiện <code>refunded = 0</code> chỉ giữ các đơn chưa hoàn. Câu cũ tính thừa 40.</p>",
        ) +
        card(
          "<h2>Thử lại với ba đơn khác</h2>" + money(g.work.orders) + predict(),
        )
      );
    case "explain":
      return card(`<p class="success">Bạn vừa tính đúng 75. Cộng cả ba đơn sẽ ra 95.</p>${compare(g)}
 ${select("reason", "Điều gì làm cách tính cũ sai?", [
   ["", "Chọn điều bạn nghĩ"],
   ["column", "Cột số tiền đã đổi tên"],
   ["rule", "Quy tắc tính doanh thu đã thay đổi"],
   ["syntax", "Câu lệnh bị lỗi cú pháp"],
 ])}
 ${text("note", "Giải thích cho một người bạn vì sao truy vấn vẫn chạy mà tổng lại sai.", "", 2)}
 ${btn("Lưu lời giải thích và xem cách đặt câu hỏi →", "submitGuide", "", false)}`);
    case "question":
      return card(`<p>Text2SQL là chuyển câu hỏi bằng lời thành câu lệnh hỏi dữ liệu. Mỗi lời giải SQL cũ giống một ghi chú đã lưu. Ta thử so sánh <b>luôn dùng lại</b> với <b>kiểm tra quy tắc trước khi dùng</b>. Nếu số lần dùng sai không giảm, ta phải xem lại dự đoán.</p>
 ${g.explanation ? "<blockquote>Lời giải thích của bạn · " + esc(g.explanation) + "</blockquote>" : ""}
 <details><summary>Đọc RQ2 nguyên văn từ đề xuất</summary><p>${esc(s.doc.questions[1][2])}</p>${link("Mở đề xuất", "/proposal")}</details>
 ${text("rq", "Câu hỏi của bạn · sửa được", s.stage === 1 || s.invalid.includes(1) ? s.fields.rq : "Kiểm tra thay đổi quy tắc trước khi dùng lại SQL có giúp giảm số lần dùng sai mà vẫn giữ được các câu còn đúng không?", 2)}
 ${text("hypothesis", "Bạn dự đoán điều gì?", s.stage === 1 || s.invalid.includes(1) ? s.fields.hypothesis : "So với dùng lại mọi câu SQL, kiểm tra quy tắc sẽ giảm tỷ lệ dùng sai khi điều kiện tính doanh thu đổi.", 2)}
 ${select("measure", "Đo gì để kiểm tra việc dùng sai?", [
   ["", "Chọn một phép đo"],
   ["speed", "Thời gian chạy câu lệnh"],
   ["reuse", "Tỷ lệ dùng lại trong nhóm đã lỗi thời hoặc chưa rõ"],
 ])}
 <small>Khi đánh giá đầy đủ, ta còn kiểm mức gán nhãn đúng và tỷ lệ giữ được câu còn hợp lệ.</small>
 ${btn("Duyệt câu hỏi và cách đo →", "submitGuide", "", false)}`);
  }
}

function readFirst(w) {
  const b = s.books[w.focus],
    i = b.name === "BIRD" && b.notes.length > 4 ? 4 : 0,
    n = b.notes[i];
  return (
    card(`<div class="eyebrow">Mình đề nghị đọc trước</div><h2>${esc(b.name)}${n ? " · " + esc(n.section) : ""}</h2>
 <p>${esc(b.use)}</p>
 ${n ? "<blockquote>" + esc(n.quote) + "</blockquote>" + source(b.id, n.page) + `<p class="hint"><b>${n.stats ? "Bản nháp từ model" : "Ghi chú mẫu"} · đối chiếu lại</b><br>` + esc(n.vi) + "</p>" : ""}
 <p>Trong đoạn này, tác giả đã kiểm tra điều gì? Điều gì còn thiếu để trả lời câu hỏi của bạn?</p>
 ${btn("Đối chiếu và ghi nhận xét →", "readFocus", i, false)}`) +
    "<details><summary>Đọc bài khác hoặc xem lại nhận xét</summary>" +
    s.selected
      .filter((k) => k !== w.focus && !s.evidence[k] && !s.open_reads?.[k])
      .map((k) => btn("Ưu tiên " + esc(s.books[k].name), "priority", k))
      .join(" ") +
    readingList(false) +
    "</details>"
  );
}
export function activity(g, body) {
  const key = g.work.key;
  if (s.stage <= 1) return lesson(g, key);
  if (key === "read") return readFirst(g.work);
  return body;
}
