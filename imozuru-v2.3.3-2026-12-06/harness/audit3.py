"""第 3 ルート (PREREG): imozuru 腕の「届いた」セルごとに、sources/ の原文ファイルに主張の特徴語があるか。
usage: py -I audit3.py <rid> ...  -> results/audit3.json
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = {
    "q1c1": ["RoFormer", "Rotary Position Embedding"],
    "q1c2": ["旋转式位置编码", "旋轉式位置編碼", "Rotary"],
    "q1c3": ["Attention Is All You Need", "Scaled Dot-Product"],
    "q1c4": ["Position Interpolation", "YaRN", "kaiokendev", "NTK"],
    "q2c1": ["ballast"],
    "q2c2": ["GOGCMIN", "heap ballast", "minimum target heap"],
    "q2c3": ["soft memory limit", "GOMEMLIMIT"],
    "q2c4": ["Guide to the Go Garbage Collector", "Memory limit", "Go 1.19"],
    "q3c1": ["標準時ト定ム", "標準時と定む", "東経百三十五度"],
    "q3c2": ["Prime Meridian", "Greenwich"],
    "q3c3": ["標準時を通報"],
    "q3c4": ["日本標準時", "標準時"],
}


def source_texts(rid: str) -> dict:
    out = {}
    for dp, _, fns in os.walk(os.path.join(ROOT, "runs-ws", rid)):
        if "sources" not in dp.replace("\\", "/").split("/"):
            continue
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                out[fn] = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                pass
    return out


if __name__ == "__main__":
    res = []
    for rid in sys.argv[1:]:
        g = json.load(open(os.path.join(ROOT, "results", f"grade-{rid}.json"), encoding="utf-8"))
        texts = source_texts(rid)
        for cid, stage in g["stages"].items():
            if stage != "reached":
                continue
            hits = [fn for fn, t in texts.items() if any(w.lower() in t.lower() for w in WORDS[cid])]
            res.append({"rid": rid, "claim": cid, "match": bool(hits), "files": hits[:4]})
    with open(os.path.join(ROOT, "results", "audit3.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("reached cells", len(res), "match", sum(r["match"] for r in res))
    for r in res:
        if not r["match"]:
            print("NO MATCH", r["rid"], r["claim"])
