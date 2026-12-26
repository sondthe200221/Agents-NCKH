import { s, esc, source } from "./ui.js";

// The model can misread a row. Look up exact first-column codes in the
// uploaded excerpt independently, never in the generated text as a source.
export function groundedAnswer(message, html) {
  const refs = (message.references || []).filter(
    (c) => s.guide?.personal && s.books[c.paper],
  );
  if (refs.length)
    html +=
      '<details class="saved-sources"><summary>Đoạn đã lưu để đối chiếu</summary>' +
      refs
        .map(
          (c) =>
            source(c.paper, c.page) +
            "<blockquote>" +
            esc(c.quote) +
            "</blockquote><p>Bạn ghi · " +
            esc(c.comment) +
            "</p>" +
            (c.limit ? "<p>Giới hạn · " + esc(c.limit) + "</p>" : ""),
        )
        .join("") +
      "<small>Hãy mở trang gốc trước khi trích dẫn.</small></details>";
  const doc = s.guide?.personal && s.guide.document;
  if (!doc || doc.type !== ".docx") return html;
  const turns = s.chat.slice(0, s.chat.indexOf(message) + 1);
  if (turns.findLast((m) => m.document)?.document !== doc.sha256) return html;
  const codes = new Set(
    (message.q + " " + message.text)
      .toUpperCase()
      .match(/\b[A-Z]{1,10}[-_]?\d{1,6}\b/g) || [],
  );
  if (!codes.size) return html;
  const rows = doc.excerpt.match(/^\[Bảng \d+, hàng \d+\] [^\n]+/gm) || [];
  const matches = rows
    .filter((row) =>
      codes.has(row.split("] ")[1]?.split("|")[0].trim().toUpperCase()),
    )
    .slice(0, 3);
  if (!matches.length) return html;
  const quotes = matches
    .map(
      (row) => '<blockquote class="verified-row">' + esc(row) + "</blockquote>",
    )
    .join("");
  return (
    "<p><b>Đối chiếu với đề xuất của bạn</b></p>" +
    quotes +
    "<small>Hàng trích theo mã trong tệp. Hãy kiểm tra bản gốc trước khi quyết định.</small>" +
    (message.stats?.model
      ? "<details><summary>Xem gợi ý của mô hình · có thể diễn giải sai</summary>" +
        html +
        "</details>"
      : message.text.startsWith("Chưa nhận được phản hồi LocalAI")
        ? '<p class="answer">Chưa nhận được phản hồi LocalAI. Hãy đọc hàng vừa tìm thấy và chọn một điều có thể kiểm tra. Bạn đã có dữ liệu nào để thử trên một trường hợp?</p>'
        : html)
  );
}
