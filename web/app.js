import { takeQuote, explain } from "./reading-help.js";
import { composeReport, csvForm, compute } from "./review.js";
import {
  suggestComparison,
  inquiryData,
  ownRead,
  changeOwn,
} from "./inquiry.js";
import {
  $,
  esc,
  dlg,
  s,
  val,
  tag,
  modal,
  api,
  error,
  fetchProject,
  btn,
} from "./ui.js";
import { converse, pick, budget } from "./coach.js";
import { openDesk, question, focusSource } from "./desk.js";
import { render } from "./views.js";
import { preview, archive } from "./history.js";
import { draftCleaner, clearDraft, saveDraft, restoreDraft } from "./drafts.js";
import { reading, showPage } from "./reader.js";
import { ask, stop, chat } from "./chat.js";
import { episode, hashFile } from "./experiment.js";

async function load() {
  await fetchProject();
  render();
}
async function act(op, data = {}, refresh = true) {
  await api("/api/action", { rev: s.rev, op, data });
  if (op === "approve" || op === "task") clearDraft($("#main"));
  if (op === "review") clearDraft(dlg);
  if (refresh) {
    dlg.close();
    await load();
  } else await fetchProject();
}
async function files(url, names) {
  let fd = new FormData();
  if (url === "/api/pdf") fd.append("rev", s.rev);
  for (let k of names) {
    let f = $("#" + k).files[0];
    if (!f) throw Error("Hãy chọn đủ tệp.");
    fd.append(["pdf", "backup"].includes(k) ? "file" : k, f);
  }
  await api(url, fd);
  dlg.close();
  await load();
}
async function guide(event, data = {}) {
  const old = s.guide.work.id;
  const main = $("#main");
  if (main.inert) return;
  const clearOld = draftCleaner(main);
  const clearPaper = ["cite", "synthesis"].includes(event)
    ? draftCleaner(dlg)
    : null;
  const nav = $("nav");
  nav.inert = true;
  main.inert = true;
  main.setAttribute("aria-busy", "true");
  try {
    await api("/api/action", {
      op: "guide",
      rev: s.rev,
      data: { event, ...data },
    });
    dlg.close();
    await fetchProject();
    if (old !== s.guide.work.id && !["personal", "template"].includes(event))
      clearOld();
    if (clearPaper) clearPaper();
    render();
  } finally {
    nav.inert = false;
    main.inert = false;
    main.removeAttribute("aria-busy");
  }
  if (old !== s.guide.work.id) $("h1").focus({ preventScroll: true });
  window.scrollTo(0, 0);
  if ($(".notice[role=status]"))
    $(".notice[role=status]").scrollIntoView({ block: "nearest" });
}
async function handle(op, a) {
  switch (op) {
    case "report":
      return composeReport();
    case "paired":
      return csvForm();
    case "compute":
      await compute();
      dlg.close();
      await load();
      $("#measures")?.scrollIntoView({ block: "center" });
      return;
    case "continue_work":
      return guide(op);
    case "synthesis":
      return guide(op, {
        finding: val("finding"),
        limitation: val("limitation"),
        next_step: val("next_step"),
      });
    case "desk":
      if (a === "back") {
        $("aside").classList.remove("show");
        return guide(s.guide.personal ? "template" : "personal");
      }
      return openDesk(a);
    case "workspace":
      return guide(a);
    case "idea":
      return suggestComparison();
    case "attach":
      return $("#proposalFile").click();
    case "selection":
      return takeQuote(false);
    case "firstSentence":
      return takeQuote(true);
    case "explain":
      return explain(a);
    case "fromNotes":
      dlg.close();
      return converse(render, "notes");
    case "explore":
      return converse(
        render,
        !s.chat.length && !s.guide.document && !val("say").trim()
          ? "clarify"
          : "plan",
      );
    case "perspective":
      if (val("say").trim()) {
        $("#say").focus();
        return;
      }
      $("#say").value = a;
      return converse(render, "ask");
    case "starter":
      if (a === "read") return openDesk("source");
      $("#say").value = "Tôi đã có bảng kết quả và muốn kiểm tra số liệu.";
      return converse(render, "plan");
    case "pick":
      return pick(Number(a));
    case "reject_one":
      return guide(op, { index: Number(a), reason: val("skipReason") });
    case "reject_all":
      return guide(op, { reason: val("skipReason") });
    case "pause":
    case "resume":
      return guide(op);
    case "choose":
      return guide(op, {
        index: Number(a),
        note: val("picked"),
        track: val("route"),
        time: val("available"),
        resources: val("assets"),
      });
    case "progress":
      await guide(op, { journal: val("journal") });
      $("#journal").value = "";
      saveDraft($("#main"));
      return;
    case "budget":
      return budget();
    case "saveBudget":
      return guide("budget", {
        time: val("available"),
        resources: val("assets"),
        pace: val("pace"),
      });
    case "past":
      return chat();
    case "inquiry": {
      const automatic = $("#suggest")?.checked;
      await guide(...inquiryData(s.guide));
      if (automatic && $("#status").dataset.listed === "true" && $("#idea"))
        void suggestComparison();
      return;
    }
    case "ownRead":
      return ownRead(a);
    case "ownCite":
      await guide("cite", {
        relation: val("relation"),
        limit: val("limit"),
        paper: a,
        page: Number(val("page")),
        quote: val("quote"),
        comment: val("comment"),
      });
      return openDesk("notes");
    case "changeOwn":
      return changeOwn(a);
    case "confirmOwn":
      return guide("edit", { target: a, confirmed: true });
    case "personalize":
      $("#preferences").hidden = false;
      $("#goal").focus();
      return;
    case "priority":
      return guide("prioritize", { paper: a });
    case "defer":
      return guide("defer");
    case "begin":
      return guide("start", {
        level: a || val("level"),
        goal: val("goal"),
        time: val("time"),
        resources: val("resources"),
      });
    case "useful":
      return guide("useful");
    case "guideSample":
      return guide("sample");
    case "guideHelp":
      modal(
        "Mình đang nghe",
        "<p>" +
          esc(s.guide.work.hint) +
          '</p><label>Bạn chưa rõ điều gì?<textarea id="obstacle" rows="3"></textarea></label>' +
          btn("Lưu câu hỏi và gợi ý cho tôi", "saveHelp", "", false),
      );
      $("#obstacle").focus();
      return;
    case "saveHelp": {
      const note = val("obstacle").trim() || "Tôi chưa biết bắt đầu từ đâu.";
      await guide("help", { note });
      if ($("#status").classList.contains("on")) return question(note);
      return;
    }
    case "resolve":
      return guide("resolve", { key: a, note: val("clear-" + a) });
    case "readFocus":
      return focusSource(Number(a));
    case "submitGuide": {
      const key = s.guide.work.key;
      if (key === "question")
        return guide("commit", {
          rq: val("rq"),
          hypothesis: val("hypothesis"),
          measure: val("measure"),
        });
      if (key === "explain")
        return guide(key, { reason: val("reason"), note: val("note") });
      return guide(key, {
        amount: val("amount") === "" ? null : Number(val("amount")),
      });
    }
    case "draft": {
      let d = await api("/api/draft", {});
      await fetchProject();
      modal(
        "Bản nháp của trợ lý",
        tag(d.stats.skill) +
          '<p class="answer">' +
          esc(d.suggestion) +
          "</p><h3>Lý do</h3><p>" +
          esc(d.rationale) +
          "</p><h3>Cách kiểm tra</h3><p>" +
          esc(d.check) +
          "</p><small>Đã lưu vào nhật ký. Bạn có thể chọn nội dung để đưa vào biểu mẫu.</small>",
      );
      return;
    }
    case "stage":
      $("aside").classList.remove("show");
      if (+a !== s.stage || s.done) preview(+a);
      return;
    case "revise":
      await act(op, { stage: +a });
      window.scrollTo(0, 0);
      return;
    case "rq":
    case "custom": {
      const original = s.doc.questions[1][2];
      const fields = $("#main");
      const previous = val("rq") === original ? "rq" : "custom";
      fields.dataset.paper = previous;
      saveDraft(fields);
      fields.dataset.paper = op;
      $("#rq").value = op === "rq" ? original : "";
      $("#hypothesis").value = op === "rq" ? s.fields.hypothesis : "";
      restoreDraft(fields);
      delete fields.dataset.paper;
      $("#rq").dispatchEvent(new Event("input", { bubbles: true }));
      saveDraft(fields);
      $("#rq").focus();
      return;
    }
    case "approve": {
      let d = [
        () => ({ profile: val("profile") }),
        () => ({
          rq: val("rq"),
          hypothesis: val("hypothesis"),
          measurable: $("#measurable").checked,
        }),
        () => ({
          selected: Array.from(
            document.querySelectorAll("input[name=paper]:checked"),
            (i) => i.value,
          ),
        }),
        () => ({}),
        () => ({ gap: val("gap"), counter: val("counter") }),
        () => ({
          compatible: $("#compatible")?.checked,
          plan: Object.fromEntries(
            Object.keys(s.fields.plan).map((k) => [
              k,
              k === "seed" ? (val(k) === "" ? null : Number(val(k))) : val(k),
            ]),
          ),
        }),
        () => ({}),
        () => ({ conclusion: val("conclusion") }),
        () => ({}),
      ][s.stage]();
      await act(op, d);
      window.scrollTo(0, 0);
      return;
    }
    case "ask":
      return ask();
    case "stop":
      return stop();
    case "savePlan":
      saveDraft($("#main"));
      return;
    case "episode":
      return episode(a || val("caseId").trim());
    case "upload":
      await files("/api/pdf", ["pdf"]);
      if (s.guide.personal) openDesk("source");
      return;
    case "search":
      return act(op, { q: val("query"), provider: val("provider") });
    case "reader":
      return reading(a);
    case "pick":
      return showPage(+a);
    case "page":
      return showPage();
    case "openRead":
      if (!val("comment").trim())
        $("#comment").value =
          "Tôi chưa hiểu đoạn này liên quan thế nào đến RQ2.";
      await act(
        "review",
        { id: a, status: "stuck", comment: val("comment") },
        false,
      );
      saveDraft(dlg);
      render();
      $("#readingHelp").innerHTML =
        '<div class="hint">Đã lưu câu hỏi. Hãy tìm trong đoạn trên một điều tác giả đã thay đổi. Họ đổi tên bảng hay thay cách tính doanh thu? Ghi lại điều bạn tìm được hoặc đóng phiếu để xem tiếp.</div>';
      $("#readingHelp").scrollIntoView({ block: "nearest" });
      return;
    case "review":
      return act(op, {
        id: a,
        page: Number(val("page")),
        quote: val("quote"),
        comment: val("comment"),
        relation: val("relation"),
        status: "checked",
      });
    case "read":
      await act(op, { id: a }, false);
      return reading(a);
    case "progress":
      await fetchProject();
      return reading(a);
    case "stuck": {
      const note = val("note").trim() || "Tôi cần hướng dẫn thêm.";
      await act("task", { note, status: "stuck" }, false);
      render();
      $(".sample").open = true;
      $("#help").innerHTML =
        '<p class="notice">Đã lưu chỗ vướng. Hãy thử ví dụ phía trên hoặc hỏi trợ lý ngay tại đây.</p>' +
        btn("Hỏi về công việc này", "coach");
      $(".sample").scrollIntoView({ block: "center" });
      return;
    }
    case "coach":
      chat();
      $("#question").value =
        "Hướng dẫn từng bước cho tôi. " +
        (s.pending_tasks?.[s.tasks.length] || "");
      return;
    case "preview":
    case "task":
      await act("task", {
        note: val("note") || (op === "preview" ? "Chỉ xem mẫu." : ""),
        status: op === "task" ? "checked" : "viewed",
        preview: op === "preview",
      });
      window.scrollTo(0, 0);
      return;
    case "fixture":
      return act(op);
    case "run":
      return files("/api/run", ["config", "results", "log"]);
    case "restore":
      if (
        confirm(
          "Phục hồi dữ liệu từ bản sao của dự án? Bản hiện tại sẽ được lưu riêng.",
        )
      )
        return files("/api/restore", ["backup"]);
  }
}
document.addEventListener("click", async (e) => {
  let b = e.target.closest("[data-do]");
  if (!b) return;
  $("#toast").hidden = true;
  document.querySelectorAll(".inline-error").forEach((el) => el.remove());
  b.disabled = true;
  b.classList.add("loading");
  try {
    await handle(b.dataset.do, b.dataset.arg);
  } catch (err) {
    error(err);
  } finally {
    b.disabled = false;
    b.classList.remove("loading");
  }
});
document.addEventListener("submit", async (e) => {
  if (e.target.id === "compose") {
    e.preventDefault();
    if (val("say").trim()) await converse(render);
    return;
  }
  if (e.target.id !== "speak") return;
  e.preventDefault();
  const q = val("say").trim();
  if (!q) return;
  $("#say").value = "";
  saveDraft($("#main"));
  try {
    await question(q);
  } catch (err) {
    error(err);
  }
});
document.addEventListener("keydown", (e) => {
  if (
    e.key === "Enter" &&
    e.target.id === "say" &&
    $("#compose") &&
    !e.shiftKey &&
    !e.isComposing
  ) {
    e.preventDefault();
    $("#compose").requestSubmit();
    return;
  }
  if (e.key === "Enter" && e.target.id === "amount")
    $("[data-do=submitGuide]").click();
});
$("#chat").onclick = chat;
$("#close").onclick = () => dlg.close();
$("#toggle").onclick = () => $("aside").classList.toggle("show");
$("main").addEventListener("click", (e) => {
  if (!e.target.closest("#toggle")) $("aside").classList.remove("show");
});
$("#archive").onclick = archive;
document.addEventListener("change", (e) => {
  if (e.target.id === "mode" && $("#spec"))
    $("#spec").open = e.target.value === "user_upload";
  if (e.target.id === "proposalFile" && e.target.files[0]) {
    void converse(render, "plan", e.target.files[0]);
    e.target.value = "";
  }
  if (e.target.id === "poolFile") hashFile(e.target);
});
async function statusCheck(probe = false) {
  const status = $("#status");
  if (status.disabled) return;
  if (probe) {
    status.disabled = true;
    status.textContent = "Đang thử trả lời…";
  }
  try {
    const result = await (probe
      ? api("/api/model/check", {})
      : api("/api/model"));
    status.dataset.listed = String(result.listed);
    if (!result.listed) delete status.dataset.reply;
    else if (probe && !result.busy)
      status.dataset.reply = result.online
        ? "● LocalAI đã trả lời"
        : "○ LocalAI lỗi · dùng hướng dẫn";
    status.textContent = result.busy
      ? "Model đang bận"
      : status.dataset.reply ||
        (result.listed ? "LocalAI · Thử kết nối" : "○ LocalAI chưa kết nối");
    status.classList.toggle(
      "on",
      result.listed && !!status.dataset.reply?.includes("đã trả lời"),
    );
    const b = $("[data-do=draft]");
    if (b) b.hidden = !status.classList.contains("on");
  } finally {
    if (probe) status.disabled = false;
  }
}
$("#status").onclick = () => statusCheck(true).catch(error);
load()
  .then(() => statusCheck())
  .catch(error);
setInterval(() => statusCheck().catch(() => {}), 30000);
