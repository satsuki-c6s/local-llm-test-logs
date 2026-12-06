"""Check every URL in a run's deliverables (from results/grade-<rid>.json). usage: py -I linkcheck.py <rid> ...
dead = HTTP 404/410 or name/connection failure; unverified = 401/403/429/5xx/timeout; ok = final 2xx/3xx."""
import json
import os
import socket
import sys
import urllib.error
import urllib.request
import urllib.parse
import re

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"


def check(url: str) -> tuple:
    # ADDENDUM 記録: cut at full-width text that the URL regex swallowed, percent-encode non-ASCII
    url = re.split(r"[　-ヿ一-鿿＀-￯]{2,}|[（）]", url)[0] if re.search(r"[（）]", url) else url
    url = urllib.parse.quote(url, safe=":/?=&%#+~@!$,;*'()")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return "ok", r.status
    except urllib.error.HTTPError as e:
        return ("dead" if e.code in (404, 410) else "unverified"), e.code
    except urllib.error.URLError as e:
        reason = e.reason
        if isinstance(reason, (socket.gaierror, ConnectionRefusedError)):
            return "dead", str(reason)[:80]
        return "unverified", str(reason)[:80]
    except Exception as e:  # timeouts, TLS errors
        return "unverified", repr(e)[:80]


for rid in sys.argv[1:]:
    g = json.load(open(os.path.join(ROOT, "results", f"grade-{rid}.json"), encoding="utf-8"))
    rows = [{"url": u, "status": s, "detail": d} for u in g["deliverable_urls"] for s, d in [check(u)]]
    with open(os.path.join(ROOT, "results", f"links-{rid}.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    c = {k: sum(r["status"] == k for r in rows) for k in ("ok", "dead", "unverified")}
    print(rid, len(rows), c)
