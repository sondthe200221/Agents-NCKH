const $ = (s) => document.querySelector(s),
  esc = (v) =>
    String(v ?? "").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
const dlg = $("dialog"),
  panel = $("#panel"),
  val = (k) => $("#" + k)?.value || "",
  pct = (x) => (x == null ? "—" : (x * 100).toFixed(1) + "%");
let s, timeout;
async function fetchProject() {
  s = await api("/api/project");
}
const card = (x) => '<section class="card">' + x + "</section>",
  tag = (x) => '<span class="tag">' + esc(x) + "</span>";
const text = (k, label, v = "", rows = 3) =>
  "<label>" +
  label +
  '<textarea id="' +
  k +
  '" rows="' +
  rows +
  '">' +
  esc(v) +
  "</textarea></label>";
const field = (k, label, v = "", type = "text") =>
  "<label>" +
  label +
  '<input id="' +
  k +
  '" type="' +
  type +
  '" value="' +
  esc(v) +
  '"></label>';
const btn = (label, action, arg = "", secondary = true) =>
  '<button class="' +
  (secondary ? "secondary" : "") +
  '" data-do="' +
  action +
  '" data-arg="' +
  esc(arg) +
  '">' +
  label +
  "</button>";
const link = (label, href) =>
  '<a target="_blank" rel="noopener noreferrer" href="' +
  esc(href) +
  '">' +
  esc(label) +
  " ↗</a>";
const source = (k, n) =>
  link(s.books[k].name + " · tr. " + n, "/pdf/" + k + "#page=" + n);
const approve = (label = "Xác nhận và tiếp tục  →") =>
  "<footer>" + btn(label, "approve", "", false) + "</footer>";
const list = () => s.selected.map((k) => s.books[k]),
  last = () => s.runs.at(-1);
function modal(title, html) {
  dlg.removeAttribute("data-paper");
  $("#title").textContent = title;
  panel.innerHTML = html;
  if (!dlg.open) dlg.showModal();
  dlg.scrollTop = 0;
}
function error(e) {
  const input = e.field && document.getElementById(e.field);
  if (input) {
    const fold = input.closest("details");
    if (fold) fold.open = true;
    input.setAttribute("aria-invalid", "true");
    input.focus();
    input.scrollIntoView({ block: "center" });
    const msg = document.createElement("div");
    msg.className = "inline-error";
    msg.setAttribute("role", "alert");
    msg.textContent = e.message;
    input.after(msg);
    return;
  }
  let t = $("#toast");
  (dlg.open ? dlg : document.body).append(t);
  t.textContent = e.message || e;
  t.hidden = false;
  clearTimeout(timeout);
  timeout = setTimeout(() => (t.hidden = true), 6500);
}
async function api(url, data) {
  let opts = {};
  if (data) {
    opts = { method: "POST", headers: { "X-Mentor": "1" }, body: data };
    if (!(data instanceof FormData)) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(data);
    }
  }
  let r = await fetch(url, opts),
    o = await r.json();
  if (!r.ok)
    throw Object.assign(
      Error(
        typeof o.detail === "string"
          ? o.detail
          : "Kiểm tra các trường vừa nhập.",
      ),
      { field: o.field },
    );
  return o;
}
export function showModelReply(received) {
  const status = $("#status");
  if (received) {
    status.dataset.reply = "● LocalAI đã trả lời";
    status.classList.add("on");
  } else if (!status.textContent.includes("chưa kết nối")) {
    status.dataset.reply = "○ LocalAI lỗi · dùng hướng dẫn";
    status.classList.remove("on");
  }
  if (status.dataset.reply) status.textContent = status.dataset.reply;
  const draft = $("[data-do=draft]");
  if (draft) draft.hidden = !status.classList.contains("on");
}
export {
  $,
  esc,
  dlg,
  panel,
  val,
  pct,
  s,
  card,
  tag,
  text,
  field,
  btn,
  link,
  source,
  approve,
  list,
  last,
  modal,
  error,
  api,
  fetchProject,
};
