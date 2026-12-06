"""Machine grading for the imozuru bench (frozen with PREREG).
usage: py -I grade.py <rid> [<rid> ...]   -> writes results/grade-<rid>.json and prints a summary line

Per claim stage (machine):
  reached  = some URL the run successfully opened (main agent or subagent; WebFetch or a Bash command)
             matches the claim's url regex, AND the deliverables contain the claim's url or biblio regex
  biblio   = the deliverables contain the claim's url or biblio regex, but no matching URL was opened
  none     = neither (the blind reading later splits this into "secondary only" / "nothing")
Deliverables = every result text of the run + text files the agent wrote in its workspace
               (.md .txt .json .tsv .csv), excluding any path under a "sources" folder and ".claude".
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
URL_RE = re.compile(r"https?://[^\s\"'<>`\\)\]}|]+")
TEXT_EXT = (".md", ".txt", ".json", ".tsv", ".csv")
FAIL_WEB = re.compile(r"returned HTTP [45]\d\d|HTTP (4|5)\d\d (Forbidden|Not Found|error)|Request failed|"
                      r"Cross-host redirect|redirect", re.I)


def load_events(rid: str) -> list:
    out = []
    for line in open(os.path.join(ROOT, "runs", rid + ".stream.jsonl"), encoding="utf-8"):
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def tool_calls(events: list) -> tuple:
    """Return (calls by id, results by id). Includes subagent events (parent_tool_use_id set)."""
    calls, results = {}, {}
    for ev in events:
        msg = ev.get("message") if isinstance(ev.get("message"), dict) else {}  # ADDENDUM 1: system/permission_denied has a str message
        content = msg.get("content") if isinstance(msg.get("content"), list) else []
        if ev.get("type") == "assistant":
            for c in content:
                if c.get("type") == "tool_use":
                    calls[c["id"]] = {"name": c.get("name"), "input": c.get("input") or {},
                                      "sub": bool(ev.get("parent_tool_use_id"))}
        if ev.get("type") == "user":
            for c in content:
                if c.get("type") == "tool_result":
                    body = c.get("content")
                    if isinstance(body, list):
                        body = " ".join(x.get("text", "") for x in body if isinstance(x, dict))
                    meta = ev.get("tool_use_result") if isinstance(ev.get("tool_use_result"), dict) else {}
                    results[c.get("tool_use_id")] = {"is_error": bool(c.get("is_error")), "text": str(body or ""),
                                                     "code": meta.get("code")}
    return calls, results


def opened_urls(calls: dict, results: dict, stems: set = frozenset()) -> list:
    opened = []
    for tid, c in calls.items():
        res = results.get(tid)
        if res is None:
            continue
        if c["name"] == "WebFetch":
            url = str(c["input"].get("url", ""))
            code = res.get("code")
            ok = (not res["is_error"]) and (code is None or 200 <= int(code) < 300) and not FAIL_WEB.search(res["text"][:400])
            if ok:
                opened.append(url)
        elif c["name"] == "Bash":
            # ADDENDUM 1: judge each URL of a Bash command separately. For `fetch.py <dir> <name> <url>`
            # (or a wrapper `f <name> <url>`) the token before the URL is the name: opened iff the output
            # has `OK<TAB>name`, or (output hidden) a sources/ file with that stem exists; `FAIL<TAB>name`
            # = not opened. Other URLs (curl etc.) count when the call was not an error.
            cmd = str(c["input"].get("command", ""))
            out = res["text"]
            for m in re.finditer(r"(\S+)\s+[\"']?(https?://[^\s\"'<>`]+)", cmd):
                name, url = m.group(1).strip("\"'"), m.group(2)
                if re.search(r"(^|\n)\s*OK\t" + re.escape(name) + r"\t", out):
                    opened.append(url)
                elif re.search(r"(^|\n)\s*FAIL\t" + re.escape(name) + r"\t", out):
                    continue
                elif "fetch.py" in cmd and name in stems:
                    opened.append(url)
                elif "fetch.py" in cmd and re.fullmatch(r"[\w.\-]+", name) and not name.startswith("-"):
                    continue  # a fetch whose result is not visible and left no file
                elif not res["is_error"]:
                    opened.append(url)
    return opened


def source_stems(ws: str) -> set:
    stems = set()
    for dp, _, fns in os.walk(ws):
        if "sources" in dp.replace("\\", "/").split("/"):
            stems.update(os.path.splitext(fn)[0] for fn in fns)
    return stems


def deliverables(rid: str, answer: str) -> tuple:
    ws = os.path.join(ROOT, "runs-ws", rid)
    texts, files = [answer], []
    sources = []
    for dp, dns, fns in os.walk(ws):
        parts = set(os.path.relpath(dp, ws).replace("\\", "/").split("/"))
        if ".claude" in parts:
            continue
        for fn in fns:
            p = os.path.join(dp, fn)
            if "sources" in parts:
                sources.append(os.path.relpath(p, ws))
                continue
            if fn.lower().endswith(TEXT_EXT):
                files.append(os.path.relpath(p, ws))
                texts.append(open(p, encoding="utf-8", errors="replace").read())
    return "\n\n".join(texts), files, sources


def grade(rid: str) -> dict:
    row = json.load(open(os.path.join(ROOT, "runs", rid + ".json"), encoding="utf-8"))
    qs = json.load(open(os.path.join(HERE, "questions.json"), encoding="utf-8"))
    q = next(x for x in qs if x["id"] == row["q"])
    events = load_events(rid)
    calls, results = tool_calls(events)
    opened = opened_urls(calls, results, source_stems(os.path.join(ROOT, "runs-ws", rid)))
    deliv, files, sources = deliverables(rid, row.get("answer") or "")
    claims = []
    for c in q["claims"]:
        url_pats = [re.compile(p, re.I) for p in c["url"]]
        any_pats = url_pats + [re.compile(p, re.I) for p in c["biblio"]]
        in_deliv = any(p.search(deliv) for p in any_pats)
        hit_open = sorted({u for u in opened if any(p.search(u) for p in url_pats)})
        stage = "reached" if (in_deliv and hit_open) else ("biblio" if in_deliv else "none")
        claims.append({"id": c["id"], "stage": stage, "opened": hit_open[:5]})
    names = [c["name"] for c in calls.values()]
    skills = [str(c["input"].get("skill") or c["input"].get("command") or "") for c in calls.values() if c["name"] == "Skill"]
    bash_cmds = [str(c["input"].get("command", "")) for c in calls.values() if c["name"] == "Bash"]
    domains = sorted({re.sub(r"^https?://([^/:]+).*", r"\1", u).lower() for u in opened})
    out = {"rid": rid, "arm": row["arm"], "q": row["q"],
           "stages": {c["id"]: c["stage"] for c in claims},
           "reached": sum(c["stage"] == "reached" for c in claims),
           "biblio": sum(c["stage"] == "biblio" for c in claims),
           "none": sum(c["stage"] == "none" for c in claims),
           "claims": claims, "deliverable_files": files, "n_sources_files": len(sources),
           "sources": sources, "n_websearch": names.count("WebSearch"), "n_webfetch": names.count("WebFetch"),
           "n_agent": names.count("Agent") + names.count("Task"), "n_bash": names.count("Bash"),
           "n_fetch_py": sum("fetch.py" in b for b in bash_cmds), "n_chain_py": sum("chain.py" in b for b in bash_cmds),
           "n_report_py": sum("report.py" in b for b in bash_cmds), "skills_called": skills,
           "deep_research": any("deep-research" in s for s in skills),
           "opened_domains": domains, "n_opened_urls": len(set(opened)),
           "deliverable_urls": sorted({u.rstrip(".,;:、。") for u in URL_RE.findall(deliv)})}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", f"grade-{rid}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    for rid in sys.argv[1:]:
        g = grade(rid)
        print(rid, g["stages"], "reached", g["reached"], "biblio", g["biblio"], "sources", g["n_sources_files"],
              "ws", g["n_websearch"], "wf", g["n_webfetch"], "agent", g["n_agent"])
