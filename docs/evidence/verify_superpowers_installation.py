"""Validate this project-scoped integration; does not run Atlas or agent evals."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote


REPO = Path(__file__).resolve().parents[2]
EVIDENCE = REPO / "docs/evidence"
NAMES = {
    "systematic-debugging",
    "verification-before-completion",
    "test-driven-development",
}
EXPECTED_BLOBS = {
    "systematic-debugging/SKILL.md": "49ac00f03e8d6cd4e5bcc231baab562530e0841d",
    "systematic-debugging/condition-based-waiting-example.ts": "703a06b653160d060bbf46ab5c6e0cd7446bd592",
    "systematic-debugging/condition-based-waiting.md": "8f08dfe34600651e502bf09e0546f987c6f250f9",
    "systematic-debugging/defense-in-depth.md": "3505fb0df769b4ae1a6b52687a4f04dfaefabb3e",
    "systematic-debugging/find-polluter.sh": "985f5d08ccf8a3f2d40739cfcaf4413bb24bf1cb",
    "systematic-debugging/root-cause-tracing.md": "0e72e8f9566b7ef85e814633d1feacad9d0c5868",
    "test-driven-development/SKILL.md": "46838cc9e893c06259e3bdad0fc2425b36242f15",
    "test-driven-development/writing-good-tests.md": "d3c4482fd30b4f9084bb61545fe73939a7502c28",
    "verification-before-completion/SKILL.md": "7d45333cc4a49c57a80df6c1fe2fa777a207afbc",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def slug(heading):
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def verify():
    baseline = json.loads((EVIDENCE / "superpowers-integration-baseline-2026-12-13.json").read_text(encoding="utf-8"))
    source = json.loads((EVIDENCE / "superpowers-source-2026-12-13.json").read_text(encoding="utf-8"))
    skills = REPO / ".agents/skills"
    assert {p.parent.name for p in skills.rglob("SKILL.md")} == NAMES
    assert {p.name for p in skills.iterdir() if p.is_dir()} == NAMES
    assert not any(p.is_symlink() for p in skills.rglob("*"))
    assert source["ref"] == "522986dabe61efd8bee711a6ffe30df679cf6195"
    downloaded = source["downloaded_files_before_adaptation"]
    assert set(downloaded) == {f".agents/skills/{p}" for p in EXPECTED_BLOBS}
    for path, blob in EXPECTED_BLOBS.items():
        assert downloaded[f".agents/skills/{path}"]["git_blob_sha1"] == blob, path
    license_bytes = (skills / "LICENSE.superpowers").read_bytes()
    assert hashlib.sha1(b"blob " + str(len(license_bytes)).encode() + b"\0" + license_bytes).hexdigest() == "abf0390320aa14406af7a520b9b0739fdda9bf08"

    validator = Path.home() / ".codex/skills/.system/skill-creator/scripts/quick_validate.py"
    checks = []
    for name in sorted(NAMES):
        command = [sys.executable, str(validator), str(skills / name)]
        result = subprocess.run(command, capture_output=True, text=True)
        checks.append({"skill": name, "command": command, "exit_code": result.returncode, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()})
        assert result.returncode == 0, checks[-1]

    docs = [REPO.parent / "AGENTS.md", REPO / "AGENTS.md", REPO / "docs/superpowers-integration.md", REPO / "docs/verification.md"]
    docs += sorted(skills.rglob("*.md"))
    local_links = []
    for doc in docs:
        text = doc.read_text(encoding="utf-8")
        if doc.is_relative_to(skills):
            assert "superpowers:" not in text, doc
        for target in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", text):
            if re.match(r"^[a-zA-Z][\w+.-]*:", target):
                continue
            relative, _, fragment = unquote(target).partition("#")
            resolved = (doc.parent / relative).resolve() if relative else doc
            assert resolved.is_file(), (doc, target)
            if fragment and resolved.suffix == ".md":
                headings = re.findall(r"^#{1,6}\s+(.+)$", resolved.read_text(encoding="utf-8"), re.M)
                assert fragment in {slug(h) for h in headings}, (doc, target, headings)
            local_links.append({"from": str(doc.relative_to(REPO.parent)), "target": target})

    changed = []
    for path, before in baseline["repo_files_sha256_before"].items():
        assert (REPO / path).is_file(), f"Missing existing file: {path}"
        if digest(REPO / path) != before:
            changed.append(path)
    assert set(changed) <= {"AGENTS.md", "docs/verification.md"}, changed
    log_prefix = (REPO / "docs/verification.md").read_bytes().split(
        "\n\n## Tích hợp ba skill lập trình Atlas ngày 13/12/2026".encode("utf-8"), 1
    )[0]
    assert hashlib.sha256(log_prefix).hexdigest() == baseline["repo_files_sha256_before"]["docs/verification.md"]
    parent_changed = []
    for path, before in baseline["parent_files_sha256_before"].items():
        if digest(REPO.parent / path) != before:
            parent_changed.append(path)
    assert parent_changed == ["AGENTS.md"], parent_changed
    assert digest(REPO / "docs/agent-playbook.md") == baseline["parent_files_sha256_before"]["AI_Agent_Coding_Practical_Playbook_Vietnamese.md"]
    assert subprocess.run(["git", "check-ignore", ".agents/skills/systematic-debugging/SKILL.md"], cwd=REPO, capture_output=True).returncode == 1
    adapted = [path for path, meta in downloaded.items() if digest(REPO / path) != meta["sha256"]]
    assert set(adapted) == {
        ".agents/skills/systematic-debugging/SKILL.md",
        ".agents/skills/systematic-debugging/root-cause-tracing.md",
        ".agents/skills/systematic-debugging/condition-based-waiting.md",
        ".agents/skills/test-driven-development/SKILL.md",
        ".agents/skills/test-driven-development/writing-good-tests.md",
        ".agents/skills/verification-before-completion/SKILL.md",
    }, adapted
    return {
        "status": "PASS",
        "verification_date_local": "2026-12-13",
        "repo": str(REPO),
        "source_commit": source["ref"],
        "upstream_blob_matches": len(EXPECTED_BLOBS),
        "license_blob_matches": True,
        "skill_validation": checks,
        "local_links_checked": len(local_links),
        "local_links": local_links,
        "baseline_repo_files": len(baseline["repo_files_sha256_before"]),
        "existing_repo_files_changed": changed,
        "existing_parent_files_changed": parent_changed,
        "original_verification_log_bytes_preserved": len(log_prefix),
        "adapted_source_files": adapted,
        "installed_files_sha256": {p.relative_to(REPO).as_posix(): digest(p) for p in sorted(skills.rglob("*")) if p.is_file()},
        "limits": ["No fresh Codex discovery/selector session", "No behavioral agent eval or pressure test", "Reference Bash/TypeScript not executed", "Atlas/model/LocalAI and application tests not run for this documentation/skill integration"],
    }


if __name__ == "__main__":
    report_path = EVIDENCE / "superpowers-check-2026-12-13.json"
    report_path.write_text('{"status": "RUNNING"}\n', encoding="utf-8")
    try:
        report = verify()
    except Exception as exc:
        report = {"status": "FAIL", "error": str(exc)}
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("status", "error", "local_links_checked", "baseline_repo_files", "existing_repo_files_changed") if key in report}, ensure_ascii=False))
    raise SystemExit(0 if report["status"] == "PASS" else 1)
