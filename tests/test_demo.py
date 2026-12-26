"""Run only against a temporary project, leaving user decisions untouched."""

import json

import pytest
from fastapi.testclient import TestClient

import app
import core
import mentor
import runs
from domain import TASKS, draft


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "DATA", tmp_path)
    monkeypatch.setattr(app, "DATA", tmp_path)
    monkeypatch.setattr(mentor, "ready", lambda: False)
    with TestClient(app.app, headers={"X-Mentor": "1"}) as c:
        revision = c.get("/api/project").json()["rev"]
        result = c.post(
            "/api/action",
            json={"rev": revision, "op": "guide", "data": {"event": "template"}},
        )
        assert result.is_success
        yield c


def state(c):
    return c.get("/api/project").json()


def action(c, op="approve", status=200, **data):
    r = c.post("/api/action", json={"rev": state(c)["rev"], "op": op, "data": data})
    assert r.status_code == status, r.text


def test_pipeline(client):
    c = client
    s = state(c)
    assert len(s["doc"]["questions"]) == 5
    assert len(s["books"]) >= 3
    assert {b["name"]: len(b["notes"]) for b in s["books"].values()} == {
        "BIRD": 8,
        "EvoSchema": 8,
        "XiYan-SQL": 8,
    }
    action(c, profile="Cá nhân, 10 tuần, dữ liệu mở.")
    action(c, status=422, rq="?", hypothesis="thiếu")
    action(
        c, rq=s["fields"]["rq"], hypothesis=s["fields"]["hypothesis"], measurable=True
    )
    action(c, selected=s["selected"])
    action(c, status=422)
    for k, b in s["books"].items():
        for note in b["notes"]:
            page = c.get(f"/api/page/{k}/{note['page']}").json()["text"]
            assert page[note["start"] : note["end"]] == note["quote"]
        action(
            c,
            "review",
            422,
            id=k,
            page=1,
            quote="A fabricated statement with no source.",
            comment="Không có chứng cứ",
        )
        action(
            c,
            "review",
            id=k,
            page=note["page"],
            quote=note["quote"],
            comment="Ghi chú kiểm thử",
        )
    action(c)
    action(c, gap=s["fields"]["gap"], counter=s["fields"]["counter"])
    action(c, plan=draft())
    action(c, "fixture", 422)
    for task in TASKS:
        action(c, "task", note="Diễn tập " + task[0])
    action(c, "fixture")
    action(c)
    assert state(c)["runs"][0]["origin"] == "illustrative"
    action(c)
    action(c)
    assert state(c)["done"]
    assert "demo-v1" not in c.get("/export/report").text
    archive = c.get("/export/backup").content
    action(c, "revise", stage=1)
    assert state(c)["tasks"] == [] and len(state(c)["protocols"]) == 1
    assert c.post("/api/restore", files={"file": ("backup.zip", archive)}).is_success
    assert state(c)["done"]


def test_paid_action_blocked(client):
    action(client, "submit_job", 403)
    assert state(client)["stage"] == 0


@pytest.mark.parametrize("key", ["pool", "revision", "evaluator", "split", "seed"])
def test_mismatch(key):
    p = {"version": 1, "spec": draft()}
    config, csv, log = runs.fixture(p)
    m = json.loads(config)
    m["spec"][key] = "wrong"
    with pytest.raises(ValueError):
        runs.review(p, [json.dumps(m).encode(), csv, log], True)


def test_leak():
    p = {"version": 1, "spec": draft()}
    config, csv, log = runs.fixture(p)
    with pytest.raises(ValueError, match="Rò rỉ"):
        runs.review(p, [config, csv.replace(b"demo0", b"train0"), log], True)
