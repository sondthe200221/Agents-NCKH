import {
  $,
  s,
  btn,
  esc,
  tag,
  card,
  field,
  link,
  text,
  approve,
  last,
  pct,
  modal,
  api,
  error,
} from "./ui.js";

export function protocol(v, guided = false) {
  const custom = s.fields.rq !== s.doc.questions[1][2];
  const question =
    (guided ? "<h2>Kế hoạch so sánh · bản " : "<h2>Giao thức v") +
    (s.protocols.length + 1) +
    "</h2><p>" +
    esc(s.fields.rq) +
    "</p><h3>Giả thuyết cần kiểm tra</h3><p>" +
    esc(s.fields.hypothesis) +
    "</p><p><b>Thử bác bỏ</b> · " +
    esc(s.fields.counter) +
    "</p>" +
    (custom
      ? '<label><input id="compatible" type="checkbox"> Tôi xác nhận câu hỏi tự viết vẫn so sánh cách lọc lịch sử theo ba chỉ số của RQ2.</label>'
      : "");
  const setup =
    '<h3>Chuẩn bị tập ứng viên trước khi khóa</h3><p>Với dữ liệu thật, sinh các câu SQL một lần cho mỗi câu hỏi, đặt mã riêng và lưu từng dòng vào pool.jsonl. Không đưa đáp án chuẩn vào tệp. Mọi phương pháp phải dùng cùng bản này.</p><details><summary>Xem một dòng minh họa</summary><pre>{"question_id":"q1","candidate_id":"c1","sql":"SELECT SUM(total) FROM orders"}</pre></details>' +
    field("poolFile", "Chọn tệp để tính mã trên máy", "", "file") +
    '<small id="hashStatus">Bỏ qua nếu đang diễn tập. Tệp được giữ trên máy bạn.</small>';
  return card(
    question +
      '<label>Loại kết quả<select id="mode"><option value="illustrative">Minh họa · không kết luận khoa học</option><option value="user_upload" ' +
      (v.mode === "user_upload" ? "selected" : "") +
      ">Thí nghiệm do bạn thực hiện</option></select></label>" +
      (guided
        ? '<p>So sánh sáu cách dùng lại SQL trên cùng dữ liệu và các câu SQL có sẵn. Đo ba điều. Bao nhiêu lần nhận định đúng? Bao nhiêu lần dùng nhầm? Bao nhiêu câu đúng được giữ lại?</p><p>Khi bạn duyệt, mình sẽ khóa cấu hình để so sánh công bằng. Nếu sửa sau đó, bạn cần duyệt lại các việc liên quan. Với minh họa, giữ cấu hình mẫu.</p><details id="spec"><summary>Xem và chỉnh cấu hình chi tiết</summary>'
        : "") +
      '<div class="grid">' +
      field("dataset", "Dữ liệu và phiên bản", v.dataset) +
      field("split", "Tập đánh giá", v.split) +
      '<label>Revision đích<select id="revision">' +
      ["R1", "R2", "R3"]
        .map(
          (r) =>
            "<option " +
            (v.revision === r ? "selected" : "") +
            ">" +
            r +
            "</option>",
        )
        .join("") +
      "</select></label>" +
      field("seed", "Seed", v.seed, "number") +
      "</div>" +
      setup +
      field("pool", "SHA-256 của tập ứng viên", v.pool) +
      field("evaluator", "Phiên bản bộ đánh giá", v.evaluator) +
      text("scripts", "Script cho từng revision", v.scripts) +
      text("rules", "Quy tắc, nguồn và định nghĩa thực thi", v.rules) +
      text("resources", "Tài nguyên và thời gian", v.resources) +
      text("stop", "Điều kiện dừng", v.stop) +
      "<h3>Đối chứng</h3><p>Giữ tất cả · bỏ lịch sử cũ · chỉ bản mới nhất · kiểm tra schema · chạy lại SQL · phân tích phụ thuộc</p><h3>Chỉ số</h3><p>" +
      s.metrics +
      "</p><h3>Episode</h3><p>" +
      s.episode +
      "</p>" +
      btn("Lưu nháp", "savePlan") +
      (guided ? "</details>" : "") +
      approve(
        guided ? "Duyệt và lưu phiên bản này" : "Duyệt và khóa giao thức",
      ),
  );
}
export async function hashFile(input) {
  const file = input.files[0],
    box = $("#hashStatus"),
    target = $("#pool"),
    lock = $("[data-do=approve]");
  if (!file) {
    lock.disabled = false;
    box.textContent = "Chọn tệp hoặc nhập mã SHA-256.";
    return;
  }
  target.value = "";
  target.dispatchEvent(new Event("input", { bubbles: true }));
  lock.disabled = true;
  box.textContent = "Đang tính mã…";
  try {
    if (!file.size || file.size > 80000000)
      throw Error(
        "Chọn tệp có dữ liệu, tối đa 80 MB hoặc nhập mã đã tính riêng.",
      );
    const digest = await crypto.subtle.digest(
      "SHA-256",
      await file.arrayBuffer(),
    );
    if (input.files[0] !== file) return;
    target.value = Array.from(new Uint8Array(digest), (b) =>
      b.toString(16).padStart(2, "0"),
    ).join("");
    target.dispatchEvent(new Event("input", { bubbles: true }));
    box.textContent =
      "Đã tính mã cho " + file.name + ". Kiểm tra nội dung trước khi khóa.";
  } catch (e) {
    box.textContent = "Chưa tính được mã.";
    error(e);
  } finally {
    if (input.files[0] === file) lock.disabled = false;
  }
}

const examples = [
  [
    "Biết chính xác bản dữ liệu dùng để người khác có thể lặp lại.",
    "Mở trang phát hành, kiểm giấy phép và lưu bản dữ liệu. Trong manifest.json ghi tên, phiên bản, đường dẫn nguồn và mã SHA-256.",
    '{"dataset":"BIRD","version":"bản thử","source":"địa chỉ tải","sha256":"mã của tệp"}',
  ],
  [
    "Tránh kiểm tra trên câu đã học.",
    "Ghi một ID mỗi dòng trong split.csv. Tách danh sách học và đánh giá rồi kiểm tra ID trùng.",
    "id,split\nq1,train\nq2,dev",
  ],
  [
    "R0 là bản sao gốc để so với mọi thay đổi.",
    "Trên SQLite, lưu một bản sao riêng khi dữ liệu đã ổn định. Mở lại bản sao, so danh sách bảng và số dòng từng bảng với bản gốc. Nếu khác, dừng và kiểm tra cách sao lưu.",
    "Ví dụ bảng orders có 2 dòng thì bản sao cũng cần 2 dòng.",
  ],
  [
    "Tách quy tắc nghiệp vụ khỏi tên cột.",
    "Đặt mã cho quy tắc. Ghi nguồn đã duyệt, ngày áp dụng và thử một đơn được tính, một đơn bị loại.",
    "BR01 · Chỉ tính doanh thu đơn chưa hoàn tiền.",
  ],
  [
    "Phân biệt thay đổi cấu trúc và thay đổi ý nghĩa.",
    "Tạo từng bản từ bản sao R0, lưu thay đổi và câu trả lời chuẩn.",
    "R1 đổi tên cột. R2 loại đơn hoàn tiền. R3 áp dụng cả hai.",
  ],
  [
    "Một episode là một lần giải đã ghi lại.",
    "Từ một câu thuộc tập học, lưu cách giải, nguồn xác minh và quy tắc phụ thuộc.",
    "q1 · R0 · SUM(total) · phụ thuộc BR01",
  ],
  [
    "SQL chạy thành công vẫn có thể sai ý nghĩa.",
    "Chạy trên bản thử có một đơn đã hoàn tiền. Đối chiếu với kết quả tự tính.",
    "Một đơn 100 và một đơn 40 đã hoàn. Tổng đúng theo quy tắc mới là 100.",
  ],
  [
    "So sánh công bằng cần cùng tập câu SQL.",
    "Mở pool.jsonl đã dùng khi khóa. So mã SHA-256 với cấu hình tải xuống và kiểm tra mỗi câu hỏi có mã ứng viên riêng.",
    "Mã khác → dừng, kiểm tra tệp trước khi so điểm.",
  ],
  [
    "Chỉ thay đổi phương pháp lọc giữa các lượt.",
    "Giữ nguyên dữ liệu, phiên bản, seed và bộ đánh giá. Dùng cùng ID ở sáu phương pháp.",
    "baseline,id,gold,prediction,used\nall,q2,STALE,VALID,1",
  ],
  [
    "Bảo đảm người khác kiểm tra lại được từng con số.",
    "Đọc lại tệp kết quả, so ID với tập học, đếm các nhãn chưa rõ và đối chiếu nhật ký.",
    "Nếu q2 có trong cả hai tập, dừng và tách lại dữ liệu.",
  ],
];
export function example(i) {
  const [why, how, sample] = examples[i];
  return (
    '<div class="hint"><b>Vì sao cần làm?</b><br>' +
    why +
    '</div><details class="sample"><summary>Xem ví dụ và từng thao tác</summary><p>' +
    how +
    "</p><pre>" +
    sample +
    "</pre><small>Ví dụ để thực hành. Hãy thay bằng dữ liệu của bạn.</small></details>"
  );
}
export function tasks(guided = false) {
  let i = s.tasks.length,
    t = s.todo[i],
    v = s.protocols.at(-1),
    demo = v.spec.mode === "illustrative";
  let top =
    '<div class="row">' +
    tag((demo ? "Minh họa" : "Người dùng thực hiện") + " · v" + v.version) +
    " " +
    link("Tải cấu hình", "/export/protocol") +
    "</div><br>";
  if (t)
    return (
      top +
      (guided && demo
        ? "<p>Chưa cần chuẩn bị dữ liệu? Bạn có thể xem cách đọc kết quả trước. Những việc để sau sẽ vẫn nằm trong mục Còn vướng.</p>" +
          btn("Để các việc còn lại sau, xem kết quả mẫu", "defer")
        : "") +
      card(
        (guided
          ? ""
          : "<small>Công việc " +
            (i + 1) +
            " / " +
            s.todo.length +
            "</small><h2>" +
            esc(t[0]) +
            "</h2>") +
          example(i) +
          t
            .slice(1)
            .map(
              (v, j) =>
                "<h3>" +
                ["Đầu vào", "Cách làm", "Cần nộp", "Tự kiểm tra", "Tài nguyên"][
                  j
                ] +
                "</h3><p>" +
                esc(v) +
                "</p>",
            )
            .join("") +
          text(
            "note",
            demo
              ? "Ghi chú diễn tập hoặc điều chưa hiểu"
              : "Bằng chứng đã kiểm tra hoặc chỗ còn vướng",
            s.pending_tasks?.[i] || "",
            2,
          ) +
          '<div class="actions">' +
          btn("Tôi đang vướng", "stuck") +
          btn("Tôi đã tự kiểm tra →", "task", "", false) +
          "</div>" +
          (demo ? btn("Chỉ xem mẫu và đi tiếp", "preview") : "") +
          '<div id="help"></div>',
      ) +
      "<details><summary>Toàn bộ lộ trình</summary>" +
      s.todo
        .map(
          (v, j) =>
            "<p>" +
            (j < i
              ? s.pending_tasks?.[j]
                ? "Còn vướng · "
                : "✓ "
              : j + 1 + ". ") +
            v[0] +
            "</p>",
        )
        .join("") +
      "</details>"
    );
  if (last()?.version === v.version)
    return top + results() + approve("Sang đánh giá  →");
  return (
    top +
    card(
      demo
        ? "<h2>Dữ liệu minh họa</h2><p>Năm episode giả lập cho sáu phương pháp. Dùng để xem cách hệ thống tính chỉ số.</p>" +
            btn("Nhập bộ minh họa", "fixture", "", false)
        : "<h2>Nộp gói kết quả</h2><p>Điền code_commit và train_ids vào bản cấu hình đã tải. CSV có các cột baseline,id,gold,prediction,used. Nhãn VALID, STALE hoặc UNKNOWN. used bằng 0 hoặc 1.</p><small>" +
            s.bases.join(" · ") +
            "</small>" +
            ["config", "results", "log"]
              .map((k, j) =>
                field(
                  k,
                  ["Cấu hình JSON", "Kết quả CSV", "Nhật ký chạy"][j],
                  "",
                  "file",
                ),
              )
              .join("") +
            btn("Kiểm tra gói kết quả", "run", "", false),
    )
  );
}
export function results() {
  let r = last();
  return card(
    "<h2>" +
      (r.origin === "illustrative"
        ? "Minh họa · không dùng làm bằng chứng"
        : "Kết quả do bạn nộp") +
      "</h2><p>" +
      r.n +
      " trường hợp · " +
      r.unknown +
      " chưa đủ thông tin · v" +
      r.version +
      '</p><div class="scroll"><table><tr><th>Phương pháp</th><th>Độ đúng</th><th>Dùng sai</th><th>Giữ đúng</th><th>ID cần xem</th></tr>' +
      r.metrics
        .map(
          (m) =>
            "<tr><td>" +
            m.name +
            "</td><td>" +
            pct(m.accuracy) +
            "</td><td>" +
            pct(m.stale) +
            "</td><td>" +
            pct(m.retention) +
            "</td><td>" +
            m.errors
              .slice(0, 10)
              .map((id) => btn(esc(id), "episode", id))
              .join(" ") +
            "</td></tr>",
        )
        .join("") +
      "</table></div><p>" +
      s.metrics +
      "</p><small>Chênh lệch độ đúng theo cặp giữa dependency và all · " +
      pct(r.delta) +
      (r.margin == null
        ? " · chưa đủ 30 cặp để ước lượng sai số"
        : " ± " + pct(r.margin) + " (xấp xỉ 95%, giả định cặp độc lập)") +
      "</small><details><summary>Nguồn kết quả</summary>" +
      esc(r.commit) +
      "<pre>" +
      esc(r.hashes.join("\n")) +
      "</pre></details>" +
      field("caseId", "Xem một ID trong tệp kết quả") +
      btn("Đối chiếu từng phương pháp", "episode") +
      (r.origin === "illustrative"
        ? "<details><summary>Vì sao all và drop cùng đúng 50%?</summary><p>Trong ví dụ, all dùng mọi ký ức kể cả ký ức cũ. Drop bỏ hết nên cũng bỏ cả hai ký ức hợp lệ. Hãy mở demo2 để xem từng quyết định.</p></details>"
        : ""),
  );
}
export async function episode(id) {
  const rows = await api("/api/episode?id=" + encodeURIComponent(id));
  modal(
    "Đối chiếu · " + id,
    "<p>VALID là còn dùng được, STALE là đã lỗi thời, UNKNOWN là chưa đủ thông tin. So nhãn chuẩn với dự đoán rồi xem câu cũ có bị dùng nhầm không.</p>" +
      Object.entries(rows)
        .map(([name, [gold, prediction, used]]) =>
          card(
            "<h3>" +
              esc(name) +
              "</h3><p>Nhãn chuẩn · " +
              esc(gold) +
              "<br>Dự đoán · " +
              esc(prediction) +
              "<br>Quyết định · " +
              (used ? "Dùng" : "Bỏ qua") +
              "</p>",
          ),
        )
        .join(""),
  );
}
