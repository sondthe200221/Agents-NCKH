import { readFields, bindPassage, assessment } from "./reading-help.js";
import { reviewNotes, reportCard } from "./review.js";
import {
  $,
  s,
  api,
  showModelReply,
  esc,
  btn,
  text,
  field,
  card,
  link,
  modal,
  val,
  source,
} from "./ui.js";
import { focusCard, memory } from "./coach.js";
import { restoreDraft } from "./drafts.js";
import { showPage } from "./reader.js";

const next = (label) => btn(label, "inquiry", "", false);
const decision = (g) =>
  g.approved
    ? "<h3>Câu hỏi đã duyệt</h3><p>" +
      esc(g.approved.question) +
      "</p><h3>Điều khiến bạn xem lại dự đoán</h3><p>" +
      esc(g.approved.counter) +
      "</p>"
    : "";
function design(g) {
  const a = g.answers;
  return [
    a.topic && ["Bạn quan tâm", a.topic],
    a.baseline && ["So sánh", a.baseline + " ↔ " + a.alternative],
    a.metric && [
      "Cách kiểm",
      a.metric +
        " · " +
        (a.direction === "less" ? "càng ít càng tốt" : "càng nhiều càng tốt"),
    ],
    a.control && ["Giữ như nhau", a.control],
  ]
    .filter(Boolean)
    .map(
      ([label, content]) =>
        "<p><b>" + label + "</b> · " + esc(content) + "</p>",
    )
    .join("");
}
export function inquiryCard(g) {
  const a = g.answers,
    key = g.work.key;
  const constraints = [g.profile?.time, g.profile?.resources]
    .filter(Boolean)
    .map(esc)
    .join(" · ");
  switch (key) {
    case "report":
      return reportCard(g);
    case "focus":
      return focusCard(g);
    case "topic":
      return card(
        text("note", "Bạn muốn tìm hiểu điều gì?", "", 2) +
          '<details id="limits"><summary>Thời gian và thiết bị bạn có (nếu đã biết)</summary>' +
          field("time", "Bạn còn bao nhiêu thời gian?") +
          field("resources", "Bạn có thiết bị hoặc dữ liệu gì?") +
          "</details>" +
          '<label><input type="checkbox" id="suggest" checked> Khi model trên máy sẵn sàng, gợi ý cho tôi một phép so sánh.</label>' +
          next("Cùng tìm cách kiểm tra →"),
      );
    case "compare":
      return card(
        "<p>Hãy thử nghĩ về một lần cụ thể. Trước đây bạn làm thế nào và muốn thử điều gì khác?</p>" +
          '<div id="idea" aria-live="polite">' +
          btn("Gợi ý dựa trên đề tài của tôi", "idea") +
          "</div>" +
          field("baseline", "Cách bạn dùng làm mốc") +
          field("alternative", "Cách mới muốn thử") +
          next("Tìm cách đo sự khác biệt →"),
      );
    case "metric":
      return card(
        (constraints
          ? "<p>Điều kiện của bạn · " +
            constraints +
            ". Mình đề nghị thử với dữ liệu sẵn có trước.</p>"
          : "") +
          field("metric", "Bạn sẽ đếm hoặc đo điều gì?") +
          '<label>Kết quả tốt hơn khi nào?<select id="direction"><option value="">Chọn hướng thay đổi</option><option value="less">Khi số đo giảm</option><option value="more">Khi số đo tăng</option></select></label>' +
          field("control", "Điều gì phải giống nhau để so sánh công bằng?") +
          next("Xem câu hỏi mình vừa xây dựng →"),
      );
    case "review":
      return card(
        "<small>Nháp dựa trên lời của bạn · Bạn quyết định nội dung cuối.</small>" +
          text("questionText", "Câu hỏi muốn thử", g.suggestion.question, 3) +
          "<p><b>Dự đoán</b> · " +
          esc(g.suggestion.hypothesis) +
          "</p><p><b>Giữ như nhau</b> · " +
          esc(a.control) +
          "</p>" +
          text("counter", "Kết quả nào khiến bạn xem lại dự đoán?", "", 2) +
          btn("Sửa cách đo", "changeOwn", "metric") +
          next("Tôi duyệt câu hỏi này →"),
      );
    case "pilot":
      return card(
        "<blockquote>" +
          esc(g.approved.question) +
          "</blockquote>" +
          design(g) +
          "<p>Ghi cả khi cách mới kém hơn. Nếu chưa có dữ liệu, có thể dừng ở đây và tải kế hoạch từ sổ tay.</p>" +
          text(
            "note",
            "Bạn đã thử trên trường hợp nào và thấy điều gì?",
            "",
            3,
          ) +
          next("Lưu ghi chép của tôi →"),
      );
    case "reflect":
      return card(
        "<h2>Ghi chép của bạn</h2><blockquote>" +
          esc(g.observation.text) +
          "</blockquote>" +
          "<p>Đây là quan sát ban đầu do bạn ghi lại. Chưa đủ để kết luận.</p>" +
          (g.claims.length
            ? "<p>Đã đối chiếu " +
              g.claims.length +
              " đoạn. Thử tìm một trường hợp cho kết quả ngược lại.</p>"
            : "") +
          btn("Đối chiếu thêm tài liệu", "desk", "source", false) +
          " " +
          btn("Xem sổ tay", "desk", "notes"),
      );
  }
}
export function inquiryData(g) {
  const key = g.work.key;
  const fields = {
    topic: ["note", "time", "resources"],
    compare: ["baseline", "alternative"],
    metric: ["metric", "direction", "control"],
    review: ["questionText", "counter"],
    pilot: ["note"],
  }[key];
  return [
    key === "review" ? "approve_plan" : key === "pilot" ? "record" : "answer",
    Object.fromEntries(fields.map((k) => [k, val(k)])),
  ];
}
function claims(g) {
  return g.claims
    .map(
      (c) =>
        "<blockquote>" +
        esc(c.quote) +
        "</blockquote>" +
        (s.books[c.paper]
          ? source(c.paper, c.page)
          : "Trang " + esc(c.page) + " · SHA-256 " + esc(c.paper)) +
        "<p>Nhận xét của bạn · " +
        esc(c.comment) +
        "</p>" +
        assessment(c),
    )
    .join("");
}
export function personalNotes(g) {
  const versions = g.versions
    .slice()
    .reverse()
    .map(
      (v, i) =>
        "<details><summary>Phiên bản " +
        (g.versions.length - i) +
        " · " +
        esc(new Date(v.at).toLocaleString("vi-VN")) +
        "</summary>" +
        design(v) +
        (v.progress || []).map((m) => "<p>" + esc(m.text) + "</p>").join("") +
        reviewNotes(v) +
        decision(v) +
        "<p>" +
        esc(v.observation?.text) +
        "</p>" +
        claims(v) +
        "</details>",
    )
    .join("");
  modal(
    "Sổ tay của tôi",
    link("Tải sổ tay Markdown", "/export/study") +
      (g.claims.length && !g.profile
        ? "<p>" +
          btn("Tìm hướng từ ghi chép này", "fromNotes", "", false) +
          "</p>"
        : "") +
      (design(g) ||
        "<p>Bạn chưa chọn chủ đề. Có thể bắt đầu bằng một khó khăn bạn gặp gần đây.</p>") +
      memory(g) +
      reviewNotes(g) +
      decision(g) +
      "<p>" +
      esc(g.observation?.text) +
      "</p>" +
      claims(g) +
      "<h3>Điều còn mở</h3><p>" +
      (Object.values(g.open).map(esc).join("<br>") ||
        "Chưa có câu hỏi nào được lưu.") +
      "</p>" +
      "<h3>Xem lại quyết định</h3>" +
      (g.answers.topic ? btn("Chủ đề", "changeOwn", "topic") : "") +
      (g.answers.baseline ? btn("So sánh", "changeOwn", "compare") : "") +
      (g.answers.metric ? btn("Cách đo", "changeOwn", "metric") : "") +
      (g.approved ? btn("Câu hỏi", "changeOwn", "review") : "") +
      versions,
  );
}
export function changeOwn(target) {
  modal(
    "Trước khi thay đổi",
    "<p>Bạn sẽ nhập lại " +
      {
        topic: "chủ đề và các phần sau",
        compare: "hai cách so sánh và cách đo",
        metric: "cách đo",
        review: "câu hỏi",
      }[target] +
      ".</p>" +
      "<p>Những quyết định sau đó, ghi chép thử và trao đổi hiện tại sẽ được giữ trong phiên bản trước. Bạn cần duyệt lại câu hỏi. Khi đổi chủ đề, các nhận xét và thắc mắc cũ cũng chuyển vào bản trước.</p>" +
      btn("Lưu phiên bản trước và sửa", "confirmOwn", target, false),
  );
}
export function personalLibrary(g) {
  modal(
    "Tài liệu của tôi",
    "<p>Chọn một PDF có văn bản trên máy. Mình sẽ mở trang để bạn tự đối chiếu một nhận định.</p>" +
      field("pdf", "PDF bạn có quyền sử dụng, tối đa 40 MB", "", "file") +
      btn("Thêm vào thư viện", "upload", "", false) +
      Object.values(s.books)
        .map((b) =>
          card(
            "<h3>" +
              esc(b.name) +
              "</h3>" +
              btn("Mở trang và ghi nhận xét", "ownRead", b.id) +
              " " +
              link("Mở PDF gốc", "/pdf/" + b.id),
          ),
        )
        .join("") +
      claims(g),
  );
}
export async function ownRead(id) {
  const b = s.books[id];
  modal(
    b.name,
    field("page", "Trang PDF · 1 đến " + b.count, "1", "number") +
      btn("Xem văn bản trang", "page") +
      '<div id="pageText"></div>' +
      readFields(id),
  );
  const dlg = $("dialog");
  dlg.dataset.paper = id;
  restoreDraft(dlg);
  bindPassage();
  await showPage();
}

export async function suggestComparison() {
  const box = $("#idea");
  if (!box) return;
  box.innerHTML =
    "<p>Mình đang tìm một phép so sánh trên máy. Bạn có thể tự nhập ngay.</p>";
  try {
    const { idea, stats } = await api("/api/inquiry/idea", { rev: s.rev });
    showModelReply(stats.model);
    if (!box.isConnected) return;
    box.innerHTML =
      '<div class="hint"><small>Gợi ý từ ' +
      esc(stats.model) +
      "</small><p>Cách làm mốc · <b>" +
      esc(idea.baseline) +
      "</b><br>Cách muốn thử · <b>" +
      esc(idea.alternative) +
      "</b></p><p>" +
      esc(idea.reason) +
      '</p><p class="first-try"><b>Thử ngay</b> · ' +
      esc(idea.first_try) +
      '</p><button type="button" class="secondary">Điền các ô còn trống</button></div>';
    box.querySelector("button").onclick = () => {
      for (const id of ["baseline", "alternative"]) {
        const field = $("#" + id);
        if (!field.value.trim()) {
          field.value = idea[id];
          field.dispatchEvent(new Event("input", { bubbles: true }));
        }
      }
      $("#baseline").focus();
    };
  } catch {
    if (box.isConnected)
      box.innerHTML =
        "<small>Chưa lấy được gợi ý. Bạn có thể tự nhập hai cách hoặc xem mẫu bên dưới.</small> " +
        btn("Thử lại", "idea");
  }
}
