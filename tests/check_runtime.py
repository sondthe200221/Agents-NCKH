"""P0 smoke test. An actual streamed answer must come back from both local endpoints."""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))


def measure():
    import benchmark
    import launch
    import mentor

    records = []
    target = root / "docs/evidence/runtime.json"
    start = time.monotonic()
    try:
        launch.combo()
        records.append({"startup_including_hash_s": time.monotonic() - start})
        for prompt in benchmark.prompts:
            for port in [18081, 18080]:
                row = benchmark.measure(port, prompt)
                assert row["answer"].strip(), row
                records.append(row)
                print(
                    port,
                    row.get("ttft_s"),
                    row.get("peak_vram_mib"),
                    row["answer"][:90],
                    flush=True,
                )
                target.write_text(
                    json.dumps(records, ensure_ascii=False, indent=2), encoding="utf8"
                )
        import core

        core.init()
        output = mentor.propose()
        records.append(output)
        with core.connect() as db:
            assert core.state(db)["stage"] == 0
        target.write_text(
            json.dumps(records, ensure_ascii=False, indent=2), encoding="utf8"
        )
    finally:
        launch.stop()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as data:
        os.environ["MENTOR_DATA"] = data
        measure()
