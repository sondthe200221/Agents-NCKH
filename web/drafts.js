import { $, s, dlg } from "./ui.js";

// Scope drafts to a document, revision, step, task and (optionally) paper.
// Deliberately exclude uploads, approvals, and accepted decisions.
function key(scope) {
  if (s.guide?.personal)
    return [
      "atlas",
      "own",
      "research",
      s.guide.versions.length,
      scope.dataset.paper || "main",
    ].join(":");
  const epoch = s.history.filter((h) => h.action === "needs_revision").length;
  return [
    "atlas",
    s.doc.hash,
    epoch,
    s.protocols.length,
    s.stage,
    s.tasks.length,
    scope.dataset.paper || "main",
  ].join(":");
}
function inputs(scope) {
  return [
    ...scope.querySelectorAll(
      "textarea[id], select[id],input[id]:not([type=file]):not([type=checkbox])",
    ),
  ];
}
export function saveDraft(scope) {
  if (!s || !scope || (scope === dlg && !dlg.dataset.paper)) return;
  const entries = inputs(scope);
  if (!entries.length) return;
  const at = new Date().toLocaleTimeString("vi-VN");
  try {
    localStorage.setItem(
      key(scope),
      JSON.stringify({
        at,
        fields: Object.fromEntries(entries.map((el) => [el.id, el.value])),
      }),
    );
    $("#saved").textContent = "Đã lưu nháp lúc " + at;
  } catch {
    $("#saved").textContent = "Không thể lưu nháp trên trình duyệt";
  }
}
export function restoreDraft(scope) {
  try {
    const data = JSON.parse(localStorage.getItem(key(scope)));
    if (!data) return;
    for (const el of inputs(scope))
      if (Object.hasOwn(data.fields, el.id)) el.value = data.fields[el.id];
    $("#saved").textContent = "Đã mở nháp lúc " + data.at;
  } catch {
    $("#saved").textContent = "Không đọc được nháp";
  }
}
export function draftCleaner(scope) {
  const id = key(scope);
  return () => {
    try {
      localStorage.removeItem(id);
    } catch {}
  };
}
export function clearDraft(scope) {
  draftCleaner(scope)();
}
document.addEventListener("input", (e) => {
  const field = e.target;
  field.removeAttribute("aria-invalid");
  field.parentElement?.querySelector(".inline-error")?.remove();
  saveDraft(field.closest("article,dialog"));
});
