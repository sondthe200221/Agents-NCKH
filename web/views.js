import { classic, desk } from "./desk.js";
import {
  $,
  s,
  esc,
  btn,
  card,
  link,
  text,
  field,
  approve,
  last,
  list,
  source,
} from "./ui.js";
import { readingList, matrix } from "./reader.js";
import { protocol, tasks, results } from "./experiment.js";
import { restoreDraft } from "./drafts.js";

const story =
  '<div class="hint"><b>Tình huống thử · Đơn hàng hoàn tiền</b><p>Hôm qua cửa hàng tính mọi đơn đã thanh toán. Hôm nay phải loại đơn hoàn tiền. SQL cũ vẫn chạy nhưng có thể cộng thừa. Làm sao biết khi nào nên dùng lại câu SQL đó?</p></div>';
const prerequisites = {
  RQ1: "Cần hiểu phiên bản dữ liệu và quan hệ phụ thuộc. Đầu ra là tỷ lệ gắn được phụ thuộc.",
  RQ2: "Cần biết SELECT và SUM. Đầu ra là bảng so sáu phương pháp bằng ba chỉ số.",
  RQ3: "Cần biết xếp hạng câu SQL. Đầu ra là độ đúng của bộ chọn trên cùng tập ứng viên.",
  RQ4: "Cần hiểu đồ thị và Attention. Đầu ra là so sánh các bộ sinh có và không dùng đồ thị.",
  RQ5: "Cần chạy được từng thành phần. Đầu ra là mức đóng góp riêng của mỗi thành phần.",
};
function questions(f) {
  const options = s.doc.questions
    .map(
      ([id, l, q], i) =>
        "<details " +
        (i === 1 ? "open" : "") +
        "><summary>" +
        esc(id) +
        " · Mức " +
        esc(l) +
        (i === 1 ? " · Lộ trình đang hỗ trợ" : " · Tham khảo") +
        "</summary><p>" +
        esc(q) +
        "</p><p>" +
        esc(prerequisites[id]) +
        "</p>" +
        (i === 1
          ? btn("Dùng ví dụ RQ2", "rq")
          : "<small>Chưa có bộ đánh giá tương ứng trong demo. Hãy dùng RQ2 để thử trọn quy trình.</small>") +
        "</details>",
    )
    .join("");
  return card(
    "<h2>So sánh hai cách xử lý</h2><p>Giữ mọi câu SQL cũ hay kiểm tra lại quy tắc trước khi dùng? Hãy thử một đơn đã hoàn tiền. Nếu cách kiểm tra không giảm số lần dùng sai, giả thuyết của bạn có còn đứng vững?</p>" +
      options +
      btn("Tự viết câu hỏi cùng phạm vi", "custom") +
      text("rq", "Câu hỏi đang chọn", f.rq, 4) +
      '<p class="notice" id="reviewRq" hidden>Đã đổi câu hỏi. Rà lại giả thuyết, khoảng trống, phương pháp và ba chỉ số trước khi khóa.</p>' +
      text("hypothesis", "Giả thuyết có thể bác bỏ", f.hypothesis) +
      '<div class="hint"><b>Ba điều cần đo</b><br>Gán nhãn đúng bao nhiêu lần? Có dùng ký ức lỗi thời hoặc chưa rõ không? Còn giữ được bao nhiêu ký ức hợp lệ?</div><label><input id="measurable" type="checkbox"> Tôi đã kiểm tra đối tượng so sánh và chỉ số đo.</label>' +
      approve(),
  );
}

function pending() {
  const books = Object.entries(s.open_reads || {}),
    tasks = Object.entries(s.pending_tasks || {});
  if (!books.length && !tasks.length) return "";
  return (
    '<details class="notice" ' +
    (s.stage === 8 ? "open" : "") +
    "><summary>Còn mở · " +
    books.length +
    " bài cần giải thích · " +
    tasks.length +
    " việc chưa tự kiểm tra</summary>" +
    books
      .map(([k, v]) => "<p>" + esc(s.books[k].name) + " · " + esc(v) + "</p>")
      .join("") +
    tasks
      .map(([i, v]) => "<p>" + esc(s.todo[i][0]) + " · " + esc(v) + "</p>")
      .join("") +
    "<small>Chọn bước cũ để xem lại. Chỉ sửa khi cần duyệt lại. Những mục này được tách riêng trong dàn ý.</small></details>"
  );
}
const art =
  '<svg viewBox="0 0 200 144" fill="none" stroke="#226b65" stroke-width="1.35" aria-hidden="true"><circle cx="108" cy="72" r="64" fill="#e0eee7" stroke="none"/><ellipse cx="106" cy="77" rx="92" ry="34" transform="rotate(-31 106 77)" stroke-dasharray="3 5"/><path fill="#b7d8cc" d="m27 89 75-28 72 28-76 32z"/><path fill="#fff" d="m27 80 75-28 72 28-76 32z"/><path fill="#fff" d="m27 70 75-28 72 28-76 32z"/><path fill="#faedd8" d="m27 60 75-28 72 28-76 32z"/><path d="m60 55 42-15 22 9-41 16zm10 11 12 5m-6-2 49-18m-34 24 45-18m-36 22 45-18"/><circle cx="46" cy="117" r="4" fill="#168278"/><path d="M155 10v24m-12-12h24M39 18v14m-7-7h14"/></svg>';
function stageIcon(i, count) {
  if (
    (i === 3 && Object.keys(s.open_reads || {}).length) ||
    (i === 6 && Object.keys(s.pending_tasks || {}).length)
  )
    return '<span aria-label="Còn vướng">?</span>';
  return i < count ? "✓" : i + 1;
}
export function render() {
  if (s.guide?.personal) return desk("", "");
  let n = s.stage,
    f = s.fields,
    [title, h, p] = s.stages[n],
    count = s.done ? 9 : n;
  $("#meter").innerHTML = '<i style="width:' + (count / 9) * 100 + '%"></i>';
  const openItems = pending();
  $("#count").textContent =
    count + (openItems ? " / 9 bước đã xem · Còn vướng" : " / 9 bước đã duyệt");
  $("nav").innerHTML = s.stages
    .map(
      ([t], i) =>
        '<button data-do="stage" data-arg="' +
        i +
        '" class="' +
        (i === n ? "active" : i < n ? "past" : "") +
        '" ' +
        (i > n ? "disabled" : "") +
        "><b>" +
        stageIcon(i, count) +
        "</b>" +
        t +
        "</button>",
    )
    .join("");
  $("#crumb").textContent = "Nghiên cứu của tôi   /   " + title;
  let body = "";
  if (!n)
    body =
      story +
      card(
        '<div class="file"><div class="doc">W</div><div><h2>Version-Aware Text2SQL</h2><small>Đề xuất nghiên cứu · DOCX &nbsp; · &nbsp; ' +
          s.doc.questions.length +
          " câu hỏi nghiên cứu</small></div></div><p>" +
          esc(s.doc.summary) +
          "</p>" +
          link("Mở đề xuất gốc", "/proposal"),
      ) +
      card(
        "<h2>Điều kiện nghiên cứu</h2><small>Ghi trình độ SQL, thời hạn và máy bạn có. Buổi đầu hãy chọn một câu hỏi, một cách so sánh và một phép đo.</small>" +
          text(
            "profile",
            "Phạm vi, kinh nghiệm, thời hạn và tài nguyên",
            f.profile,
          ) +
          approve("Xác nhận hồ sơ  →"),
      );
  if (n === 1) body = questions(f);
  if (n === 2)
    body =
      card(
        "<h2>Thư viện toàn văn</h2><p>Chọn từ 3 đến 5 bài. Các bài gợi ý lấy từ danh mục tham khảo.</p>" +
          Object.values(s.books)
            .map(
              (b) =>
                '<label><input name="paper" type="checkbox" value="' +
                b.id +
                '" ' +
                (s.selected.includes(b.id) ? "checked" : "") +
                "> " +
                esc(b.name) +
                " · " +
                b.count +
                " trang</label><small>" +
                esc(b.use) +
                "</small>",
            )
            .join("") +
          "<details><summary>Thêm PDF từ máy</summary>" +
          field("pdf", "Bổ sung PDF từ máy", "", "file") +
          btn("Nhập PDF", "upload") +
          "</details>" +
          approve("Chốt danh sách đọc  →"),
      ) +
      card(
        "<details " +
          (s.queries.length ? "open" : "") +
          "><summary>Tìm thêm bài báo</summary><small>Chỉ từ khóa bạn nhập được gửi đến dịch vụ đã chọn. Kết quả là thông tin thư mục.</small>" +
          field("query", "Từ khóa công khai") +
          '<select id="provider"><option>Crossref</option><option>OpenAlex</option></select>' +
          btn("Tìm bài báo", "search") +
          s.queries
            .slice()
            .reverse()
            .map(
              (q) =>
                "<h3>" +
                esc(q.query) +
                " · " +
                q.provider +
                "</h3>" +
                q.results
                  .map(
                    (r) =>
                      "<p>" +
                      (/^https:\/\//.test(r.url)
                        ? link(r.title, r.url)
                        : esc(r.title)) +
                      "</p>",
                  )
                  .join(""),
            )
            .join("") +
          "</details>",
      );
  if (n === 3) body = readingList();
  if (n === 4)
    body =
      card(
        "<h2>Ma trận bằng chứng</h2><p>So sánh điều từng bài đã thử với trường hợp đổi quy tắc nhưng giữ nguyên cột. Chưa tìm thấy trong ba bài chưa đủ để khẳng định tính mới.</p>" +
          matrix(),
      ) +
      card(
        "<small>Bản nháp mẫu · Hãy sửa theo đoạn đã đọc.</small>" +
          text("gap", "Khoảng trống ứng viên", f.gap) +
          text("counter", "Phản chứng và cách bác bỏ", f.counter) +
          approve(),
      );
  if (n === 5) body = protocol(f.plan, !classic);
  if (n === 6) body = tasks(!classic);
  if (n === 7)
    body =
      results() +
      card(
        (last().origin === "illustrative"
          ? "<p>Chỉ duyệt cách hiển thị và tính toán. Dàn ý sẽ loại bỏ điểm minh họa.</p>"
          : text(
              "conclusion",
              "Diễn giải, kết quả âm và giới hạn",
              f.conclusion,
              5,
            )) + approve("Duyệt đánh giá  →"),
      );
  if (n === 8)
    body = card(
      "<h2>Version-Aware Text2SQL</h2>" +
        [f.rq, f.hypothesis, f.gap, f.counter, f.conclusion]
          .map(
            (v, i) =>
              "<h3>" +
              [
                "Câu hỏi",
                "Giả thuyết",
                "Khoảng trống ứng viên",
                "Phản chứng",
                "Diễn giải",
              ][i] +
              "</h3><p>" +
              esc(v) +
              "</p>",
          )
          .join("") +
        list()
          .filter((b) => s.evidence[b.id])
          .map((b) => source(b.id, s.evidence[b.id].page))
          .join(" · ") +
        "<hr>" +
        link("Tải dàn ý Markdown", "/export/report") +
        (s.done
          ? openItems
            ? "<p>Đã xem hết lộ trình minh họa. Vẫn còn mục cần làm rõ.</p>"
            : classic
              ? "<p>Đã duyệt toàn bộ 9 bước.</p>"
              : "<p>Đã duyệt dàn ý. Hãy kiểm tra giới hạn và nguồn trước khi chia sẻ.</p>"
          : approve("Xác nhận dàn ý")),
    );
  if (!classic && s.guide) return desk(body, openItems);
  let suggest =
    s.done || (n >= 7 && last()?.origin === "illustrative")
      ? ""
      : btn("✧  Gợi ý cho bước này", "draft");
  $("#main").innerHTML =
    '<div class="hero"><div><div class="eyebrow">Bước 0' +
    (n + 1) +
    " &nbsp; / &nbsp; 09 &nbsp; · &nbsp; " +
    title +
    "</div><h1>" +
    h +
    "</h1><p>" +
    p +
    "</p>" +
    suggest +
    "</div>" +
    art +
    "</div>" +
    openItems +
    body;
  $("#saved").textContent = "";
  const draft = $("[data-do=draft]");
  if (draft) draft.hidden = !$("#status").classList.contains("on");
  restoreDraft($("#main"));
  if (n === 1) {
    const changed = () => {
      $("#reviewRq").hidden = $("#rq").value === f.rq;
      $("#measurable").checked = false;
    };
    $("#rq").oninput = changed;
    $("#hypothesis").oninput = changed;
    changed();
  }
}
