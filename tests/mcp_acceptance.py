import asyncio
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))


async def main():
    import core
    from integrations.mcp_server import mcp

    core.init()
    server = uvicorn.Server(
        uvicorn.Config(
            mcp.streamable_http_app(), host="127.0.0.1", port=18773, log_level="error"
        )
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        await asyncio.sleep(0.05)
    assert server.started
    try:
        async with (
            streamable_http_client("http://127.0.0.1:18773/mcp") as (read, write),
            ClientSession(read, write) as client,
        ):
            await client.initialize()
            tools = sorted(t.name for t in (await client.list_tools()).tools)
            assert set(tools) == {
                "get_current_task",
                "search_papers",
                "get_source_span",
                "search_evidence",
                "get_experiment_spec",
                "review_run",
                "save_task_submission",
            }
            with core.connect() as conn:
                k = core.state(conn)["selected"][0]
            events = []
            for name, args, err in [
                ("get_current_task", {}, False),
                ("search_papers", {"query": "BIRD"}, False),
                ("search_evidence", {"query": "schema evolution"}, False),
                ("get_source_span", {"paper_id": k, "page": 1}, False),
                ("get_experiment_spec", {}, False),
                ("review_run", {}, False),
                ("save_task_submission", {"note": "test"}, True),
                ("submit_job", {}, True),
            ]:
                r = await client.call_tool(name, args)
                assert r.is_error == err and r.content, (name, r)
                events.append(
                    {
                        "tool": name,
                        "rejected": r.is_error,
                        "response_preview": r.content[0].text[:100],
                    }
                )
            with core.connect() as conn:
                s = core.state(conn)
                assert s["stage"] == 0 and not s["submissions"]
                # Isolate the write boundary by setting a test project at G6.
                s["stage"] = 6
                core.save(conn, s)
            draft = await client.call_tool(
                "save_task_submission", {"note": "Bản nháp kiểm thử G6"}
            )
            assert not draft.is_error
            with core.connect() as conn:
                s = core.state(conn)
                assert (
                    s["stage"] == 6
                    and not s["tasks"]
                    and s["submissions"][0]["status"] == "needs_review"
                )
            events.append(
                {
                    "tool": "save_task_submission",
                    "stage": 6,
                    "rejected": False,
                    "status": "needs_review",
                }
            )
            (root / "docs/evidence/mcp.json").write_text(
                json.dumps(
                    {"tools": tools, "calls": events}, ensure_ascii=False, indent=2
                ),
                encoding="utf8",
            )
            print("MCP verified", len(events))
    finally:
        server.should_exit = True
        thread.join(5)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["MENTOR_DATA"] = tmp
        asyncio.run(main())
