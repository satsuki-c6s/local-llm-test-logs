"""D3 (b): same rows answered by text generation on /v1/chat/completions.

The model must return {"choice": "<option id>"} as JSON. Broken JSON or an unknown id counts as
unanswered (recorded with "error"). Output rows: {id, option_ids, probabilities (one-hot), latency_s}.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import requests

URL = "http://127.0.0.1:8080/v1/chat/completions"


def prompt(row: dict) -> str:
    opts = "\n".join(f"- {opt['id']}: {opt['description']}" for opt in row["options"])
    return (
        f"Situation:\n{row['state']}\n\nQuestion: {row['question']}\n\nOptions:\n{opts}\n\n"
        'Reply with JSON only, exactly {"choice": "<option id>"}.'
    )


def parse_choice(text: str, option_ids: list[str]) -> str:
    m = re.search(r"\{.*?\}", text, re.S)
    if not m:
        raise ValueError("no JSON object")
    obj = json.loads(m.group(0))
    choice = obj.get("choice")
    if choice not in option_ids:
        raise ValueError(f"unknown choice {choice!r}")
    return choice


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--max-tokens", type=int, default=64)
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
            option_ids = [opt["id"] for opt in row["options"]]
            body = {
                "model": "diffusiongemma-26b",
                "messages": [{"role": "user", "content": prompt(row)}],
                "max_tokens": args.max_tokens,
                "response_format": {"type": "json_object"},
            }
            text = ""
            t0 = time.perf_counter()
            try:
                r = session.post(URL, json=body, timeout=300)
                latency = time.perf_counter() - t0
                if r.status_code != 200:
                    raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
                j = r.json()
                text = j["choices"][0]["message"]["content"] or ""
                choice = parse_choice(text, option_ids)
                rec = {
                    "id": row["id"],
                    "option_ids": option_ids,
                    "probabilities": [1.0 if oid == choice else 0.0 for oid in option_ids],
                    "choice": choice,
                    "raw_text": text[:300],
                    "output_tokens": j.get("usage", {}).get("completion_tokens"),
                }
            except Exception as exc:  # noqa: BLE001
                errors += 1
                rec = {"id": row["id"], "error": str(exc)[:300], "raw_text": text[:300]}
                latency = time.perf_counter() - t0
            rec["latency_s"] = latency
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if i % 25 == 0 or i == len(rows):
                print(f"{i}/{len(rows)} errors={errors} elapsed={time.perf_counter()-t_all:.1f}s", flush=True)
    print(json.dumps({"rows": len(rows), "errors": errors, "wall_s": time.perf_counter() - t_all}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
