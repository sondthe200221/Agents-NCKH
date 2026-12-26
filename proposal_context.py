"""Find short source passages in Word tables without modifying the project or DOCX."""

import re
from functools import lru_cache
from io import BytesIO
from itertools import pairwise

from docx import Document

from domain import PROPOSAL, sha


@lru_cache(maxsize=2)
def _table_rows(content):
    records = []
    for table_no, table in enumerate(Document(BytesIO(content)).tables, 1):
        for row_no, row in enumerate(table.rows, 1):
            cells = list(
                dict.fromkeys(c.text.strip() for c in row.cells if c.text.strip())
            )
            if len(cells) > 1:
                records.append((table_no, row_no, cells[0], " | ".join(cells)))
    return records


def find_rows(digest, question):
    content = PROPOSAL.read_bytes()
    if sha(content) != digest:
        return []
    terms = re.findall(r"\w+", question.casefold())
    phrases = {f"{a} {b}" for a, b in pairwise(terms) if len(a) + len(b) >= 9}
    labels = {
        s for s in terms if len(s) >= 5 or any(c.isdigit() for c in s) and len(s) >= 3
    }
    labels.discard("không")
    ranked = []
    for table, row, name, quote in _table_rows(content):
        text = quote.casefold()
        score = sum(4 for phrase in phrases if phrase in text) + sum(
            1 for word in labels if word in text
        )
        if any(term in labels for term in re.findall(r"\w+", name.casefold())):
            score += 3
        if row > 1 and name.casefold() in terms:
            score += 5
        if score and row > 1:
            ranked.append(
                (score, len(quote), {"table": table, "row": row, "quote": quote[:700]})
            )
    return [r for _, _, r in sorted(ranked, key=lambda x: (-x[0], x[1]))[:3]]
