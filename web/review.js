import { $, s, val, esc, modal, btn, field, text, api, link } from "./ui.js";
import { restoreDraft } from "./drafts.js";

function stats(m) {
  if (!m) return "";
  const number = (n) =>
    n.toLocaleString("vi-VN", { maximumSignificantDigits: 6 });
  const point = (p) =>
    esc(p.id) + " (" + number(p.a) + " → " + number(p.b) + ")";
  return (
    '<section class="hint" id="measures"><small>' +
    (m.origin === "user"
      ? "CSV của bạn"
      : "Minh họa · loại khỏi phần kết quả khi xuất") +
    "</small><h3>" +
    m.count +
    " cặp · " +
    esc(m.unit) +
    "</h3><p>Trung bình " +
    esc(m.labels[1]) +
    " = " +
    number(m.a) +
    " · " +
    esc(m.labels[2]) +
    " = " +
    number(m.b) +
    "</p><p>Chênh lệch trung bình (sau − trước) <b>" +
    number(m.delta) +
    "</b>. Đây chỉ là mô tả, chưa kiểm định.</p><details><summary>Kiểm tra lại hai đầu của dãy chênh lệch</summary><p>Nhỏ nhất · " +
    point(m.minimum) +
    "<br>Lớn nhất · " +
    point(m.maximum) +
    "</p><small>SHA-256 · " +
    esc(m.sha256) +
    "</small></details></section>"
  );
}
function finding(r) {
  return r
    ? "<h3>Nhận định tạm thời</h3><p>" +
        esc(r.finding) +
        "</p><p><b>Giới hạn</b> · " +
        esc(r.limitation) +
        "</p><p><b>Việc tiếp theo</b> · " +
        esc(r.next_step) +
        "</p>"
    : "";
}
export function reviewNotes(g) {
  return (
    stats(g.measurement) +
    finding(g.summary) +
    (g.summaries || [])
      .map(
        (r) =>
          "<details><summary>Bản tiến độ trước · " +
          esc(new Date(r.at).toLocaleString("vi-VN")) +
          "</summary>" +
          finding(r) +
          "</details>",
      )
      .join("") +
    (g.measurements || [])
      .map(
        (m) =>
          "<details><summary>CSV trước · " +
          esc(new Date(m.at).toLocaleString("vi-VN")) +
          "</summary>" +
          stats(m) +
          "</details>",
      )
      .join("")
  );
}
export function reviewTools(g) {
  if (!g.profile || g.paused || g.summary) return "";
  const done =
    g.progress?.length ||
    g.claims.length ||
    g.observation ||
    g.measurement?.origin === "user";
  return (
    stats(g.measurement) +
    '<div class="row">' +
    (done ? btn("Viết bản tiến độ", "report") : "") +
    btn("Kiểm tra CSV", "paired") +
    "</div>"
  );
}
export function reportCard(g) {
  return (
    '<section class="focus-card">' +
    finding(g.summary) +
    '<div class="row">' +
    btn("Tiếp tục nghiên cứu", "continue_work", "", false) +
    btn("Sửa bản tiến độ", "report") +
    link("Tải bản tiến độ", "/export/report") +
    "</div><small>Khi tiếp tục, bản này vẫn nằm trong sổ tay.</small></section>"
  );
}
export function composeReport() {
  const g = s.guide,
    r = g.summary || g.summaries?.at(-1) || {};
  const items = [
    g.observation?.text,
    ...(g.progress || []).map((v) => v.text),
    ...g.claims.map((c) => "Trang " + c.page + " · " + c.comment),
  ].filter(Boolean);
  modal(
    "Viết bản tiến độ",
    "<p>" +
      esc(g.answers.topic) +
      "</p>" +
      items
        .slice(-3)
        .map((x) => "<blockquote>" + esc(x) + "</blockquote>")
        .join("") +
      stats(g.measurement) +
      "<p>Chỉ mô tả điều bạn đã kiểm tra. Không dùng ví dụ minh họa làm bằng chứng. Mỗi ý từ 8 ký tự.</p>" +
      text(
        "finding",
        "Bạn đã thấy gì? Dựa vào ghi chép hoặc nguồn nào?",
        r.finding || "",
        2,
      ) +
      text(
        "limitation",
        "Điều gì khiến bạn chưa thể kết luận?",
        r.limitation || "",
        2,
      ) +
      text(
        "next_step",
        "Lần sau bạn sẽ kiểm tra điều gì?",
        r.next_step || "",
        2,
      ) +
      btn("Lưu bản tiến độ", "synthesis", "", false),
  );
  $("dialog").dataset.paper = "report-" + (g.summaries?.length || 0);
  restoreDraft($("dialog"));
}
export function csvForm() {
  modal(
    "So sánh hai cách trên cùng trường hợp",
    "<p>CSV UTF-8, tối đa 1 MB và 10.000 dòng dữ liệu. Ba cột theo thứ tự mã riêng, kết quả trước, kết quả sau. Dùng dấu chấm cho số thập phân.</p><pre>ma,cu,moi\nA,3,2\nB,4,1</pre>" +
      field("tableFile", "Chọn CSV từ máy", "", "file") +
      field("unit", "Hai cột cùng đơn vị gì? Ví dụ số lỗi") +
      '<label>Nguồn dữ liệu<select id="origin"><option value="illustrative">Minh họa để tập đọc kết quả</option><option value="user">Dữ liệu tôi đã thu thập</option></select></label><p>Atlas lưu thống kê và mã kiểm tra. Hãy giữ tệp gốc trên máy.</p>' +
      btn("Tính chênh lệch", "compute", "", false),
  );
  $("#tableFile").accept = ".csv";
}
export async function compute() {
  const file = $("#tableFile").files[0];
  if (!file || !val("unit").trim())
    throw Error("Chọn tệp CSV và nhập đơn vị chung.");
  const form = new FormData();
  for (const [k, v] of Object.entries({
    file,
    unit: val("unit"),
    origin: val("origin"),
    rev: s.rev,
  }))
    form.append(k, v);
  await api("/api/paired", form);
}
