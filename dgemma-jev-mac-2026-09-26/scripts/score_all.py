"""Score the 09-25 resumed run (PREREG 変更履歴 09:30Z). Run with: py -X utf8 score_all.py

Route 1: the previous project's evaluate.py / evaluate_external.py (subprocess, unchanged).
Route 2: an independent reimplementation of mean_family_balanced_accuracy, modal agreement and TV.
Every aggregate from route 1 is asserted equal to route 2 before anything is written.
Output: results/summary.json (+ out/evalcmp-*.json, out/extts-*.json from route 1).
"""
from __future__ import annotations

import json
import math
import random
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
PREV = Path(r"D:\ai\verify\oss-0918\openjev-verify")
EVAL = PREV / "repo/benchmarks/evaluate.py"
EVAL_EXT = PREV / "repo/benchmarks/evaluate_external.py"
GOLD = {
    "authored144": PREV / "repo/benchmarks/data/authored144.jsonl",
    "wanli256": PREV / "built/wanli256.jsonl",
    "typesafe102": PREV / "built/typesafe102.jsonl",
}
QWEN = {"authored144": PREV / "out/direct-authored144.jsonl", "wanli256": PREV / "out/direct-wanli256.jsonl"}
QWEN_TYPESAFE = {"equal_case_modal_agreement": 0.8453205128205128, "equal_case_total_variation": 0.17703463676437248}
# Source of QWEN_TYPESAFE: evaluate_external on the upstream repo's published predictions (not a local run).
QWEN_TYPESAFE_PRED = PREV / "repo/results/raw/predictions/direct-typesafe102.jsonl"
POSTHOC = OUT / "posthoc-nosleep"
ROUNDS = (1, 2, 3)


def read(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def argmax(values: list[float]) -> int:
    best = 0
    for k, v in enumerate(values):
        if v > values[best]:
            best = k
    return best


def mean_se(xs: list[float]) -> dict:
    n = len(xs)
    sd = statistics.stdev(xs) if n > 1 else 0.0
    return {"n": n, "mean": statistics.mean(xs), "sd": sd, "se": sd / math.sqrt(n) if n else None, "values": xs}


# ---------- route 2: independent scoring ----------
def predicted_ids(gold: list[dict], preds: list[dict]) -> dict[str, str | None]:
    by_id = {p["id"]: p for p in preds}
    result = {}
    for g in gold:
        ids = [o["id"] for o in g["options"]]
        p = by_id.get(g["id"])
        if p is None or p.get("error") or p.get("probabilities") is None:
            result[g["id"]] = None
            continue
        probs = dict(zip(p["option_ids"], p["probabilities"]))
        result[g["id"]] = ids[argmax([probs[i] for i in ids])]
    return result


def family_balanced(gold: list[dict], pred: dict[str, str | None], ids_subset: list[str] | None = None) -> float:
    rows = gold if ids_subset is None else [g for g in gold if g["id"] in set(ids_subset)]
    fam: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    for g in rows:
        gold_id = g["options"][g["label"]]["id"]
        fam[g["family"]][gold_id].append(pred[g["id"]] == gold_id)
    per_family = [statistics.mean(statistics.mean(v) for v in classes.values()) for classes in fam.values()]
    return statistics.mean(per_family)


def plain_agreement(gold: list[dict], pred: dict) -> tuple[int, int]:
    hit = sum(pred[g["id"]] == g["options"][g["label"]]["id"] for g in gold)
    return hit, len(gold)


def group_bootstrap_se(gold: list[dict], pred: dict, samples: int = 1000, seed: int = 11) -> float:
    """SE of mean_family_balanced_accuracy by resampling source groups within family (item-level uncertainty)."""
    strata: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for g in gold:
        strata[g["family"]][g["group_id"]].append(g)
    rng, vals = random.Random(seed), []
    for _ in range(samples):
        fam_scores = []
        for groups in strata.values():
            units = list(groups.values())
            draw = [r for _ in units for r in units[rng.randrange(len(units))]]
            classes: dict[str, list[bool]] = defaultdict(list)
            for g in draw:
                gid = g["options"][g["label"]]["id"]
                classes[gid].append(pred[g["id"]] == gid)
            fam_scores.append(statistics.mean(statistics.mean(v) for v in classes.values()))
        vals.append(statistics.mean(fam_scores))
    return statistics.stdev(vals)


# ---------- route 1 ----------
def run_evaluate(set_name: str, rnd: int) -> dict:
    dest = OUT / f"evalcmp-{set_name}-r{rnd}.json"
    if not dest.exists():
        cmd = [sys.executable, "-X", "utf8", str(EVAL), "--gold", str(GOLD[set_name]),
               "--predictions", str(OUT / f"d2-{set_name}-r{rnd}.jsonl"), "--output", str(dest)]
        if set_name in QWEN:
            cmd += ["--comparison", str(QWEN[set_name])]
        subprocess.run(cmd, check=True, capture_output=True)
    return json.loads(dest.read_text(encoding="utf-8"))


def run_external(rnd: int) -> dict:
    dest = OUT / f"extts-typesafe102-r{rnd}.json"
    if not dest.exists():
        pred = OUT / f"d2-typesafe102-r{rnd}.jsonl"
        r = subprocess.run([sys.executable, "-X", "utf8", str(EVAL_EXT), "--source", "typesafe", "--gold",
                            str(GOLD["typesafe102"]), "--direct", str(pred), "--reranker", str(pred)],
                           check=True, capture_output=True, text=True, encoding="utf-8")
        dest.write_text(r.stdout, encoding="utf-8")
    return json.loads(dest.read_text(encoding="utf-8"))


def close(a: float, b: float, what: str) -> None:
    if abs(a - b) > 1e-12:
        raise SystemExit(f"ROUTE MISMATCH {what}: {a} vs {b}")


# ---------- typesafe extras ----------
def dist_of(gold_row: dict, pred_row: dict) -> list[float]:
    ids = [o["id"] for o in gold_row["options"]]
    probs = dict(zip(pred_row["option_ids"], pred_row["probabilities"]))
    return [probs[i] for i in ids]


def calib(rows: list[tuple[list[float], int]]) -> dict:
    brier = statistics.mean(sum((p - (k == y)) ** 2 for k, p in enumerate(d)) for d, y in rows)
    bins: dict[int, list[tuple[float, bool]]] = defaultdict(list)
    for d, y in rows:
        k = argmax(d)
        bins[min(9, int(d[k] * 10))].append((d[k], k == y))
    n = len(rows)
    ece = sum(len(b) / n * abs(statistics.mean(c for c, _ in b) - statistics.mean(h for _, h in b)) for b in bins.values())
    acc = statistics.mean(argmax(d) == y for d, y in rows)
    return {"n": n, "brier_multiclass": brier, "ece_top1_10bins": ece, "top1_accuracy_vs_label": acc,
            "mean_top1_confidence": statistics.mean(max(d) for d, _ in rows)}


def typesafe_extras(gold: list[dict], preds: list[dict]) -> dict:
    by_id = {p["id"]: p for p in preds}
    agree_jev, tv_jev, cases_agree, cases_tv = [], [], defaultdict(list), defaultdict(list)
    modal_label, tv_target = defaultdict(list), defaultdict(list)
    dg_rows = []
    for g in gold:
        d = dist_of(g, by_id[g["id"]])
        jev = g["published_models"]["typesafe"]["distribution"]
        a = float(argmax(d) == argmax(jev))
        tv = sum(abs(x - y) for x, y in zip(d, jev)) / 2
        agree_jev.append(a); tv_jev.append(tv)
        cases_agree[g["group_id"]].append(a); cases_tv[g["group_id"]].append(tv)
        modal_label[g["group_id"]].append(float(argmax(d) == g["label"]))
        tv_target[g["group_id"]].append(sum(abs(x - y) for x, y in zip(d, g["target_distribution"])) / 2)
        dg_rows.append((d, g["label"]))
    n = len(gold)
    p = statistics.mean(agree_jev)
    return {
        "argmax_agree_with_jev_rows": {"k": int(sum(agree_jev)), "n": n, "rate": p, "binomial_se": math.sqrt(p * (1 - p) / n)},
        "argmax_agree_with_jev_equal_case": statistics.mean(statistics.mean(v) for v in cases_agree.values()),
        "tv_to_jev_rows_mean": statistics.mean(tv_jev),
        "tv_to_jev_equal_case": statistics.mean(statistics.mean(v) for v in cases_tv.values()),
        "route2_equal_case_modal_agreement_vs_label": statistics.mean(statistics.mean(v) for v in modal_label.values()),
        "route2_equal_case_tv_vs_target": statistics.mean(statistics.mean(v) for v in tv_target.values()),
        "calibration_dgemma": calib(dg_rows),
        "cases": len(cases_agree),
    }


def reference_calibration(gold: list[dict]) -> dict:
    out = {}
    for name in ("typesafe", "opus", "sol"):
        rows = [(g["published_models"][name]["distribution"], g["label"]) for g in gold if name in g["published_models"]]
        out[name] = calib(rows)
    return out


# ---------- D3 ----------
def read_choice(row: dict) -> str:
    return row["option_ids"][argmax(row["probabilities"])]


def linfit(xs: list[float], ys: list[float]) -> dict:
    mx, my = statistics.mean(xs), statistics.mean(ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    b = sxy / sxx
    return {"n": len(xs), "intercept_s": my - b * mx, "slope_s_per_1k_tokens": b * 1000,
            "r": sxy / math.sqrt(sxx * syy), "input_tokens_median": statistics.median(xs),
            "input_tokens_range": [min(xs), max(xs)], "latency_median_s": statistics.median(ys)}


def published_refs(gold_ts: list[dict]) -> dict:
    """Route 2 for the published Jev / Opus / Sol references, asserted against upstream quality-comparison.json."""
    qc = json.loads((PREV / "repo/results/raw/quality-comparison.json").read_text(encoding="utf-8"))["typesafe"]["systems"]
    refs = {}
    for name in ("typesafe", "opus", "sol"):
        agree, tv = defaultdict(list), defaultdict(list)
        for g in gold_ts:
            if name not in g["published_models"]:
                continue
            d = g["published_models"][name]["distribution"]
            agree[g["group_id"]].append(float(argmax(d) == g["label"]))
            tv[g["group_id"]].append(sum(abs(x - y) for x, y in zip(d, g["target_distribution"])) / 2)
        a = statistics.mean(statistics.mean(v) for v in agree.values())
        t = statistics.mean(statistics.mean(v) for v in tv.values())
        close(a, qc[name]["agreement"], f"published {name} agreement")
        close(t, qc[name]["tv"], f"published {name} tv")
        refs[name] = {"equal_case_modal_agreement": a, "equal_case_total_variation": t, "rows": qc[name]["rows"]}
    return refs


def sleep_by_segment() -> dict:
    """Sleep events from `pmset -g log` (JST) per segment of times-0925.txt (UTC)."""
    import datetime as dt
    pm, tt = OUT / "pmset-0925-0926.txt", OUT / "times-0925.txt"
    if not (pm.exists() and tt.exists()):
        return {}
    ev = []
    for line in pm.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"(\S+ \S+) \+0900 (Sleep|DarkWake|Wake)\s+\t(.*)", line)
        if m:
            d = re.search(r"(\d+) secs", m.group(3))
            ev.append((dt.datetime.fromisoformat(m.group(1)) - dt.timedelta(hours=9), m.group(2),
                       int(d.group(1)) if d else 0))
    T = {}
    for line in tt.read_text(encoding="utf-8").splitlines():
        k, v = line.split("=", 1)
        T[k] = dt.datetime.fromisoformat(v.split()[0].replace("Z", ""))
    segs = [(f"d2_{s}_r{r}", T[f"d2_{s}_r{r}_START"], T[f"d2_{s}_r{r}_END"])
            for r in (2, 3) for s in ("authored144", "wanli256")]
    prev = T["GEN_SMOKE"]
    for r in range(1, 6):
        segs.append((f"d3_read_vs_gen_r{r}_incl_idle", prev, T[f"D3_RVG_r{r}"]))
        prev = T[f"D3_RVG_r{r}"]
    for sd in range(1, 6):
        segs.append((f"d3_load_seed{sd}_incl_idle", prev, T[f"D3_LOAD_s{sd}"]))
        prev = T[f"D3_LOAD_s{sd}"]
    segs.append(("d3_load_32_64", prev, T["D3_LOAD_3264"]))
    segs += [(f"d2_typesafe102_r{r}", T[f"d2_typesafe102_r{r}_START"], T[f"d2_typesafe102_r{r}_END"]) for r in (1, 2, 3)]
    table = {}
    for name, s0, s1 in segs:
        sl = [e for e in ev if s0 <= e[0] < s1 and e[1] == "Sleep"]
        mins = (s1 - s0).total_seconds() / 60
        table[name] = {"start": s0.isoformat() + "Z", "end": s1.isoformat() + "Z", "minutes": mins,
                       "sleeps": len(sl), "sleep_seconds": sum(e[2] for e in sl),
                       "sleeps_per_hour": len(sl) / mins * 60}
    return table


def aux(gold_ts: list[dict]) -> dict:
    """Non-score numbers quoted in RESULTS.md, kept here so they are reproducible."""
    out: dict = {"published_reference_equal_case": published_refs(gold_ts), "read_latency_vs_input_tokens": {}}
    for f in ("d2-authored144-r1", "d2-wanli256-r1", "d2-typesafe102-r1", "posthoc-nosleep/d3-read-p1"):
        path = OUT / f"{f}.jsonl"
        if path.exists():
            rows = read(path)
            out["read_latency_vs_input_tokens"][f] = linfit([r["input_tokens"] for r in rows],
                                                            [r["latency_s"] for r in rows])
    a = {x["id"]: x for x in read(OUT / "d2-typesafe102-r1-partial90.jsonl")}
    b = {x["id"]: x for x in read(OUT / "d2-typesafe102-r1.jsonl")}
    ids = [i for i in a if i in b]
    out["typesafe_0922_partial_vs_0926_r1"] = {
        "rows": len(ids), "identical_probabilities": sum(a[i]["probabilities"] == b[i]["probabilities"] for i in ids),
        "latency_sum_0922_s": sum(a[i]["latency_s"] for i in ids),
        "latency_sum_0926_s": sum(b[i]["latency_s"] for i in ids),
        "per_row_ratio_median": statistics.median(a[i]["latency_s"] / b[i]["latency_s"] for i in ids),
        "note": "record only; partial90 is not scored",
    }
    out["sleep_by_segment"] = sleep_by_segment()
    return out



def wall(log: Path) -> dict | None:
    if not log.exists():
        return None
    last = log.read_text(encoding="utf-8").strip().splitlines()[-1]
    return json.loads(last)


def d3(base: Path = OUT, reps=("r1", "r2", "r3", "r4", "r5"), load_glob: str = "d3-load-*.jsonl") -> dict:
    res: dict = {"read_vs_gen": [], "load": {}}
    for r in reps:
        rl, gl = wall(base / f"d3-read-{r}.log"), wall(base / f"d3-gen-{r}.log")
        if not rl or not gl:
            continue
        gen_rows = read(base / f"d3-gen-{r}.jsonl")
        gold = read(GOLD["authored144"])
        gp = {x["id"]: x.get("choice") for x in gen_rows}
        gen_ok = sum(1 for x in gen_rows if not x.get("error"))
        err_kinds: dict[str, int] = defaultdict(int)
        for x in gen_rows:
            if x.get("error"):
                err_kinds[" ".join(x["error"].split(" ")[:2])] += 1
        gen_correct = sum(gp.get(g["id"]) == g["options"][g["label"]]["id"] for g in gold)
        read_rows = read(base / f"d3-read-{r}.jsonl")
        read_by = {x["id"]: x for x in read_rows}
        fam_of = {g["id"]: g["family"] for g in gold}
        # route 2 for wall time: sum of per-row latencies (excludes client overhead between rows)
        res["read_vs_gen"].append({
            "rep": r, "read_wall_s": rl["wall_s"], "gen_wall_s": gl["wall_s"], "ratio": gl["wall_s"] / rl["wall_s"],
            "read_sum_latency_s": sum(x["latency_s"] for x in read_rows),
            "gen_sum_latency_s": sum(x["latency_s"] for x in gen_rows),
            "read_errors": rl["errors"], "gen_errors": gl["errors"], "gen_valid_json": gen_ok,
            "gen_correct": gen_correct, "gen_n": len(gold), "gen_error_kinds": dict(err_kinds),
            "gen_family_balanced": family_balanced(gold, {g["id"]: gp.get(g["id"]) for g in gold}),
            "gen_output_tokens_counts": {str(k): v for k, v in sorted(
                Counter(x.get("output_tokens") for x in gen_rows if not x.get("error")).items())},
            "gen_errors_by_family": dict(Counter(fam_of[x["id"]] for x in gen_rows if x.get("error"))),
            "gen_agree_with_read_argmax": sum(
                1 for x in gen_rows if x.get("choice") and x["choice"] == read_choice(read_by[x["id"]])),
        })
    ratios = [x["ratio"] for x in res["read_vs_gen"]]
    if ratios:
        res["read_vs_gen_ratio_median"] = statistics.median(ratios)
        res["read_vs_gen_ratio_median_route2"] = statistics.median(
            x["gen_sum_latency_s"] / x["read_sum_latency_s"] for x in res["read_vs_gen"])
        res["read_vs_gen_ratio_stats"] = mean_se(ratios)
        res["read_vs_gen_ratio_minmax"] = [min(ratios), max(ratios)]
        # PREREG wording: ratio of the medians of total wall time = median(gen wall) / median(read wall). Decision value.
        res["read_vs_gen_ratio_of_medians"] = (statistics.median(x["gen_wall_s"] for x in res["read_vs_gen"])
                                               / statistics.median(x["read_wall_s"] for x in res["read_vs_gen"]))
    by_level: dict[int, list[dict]] = defaultdict(list)
    for f in sorted(base.glob(load_glob)):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line); row["file"] = f.name
                by_level[row["concurrency"]].append(row)
    for c, rows in sorted(by_level.items()):
        res["load"][str(c)] = {
            "runs": rows,
            "req_per_s": mean_se([r["req_per_s"] for r in rows]),
            "p50_ms": mean_se([r["p50_ms"] for r in rows]),
            "p95_ms": mean_se([r["p95_ms"] for r in rows]),
            "failures_total": sum(r["failures"] for r in rows),
            "route2_req_per_s_from_wall": [(r["requests"] - r["failures"]) / r["wall_s"] for r in rows],
            "req_per_s_median": statistics.median(r["req_per_s"] for r in rows),
            "p50_ms_median": statistics.median(r["p50_ms"] for r in rows),
            "p95_ms_median": statistics.median(r["p95_ms"] for r in rows),
            "req_per_s_minmax": [min(r["req_per_s"] for r in rows), max(r["req_per_s"] for r in rows)],
            "p50_ms_minmax": [min(r["p50_ms"] for r in rows), max(r["p50_ms"] for r in rows)],
        }
    return res


def main() -> None:
    summary: dict = {"generated_by": "score_all.py", "d2": {}}
    for set_name in ("authored144", "wanli256", "typesafe102"):
        gold = read(GOLD[set_name])
        per_round, preds_by_round = [], {}
        for rnd in ROUNDS:
            f = OUT / f"d2-{set_name}-r{rnd}.jsonl"
            if not f.exists():
                continue
            preds = read(f)
            pred = predicted_ids(gold, preds)
            preds_by_round[rnd] = pred
            r1 = run_evaluate(set_name, rnd)
            r2 = family_balanced(gold, pred)
            close(r1["mean_family_balanced_accuracy"], r2, f"{set_name} r{rnd} balanced")
            hit, n = plain_agreement(gold, pred)
            entry = {"round": rnd, "rows": len(preds), "errors": sum(1 for p in preds if p.get("error")),
                     "mean_family_balanced_accuracy": r1["mean_family_balanced_accuracy"],
                     "route2_balanced": r2, "plain_argmax_agreement": {"k": hit, "n": n, "rate": hit / n,
                                                                        "binomial_se": math.sqrt(hit / n * (1 - hit / n) / n)},
                     "item_level_group_bootstrap_se": group_bootstrap_se(gold, pred),
                     "wall_s_sum_latency": sum(p["latency_s"] for p in preds)}
            if "paired_comparison" in r1:
                entry["paired_vs_qwen"] = {k: r1["paired_comparison"][k] for k in ("difference", "paired_source_group_bootstrap_95", "source_groups", "samples", "seed")}
            if set_name == "typesafe102":
                ext = run_external(rnd)["direct"]
                extra = typesafe_extras(gold, preds)
                close(ext["equal_case_modal_agreement"], extra["route2_equal_case_modal_agreement_vs_label"], f"typesafe r{rnd} modal")
                close(ext["equal_case_total_variation"], extra["route2_equal_case_tv_vs_target"], f"typesafe r{rnd} tv")
                entry["evaluate_external_direct"] = ext
                entry["extras"] = extra
            per_round.append(entry)
        if not per_round:
            continue
        agg = {"rounds": per_round, "balanced_across_rounds": mean_se([e["mean_family_balanced_accuracy"] for e in per_round])}
        if len(preds_by_round) > 1:
            first = next(iter(preds_by_round.values()))
            agg["rows_argmax_changed_across_rounds"] = sum(
                1 for g in gold if len({p[g["id"]] for p in preds_by_round.values()}) > 1)
        if set_name in QWEN:
            qp = predicted_ids(gold, read(QWEN[set_name]))
            agg["qwen_prev_balanced_route2"] = family_balanced(gold, qp)
            diffs = [e["paired_vs_qwen"]["difference"] for e in per_round]
            agg["paired_vs_qwen_difference_across_rounds"] = mean_se(diffs)
        if set_name == "typesafe102":
            agg["reference_calibration_published"] = reference_calibration(gold)
            agg["qwen_prev_typesafe"] = QWEN_TYPESAFE
            qx = typesafe_extras(gold, read(QWEN_TYPESAFE_PRED))
            close(qx["route2_equal_case_modal_agreement_vs_label"], QWEN_TYPESAFE["equal_case_modal_agreement"], "qwen typesafe modal")
            close(qx["route2_equal_case_tv_vs_target"], QWEN_TYPESAFE["equal_case_total_variation"], "qwen typesafe tv")
            agg["qwen_upstream_published_typesafe_extras"] = qx
            for key in ("equal_case_modal_agreement", "equal_case_total_variation"):
                agg[key + "_across_rounds"] = mean_se([e["evaluate_external_direct"][key] for e in per_round])
            agg["argmax_agree_with_jev_across_rounds"] = mean_se([e["extras"]["argmax_agree_with_jev_rows"]["rate"] for e in per_round])
            agg["tv_to_jev_equal_case_across_rounds"] = mean_se([e["extras"]["tv_to_jev_equal_case"] for e in per_round])
            agg["brier_across_rounds"] = mean_se([e["extras"]["calibration_dgemma"]["brier_multiclass"] for e in per_round])
            agg["ece_across_rounds"] = mean_se([e["extras"]["calibration_dgemma"]["ece_top1_10bins"] for e in per_round])
        summary["d2"][set_name] = agg
    summary["d3"] = d3()
    summary["aux"] = aux(read(GOLD["typesafe102"]))
    if (POSTHOC / "d3-read-p1.log").exists():
        ph = d3(POSTHOC, reps=("p1",), load_glob="d3-load-s7.jsonl")
        ph["note"] = "post_hoc (PREREG 09-26 07:27Z): no-sleep re-check under caffeinate. Not used for the verdict."
        main_ = summary["d3"]
        chk = {}
        if ph["read_vs_gen"]:
            lo, hi = main_["read_vs_gen_ratio_minmax"]
            v = ph["read_vs_gen"][0]["ratio"]
            chk["ratio"] = {"posthoc": v, "main_min": lo, "main_max": hi, "in_range": lo <= v <= hi}
        for c in ("1", "16"):
            if c in ph["load"] and c in main_["load"]:
                for key in ("req_per_s", "p50_ms"):
                    lo, hi = main_["load"][c][key + "_minmax"]
                    v = ph["load"][c]["runs"][0][key]
                    chk[f"c{c}_{key}"] = {"posthoc": v, "main_min": lo, "main_max": hi, "in_range": lo <= v <= hi}
        ph["same_range_check"] = chk
        summary["post_hoc_nosleep"] = ph
    a = summary["d2"]["authored144"]["balanced_across_rounds"]["mean"]
    ratio = summary["d3"]["read_vs_gen_ratio_of_medians"]
    d1_pass = True  # 09-22: /v1/systemone answered; README example argmax matched (out/d1-example.json)
    passes = {"d1_start": d1_pass, "d2_authored144_ge_0.75": a >= 0.75, "d3_read_vs_gen_ge_3x": ratio >= 3.0}
    k = sum(passes.values())
    summary["verdict"] = {
        "grade": "◎" if k == 3 else "○" if k == 2 else "△", "passes": passes,
        "authored144_mean": a, "read_vs_gen_ratio_of_medians": ratio,
        "read_vs_gen_ratio_median_of_per_rep_ratios": summary["d3"]["read_vs_gen_ratio_median"],
        "rule": "PREREG: ◎ all 3 / ○ 2 of 3 / △ ≤1",
    }
    summary["meta"] = {
        "machine": "Mac mini M1 Pro 32GB (mac222), MLX backend, mlx-community/diffusiongemma-26B-A4B-it-4bit",
        "openjev_commit": "e04794a",
        "rtx5090": "not measured: 3 PC crashes (bugcheck 0x00020001) while starting vLLM (09-22)",
        "sleep_note": "D2 authored/wanli r2-r3, D3 read-vs-gen r1-r5 and load seeds 1-5 were measured while the Mac repeatedly entered Maintenance Sleep (no caffeinate). Load 32/64 and typesafe102 x3 ran under caffeinate with 0 sleeps. post_hoc_nosleep holds a no-sleep re-check (not used for the verdict).",
        "rounds_identical": "D2 probabilities were bit-identical across the 3 rounds (fixed seed); across-round SE is 0 and item-level SE is reported instead.",
        "qwen_prev": "authored144/wanli256 Qwen values are the 09-18 local 5090 run; typesafe102 Qwen values are the upstream repo's published predictions.",
    }
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    brief = {s: (v["balanced_across_rounds"]["mean"], v["balanced_across_rounds"]["se"], len(v["rounds"])) for s, v in summary["d2"].items()}
    print(json.dumps(brief))


if __name__ == "__main__":
    main()
