import { groundedAnswer } from "./row-source.js";
import {
  $,
  esc,
  dlg,
  s,
  modal,
  btn,
  text,
  source,
  fetchProject,
  showModelReply,
  val,
  error,
} from "./ui.js";
let active;
export function chat() {
  const history = s.chat
    .slice(-6)
    .map(
      (m) =>
        '<section><div class="hint">' +
        esc(m.q) +
        "</div><small>" +
        esc(
          m.stats.filtered
            ? "Gợi ý có sẵn · đã lọc bản nháp"
            : m.stats.model
              ? "Bản nháp từ " + m.stats.model
              : "Hướng dẫn có sẵn",
        ) +
        " · " +
        esc(m.work || s.stages[m.stage][0]) +
        "</small>" +
        groundedAnswer(
          m,
          '<p class="answer">' +
            esc(m.text).replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>") +
            "</p>",
        ) +
        (m.proposal_hash && m.proposal_hash === s.doc?.hash
          ? "<details><summary>Nguồn ngữ cảnh · Đề xuất gốc</summary><p>" +
            esc(s.doc.summary) +
            "</p>" +
            (m.proposal_rows || [])
              .map(
                (row) =>
                  "<small>Bảng thứ " +
                  esc(row.table) +
                  " · hàng " +
                  esc(row.row) +
                  "</small><blockquote>" +
                  esc(row.quote) +
                  "</blockquote>",
              )
              .join("") +
            "<p>RQ4 · " +
            esc(s.doc.questions[3][2]) +
            '</p><a href="/proposal">Tải bản Word để đối chiếu</a></details>'
          : "") +
        (m.hits.length
          ? "<small>Đoạn tìm theo từ khóa · Hãy kiểm tra mức liên quan trước khi trích dẫn.</small>"
          : "") +
        m.hits
          .map(
            (h) =>
              "<details><summary>" +
              esc(s.books[h.id]?.name) +
              " · tr. " +
              h.page +
              "</summary>" +
              source(h.id, h.page) +
              "<blockquote>" +
              esc(h.quote) +
              "</blockquote></details>",
          )
          .join("") +
        "</section>",
    )
    .join("");
  modal(
    "Hỏi trợ lý",
    "<small>" +
      esc(s.guide?.work.title || s.stages[s.stage][0]) +
      "</small>" +
      history +
      '<div id="reply" aria-live="polite"></div>' +
      text("question", "Bạn đang vướng ở đâu?", "", 3) +
      '<label><input type="checkbox" id="details"> Giải thích chi tiết thay vì trả lời ngắn</label><div class="actions">' +
      btn("Gửi câu hỏi →", "ask", "", false) +
      btn("Dừng trả lời", "stop") +
      "</div>",
  );
  $("[data-do=stop]").hidden = true;
  $("#question").maxLength = 1600;
  $("#question").focus();
}
export function stop() {
  active?.abort();
}
// A queued close from the previous dialog may arrive after a new chat opens.
dlg.addEventListener("close", () => {
  if (!dlg.open) stop();
});
export async function ask(inline = false) {
  const q = val(inline ? "say" : "question").trim();
  if (!q) throw Error("Nhập câu hỏi trước khi gửi.");
  const controller = new AbortController();
  active = controller;
  const box = $(inline ? "#liveReply" : "#reply"),
    button = $("[data-do=stop]"),
    input = $(inline ? "#say" : "#question");
  button.hidden = false;
  if (!inline) $("[data-do=ask]").disabled = true;
  input.readOnly = true;
  const start = Date.now();
  const tick = () =>
    (box.textContent =
      "Đang xử lý · " + Math.round((Date.now() - start) / 1000) + " giây");
  tick();
  const timer = setInterval(tick, 1000);
  button.scrollIntoView({ block: "nearest" });
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Mentor": "1" },
      body: JSON.stringify({
        rev: s.rev,
        q,
        detailed: !inline && $("#details").checked,
      }),
      signal: controller.signal,
    });
    if (!response.ok)
      throw Error((await response.json()).detail || "Thử lại câu hỏi.");
    let buffer = "";
    const r = response.body.pipeThrough(new TextDecoderStream()).getReader();
    while (true) {
      const chunk = await r.read();
      if (chunk.done) break;
      buffer += chunk.value;
      const rows = buffer.split("\n");
      buffer = rows.pop();
      for (const row of rows) {
        const part = JSON.parse(row);
        if (part.error) throw Error(part.error);
        if (part.text) {
          clearInterval(timer);
          box.textContent = part.text;
        }
        if (part.done) {
          await fetchProject();
          const stats = s.chat.at(-1)?.stats;
          if (!stats?.local && !stats?.filtered) showModelReply(stats?.model);
          if (inline) return true;
          if (box.isConnected && dlg.open && !controller.signal.aborted) {
            chat();
            const latest = $("#panel section:last-of-type");
            latest?.scrollIntoView({ block: "start" });
          }
          return;
        }
      }
    }
    throw Error("Luồng trả lời bị ngắt. Hãy thử lại.");
  } catch (e) {
    box.textContent = controller.signal.aborted
      ? "Đã dừng. Bạn có thể sửa và gửi lại."
      : "";
    if (!controller.signal.aborted) error(e);
  } finally {
    clearInterval(timer);
    button.hidden = true;
    input.readOnly = false;
    if (!inline && input.isConnected) $("[data-do=ask]").disabled = false;
    if (active === controller) active = null;
  }
}
