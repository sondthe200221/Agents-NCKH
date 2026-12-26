import {
  $,
  s,
  api,
  btn,
  text,
  esc,
  val,
  source,
  showModelReply,
} from "./ui.js";

const positions = {
  pending: "Chưa đánh giá",
  supports: "Ủng hộ nhận định",
  contradicts: "Trái với nhận định",
  unclear: "Chưa đủ căn cứ",
};

export function readFields(id) {
  return (
    '<div class="reading-tools">' +
    btn("Dùng đoạn đã bôi đen", "selection") +
    btn("Chọn câu đầu", "firstSentence") +
    "</div>" +
    text("quote", "Đoạn cần hiểu · chọn ở trên hoặc dán nguyên văn", "", 2) +
    btn("Giải thích đoạn này", "explain", id, false) +
    '<div id="insight" role="status"></div>' +
    text("comment", "Theo bạn, đoạn này cho thấy điều gì?", "", 2) +
    '<label>Đoạn trích có ủng hộ nhận định của bạn không?<select id="relation">' +
    Object.entries(positions)
      .map(([v, label]) => '<option value="' + v + '">' + label + "</option>")
      .join("") +
    "</select></label>" +
    text("limit", "Điều gì vẫn chưa biết? (nếu có)", "", 2) +
    "<small>Atlas kiểm tra câu chữ và cảnh báo số liệu không khớp. Bạn quyết định ý nghĩa.</small>" +
    '<div class="reading-tools">' +
    btn("Lưu vào sổ tay", "ownCite", id, false) +
    "</div>"
  );
}
export function bindPassage() {
  const clear = () => $("#insight")?.replaceChildren();
  const lose = () => {
    clear();
    $("#relation").value = "pending";
  };
  $("#quote").oninput = lose;
  $("#page").oninput = () => {
    $("#pageText").replaceChildren();
    lose();
  };
  $("#comment").oninput = () => $("#sourceWarnings")?.replaceChildren();
  const picker = $('[data-do="selection"]');
  picker.onmousedown = (e) => e.preventDefault();
}
export function takeQuote(first) {
  const page = $("#pageText .reading");
  if (!page) throw Error("Mở văn bản trang trước.");
  const selection = window.getSelection();
  const value = first
    ? page.textContent.trim().match(/^.{15,650}?(?:[.!?](?=\s|$)|$)/su)?.[0] ||
      page.textContent.slice(0, 600)
    : page.contains(selection.anchorNode) && page.contains(selection.focusNode)
      ? selection.toString()
      : "";
  if (value.trim().length < 15)
    throw Error("Bôi đen ít nhất 15 ký tự trong trang hoặc chọn câu đầu.");
  if (
    val("quote").trim() &&
    val("quote").trim() !== value.trim() &&
    !confirm("Thay đoạn đang chọn bằng đoạn mới?")
  )
    return;
  const field = $("#quote");
  field.value = value.trim();
  field.dispatchEvent(new Event("input", { bubbles: true }));
  field.focus();
}
export async function explain(paper) {
  const box = $("#insight"),
    page = Number(val("page")),
    quote = val("quote"),
    comment = val("comment");
  if (quote.trim().length < 15)
    throw Object.assign(Error("Chọn một câu có ít nhất 15 ký tự."), {
      field: "quote",
    });
  box.textContent = "Mình đang đối chiếu đoạn bạn chọn với trang gốc…";
  try {
    const r = await api("/api/reading", {
      rev: s.rev,
      paper,
      page,
      quote,
      comment,
    });
    if (
      !box.isConnected ||
      page !== Number(val("page")) ||
      quote !== val("quote")
    )
      return;
    if (r.model) showModelReply(true);
    box.innerHTML =
      '<div class="source-guide"><small>Đã khớp nguyên văn · ' +
      source(r.paper, r.page) +
      "</small><h3>" +
      (r.model ? "Cách hiểu gợi ý" : "Gợi ý tự đọc") +
      "</h3><p>" +
      esc(r.explanation) +
      "</p><p><b>Giới hạn</b> · " +
      esc(r.limit) +
      '</p><p class="probe">' +
      esc(r.question) +
      '</p><div id="sourceWarnings">' +
      (comment === val("comment") ? warnings(r) : "") +
      "</div></div>";
    box.scrollIntoView({ block: "center" });
  } catch (e) {
    if (box.isConnected) {
      box.replaceChildren();
      throw e;
    }
  }
}
function warnings(c) {
  return (c.warnings || [])
    .map((x) => '<p class="source-alert">' + esc(x) + "</p>")
    .join("");
}
export function assessment(c) {
  return (
    "<p><b>Đánh giá của bạn</b> · " +
    esc(positions[c.relation] || positions.pending) +
    "</p>" +
    (c.limit ? "<p>Giới hạn · " + esc(c.limit) + "</p>" : "") +
    warnings(c)
  );
}
