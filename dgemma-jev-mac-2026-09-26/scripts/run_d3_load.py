"""D3 concurrency: README's 3-question request at concurrency 1/16/32/64, N requests each.

State is varied per request (a counter and a random word) so prefix caching does not serve a hit.
Reports req/s, p50 and p95 latency per level as JSON lines.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

URL = "http://127.0.0.1:8080/v1/systemone"
WORDS = ["router", "invoice", "printer", "login", "refund", "outage", "latency", "portal", "badge", "backup"]


def request_body(n: int) -> dict:
    w = random.choice(WORDS)
    return {
        "model": "openjev-latest",
        "state": f"Ticket #{n}: the {w} is broken again and we have a demo with our biggest client at noon.",
        "questions": {
            "urgent": {"type": "noul", "instructions": "Does the customer need a reply within the hour?"},
            "team": {"type": "choice", "instructions": "Which team should handle it?",
                     "criteria": {"outage": "service down", "billing": "charges, refunds", "feature": "requests, how-to"}},
            "tone": {"type": "score", "instructions": "How upset is the customer?",
                     "criteria": ["calm", "annoyed", "furious"]},
        },
    }


def one(session: requests.Session, n: int) -> tuple[float, bool]:
    t0 = time.perf_counter()
    try:
        r = session.post(URL, json=request_body(n), timeout=120)
        ok = r.status_code == 200
    except Exception:  # noqa: BLE001
        ok = False
    return time.perf_counter() - t0, ok


def level(conc: int, n_req: int) -> dict:
    local = threading.local()

    def worker(i: int):
        if not hasattr(local, "s"):
            local.s = requests.Session()
        return one(local.s, i)

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=conc) as pool:
        results = list(pool.map(worker, range(n_req)))
    wall = time.perf_counter() - t0
    lat = sorted(l for l, ok in results if ok)
    fails = sum(1 for _, ok in results if not ok)
    q = statistics.quantiles(lat, n=20) if len(lat) >= 20 else None
    return {
        "concurrency": conc, "requests": n_req, "failures": fails, "wall_s": wall,
        "req_per_s": (n_req - fails) / wall,
        "p50_ms": statistics.median(lat) * 1000 if lat else None,
        "p95_ms": (q[18] * 1000) if q else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--levels", default="1,16,32,64")
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    random.seed(args.seed)
    for c in (int(x) for x in args.levels.split(",")):
        level(c, 8)  # warm-up
        print(json.dumps(level(c, args.n)), flush=True)


if __name__ == "__main__":
    main()
