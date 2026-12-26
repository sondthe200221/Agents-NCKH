import subprocess
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

from pypdf import PdfReader

papers = {
    "EvoSchema": "https://www.vldb.org/pvldb/vol18/p3655-zhang.pdf",
    "BIRD": "https://arxiv.org/pdf/2305.03111",
    "XiYan-SQL": "https://arxiv.org/pdf/2507.04701",
}


def get(pair):
    title, url = pair
    path = Path(__file__).parent / "library" / f"{title}.pdf"
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        subprocess.run(
            [
                "curl.exe",
                "-fsSL",
                "--max-time",
                "90",
                "--retry",
                "2",
                url,
                "-o",
                str(path),
            ],
            check=True,
        )
    doc = PdfReader(path)
    print(
        title,
        len(doc.pages),
        sha256(path.read_bytes()).hexdigest(),
        doc.pages[0].extract_text()[:90],
        flush=True,
    )


if __name__ == "__main__":
    list(ThreadPoolExecutor(3).map(get, papers.items()))
