"""副指標 (PREREG): 検索役の起動・web-fetch の数・report.html / digest.html の有無。
usage: py -I searchers.py <rid> ...  -> results/searchers.json (全 rid をまとめて)
検索役 = メインが Agent/Task で起こしたサブエージェントのうち、種別が web-fetch でなく、その中で WebSearch を 1 回以上呼んだ物。
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def one(rid: str) -> dict:
    agents, sub_tools = {}, {}
    for line in open(os.path.join(ROOT, "runs", rid + ".stream.jsonl"), encoding="utf-8"):
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("type") != "assistant":
            continue
        parent = ev.get("parent_tool_use_id")
        for c in (ev.get("message") or {}).get("content") or []:
            if not isinstance(c, dict) or c.get("type") != "tool_use":
                continue
            if c.get("name") in ("Agent", "Task") and not parent:
                inp = c.get("input") or {}
                agents[c["id"]] = {"type": inp.get("subagent_type") or "general-purpose",
                                   "model": inp.get("model"), "desc": inp.get("description")}
            if parent:
                sub_tools.setdefault(parent, []).append(c.get("name"))
    rows = [{**a, "tools": sub_tools.get(k, []), "websearch": sub_tools.get(k, []).count("WebSearch")}
            for k, a in agents.items()]
    ws = os.path.join(ROOT, "runs-ws", rid)
    names = {fn for _, _, fns in os.walk(ws) for fn in fns}
    return {"rid": rid,
            "searchers": sum(1 for r in rows if r["type"] != "web-fetch" and r["websearch"] > 0),
            "web_fetch_agents": sum(1 for r in rows if r["type"] == "web-fetch"),
            "other_agents": sum(1 for r in rows if r["type"] != "web-fetch" and r["websearch"] == 0),
            "report_html": "report.html" in names, "digest_html": "digest.html" in names,
            "agents": rows}


if __name__ == "__main__":
    out = [one(r) for r in sys.argv[1:]]
    with open(os.path.join(ROOT, "results", "searchers.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for o in out:
        print(o["rid"], "searchers", o["searchers"], "web-fetch", o["web_fetch_agents"], "other", o["other_agents"],
              "report", o["report_html"], "digest", o["digest_html"])
