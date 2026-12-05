import json, time, requests
URL = "http://127.0.0.1:8080/v1/chat/completions"
P = {"a": "自己紹介をしてください。", "b": "Introduce yourself.", "c": "あなたはどのモデルですか。開発元と名前を教えてください。"}
for key, text in P.items():
    for tmode in ("default", "t0"):
        body = {"model": "diffusiongemma-26b", "messages": [{"role": "user", "content": text}], "max_tokens": 512}
        if tmode == "t0":
            body["temperature"] = 0
        t0 = time.perf_counter()
        r = requests.post(URL, json=body, timeout=900)
        dt = time.perf_counter() - t0
        j = r.json()
        rec = {"prompt_key": key, "prompt": text, "temperature_mode": tmode, "request": body,
               "status": r.status_code, "latency_s": round(dt, 2), "response": j}
        name = f"{key}-{tmode}"
        open(f"{name}.json", "w", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False, indent=2))
        content = j.get("choices", [{}])[0].get("message", {}).get("content", "") if r.status_code == 200 else r.text
        open(f"{name}.txt", "w", encoding="utf-8").write(content)
        print(name, r.status_code, round(dt, 1), j.get("usage"), j.get("choices", [{}])[0].get("finish_reason"), flush=True)
