"""Local launcher for the Atlas desktop demo."""

import hashlib
import json
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

import httpx
import uvicorn

import mentor
from domain import ROOT

R = ROOT.parent / "runtime"
os.chdir(ROOT)
children = []
bridges = []


def spawn(args, cwd, log):
    with (R / log).open("ab") as f:
        proc = subprocess.Popen(
            args,
            cwd=cwd,
            stdout=f,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    children.append(proc)
    return proc


def stop():
    for p in children[::-1]:
        if p.poll() is None:
            p.terminate()
    for bridge in bridges:
        bridge.stop(0).wait()


def wait_url(c, url, proc, seconds=360):
    for i in range(seconds):
        if proc.poll() is not None:
            raise RuntimeError(f"Dịch vụ dừng, xem log trong {R}")
        try:
            if c.get(url, timeout=2).is_success:
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)
    raise RuntimeError("Dịch vụ chưa sẵn sàng. Xem nhật ký runtime.")


def localai_args(local, directory, port=18080):
    args = [
        str(local),
        "run",
        "--address",
        f"127.0.0.1:{port}",
        "--addons-enabled=false",
    ]
    for name in ["data-path", "models-path", "localai-config-dir", "backends-path"]:
        (directory / name).mkdir(exist_ok=True)
        args.extend(["--" + name, "./" + name])
    return args


def localai_listener():
    if os.name != "nt":
        raise RuntimeError("Tự phục hồi cổng 18080 hiện chỉ hỗ trợ Windows.")
    script = """
    $listener = Get-NetTCPConnection -LocalPort 18080 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($listener) {
        Get-CimInstance Win32_Process -Filter ("ProcessId=" + $listener.OwningProcess) |
            Select-Object ProcessId,ExecutablePath,CommandLine | ConvertTo-Json -Compress
    }
    exit 0
    """
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        capture_output=True,
        text=True,
        check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return json.loads(result.stdout) if result.stdout.strip() else None


def terminate_localai(pid):
    # Query ownership again immediately before stopping this specific process.
    owner = localai_listener()
    if not owner or owner["ProcessId"] != pid:
        raise RuntimeError("Tiến trình cổng 18080 đã đổi. Thử lại.")
    validate_localai_owner(owner)
    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-Command",
            f"Stop-Process -Id {int(pid)} -ErrorAction Stop",
        ],
        check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def validate_localai_owner(owner):
    path = owner.get("ExecutablePath")
    expected = R / "local-ai-v5.2.0-windows-amd64.exe"
    if (
        not path
        or Path(path).resolve() != expected.resolve()
        or "--address 127.0.0.1:18080" not in (owner.get("CommandLine") or "")
    ):
        raise RuntimeError("Cổng 18080 thuộc chương trình khác. Không thể tự nối lại.")


def release_localai_port():
    owner = localai_listener()
    if owner:
        validate_localai_owner(owner)
        terminate_localai(owner["ProcessId"])
        for _ in range(30):
            with socket.socket() as sock:
                if sock.connect_ex(("127.0.0.1", 18080)) != 0:
                    return
            time.sleep(0.1)
        raise RuntimeError("Cổng 18080 chưa được giải phóng.")


def llama_available(client):
    try:
        client.get("http://127.0.0.1:18081/health", timeout=2).raise_for_status()
        models = client.get("http://127.0.0.1:18081/v1/models", timeout=2)
        models.raise_for_status()
        return any(m["id"] == mentor.MODEL for m in models.json()["data"])
    except (httpx.HTTPError, ValueError, KeyError):
        return False


def verify_localai(client):
    return mentor.verify_reply(client)


def connect_localai(client):
    from integrations import loopback

    release_localai_port()
    bridge, options = loopback.start(18081, mentor.MODEL)
    bridges.append(bridge)
    local = R / "local-ai-v5.2.0-windows-amd64.exe"
    la = spawn(localai_args(local, R) + options, R, "localai.log")
    base = "http://127.0.0.1:18080"
    wait_url(client, base + "/readyz", la)
    if not mentor.ready():
        client.post(
            base + "/api/remotes",
            json={
                "kind": "openai",
                "name": "Atlas",
                "url": "http://127.0.0.1:18081/v1",
                "models": [{"id": mentor.MODEL}],
            },
        ).raise_for_status()
    verify_localai(client)
    print("LocalAI đã trả lời qua llama-server.", flush=True)


def combo():
    with httpx.Client(trust_env=False) as client:
        if llama_available(client):
            connect_localai(client)
            return
    llama = next((R / "llama").rglob("llama-server.exe"), None)
    local = R / "local-ai-v5.2.0-windows-amd64.exe"
    weights = sorted(R.glob("Qwen4-35B-A3B-UD-IQ2_XXS-*.gguf"))
    if not (llama and local.exists() and len(weights) == 2):
        raise RuntimeError("Chưa đủ tệp combo 1. Chế độ hướng dẫn vẫn khả dụng.")
    for file, h in zip(
        weights,
        [
            "a3279790ac5ed52479275f9d7877f473f98261620541184d51a46d4414e2cc3b",
            "419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4",
        ],
    ):
        with file.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != h:
                raise RuntimeError("Sai SHA-256 " + file.name)
    from argparse import ArgumentParser

    parser = ArgumentParser()
    parser.add_argument("--ai", action="store_true")
    parser.add_argument("--ctx", type=int, choices=[16384, 24576, 32768], default=16384)
    parser.add_argument("--cache", type=int, default=0)
    parser.add_argument("--mtp", action="store_true")
    opt = parser.parse_args()
    args = [
        str(llama),
        "-m",
        str(weights[0]),
        "--host",
        "127.0.0.1",
        "--port",
        "18081",
        "--alias",
        mentor.MODEL,
        "-c",
        str(opt.ctx),
        "-np",
        "1",
        "-fa",
        "on",
        "-ctk",
        "q8_0",
        "-ctv",
        "q8_0",
    ]
    if opt.cache:
        args += ["--moe-cache-mib", str(opt.cache)]
    if opt.mtp:
        args += ["--spec-type", "draft-mtp", "--spec-draft-n-max", "3"]
    (R / "flags.json").write_text(json.dumps(args))
    with httpx.Client(trust_env=False, timeout=30) as c:
        ll = spawn(args, llama.parent, "llama.log")
        wait_url(c, "http://127.0.0.1:18081/health", ll)
        connect_localai(c)


def start_ai():
    try:
        combo()
    except (RuntimeError, httpx.HTTPError, OSError) as e:
        stop()
        print(e, flush=True)


def open_browser():
    for _ in range(150):
        try:
            with socket.create_connection(("127.0.0.1", 18772), timeout=1):
                break
        except OSError:
            time.sleep(1)
    else:
        return
    webbrowser.open("http://127.0.0.1:18772")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    R.mkdir(exist_ok=True)
    try:
        if "--repair-localai" in sys.argv:
            with httpx.Client(trust_env=False) as client:
                if not llama_available(client):
                    raise RuntimeError("Chưa có model tại cổng 18081 để nối lại.")
                connect_localai(client)
                # Keep the bridge alive for the lifetime of the existing llama-server.
                while llama_available(client) and all(
                    p.poll() is None for p in children
                ):
                    time.sleep(5)
            sys.exit(0)
        if "--ai" in sys.argv:
            threading.Thread(target=start_ai, daemon=True).start()
        threading.Thread(target=open_browser, daemon=True).start()
        uvicorn.run("app:app", host="127.0.0.1", port=18772)
    finally:
        stop()
