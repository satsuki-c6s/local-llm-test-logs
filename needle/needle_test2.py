# -*- coding: utf-8 -*-
# PREREG-needle.md 変更履歴 (2026-08-21) で宣言した追試: 履歴なし条件 (1問ごとに新規 agent)。
# プロンプト・ツール・判定基準は本試験と同一。各1回のみ。出力: needle_results2.json
import json
import time

import needle

RESULTS = {"condition": "stateless (fresh agent per prompt)", "tests": {}}


@needle.tool
def get_weather(city: str):
    "Get current weather"
    return {"city": city, "temp_c": 27}


@needle.tool
def set_alarm(time_str: str):
    "Set an alarm at the given time"
    return {"alarm": time_str}


@needle.tool
def send_message(to: str, body: str):
    "Send a text message to a contact"
    return {"to": to, "body": body}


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
        agent = needle.Needle(tools=[get_weather, set_alarm, send_message])
        t0 = time.perf_counter()
        try:
            out = agent.run(q)
            err = None
        except Exception as e:
            out, err = None, repr(e)
        sec = time.perf_counter() - t0
        rows.append({"expected": expected, "prompt": q, "sec": round(sec, 3), "out": out, "error": err})
        print(f"[{name}] {expected} <- {q[:30]}... {round(sec,3)}s", flush=True)
    RESULTS["tests"][name] = rows


run_battery("T-B2", PROMPTS_EN)
run_battery("T-C2", PROMPTS_JA)

with open("needle_results2.json", "w", encoding="utf-8") as f:
    json.dump(RESULTS, f, ensure_ascii=False, indent=1, default=str)
print("DONE", flush=True)
