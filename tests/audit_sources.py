"""Check source offsets and anchors with independent PDF extraction and Qwen4 token counts."""

import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT.parent / "work/tokenlib")]
from tokenizers import Tokenizer

import papers


def normalized(t):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", t).casefold())


def main(output=ROOT / "docs/evidence/sources.json"):
    tokpath = ROOT.parent / "runtime/tokenizer.json"
    t = Tokenizer.from_file(str(tokpath))
    result = {
        "tokenizer": "Qwen/Qwen4-35B-A3B/tokenizer-compat/tokenizer.json",
        "tokenizer_sha256": hashlib.sha256(tokpath.read_bytes()).hexdigest(),
        "documents": [],
    }
    db = sqlite3.connect(":memory:")
    db.executescript(
        "create table papers(id,body);create table spans(paper,page,text);"
    )
    for name, expected in papers.EDITIONS.items():
        file = ROOT / "library" / (name + ".pdf")
        key = papers.index(db, file, name)
        assert key == expected
        book = json.loads(
            db.execute("select body from papers where id=?", (key,)).fetchone()[0]
        )
        pages = [
            r[0]
            for r in db.execute(
                "select text from spans where paper=? order by page", (key,)
            )
        ]
        doc = pdfium.PdfDocument(file)
        assert len(doc) == len(pages) == book["processed"]
        matches = []
        assert len(book["notes"]) == len(papers.NOTES[name][2])
        for note, (n, a, section, vi) in zip(book["notes"], papers.NOTES[name][2]):
            page = doc[n - 1]
            textpage = page.get_textpage()
            source = textpage.get_text_bounded()
            assert (
                note["page"] == n
                and pages[n - 1][note["start"] : note["end"]] == note["quote"]
            )
            assert normalized(a) in normalized(note["quote"])
            matches.append(
                {
                    "page": n,
                    "section": section,
                    "anchor": a,
                    "interpretation": vi,
                    "start": note["start"],
                    "end": note["end"],
                    "literal_offset": True,
                    "pdfium_anchor": normalized(a) in normalized(source),
                }
            )
            textpage.close()
            page.close()
        doc.close()
        count = len(t.encode("\n".join(pages)).ids)
        result["documents"].append(
            {
                "name": name,
                "sha256": key,
                "pages": len(pages),
                "tokens": count,
                "flagged": book["flagged"],
                "claims": matches,
            }
        )
        print(
            name,
            len(pages),
            count,
            len(matches),
            [x["anchor"] for x in matches if not x["pdfium_anchor"]],
        )
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    assert all(c["pdfium_anchor"] for b in result["documents"] for c in b["claims"])


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
