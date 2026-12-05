"""D2: send every row of a frozen benchmark set to /v1/systemone as one choice question.

Conversion is fixed in PREREG.md (do not change after seeing results):
  state = row.state, instructions = row.question, criteria = {opt.id: opt.description}.
Output rows: {id, option_ids, probabilities, confidence, latency_s, input_tokens} in row.options order.
Rows the server rejects are written with "error" and counted as unanswered.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import requests

URL = "http://127.0.0.1:8080/v1/systemone"


def to_request(row: dict) -> dict:
    return {
        "model": "openjev-latest",
        "state": row["state"],
        "questions": {
            "q": {
                "type": "choice",
                "instructions": row["question"],
                "criteria": {opt["id"]: opt["description"] for opt in row["options"]},
            }
        },
    }


def read_answer(row: dict, body: dict) -> dict:
    ans = body["answers"]["q"]
    option_ids = [opt["id"] for opt in row["options"]]
    probs = ans["probabilities"]
    ordered = [float(probs[oid]) for oid in option_ids]
    total = sum(ordered)
    if total <= 0:
        raise ValueError("zero probability mass")
    return {
        "id": row["id"],
        "option_ids": option_ids,
        "probabilities": [p / total for p in ordered],
        "raw_probabilities": ordered,
        "choice": ans.get("choice"),
        "confidence": ans.get("confidence"),
        "input_tokens": body.get("usage", {}).get("input_tokens"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    rows = [json.loads(line) for line in Path(args.input).read_text(encoding="utf-8").splitlines() if line.strip()]
    if args.limit:
        rows = rows[: args.limit]
    out_path = Path(args.output)
    if out_path.exists():
        print(f"refusing to overwrite {out_path}", file=sys.stderr)
        return 2

    session = requests.Session()
    errors = 0
    t_all = time.perf_counter()
    with out_path.open("w", encoding="utf-8") as out:
        for i, row in enumerate(rows, 1):
            t0 = time.perf_counter()
            try:
                r = session.post(URL, json=to_request(row), timeout=120)
                latency = time.perf_counter() - t0
                if r.status_code != 200:
                    raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
                rec = read_answer(row, r.json())
            except Exception as exc:  # noqa: BLE001 - record and continue
                errors += 1
                rec = {"id": row["id"], "error": str(exc)[:300]}
                latency = time.perf_counter() - t0
            rec["latency_s"] = latency
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if i % 25 == 0 or i == len(rows):
                print(f"{i}/{len(rows)} errors={errors} elapsed={time.perf_counter()-t_all:.1f}s", flush=True)
    print(json.dumps({"rows": len(rows), "errors": errors, "wall_s": time.perf_counter() - t_all}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
