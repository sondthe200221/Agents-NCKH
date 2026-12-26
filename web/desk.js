import { reviewTools } from "./review.js";
import { composer, intake, planLine, thread } from "./coach.js";
import { inquiryCard, personalNotes, personalLibrary } from "./inquiry.js";
import { $, s, esc, btn, val, link, modal, dlg, text } from "./ui.js";
import { restoreDraft } from "./drafts.js";
import { activity } from "./lessons.js";
import { reading, showPage } from "./reader.js";
import { chat, ask } from "./chat.js";

export const classic = new URLSearchParams(location.search).has("classic");
const icons = {
  now: '<path d="m12 2 2.6 7.4L22 12l-7.4 2.6L12 22l-2.6-7.4L2 12l7.4-2.6Z"/>',
  notes:
    '<rect x="5" y="3" width="15" height="18" rx="2"/><path d="M9 3v18m4-13h4m-4 4h3"/>',
  source: '<path d="M12 6Q7 2 2 5v14q5-3 10 1 5-4 10-1V5q-5-3-10 1v14"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 4 3q-1 0-1 2m0 2v1"/>',
  back: '<path d="M3 11a9 9 0 1 1 2 7M3 5v6h6m3-4v6l4 2"/>',
};
const icon = (key) =>
  '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round">' +
  icons[key] +
  "</svg>";
function openCount(g) {
  return (
    g.personal ? [g.open] : [g.open, s.open_reads, s.pending_tasks]
  ).reduce((n, o) => n + Object.keys(o || {}).length, 0);
}
function outputs(g) {
  return [
    g.trial && "Phép thử hai đơn",
    g.transfer && "Thử lại với ba đơn",
    g.explanation && "Lời giải thích của bạn",
    s.stage >= 2 && "Câu hỏi và giả thuyết",
    Object.keys(s.evidence).length > 0 &&
      Object.keys(s.evidence).length + " bài đã đối chiếu",
    s.stage >= 6 && "Thiết kế v" + s.protocols.length,
    s.tasks.length &&
      s.tasks.filter((t) => !t.status || t.status === "checked").length +
        " việc tự kiểm tra",
    s.stage === 8 && "Dàn ý",
  ].filter(Boolean);
}
function notebook(g) {
  const p = g.profile,
    items = outputs(g);
  modal(
    "Sổ tay của tôi",
    '<div class="row">' +
      link("Tải sổ tay Markdown", "/export/study") +
      (s.stage === 8 ? link("Tải dàn ý", "/export/report") : "") +
      "</div>" +
      (p
        ? "<h3>Điều bạn muốn làm</h3><p>" +
          [p.goal, p.time, p.resources].map(esc).join(" · ") +
          "</p>"
        : "") +
      "<h3>Sản phẩm đã lưu</h3><p>" +
      esc(
        items.join(" · ") ||
          "Mình sẽ lưu sản phẩm đầu tiên khi bạn thử bài toán.",
      ) +
      "</p>" +
      (g.trial
        ? "<p>Minh họa · Tổng cũ 140, sau khi loại khoản hoàn tiền còn 100.</p>"
        : "") +
      (g.explanation
        ? "<blockquote>" + esc(g.explanation) + "</blockquote>"
        : "") +
      (s.stage >= 2
        ? "<h3>Câu hỏi đã chọn</h3><p>" + esc(s.fields.rq) + "</p>"
        : "") +
      "<h3>Các quyết định có thể xem lại</h3>" +
      s.stages
        .slice(0, s.stage + (s.done ? 1 : 0))
        .map(([title], i) => btn(esc(title), "stage", i))
        .join(" ") +
      "<p>Nháp ở trình duyệt này. Các nội dung bạn duyệt và câu hỏi đã lưu nằm trong hồ sơ trên máy.</p><h3>Những lần bạn đã thử</h3>" +
      (g.events || [])
        .slice()
        .reverse()
        .map(
          (e) =>
            "<details><summary>" +
            esc(e.title) +
            " · " +
            esc(
              {
                start: "Bắt đầu",
                help: "Cần giúp",
                sample: "Xem mẫu",
                resolve: "Đã làm rõ",
                commit: "Đã duyệt",
                useful: "Cách giải thích hữu ích",
                prioritize: "Ưu tiên bài khác",
                defer: "Để sau",
              }[e.event] || "Đã thử",
            ) +
            "</summary><small>" +
            esc(new Date(e.at).toLocaleString("vi-VN")) +
            "</small><p>" +
            esc(e.answer) +
            "</p><p>" +
            esc(e.reply) +
            "</p></details>",
        )
        .join(""),
  );
}
function doubts(g) {
  const qs = Object.entries(g.open)
    .map(
      ([key, note]) =>
        '<section class="card"><h3>' +
        esc(g.events.find((e) => e.work === key)?.title) +
        "</h3><p>" +
        esc(note) +
        "</p>" +
        text("clear-" + key, "Bạn đã làm rõ được gì?", "", 2) +
        btn("Lưu lời giải thích", "resolve", key) +
        "</section>",
    )
    .join("");
  const others = g.personal
    ? ""
    : Object.entries(s.open_reads || {})
        .map(([k, n]) => "<p>" + esc(s.books[k].name) + " · " + esc(n) + "</p>")
        .join("") +
      Object.entries(s.pending_tasks || {})
        .map(([i, n]) => "<p>" + esc(s.todo[i][0]) + " · " + esc(n) + "</p>")
        .join("");
  modal(
    "Điều còn vướng",
    qs +
      (others
        ? others +
          "<small>Mở lại phiếu đọc hoặc thẻ tương ứng để tự kiểm tra. Nếu đã duyệt, xem tác động trong sổ tay trước khi sửa.</small>"
        : "") +
      (!qs && !others
        ? "<p>Bạn chưa ghi câu hỏi nào. Hãy chọn “Tôi đang vướng” ngay tại việc đang làm.</p>"
        : ""),
  );
}
function materials() {
  modal(
    "Tài liệu của đề tài",
    '<section class="card"><h3>Đề xuất · Version-Aware Text2SQL</h3><p>' +
      esc(s.doc.summary) +
      "</p>" +
      link("Mở tệp Word gốc", "/proposal") +
      "<details><summary>Câu hỏi RQ2 trong đề xuất</summary><p>" +
      esc(s.doc.questions[1][2]) +
      "</p></details></section>" +
      Object.values(s.books)
        .map(
          (b) =>
            '<section class="card"><h3>' +
            esc(b.name) +
            "</h3><p>" +
            esc(b.use) +
            "</p>" +
            link("Mở PDF · " + b.count + " trang", "/pdf/" + b.id) +
            "</section>",
        )
        .join(""),
  );
}
function context(g) {
  const p = g.profile,
    key = g.work.key;
  if (g.personal)
    return ["metric", "review", "reflect", "focus"].includes(key)
      ? "Chủ đề của bạn · " + g.answers.topic
      : "";
  if (key === "welcome") return "";
  if (key === "predict")
    return (
      (p.goal === "Tìm hiểu đề xuất Text2SQL"
        ? ""
        : "Mục tiêu của bạn · " + p.goal.replace(/[.]$/, "") + ". ") +
      (p.level === "new"
        ? "Hãy tính bằng tay. Mình sẽ chạy SQL, tức câu lệnh hỏi dữ liệu, sau khi bạn đoán."
        : "Bạn thử tính tay trước. Mình sẽ chạy SUM trên cùng dữ liệu.")
    );
  if (key === "design" && p)
    return (
      "Điều kiện của bạn · " +
      p.time +
      " · " +
      p.resources +
      ". Hãy thử trên một cơ sở dữ liệu nhỏ trước khi mở rộng."
    );
  if (key === "done" && s.runs.at(-1)?.origin === "illustrative")
    return "Bạn đã tập đọc kết quả mẫu. Để thử với dữ liệu của mình, mở Sổ tay, xem lại thiết kế và chọn thí nghiệm do bạn thực hiện.";
  if (key === "library")
    return "Bạn vừa chọn cách đo mức dùng sai. Mình đề nghị tìm xem các tác giả đã kiểm tra kết quả SQL bằng cách nào.";
  if (key === "task" && s.pending_tasks?.[s.tasks.length])
    return "Bạn còn vướng ở đây. Mở ví dụ bên dưới rồi thử lại trên dữ liệu của mình.";
  if (key === "task" && p && !s.tasks.length)
    return (
      "Theo điều kiện của bạn · " +
      p.resources +
      " · " +
      p.time +
      ". Hãy bắt đầu bằng một cơ sở dữ liệu nhỏ. Nếu chưa có dữ liệu, mình đề nghị xem kết quả mẫu."
    );
  const list = outputs(g);
  return list.length ? "Đã lưu · " + list.slice(-2).join(" · ") : "";
}
export function desk(body, pending) {
  const g = s.guide,
    w = g.work,
    key = w.key,
    total = openCount(g);
  document.body.classList.add("guided");
  $("#meter").hidden = true;
  const own = g.personal;
  $(".project").textContent = own
    ? g.answers.topic || "Đề tài của tôi"
    : key === "welcome"
      ? "Bắt đầu nghiên cứu"
      : "Version-Aware Text2SQL";
  $("#count").textContent = own
    ? key === "topic"
      ? "Đang tìm hướng"
      : key === "focus"
        ? g.paused
          ? "Tạm dừng"
          : "Đang tìm hiểu"
        : g.approved
          ? "Đã duyệt câu hỏi"
          : "Đang tìm cách kiểm tra"
    : key === "welcome"
      ? "Chọn cách bắt đầu"
      : "Đề xuất mẫu";
  $(".cap").textContent = own
    ? "Sổ nghiên cứu"
    : key === "welcome"
      ? "Atlas"
      : "Ví dụ thực hành";
  $("nav").innerHTML = [
    [
      "now",
      key === "topic"
        ? "Trò chuyện"
        : key === "welcome"
          ? "Việc hiện tại"
          : "Tiếp tục việc hiện tại",
    ],
    ["notes", "Sổ tay của tôi"],
    ["source", "Tài liệu"],
    ["help", "Còn vướng · " + total],
    ...(key === "welcome" && !s.has_personal
      ? []
      : [["back", own ? "Thử ví dụ mẫu" : "Đề tài của tôi"]]),
  ]
    .map(
      ([k, label]) =>
        '<button data-do="desk" data-arg="' +
        k +
        '" class="' +
        (k === "now" ? "active" : "") +
        '">' +
        icon(k) +
        label +
        "</button>",
    )
    .join("");
  $("#archive").innerHTML = icon("back") + "Nhật ký và sao lưu";
  $("#crumb").textContent = own
    ? "Phòng nghiên cứu   /   Đề tài của tôi"
    : key === "welcome"
      ? "Phòng nghiên cứu"
      : "Ví dụ thực hành   /   Text2SQL";
  const main = $("#main");
  main.dataset.paper = "guide-" + w.id;
  const tip = g.feedback
    ? '<div class="notice" role="status"><b>Thử theo cách này</b><br>' +
      esc(g.feedback) +
      (g.profile && [w.hint, w.example].includes(g.feedback)
        ? g.profile.helpful === (g.feedback === w.example ? "example" : "hint")
          ? "<br><small>Đã ghi nhớ cách giải thích này. Câu hỏi còn mở cho đến khi bạn tự giải thích.</small>"
          : "<br>" + btn("Cách giải thích này giúp tôi", "useful")
        : "") +
      "</div>"
    : "";
  const help =
    '<div class="tools">' +
    btn("Tôi đang vướng", "guideHelp") +
    btn("Cho tôi xem mẫu", "guideSample") +
    "</div>";
  const prompt =
    '<form id="speak"><input id="say" maxlength="1500" aria-label="Hỏi Atlas về việc hiện tại" placeholder="' +
    (own && key === "topic"
      ? "Kể điều bạn quan tâm hoặc hỏi Atlas để chọn đề tài…"
      : "Hỏi mình điều bạn chưa hiểu…") +
    '" autocomplete="off"><button type="submit" aria-label="Gửi cho Atlas">↑</button></form>';
  main.innerHTML =
    own && key === "topic"
      ? intake(g, tip, inquiryCard(g))
      : '<div class="byline">' +
        icon("now") +
        " Atlas · " +
        (key === "welcome" ? "Buổi đầu nghiên cứu" : "Cùng làm tiếp") +
        '</div><h1 tabindex="-1">' +
        esc(w.title) +
        '</h1><p class="purpose">' +
        esc(w.why) +
        "</p>" +
        (context(g) ? '<p class="recap">' + esc(context(g)) + "</p>" : "") +
        (g.open[w.id]
          ? '<p class="recap">Bạn còn hỏi · ' +
            esc(g.open[w.id]) +
            " " +
            btn("Ghi điều đã hiểu", "desk", "help") +
            "</p>"
          : "") +
        tip +
        (!own && s.stage >= 4 ? pending : "") +
        (own && key !== "focus" && g.next_action
          ? '<p class="recap">Bạn đã hẹn · ' + esc(g.next_action) + "</p>"
          : "") +
        (own ? planLine(g) : "") +
        (own ? inquiryCard(g) + reviewTools(g) : activity(g, body)) +
        (key === "task" ? "" : help) +
        (own ? thread(g) + composer(g) : prompt) +
        (!own &&
        s.stage >= 2 &&
        !s.done &&
        !(s.stage >= 7 && s.runs.at(-1)?.origin === "illustrative")
          ? btn("Gợi ý bản nháp cho việc này", "draft")
          : "");
  $("#saved").textContent = "";
  if (key === "welcome" && g.editing_profile && g.profile) {
    for (const field of ["level", "time", "goal", "resources"])
      $("#" + field).value = g.profile[field];
    $("[data-do=begin]").hidden = true;
    $("#preferences").hidden = false;
  }
  restoreDraft(main);
  if (
    key === "topic" &&
    (val("note") ||
      val("resources") ||
      val("time") ||
      g.feedback?.startsWith("Chưa có đề tài"))
  )
    $("#manual").open = true;
  if (key === "topic" && (val("resources") || val("time")))
    $("#limits").open = true;
  if (key === "design" && val("mode") === "user_upload") $("#spec").open = true;
  if (key === "welcome" && (val("time") || val("goal") || val("resources")))
    $("#preferences").hidden = false;
  if (
    key === "design" &&
    !s.protocols.length &&
    g.profile &&
    !$("#saved").textContent &&
    (g.profile.resources !== "Máy cá nhân" ||
      g.profile.time !== "Chưa rõ thời hạn")
  )
    $("#resources").value =
      g.profile.resources +
      " · " +
      g.profile.time +
      " · Thử bộ nhỏ trước khi mở rộng.";
  if (key === "task" && s.pending_tasks?.[s.tasks.length])
    $(".sample").open = true;
  const draft = $("[data-do=draft]");
  if (draft) draft.hidden = !$("#status").classList.contains("on");
}
export function openDesk(a) {
  $("aside").classList.remove("show");
  if (a === "notes")
    return s.guide.personal ? personalNotes(s.guide) : notebook(s.guide);
  if (a === "help") return doubts(s.guide);
  if (a === "source")
    return s.guide.personal ? personalLibrary(s.guide) : materials();
  dlg.close();
  $("h1").focus();
  window.scrollTo(0, 0);
}
export function question(q) {
  chat();
  $("#question").value = q;
  return ask();
}
export async function focusSource(index) {
  const k = s.guide.work.focus;
  reading(k);
  if (
    s.books[k].notes[index] &&
    !val("comment") &&
    !$("#saved").textContent.includes("mở nháp")
  )
    await showPage(index);
}
