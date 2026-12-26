import {
  $,
  esc,
  dlg,
  s,
  card,
  tag,
  text,
  field,
  btn,
  source,
  approve,
  list,
  modal,
  api,
  val,
  error,
} from "./ui.js";
import { saveDraft, restoreDraft } from "./drafts.js";

const relations = {
  support: "Ủng hộ",
  counter: "Phản bác",
  unclear: "Chưa rõ",
};
export function readingList(withApproval = true) {
  return (
    "<p>Thử một bài trước. Đọc đoạn gốc, diễn đạt lại rồi ghi một giới hạn. Nếu chưa rõ, lưu câu hỏi để quay lại.</p>" +
    list()
      .map((b) =>
        card(
          '<div class="row"><h2>' +
            esc(b.name) +
            "</h2>" +
            tag(
              s.open_reads?.[b.id]
                ? "Còn vướng"
                : s.read[b.id]
                  ? "Đã đối chiếu"
                  : b.role,
            ) +
            "</div><p>" +
            esc(b.use) +
            "</p><small>" +
            b.processed +
            "/" +
            b.count +
            " trang có văn bản · " +
            b.notes.length +
            " ghi chú · " +
            b.flagged.length +
            " trang cần rà</small><br>" +
            btn(
              s.read[b.id] ? "Xem lại hoặc thêm đoạn" : "Mở phiếu đọc",
              "reader",
              b.id,
              false,
            ),
        ),
      )
      .join("") +
    (withApproval ? approve("Lập ma trận bằng chứng →") : "")
  );
}
export function matrix() {
  return list()
    .map((b) => {
      const e = s.evidence[b.id];
      const items = e ? [...(e.extra || []), e] : [];
      const q = s.open_reads?.[b.id];
      return (
        "<details open><summary>" +
        esc(b.name) +
        " · " +
        esc(b.role) +
        "</summary>" +
        items
          .map(
            (v) =>
              "<blockquote>" +
              esc(v.quote) +
              "</blockquote>" +
              source(b.id, v.page) +
              " " +
              tag(relations[v.relation] || "Nhận xét") +
              "<p>" +
              esc(v.vi) +
              "</p>",
          )
          .join("") +
        (q ? '<p class="notice">Câu hỏi còn mở · ' + esc(q) + "</p>" : "") +
        "</details>"
      );
    })
    .join("");
}
export function reading(k) {
  const b = s.books[k],
    j = s.jobs[k],
    e = s.evidence[k] || b.notes[0];
  const tips = b.notes.length
    ? '<div class="hint"><b>Đọc trước</b> · ' +
      b.notes
        .slice(0, 2)
        .map((v, i) => btn(esc(v.section) + " · tr. " + v.page, "pick", i))
        .join(" ") +
      "<br>" +
      esc(b.use) +
      (b.name === "EvoSchema"
        ? " Tìm riêng bằng chứng về đổi quy tắc khi vẫn giữ nguyên cột."
        : "") +
      "</div>"
    : "";
  modal(
    b.name,
    tips +
      "<small>" +
      b.processed +
      "/" +
      b.count +
      " trang có văn bản. Kiểm tra hình và công thức trên PDF gốc. " +
      (b.flagged.length ? "Cần rà trang " + b.flagged.join(", ") : "") +
      "</small>" +
      (j
        ? "<p>Đã đọc bằng model " +
          j.completed +
          "/" +
          b.count +
          " · " +
          esc(j.error || j.status) +
          "</p>"
        : "") +
      (j?.status === "running"
        ? btn("Cập nhật tiến độ", "progress", k)
        : j?.status === "done"
          ? ""
          : $("#status").classList.contains("on")
            ? btn("Đọc từng trang với LocalAI", "read", k)
            : "<small>Chế độ hướng dẫn · Đọc thủ công hoặc xem ghi chú bên dưới.</small>") +
      "<h3>Ghi chú theo nguồn</h3>" +
      b.notes
        .map(
          (note, i) =>
            "<details><summary>" +
            (i + 1) +
            ". " +
            esc(note.section) +
            " · tr. " +
            note.page +
            "</summary><small>" +
            (note.stats ? "Bản nháp từ model" : "Phiếu mẫu soạn sẵn") +
            "</small><p>" +
            esc(note.vi) +
            "</p><blockquote>" +
            esc(note.quote) +
            '</blockquote><div class="row">' +
            source(k, note.page) +
            btn("Chọn đoạn", "pick", i) +
            "</div></details>",
        )
        .join("") +
      "<h3>Đưa vào ma trận</h3>" +
      field("page", "Trang PDF", e?.page || 1, "number") +
      btn("Xem văn bản trang", "page") +
      '<div id="pageText" aria-live="polite"></div>' +
      text("quote", "Đoạn nguyên văn", e?.quote, 4) +
      '<label>Liên hệ với câu hỏi<select id="relation">' +
      Object.entries(relations)
        .map(
          ([key, label]) =>
            '<option value="' +
            key +
            '" ' +
            ((e?.relation || "unclear") === key ? "selected" : "") +
            ">" +
            label +
            "</option>",
        )
        .join("") +
      "</select></label>" +
      text(
        "comment",
        "Bài thử điều gì, còn thiếu gì và liên quan thế nào đến RQ2?",
        s.open_reads?.[k] || s.read[k] || "",
      ) +
      "<small>Đổi đoạn sẽ thêm bằng chứng. Cùng đoạn sẽ cập nhật nhận xét. Nếu chưa hiểu, chọn “Tôi đang vướng” để lưu câu hỏi riêng.</small>" +
      '<div class="actions">' +
      btn("Tôi đang vướng", "openRead", k) +
      btn("Tôi đã đối chiếu", "review", k, false) +
      '</div><div id="readingHelp"></div>',
  );
  dlg.dataset.paper = k;
  restoreDraft(dlg);
  $("#page").oninput = invalidate;
  $("#quote").oninput = invalidate;
}
let sequence = 0;
function invalidate() {
  sequence++;
  $("#pageText").replaceChildren();
}
export async function showPage(index) {
  const k = dlg.dataset.paper;
  if (
    index !== undefined &&
    (val("quote") !== s.books[k].notes[index].quote ||
      Number(val("page")) !== s.books[k].notes[index].page)
  ) {
    const note = s.books[k].notes[index];
    const comment = val("comment").trim();
    if (
      comment &&
      comment !== s.open_reads?.[k] &&
      comment !== s.read[k] &&
      !confirm(
        "Đổi đoạn sẽ thay nhận xét đang viết. Hủy để tiếp tục giữ nháp hoặc xác nhận để chọn đoạn mới.",
      )
    )
      return;
    $("#page").value = note.page;
    $("#quote").value = note.quote;
    const e = s.evidence[k];
    const saved =
      e &&
      [e, ...(e.extra || [])].find(
        (v) => v.page === note.page && v.quote === note.quote,
      );
    $("#comment").value = saved?.vi || "";
    $("#relation").value = saved?.relation || "unclear";
    saveDraft(dlg);
  }
  const current = ++sequence,
    page = Number(val("page")),
    box = $("#pageText");
  box.textContent = "Đang mở trang " + page + "…";
  try {
    const { text } = await api("/api/page/" + k + "/" + page);
    if (sequence !== current || !box.isConnected) return;
    const quote = val("quote").trim(),
      pos = quote ? text.indexOf(quote) : -1;
    box.innerHTML =
      "<h3>" +
      source(k, page) +
      '</h3><div class="reading">' +
      (pos < 0
        ? esc(text)
        : esc(text.slice(0, pos)) +
          "<mark>" +
          esc(quote) +
          "</mark>" +
          esc(text.slice(pos + quote.length))) +
      "</div>";
    const target = box.querySelector("mark") || box;
    target.scrollIntoView({ block: "center" });
  } catch (e) {
    if (sequence === current && box.isConnected) {
      box.textContent = "Không tải được trang. Kiểm tra số trang và thử lại.";
      error(e);
    }
  }
}
