"""Time the normal Atlas model startup. Leave the local bridge active for the UI."""

import json
import sys
import threading
import time
from pathlib import Path

import httpx
import psutil

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import benchmark
import launch


def main(target):
    stop = threading.Event()
    samples = []
    with httpx.Client(trust_env=False) as c:
        reuse = launch.llama_available(c)
    thread = threading.Thread(
        target=benchmark.sample, args=(stop, samples), daemon=True
    )
    thread.start()
    started = time.monotonic()
    try:
        launch.combo()
    finally:
        elapsed = time.monotonic() - started
        stop.set()
        thread.join(5)
    with httpx.Client(trust_env=False) as c:
        assert launch.llama_available(c)
        test = launch.verify_localai(c)
    data = {
        "reused": reuse,
        "combo_to_first_reply_seconds": round(elapsed, 2),
        "os_cache": "unchanged",
        "sample_count": len(samples),
        "system_ram_peak_bytes": max(ram for _, ram in samples),
        "gpu_peak_mib": max(v for v, _ in samples),
        "check": test["choices"][0]["message"]["content"],
        "model": test["model"],
        "llama_pid": next(
            (p.pid for p in launch.children if "llama-server.exe" in str(p.args)), None
        ),
        "free_ram_end": psutil.virtual_memory().available,
    }
    target.write_text(json.dumps(data, indent=2), encoding="utf8")
    print(data, flush=True)
    with httpx.Client(trust_env=False) as c:
        while all(p.poll() is None for p in launch.children) and launch.llama_available(
            c
        ):
            time.sleep(5)


if __name__ == "__main__":
    try:
        main(Path(sys.argv.pop(1)))
    finally:
        launch.stop()
