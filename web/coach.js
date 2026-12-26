import { groundedAnswer } from "./row-source.js";
import {
  $,
  s,
  esc,
  btn,
  field,
  text,
  val,
  modal,
  api,
  fetchProject,
  showModelReply,
  error,
} from "./ui.js";
import { saveDraft } from "./drafts.js";
import { ask } from "./chat.js";

const routes = {
  observe: "Mô tả điều quan sát được",
  read: "Đọc và đối chiếu nguồn",
  results: "Kiểm tra số liệu",
  compare: "So sánh hai cách làm",
};
const clip =
  '<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M20 11 11 20a6 6 0 0 1-8-9l9-9a4.5 4.5 0 0 1 6 6L9 17a2.5 2.5 0 0 1-3.5-3.5l8-8"/></svg>';

export function thread(g) {
  const recent = s.chat.slice(-2);
  return (
    '<div class="thread">' +
    (s.chat.length > 2 ? btn("Xem thêm trao đổi", "past") : "") +
    recent
      .map(
        (m) =>
          '<div class="said">' +
          esc(m.q) +
          '</div><div class="reply"><small>Atlas · ' +
          (m.stats?.label ? esc(m.stats.label) + " · " : "") +
          (m.stats?.model
            ? "Gợi ý từ mô hình"
            : m.stats?.filtered
              ? "Cần đối chiếu"
              : m.stats?.local
                ? "Từ hồ sơ của bạn"
                : "Hướng dẫn có sẵn") +
          "</small>" +
          groundedAnswer(m, '<p class="answer">' + esc(m.text) + "</p>") +
          "</div>",
      )
      .join("") +
    "</div>"
  );
}
export function composer(g) {
  const start = g.work.key === "topic";
  return (
    '<div id="liveReply" role="status"></div><form id="compose"><textarea id="say" maxlength="1500" rows="' +
    (start ? 3 : 2) +
    '" aria-label="Trao đổi với Atlas" placeholder="' +
    (start
      ? "Kể mình nghe điều bạn quan tâm, hoặc gửi đề xuất để cùng đọc…"
      : "Hỏi thêm về việc đang làm…") +
    '"></textarea><div class="compose-bar">' +
    (start
      ? '<input id="proposalFile" hidden type="file" accept=".docx,.pdf,.txt"><button type="button" class="attach" data-do="attach">' +
        clip +
        " Gửi đề xuất</button>"
      : "<small>Hỏi giữa chừng, vẫn giữ việc đang làm</small>") +
    '<button id="send" type="submit">Gửi <span aria-hidden="true">↑</span></button><button type="button" data-do="stop" hidden>Dừng</button></div></form>' +
    (start
      ? '<div class="file-info">DOCX, PDF có chữ hoặc TXT · Tối đa 8 MB · Lưu trên máy</div>'
      : "")
  );
}
export function options(g) {
  if (!g.options?.length) return "";
  return (
    '<div class="paths">' +
    g.options
      .map(
        (o, i) =>
          '<section class="path-option"><small>' +
          esc(routes[o.track]) +
          "</small><h3>" +
          esc(o.title) +
          "</h3><p>" +
          esc(o.why) +
          "</p><p><b>Thử ngay</b> · " +
          esc(o.step) +
          "</p>" +
          (o.risk
            ? '<details class="tradeoff"><summary>Cân nhắc trước khi chọn</summary><p>' +
              esc(o.question) +
              "</p><p>" +
              esc(o.risk) +
              "</p></details>"
            : "") +
          "<div>" +
          btn("Chọn và chỉnh sửa", "pick", i, false) +
          btn("Bỏ hướng này", "reject_one", i) +
          "</div></section>",
      )
      .join("") +
    "</div>" +
    field(
      "skipReason",
      "Nếu bỏ hướng, bạn có thể nói lý do để mình gợi ý sát hơn",
      "",
    ) +
    btn("Chưa phù hợp, tìm hướng khác", "reject_all")
  );
}
export function intake(g, tip, manual) {
  const doc = g.document;
  const fresh = !s.chat.length && !doc && !g.claims.length;
  const heading = fresh
    ? "Hôm nay bạn muốn tìm hiểu gì?"
    : "Cùng tìm một hướng vừa sức";
  return (
    '<div class="intro-coach ' +
    (fresh ? "first" : "") +
    '"><div class="byline"><span aria-hidden="true">✧</span> Atlas · Đồng hành nghiên cứu</div><h1 tabindex="-1">' +
    heading +
    "</h1>" +
    (fresh
      ? '<p class="purpose">Bạn có thể bắt đầu từ một điều còn băn khoăn. Mình sẽ cùng bạn tìm việc đầu tiên có thể làm được.</p>'
      : "") +
    (doc
      ? '<details class="extract"><summary>Đề xuất đã gửi · ' +
        esc(doc.name) +
        "</summary><small>Trích từ tệp bạn gửi · " +
        (doc.truncated ? "Chỉ lấy 12.000 ký tự đầu" : "Văn bản đã trích xuất") +
        " · Gợi ý ban đầu dùng tối đa 4.500 ký tự đầu.</small><blockquote>" +
        esc(doc.excerpt) +
        "</blockquote></details>"
      : "") +
    (g.claims.length
      ? '<div class="from-notes"><small>Từ sổ tay của bạn</small><p>' +
        esc(g.claims.at(-1).comment) +
        "</p>" +
        btn("Gợi ý hướng từ ghi chép", "fromNotes") +
        "</div>"
      : "") +
    thread(g) +
    tip +
    options(g) +
    composer(g) +
    '<div class="starts">' +
    (fresh
      ? btn("Tôi chưa có đề tài", "explore") +
        btn("Tôi muốn đọc bài báo", "starter", "read") +
        btn("Tôi đã có kết quả", "starter", "results")
      : btn("Gợi ý hướng từ cuộc trao đổi", "explore")) +
    "</div>" +
    '<details id="manual"><summary>Tôi đã có ý tưởng và muốn so sánh hai cách</summary>' +
    manual +
    "</details></div>"
  );
}
export function focusCard(g) {
  const last = g.progress?.at(-1);
  return (
    '<div class="focus-card">' +
    (last
      ? '<small>Bạn đã ghi lại</small><blockquote id="latest">' +
        esc(last.text) +
        "</blockquote>"
      : "") +
    "<h3>" +
    esc(g.work.hint) +
    "</h3>" +
    (g.paused
      ? btn("Tiếp tục việc này", "resume", "", false)
      : (g.track === "read" ? btn("Mở tài liệu", "desk", "source") : "") +
        text(
          "journal",
          "Ghi lại điều bạn vừa kiểm tra hoặc muốn hỏi người hướng dẫn",
          "",
          3,
        ) +
        btn("Lưu vào sổ tay", "progress", "", false) +
        btn("Để sau", "pause") +
        (last
          ? btn(
              "Thử nhìn cách khác",
              "perspective",
              "Thử nhìn cách khác về ghi chép gần nhất của tôi. Điều gì có thể khiến mình đổi ý?",
            )
          : "")) +
    "</div>"
  );
}
export function planLine(g) {
  if (!g.profile) return "";
  return (
    '<div class="plan-line"><span>' +
    esc(
      [g.profile.time, g.profile.resources].filter(Boolean).join(" · ") ||
        "Thời gian và dữ liệu của bạn",
    ) +
    "</span>" +
    btn("Điều chỉnh", "budget") +
    "</div>"
  );
}
function limits(time = "", resources = "") {
  return (
    field("available", "Thời gian bạn có", time) +
    field("assets", "Dữ liệu và thiết bị sẵn có", resources)
  );
}
export function pick(index) {
  const o = s.guide.options[index];
  modal(
    "Bạn muốn giữ lại điều gì?",
    text("picked", "Chủ đề hoặc câu hỏi của bạn · có thể sửa", o.title, 2) +
      '<label>Cách bắt đầu<select id="route">' +
      Object.entries(routes)
        .map(
          ([k, v]) =>
            '<option value="' +
            k +
            '" ' +
            (k === o.track ? "selected" : "") +
            ">" +
            v +
            "</option>",
        )
        .join("") +
      "</select></label>" +
      limits(s.guide.limits?.time, s.guide.limits?.resources) +
      "<small>Chỉ chủ đề và điều kiện bạn đồng ý mới được dùng để lập kế hoạch.</small><p>" +
      btn("Lưu hướng này và bắt đầu", "choose", index, false) +
      "</p>",
  );
}
export function budget() {
  const g = s.guide;
  modal(
    "Điều chỉnh kế hoạch",
    limits(g.profile.time, g.profile.resources) +
      '<label>Phạm vi phiên này<select id="pace"><option value="normal">Theo việc hiện tại</option><option value="short">Thu nhỏ còn một chi tiết</option></select></label><p>Atlas sẽ lưu điều kiện cũ trong sổ tay.</p>' +
      btn("Cập nhật kế hoạch", "saveBudget", "", false),
  );
  $("#pace").value = g.profile.pace || "normal";
}
export function memory(g) {
  return (
    (g.profile
      ? "<p>" +
        esc([g.profile.time, g.profile.resources].filter(Boolean).join(" · ")) +
        "</p>"
      : "") +
    (g.choice
      ? "<details><summary>Gợi ý ban đầu</summary><p>" +
        esc(g.choice.title) +
        " · " +
        esc(g.choice.why) +
        "</p></details>"
      : "") +
    (g.changes?.length
      ? "<details><summary>Điều kiện trước đây</summary>" +
        g.changes
          .map((p) => "<p>" + esc(p.time) + " · " + esc(p.resources) + "</p>")
          .join("") +
        "</details>"
      : "") +
    (g.progress?.length
      ? "<h3>Ghi chép của bạn</h3>" +
        g.progress.map((m) => "<p>" + esc(m.text) + "</p>").join("")
      : "") +
    (g.profile ? "<h3>Việc tiếp theo</h3><p>" + esc(g.work.hint) + "</p>" : "")
  );
}

let busy = false;
export async function converse(render, mode = "", file = null) {
  if (busy) return;
  const start = s.guide.work.key === "topic";
  const q = val("say").trim();
  const request =
    (mode === "notes" ? "Gợi ý hai hướng từ ghi chép gần nhất của tôi." : q) ||
    (file
      ? "Đọc đề xuất này và giúp tôi tìm hai hướng có thể bắt đầu."
      : s.chat.length
        ? "Tìm hai hướng từ điều chúng ta vừa trao đổi."
        : "Tôi chưa có đề tài. Hãy giúp tôi tìm một hướng nhỏ.");
  const planning =
    start &&
    mode !== "ask" &&
    (file ||
      mode === "notes" ||
      mode === "clarify" ||
      mode === "plan" ||
      (!s.chat.length &&
        /^(em |tôi |mình )?chưa (có đề tài|biết bắt đầu từ đâu)[.!? ]*$/i.test(
          q,
        )) ||
      (!s.guide.options?.length &&
        !/(^|\s)(giải thích|nghĩa là|là gì|phản biện|khoảng trống|kiểm chứng|kiểm tra trích dẫn|làm đến đâu|đọc giúp|phân tích kết quả|nhanh hơn)|^(tại sao|vì sao)|\d\s*%|\?$/i.test(
          q,
        )) ||
      /gợi ý hướng|hướng khác|chọn đề tài/i.test(q));
  busy = true;
  const input = $("#say"),
    main = $("#main"),
    output = $("#liveReply");
  const disable = [
    ...document.querySelectorAll(
      "nav button,#main [data-do]:not([data-do=stop]),#send,#chat,#archive",
    ),
  ].filter((b) => !b.disabled);
  for (const b of disable) b.disabled = true;
  input.readOnly = true;
  output.textContent = "Mình đang xem lại những gì bạn vừa gửi…";
  try {
    if (file) {
      const form = new FormData();
      form.append("rev", s.rev);
      form.append("file", file);
      const meta = await api("/api/idea-file", form);
      s.rev = meta.rev;
      output.textContent =
        "Đã lưu " + meta.name + ". Mình đang tìm hướng từ văn bản trong tệp…";
    }
    if (planning) {
      const result = await api("/api/directions", {
        q: request,
        from_notes: mode === "notes",
        rev: s.rev,
        clarify:
          mode === "clarify" ||
          (!file &&
            !s.chat.length &&
            /^(em |tôi |mình )?chưa (có đề tài|biết bắt đầu từ đâu)[.!? ]*$/i.test(
              q,
            )),
      });
      await fetchProject();
      if (result.stats.model) showModelReply(true);
    } else if (!(await ask(true))) return;
    if (mode !== "notes") input.value = "";
    saveDraft(main);
    render();
    const latest = $(".thread .reply:last-child") || $("#compose");
    if (latest) latest.scrollIntoView({ block: "start" });
  } catch (e) {
    output.textContent = "";
    error(e);
  } finally {
    for (const b of disable) b.disabled = false;
    input.readOnly = false;
    busy = false;
  }
}
