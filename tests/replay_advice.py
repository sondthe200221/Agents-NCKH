"""Replay the four synthetic research questions against an isolated Atlas API."""

import json
import os
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
EVIDENCE = ROOT / "docs" / "evidence"


def main():
    original = EVIDENCE / "atlas-skill-eval-2026-12-14" / "guided.json"
    results = []
    with tempfile.TemporaryDirectory(dir=ROOT.parent) as tmp:
        os.environ["MENTOR_DATA"] = tmp
        import app
        import core

        assert core.DATA.resolve() == Path(tmp).resolve()
        with TestClient(app.app, headers={"X-Mentor": "1"}) as client:
            for run in json.loads(original.read_text(encoding="utf8"))["runs"]:
                if run["mode"] != "guided":
                    continue
                ctx = run["context"]
                with core.connect() as db:
                    state = core.initial()
                    state["personal"].update(
                        answers=ctx["answers"],
                        profile=ctx["profile"],
                        track=ctx["track"],
                        progress=ctx["recent_notes"],
                    )
                    core.save(db, state)
                rev = client.get("/api/project").json()["rev"]
                response = client.post(
                    "/api/chat", json={"rev": rev, "q": ctx["question"]}
                )
                response.raise_for_status()
                answer = client.get("/api/project").json()["chat"][-1]
                assert answer["stats"]["skill"] == "results"
                results.append(
                    {
                        "case": run["case"],
                        "criterion": run["criterion"],
                        "notes": ctx["recent_notes"],
                        "earlier_prompt_trial": run["reply"],
                        "current": answer,
                    }
                )
                print(run["case"], answer["text"], flush=True)
    assert len(results) == 4
    path = EVIDENCE / "atlas-research-2026-12-14" / "replay.json"
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
