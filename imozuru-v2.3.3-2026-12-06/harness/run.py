"""One cell of the imozuru bench: arm x question, keyless `claude -p` (subscription login).
usage: py -I run.py <arm> <qid> <rep> [--model M] [--prompt-file F] [--timeout S]
arms: none | imozuru

- Workspace: <path> (private parent per run, no CLAUDE.md/.claude in ancestors).
  TMP/TEMP/TMPDIR: <path> CLAUDE_CONFIG_DIR is NOT changed (OAuth login lives there);
  user settings/plugins/skills/hooks/CLAUDE.md are kept out with --setting-sources project.
- imozuru arm: the `npx skills add` copy is placed in <ws>/.claude/skills/imozuru and the prompt gets "/imozuru ".
- The full stream is saved (no truncation). After the run the workspace parent is moved to runs-ws/<rid>.
- Limit words in stdout/stderr create results/LIMIT_HIT (the batch stops starting new runs).
"""
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILL_SRC = os.path.join(ROOT, "install-test", "npx-proj", ".claude", "skills", "imozuru")
CLAUDE = shutil.which("claude") or os.path.join(os.environ["USERPROFILE"], ".local", "bin", "claude.exe")
MODEL = "claude-sonnet-5-5"
TIMEOUT_S = 3600
ALLOWED = "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch,Task,Agent,TaskStop,Skill"
LIMIT_RE = re.compile(r"rate[ _-]?limit|usage[ _-]?limit|out of (credit|usage)|limit reached|"
                      r"hit your limit|5-hour limit|weekly limit|credit balance", re.I)
SUFFIX = ("\n\n調べたことを日本語で答えてください。答えの根拠にした資料は、主張ごとに URL か書誌を添えてください。"
          "ファイルを保存する場合は、この作業フォルダの中に置いてください。")


def research_snapshot() -> dict:
    base = os.path.join(os.environ["USERPROFILE"], "research")
    snap = {}
    if os.path.isdir(base):
        for dp, _, fns in os.walk(base):
            for fn in fns:
                p = os.path.join(dp, fn)
                snap[p] = os.path.getmtime(p)
    return snap


def leftover_procs(tag: str) -> list:
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*" + tag +
          "*' } | ForEach-Object { \"$($_.ProcessId) $($_.Name)\" }")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    return [x for x in r.stdout.splitlines() if x.strip() and "powershell" not in x.lower()]


def main() -> None:
    args = sys.argv[1:]
    arm, qid, rep = args[0], args[1], args[2]
    assert arm in ("none", "imozuru"), arm
    opts = dict(zip(args[3::2], args[4::2]))
    model = opts.get("--model", MODEL)
    timeout_s = int(opts.get("--timeout", TIMEOUT_S))
    if "--prompt-file" in opts:
        question = open(opts["--prompt-file"], encoding="utf-8").read().strip()
        suffix = ""
    else:
        qs = json.load(open(os.path.join(HERE, "questions.json"), encoding="utf-8"))
        question = next(q for q in qs if q["id"] == qid)["prompt"]
        suffix = SUFFIX
    rid = f"{arm}-{qid}-{rep}"
    hexid = secrets.token_hex(4)
    parent = f"<path>"
    ws = f"{parent}/{secrets.token_hex(4)}"
    tmp = f"<path>"
    for d in (ws, tmp):
        os.makedirs(d)
    runs = os.path.join(ROOT, "runs")
    os.makedirs(runs, exist_ok=True)
    prompt = question + suffix
    if arm == "imozuru":
        shutil.copytree(SKILL_SRC, os.path.join(ws, ".claude", "skills", "imozuru"))
        if suffix:  # dry runs (--prompt-file) keep the skill installed but do not invoke it
            prompt = "/imozuru " + prompt
    cmd = [CLAUDE, "-p", prompt, "--model", model, "--output-format", "stream-json", "--verbose",
           "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
           "--allowedTools", ALLOWED]
    env = dict(os.environ)
    for k in list(env):
        if k.upper().startswith("ANTHROPIC") or k in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT",
                                                      "CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_CONFIG_DIR"):
            env.pop(k)
    env.update({"TMPDIR": tmp, "TEMP": tmp, "TMP": tmp, "PYTHONIOENCODING": "utf-8"})
    snap0 = research_snapshot()
    t0 = time.time()
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(os.path.join(runs, rid + ".pid"), "w") as f:
        pass
    p = subprocess.Popen(cmd, cwd=ws, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, encoding="utf-8", errors="replace")
    with open(os.path.join(runs, rid + ".pid"), "w") as f:
        f.write(str(p.pid))
    timed_out = False
    try:
        stdout, stderr = p.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        stdout, stderr = p.communicate()
    wall = time.time() - t0
    with open(os.path.join(runs, rid + ".stream.jsonl"), "w", encoding="utf-8") as f:
        f.write(stdout or "")
    with open(os.path.join(runs, rid + ".stderr.txt"), "w", encoding="utf-8") as f:
        f.write(stderr or "")
    leftovers = leftover_procs(hexid)
    snap1 = research_snapshot()
    home_research = sorted(k for k in snap1 if snap0.get(k) != snap1[k])

    # background subagents make the session end a turn, then resume: several init/result pairs.
    results, inits, rate = [], 0, []
    limit_hits = []
    for line in (stdout or "").splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init" and not ev.get("parent_tool_use_id"):
            inits += 1
        if ev.get("type") == "result":
            results.append(ev)
        if ev.get("type") == "rate_limit_event":
            info = ev.get("rate_limit_info") or {}
            rate.append({"status": info.get("status"), "type": info.get("rateLimitType"),
                         "five_hour": (info.get("unifiedWindows") or {}).get("five_hour", {}).get("utilization"),
                         "seven_day": (info.get("unifiedWindows") or {}).get("seven_day", {}).get("utilization")})
            if info.get("status") not in (None, "allowed"):
                limit_hits.append("rate_limit_event " + str(info.get("status")))
    result = results[-1] if results else None
    all_text = "\n\n".join((x.get("result") or "") for x in results)
    for m in LIMIT_RE.finditer((stderr or "") + "\n" + all_text):
        limit_hits.append(m.group(0))
    for x in results:
        if x.get("is_error") and x.get("api_error_status") in (429,):
            limit_hits.append("api_error_status 429")
    if limit_hits:
        os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
        with open(os.path.join(ROOT, "results", "LIMIT_HIT"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"rid": rid, "hits": limit_hits}, ensure_ascii=False) + "\n")

    dest = os.path.join(ROOT, "runs-ws", rid)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    moved = True
    try:
        if os.path.exists(dest):
            dest = dest + "-" + hexid
        shutil.move(parent, dest)
    except Exception as e:  # a leftover process may still hold a file
        moved = repr(e)
    r = result or {}

    def total(key: str) -> int:
        return sum(((x.get("usage") or {}).get(key) or 0) for x in results)

    row = {"arm": arm, "q": qid, "rep": rep, "rid": rid, "hex": hexid, "model": model, "started": started,
           "wall_s": round(wall, 1), "n_results": len(results),
           "duration_ms": sum((x.get("duration_ms") or 0) for x in results),
           "turns": sum((x.get("num_turns") or 0) for x in results),
           "cost_nominal": r.get("total_cost_usd"), "in": total("input_tokens"),
           "cache_w": total("cache_creation_input_tokens"), "cache_r": total("cache_read_input_tokens"),
           "out": total("output_tokens"), "err": r.get("is_error") if result else True,
           "subtype": r.get("subtype"),
           "permission_denials": sum(len(x.get("permission_denials") or []) for x in results),
           "rate_last": rate[-1] if rate else None,
           "inits": inits, "rc": p.returncode, "timed_out": timed_out, "limit_hits": limit_hits,
           "leftover_procs": leftovers, "home_research_changed": home_research, "ws_moved": moved,
           "ws_dest": dest}
    with open(os.path.join(runs, rid + ".json"), "w", encoding="utf-8") as f:
        json.dump({**row, "answer": all_text}, f, ensure_ascii=False, indent=1)
    print(json.dumps(row, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
