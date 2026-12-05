# -*- coding: utf-8 -*-
# PREREG-needle.md (2026-08-21 凍結) の実装。各テスト1回のみ・リトライなし。
# 出力: needle_results.json (生記録) + stdout サマリ
import json
import sys
import time
import inspect

import psutil
import needle

RESULTS = {"pkg_version": getattr(needle, "__version__", "?"), "tests": {}}
PROC = psutil.Process()
PEAK = {"rss": 0}


def sample_rss():
    rss = PROC.memory_info().rss
    if rss > PEAK["rss"]:
        PEAK["rss"] = rss
    return rss


# ---------- T-A: README verbatim ----------
@needle.tool
def get_weather(city: str):
    "Get current weather"
    return {"city": city, "temp_c": 27}


t0 = time.perf_counter()
agent_a = needle.Needle(tools=[get_weather])
init_sec = time.perf_counter() - t0
sample_rss()
t0 = time.perf_counter()
try:
    out_a = agent_a.run("what's the weather in Lagos?")
    ta_err = None
except Exception as e:  # 動かない場合も生記録 (採点外の切り分けは別途)
    out_a, ta_err = None, repr(e)
ta_sec = time.perf_counter() - t0
sample_rss()
RESULTS["tests"]["T-A"] = {"init_sec": round(init_sec, 3), "sec": round(ta_sec, 3), "out": out_a, "error": ta_err}
print("T-A:", json.dumps(out_a, ensure_ascii=False, default=str)[:400], "err=", ta_err, flush=True)


# ---------- T-B / T-C: 3ツール同時登録 ----------
@needle.tool
def set_alarm(time_str: str):
    "Set an alarm at the given time"
    return {"alarm": time_str}


@needle.tool
def send_message(to: str, body: str):
    "Send a text message to a contact"
    return {"to": to, "body": body}


agent = needle.Needle(tools=[get_weather, set_alarm, send_message])

PROMPTS_EN = [
    ("get_weather", "What's the weather like in Tokyo right now?"),
    ("get_weather", "Is it raining in Paris?"),
    ("get_weather", "Tell me the current temperature in New York"),
    ("set_alarm", "Set an alarm for 7:30 am"),
    ("set_alarm", "Wake me up at 6 tomorrow"),
    ("set_alarm", "I need an alarm at 22:15"),
    ("send_message", "Send a message to Alice saying I'll be late"),
    ("send_message", "Text Bob that the meeting moved to 3pm"),
    ("send_message", "Message Mom: I arrived safely"),
]
PROMPTS_JA = [
    ("get_weather", "東京の今の天気を教えて"),
    ("get_weather", "パリは雨が降ってる?"),
    ("get_weather", "ニューヨークの現在の気温は?"),
    ("set_alarm", "朝7時30分にアラームをセットして"),
    ("set_alarm", "明日の6時に起こして"),
    ("set_alarm", "22時15分にアラームをかけて"),
    ("send_message", "アリスに「遅れます」とメッセージを送って"),
    ("send_message", "ボブに会議は15時に変更と送信して"),
    ("send_message", "母さんに「無事着いた」とメッセージして"),
]


def run_battery(name, prompts):
    rows = []
    for expected, q in prompts:
        t0 = time.perf_counter()
        try:
            out = agent.run(q)
            err = None
        except Exception as e:
            out, err = None, repr(e)
        sec = time.perf_counter() - t0
        sample_rss()
        rows.append({"expected": expected, "prompt": q, "sec": round(sec, 3), "out": out, "error": err})
        print(f"[{name}] {expected} <- {q[:30]}... {round(sec,3)}s", flush=True)
    RESULTS["tests"][name] = rows


run_battery("T-B", PROMPTS_EN)
run_battery("T-C", PROMPTS_JA)

# ---------- T-D: 構造化抽出 (Pydantic) ----------
from pydantic import BaseModel


class Receipt(BaseModel):
    store: str
    date: str
    total_yen: int


RECEIPT_EN = "Receipt - Lawson Shibuya\nDate: 2026-08-15\nOnigiri 150 yen\nGreen tea 120 yen\nTotal: 270 yen"
RECEIPT_JA = "レシート ローソン渋谷店\n日付: 2026-08-15\nおにぎり 150円\nお茶 120円\n合計 270円"

RESULTS["tests"]["T-D"] = {"extract_sig": str(inspect.signature(needle.extract))}
for key, text in [("en", RECEIPT_EN), ("ja", RECEIPT_JA)]:
    t0 = time.perf_counter()
    try:
        out = needle.extract(text, Receipt)
        if hasattr(out, "model_dump"):
            out = out.model_dump()
        err = None
    except Exception as e:
        out, err = None, repr(e)
    sec = time.perf_counter() - t0
    sample_rss()
    RESULTS["tests"]["T-D"][key] = {"input": text, "sec": round(sec, 3), "out": out, "error": err}
    print(f"[T-D:{key}] {json.dumps(out, ensure_ascii=False, default=str)[:300]} err={err}", flush=True)

# ---------- T-E: リソース ----------
RESULTS["tests"]["T-E"] = {"peak_rss_bytes": PEAK["rss"], "peak_rss_mb": round(PEAK["rss"] / 1e6, 1)}
print("peak RSS MB:", RESULTS["tests"]["T-E"]["peak_rss_mb"], flush=True)

with open("needle_results.json", "w", encoding="utf-8") as f:
    json.dump(RESULTS, f, ensure_ascii=False, indent=1, default=str)
print("DONE", flush=True)
