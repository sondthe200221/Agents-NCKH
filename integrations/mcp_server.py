"""Bounded research tools for the local project. All decisions stay in the UI."""

from mcp.server.mcpserver import MCPServer

import core
import papers
from domain import STAGES, TASKS

mcp = MCPServer("Atlas")


@mcp.tool()
def get_current_task() -> dict:
    with core.connect() as db:
        s = core.state(db)
        i = len(s["tasks"])
        return {
            "project": "text2sql",
            "stage": STAGES[s["stage"]],
            "task": TASKS[i] if i < len(TASKS) and s["stage"] == 6 else None,
            "rq": s["fields"]["rq"],
        }


@mcp.tool()
def search_papers(query: str) -> list:
    """Search local full-text catalog. External discovery requires UI input."""
    with core.connect() as db:
        return [
            {"id": k, "title": b["name"], "url": b["url"]}
            for k, b in core.catalog(db).items()
            if query.casefold() in (b["name"] + " " + b["use"]).casefold()
        ]


@mcp.tool()
def get_source_span(paper_id: str, page: int, start: int = 0) -> dict:
    with core.connect() as db:
        r = db.execute(
            "select text from spans where paper=? and page=?", (paper_id, page)
        ).fetchone()
        core.require(r and 0 <= start < len(r[0]), "Trang hoặc vị trí không hợp lệ.")
        return {
            "id": paper_id,
            "page": page,
            "start": start,
            "text": r[0][start : start + 2200],
        }


@mcp.tool()
def search_evidence(query: str) -> list:
    with core.connect() as db:
        return papers.search(db, query, core.state(db)["selected"])


@mcp.tool()
def save_task_submission(note: str) -> dict:
    """Save only a draft. No transition, approval or execution."""
    core.require(0 < len(note.strip()) <= 3000, "Nội dung cần từ 1 đến 3000 ký tự.")
    with core.connect() as db:
        s = core.state(db)
        core.require(
            s["stage"] == 6 and len(s["tasks"]) < len(TASKS), "Chưa đến bước nộp."
        )
        d = {
            "task": len(s["tasks"]),
            "note": note,
            "at": core.now(),
            "status": "needs_review",
        }
        s["submissions"].append(d)
        core.log(s, "draft", d)
        core.save(db, s)
        return d


@mcp.tool()
def get_experiment_spec() -> dict:
    with core.connect() as db:
        s = core.state(db)
        return s["protocols"][-1] if s["stage"] >= 6 else {"status": "draft"}


@mcp.tool()
def review_run() -> dict:
    with core.connect() as db:
        s = core.state(db)
        return (
            s["runs"][-1]
            if s["runs"]
            and s["stage"] >= 6
            and s["runs"][-1]["version"] == len(s["protocols"])
            else {"status": "no_run"}
        )


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=18773)
