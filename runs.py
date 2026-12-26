import csv
import io
import json
import math
import re

from domain import BASES, sha


def fixture(protocol):
    meta = {
        "protocol": protocol["version"],
        "spec": protocol["spec"],
        "code_commit": "demo-v1",
        "train_ids": ["train0"],
    }
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["baseline", "id", "gold", "prediction", "used"])
    for b, mask in zip(BASES, ["11111", "00000", "10000", "11100", "11110", "11000"]):
        for i, (g, u) in enumerate(
            zip(["VALID", "VALID", "STALE", "STALE", "UNKNOWN"], mask)
        ):
            w.writerow([b, f"demo{i}", g, "VALID" if int(u) else "STALE", u])
    return json.dumps(meta).encode(), out.getvalue().encode(), b"illustrative only"


def review(protocol, files, example=False):
    config, results, log = files
    m = json.loads(config)
    if (
        not isinstance(m, dict)
        or m.get("protocol") != protocol["version"]
        or m.get("spec") != protocol["spec"]
    ):
        raise ValueError("Sai giao thức, revision, split, pool, seed hoặc evaluator.")
    if (
        not m.get("code_commit")
        or not log.strip()
        or not isinstance(m.get("train_ids"), list)
        or not m["train_ids"]
    ):
        raise ValueError("Cần code_commit, log và train_ids để kiểm tra rò rỉ.")
    if (protocol["spec"]["mode"] == "illustrative") != example:
        raise ValueError("Nguồn kết quả khác chế độ giao thức.")
    if not example and (
        not re.fullmatch("[a-f0-9]{7,64}", str(m["code_commit"]))
        or log == b"illustrative only"
    ):
        raise ValueError("Cần mã commit thật và log của bạn.")
    rows = {b: {} for b in BASES}
    train = set(map(str, m["train_ids"]))
    for r in csv.DictReader(io.StringIO(results.decode("utf-8-sig")), strict=True):
        b, i, g, p, u = [
            (r.get(k) or "").strip()
            for k in ("baseline", "id", "gold", "prediction", "used")
        ]
        if i in train:
            raise ValueError("Rò rỉ dữ liệu train ở ID " + i)
        if (
            b not in rows
            or not i
            or i in rows[b]
            or g not in ("VALID", "STALE", "UNKNOWN")
            or p not in ("VALID", "STALE", "REVALIDATE", "UNKNOWN")
            or u not in ("0", "1")
        ):
            raise ValueError("CSV trùng ID hoặc sai định dạng.")
        if b == "dependency" and u == "1" and (p != "VALID" or g == "UNKNOWN"):
            raise ValueError("Bộ lọc dùng episode chưa xác minh.")
        rows[b][i] = (g, p, int(u))
    gold = {k: v[0] for k, v in rows["all"].items()}
    metrics = []
    for b, items in rows.items():
        if not gold or {k: v[0] for k, v in items.items()} != gold:
            raise ValueError("Sáu baseline phải cùng ID và nhãn tham chiếu.")

        def rate(a):
            return sum(a) / len(a) if a else None

        v = list(items.values())
        metrics.append(
            {
                "name": b,
                "accuracy": rate([g == p for g, p, u in v if g != "UNKNOWN"]),
                "stale": rate([u for g, p, u in v if g != "VALID"]),
                "retention": rate([u for g, p, u in v if g == "VALID"]),
                "errors": [
                    i
                    for i, (g, p, u) in items.items()
                    if (g != "UNKNOWN" and g != p) or (g != "VALID" and u)
                ],
            }
        )
    pairs = [
        int(v[1] == v[0]) - int(rows["all"][i][1] == v[0])
        for i, v in rows["dependency"].items()
        if v[0] != "UNKNOWN"
    ]
    delta = rate(pairs)
    margin = (
        1.96
        * math.sqrt(
            sum((x - delta) ** 2 for x in pairs) / (len(pairs) * (len(pairs) - 1))
        )
        if len(pairs) >= 30
        else None
    )
    return {
        "origin": "illustrative" if example else "user_upload",
        "hashes": [sha(f) for f in files],
        "metrics": metrics,
        "n": len(gold),
        "unknown": list(gold.values()).count("UNKNOWN"),
        "version": protocol["version"],
        "delta": delta,
        "margin": margin,
        "commit": m["code_commit"],
    }
