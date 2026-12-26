import { s, esc, modal, list, btn, link, field } from "./ui.js";
import { matrix } from "./reader.js";
import { results } from "./experiment.js";

export function preview(n) {
  const f = s.fields;
  const rows = [
    () => textInfo(f.profile),
    () => textInfo(f.rq, f.hypothesis),
    () =>
      list()
        .map((b) => textInfo(b.name, b.use))
        .join(""),
    matrix,
    () => textInfo(f.gap, f.counter),
    () =>
      textInfo(
        f.plan.dataset,
        f.plan.split,
        f.plan.revision,
        f.plan.scripts,
        f.plan.rules,
        f.plan.pool,
        f.plan.evaluator,
        f.plan.resources,
        f.plan.stop,
      ),
    () =>
      s.todo
        .map(
          ([title], i) =>
            "<details><summary>" +
            (i + 1) +
            " · " +
            esc(title) +
            "</summary>" +
            textInfo(
              (s.pending_tasks?.[i] ? "Còn vướng · " : "") +
                (s.tasks[i]?.note || "Chưa ghi"),
            ) +
            "</details>",
        )
        .join(""),
    results,
    () => textInfo(f.conclusion),
  ];
  const impact =
    (n <= 3 ? "Cần đối chiếu lại " + s.selected.length + " bài. " : "") +
    (n <= 6
      ? "Sẽ bắt đầu lại " + s.tasks.length + " thẻ trong danh sách hiện tại. "
      : "");
  modal(
    "Xem lại · " + s.stages[n][0],
    "<p>Đang xem bản đã lưu. Đóng cửa sổ để tiếp tục bước hiện tại.</p>" +
      rows[n]() +
      "<details><summary>Chỉnh sửa bước này</summary><p>" +
      impact +
      "Cần duyệt lại từ phần này đến dàn ý. Lịch sử và các phiên bản cũ vẫn được giữ.</p>" +
      btn("Bắt đầu chỉnh sửa", "revise", n) +
      "</details>",
  );
}
function textInfo(...values) {
  return values.map((v) => "<p>" + esc(v) + "</p>").join("");
}
function changes(previous) {
  if (!previous) return "";
  const labels = {
    profile: "Phạm vi",
    rq: "Câu hỏi",
    hypothesis: "Giả thuyết",
    gap: "Khoảng trống",
    counter: "Phản chứng",
    conclusion: "Diễn giải",
    dataset: "Dữ liệu",
    split: "Tập đánh giá",
    revision: "Phiên bản",
    seed: "Seed",
    pool: "Tập ứng viên",
    mode: "Chế độ",
    rules: "Quy tắc",
    evaluator: "Bộ đánh giá",
    resources: "Tài nguyên",
    stop: "Điều kiện dừng",
    scripts: "Mã tạo phiên bản",
  };
  const old = { ...previous, ...previous.plan },
    current = { ...s.fields, ...s.fields.plan };
  const rows = Object.entries(labels)
    .filter(([key]) => old[key] !== current[key])
    .map(
      ([key, label]) =>
        "<h3>" +
        label +
        "</h3><p>Trước · " +
        esc(old[key] ?? "Chưa ghi") +
        "</p><p>Hiện tại · " +
        esc(current[key] ?? "Cần duyệt lại") +
        "</p>",
    )
    .join("");
  return rows ? "<h3>Thay đổi so với lúc mở lại</h3>" + rows : "";
}
export function archive() {
  const names = {
    needs_revision: "Mở lại",
    review: "Đối chiếu",
    draft: "Nháp",
    accepted: "Xác nhận",
    run: "Nhập kết quả",
    task: "Thẻ việc",
    question: "Cần giải thích",
  };
  modal(
    "Nhật ký & dữ liệu",
    '<div class="row">' +
      link("Sao lưu dự án", "/export/backup") +
      link(s.guide.personal ? "Xuất tiến độ" : "Xuất dàn ý", "/export/report") +
      "</div><details><summary>Phục hồi từ bản sao trên máy</summary>" +
      field("backup", "Tệp ZIP do ứng dụng tạo", "", "file") +
      btn("Phục hồi", "restore") +
      "</details><h3>Lịch sử quyết định</h3>" +
      s.history
        .slice()
        .reverse()
        .map(
          (h) =>
            "<details><summary>" +
            esc(s.stages[h.detail?.target ?? h.stage][0]) +
            " · " +
            esc(names[h.action] || h.action) +
            "</summary><small>" +
            new Date(h.at).toLocaleString("vi-VN") +
            "</small>" +
            changes(h.detail.fields) +
            textInfo(
              h.detail.note ||
                h.detail.suggestion ||
                h.detail.comment ||
                h.detail.rq ||
                h.detail.fields?.rq ||
                h.detail.profile ||
                h.detail.gap ||
                "",
            ) +
            "<details><summary>Dữ liệu đã lưu</summary><pre>" +
            esc(JSON.stringify(h.detail, null, 2)) +
            "</pre></details></details>",
        )
        .join(""),
  );
}
