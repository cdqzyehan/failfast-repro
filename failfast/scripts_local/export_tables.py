#!/usr/bin/env python3
import sys
import re
import csv
import argparse
from pathlib import Path
from collections import defaultdict

REPO_DIR = Path(__file__).resolve().parents[1]
REPRO_ROOT = REPO_DIR.parent
sys.path.insert(0, str(REPO_DIR))

from parse_log import parse_log  # noqa: E402

DATASET_ORDER = ["math", "aime", "gsm8k", "gpqa", "humaneval"]
METHOD_ORDER = ["AR Draft Model", "Fast-dLLM", "FailFast"]
LOG_RE = re.compile(r"^(ar|dllm|failfast)_(.+)_(math|aime|gsm8k|gpqa|humaneval)\.ansi$")

def method_name_from_log_kind(kind: str) -> str:
    return {
        "ar": "AR Draft Model",
        "dllm": "Fast-dLLM",
        "failfast": "FailFast",
    }[kind]

def drafter_matches(kind: str, drafter: str) -> bool:
    if kind == "ar":
        return drafter.startswith("ar_")
    if kind == "dllm":
        return drafter.startswith("dllm_") and "_sf_" in drafter
    if kind == "failfast":
        return drafter.startswith("dllm_") and "_df_" in drafter
    return False

def safe_mean(sum_v, cnt_v):
    return None if cnt_v == 0 else (sum_v / cnt_v)

def aggregate_by_drafter(data):
    sums = defaultdict(
        lambda: {
            "engines": {},
            "acc_rate_sum": 0.0,
            "acc_rate_cnt": 0,
            "avg_acc_sum": 0.0,
            "avg_acc_cnt": 0,
            "avg_spec_sum": 0.0,
            "avg_spec_cnt": 0,
            "max_acc_max": None,
            "max_spec_max": None,
            "rounds_sum": 0.0,
            "rounds_cnt": 0,
            "fwd_sum": 0.0,
            "fwd_cnt": 0,
        }
    )

    for _, drafters in data.items():
        for drafter, stats in drafters.items():
            for engine, eng_stats in stats.get("engines", {}).items():
                ed = sums[drafter]["engines"].setdefault(
                    engine,
                    {
                        "speed_sum": 0.0,
                        "speed_cnt": 0,
                        "spec_sum": 0.0,
                        "spec_cnt": 0,
                        "total_sum": 0.0,
                        "total_cnt": 0,
                    },
                )
                sp = eng_stats.get("speed")
                if sp is not None:
                    ed["speed_sum"] += sp
                    ed["speed_cnt"] += 1
                spec = eng_stats.get("spec_ms")
                if spec is not None:
                    ed["spec_sum"] += spec
                    ed["spec_cnt"] += 1
                tot = eng_stats.get("total_ms")
                if tot is not None:
                    ed["total_sum"] += tot
                    ed["total_cnt"] += 1

            if stats.get("accept_rate") is not None:
                sums[drafter]["acc_rate_sum"] += stats["accept_rate"]
                sums[drafter]["acc_rate_cnt"] += 1
            if stats.get("avg_acc") is not None:
                sums[drafter]["avg_acc_sum"] += stats["avg_acc"]
                sums[drafter]["avg_acc_cnt"] += 1
            if stats.get("avg_spec") is not None:
                sums[drafter]["avg_spec_sum"] += stats["avg_spec"]
                sums[drafter]["avg_spec_cnt"] += 1
            if stats.get("max_acc") is not None:
                cur = sums[drafter]["max_acc_max"]
                if cur is None or stats["max_acc"] > cur:
                    sums[drafter]["max_acc_max"] = stats["max_acc"]
            if stats.get("max_spec") is not None:
                cur = sums[drafter]["max_spec_max"]
                if cur is None or stats["max_spec"] > cur:
                    sums[drafter]["max_spec_max"] = stats["max_spec"]
            if stats.get("num_rounds") is not None:
                sums[drafter]["rounds_sum"] += stats["num_rounds"]
                sums[drafter]["rounds_cnt"] += 1
            if stats.get("avg_fwd_passes") is not None:
                sums[drafter]["fwd_sum"] += stats["avg_fwd_passes"]
                sums[drafter]["fwd_cnt"] += 1

    rows = []
    for drafter, s in sums.items():
        for engine, ed in s["engines"].items():
            avg_speed = safe_mean(ed["speed_sum"], ed["speed_cnt"])
            avg_spec = safe_mean(ed["spec_sum"], ed["spec_cnt"])
            avg_total = safe_mean(ed["total_sum"], ed["total_cnt"])
            avg_verify = None
            if avg_spec is not None and avg_total is not None:
                avg_verify = avg_total - avg_spec

            rows.append(
                {
                    "drafter_name": drafter,
                    "engine": engine,
                    "avg_speedup": avg_speed,
                    "accept_rate": safe_mean(s["acc_rate_sum"], s["acc_rate_cnt"]),
                    "num_rounds": safe_mean(s["rounds_sum"], s["rounds_cnt"]),
                    "avg_fwd_passes": safe_mean(s["fwd_sum"], s["fwd_cnt"]),
                    "avg_acc_len": safe_mean(s["avg_acc_sum"], s["avg_acc_cnt"]),
                    "avg_spec_len": safe_mean(s["avg_spec_sum"], s["avg_spec_cnt"]),
                    "max_acc_len": s["max_acc_max"],
                    "max_spec_len": s["max_spec_max"],
                    "avg_spec_latency_ms": avg_spec,
                    "avg_total_latency_ms": avg_total,
                    "avg_verify_latency_ms": avg_verify,
                }
            )
    return rows

def best_row(rows, log_kind, engine):
    candidates = [
        r for r in rows
        if r["engine"] == engine
        and drafter_matches(log_kind, r["drafter_name"])
        and r["avg_speedup"] is not None
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda x: x["avg_speedup"])

def target_short(target_model: str) -> str:
    if "32B" in target_model:
        return "32B"
    if "14B" in target_model:
        return "14B"
    if "7B" in target_model:
        return "7B"
    return target_model

def fmt_float(x, digits=3):
    if x is None:
        return ""
    return f"{x:.{digits}f}"

def fmt_percent(x):
    if x is None:
        return ""
    return f"{x:.1f}%"

def fmt_pair(a, b):
    if a is None or b is None:
        return ""
    return f"{a:.1f}/{b:.1f}"

def write_csv(path: Path, headers, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

def render_markdown(headers, rows):
    out = []
    out.append("| " + " | ".join(headers) + " |")
    out.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        out.append("| " + " | ".join(str(x) for x in row) + " |")
    return "\n".join(out) + "\n"

def latex_escape(s):
    return str(s).replace("_", r"\_").replace("%", r"\%")

def render_latex(headers, rows, caption="", label=""):
    cols = "l" + "c" * (len(headers) - 1)
    out = []
    out.append(r"\begin{table}[t]")
    out.append(r"\centering")
    out.append(rf"\begin{{tabular}}{{{cols}}}")
    out.append(r"\hline")
    out.append(" & ".join(latex_escape(h) for h in headers) + r" \\")
    out.append(r"\hline")
    for row in rows:
        out.append(" & ".join(latex_escape(x) for x in row) + r" \\")
    out.append(r"\hline")
    out.append(r"\end{tabular}")
    if caption:
        out.append(rf"\caption{{{latex_escape(caption)}}}")
    if label:
        out.append(rf"\label{{{latex_escape(label)}}}")
    out.append(r"\end{table}")
    out.append("")
    return "\n".join(out)

def write_text(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def build_wide_rows(long_rows, target_model, metric_key):
    headers = ["dataset"] + METHOD_ORDER
    rows = []
    for dataset in DATASET_ORDER:
        one = [dataset]
        for method in METHOD_ORDER:
            match = None
            for r in long_rows:
                if r["target_model"] == target_model and r["dataset"] == dataset and r["method"] == method:
                    match = r
                    break
            if match is None:
                one.append("")
            else:
                if metric_key == "avg_speedup":
                    one.append(fmt_float(match["avg_speedup"], 3))
                elif metric_key == "accept_rate":
                    one.append(fmt_percent(match["accept_rate"]))
                elif metric_key == "num_rounds":
                    one.append(fmt_float(match["num_rounds"], 1))
                elif metric_key == "avg_fwd_passes":
                    one.append(fmt_float(match["avg_fwd_passes"], 2))
                elif metric_key == "avg_acc_spec":
                    one.append(fmt_pair(match["avg_acc_len"], match["avg_spec_len"]))
                elif metric_key == "max_acc_spec":
                    one.append(fmt_pair(match["max_acc_len"], match["max_spec_len"]))
                else:
                    raise ValueError(metric_key)
        rows.append(one)
    return headers, rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--logs_dir", type=str, default=str(REPRO_ROOT / "outputs_failfast" / "logs"))
    parser.add_argument("--out_root", type=str, default=str(REPRO_ROOT / "outputs_failfast"))
    parser.add_argument("--engine", type=str, default="vLLM_A6000")
    args = parser.parse_args()

    logs_dir = Path(args.logs_dir)
    out_root = Path(args.out_root)
    csv_dir = out_root / "csv"
    md_dir = out_root / "markdown"
    tex_dir = out_root / "latex"

    long_rows = []

    for log_path in sorted(logs_dir.glob("*.ansi")):
        m = LOG_RE.match(log_path.name)
        if not m:
            continue

        log_kind, target_model, dataset = m.groups()
        parsed = parse_log(str(log_path))
        agg_rows = aggregate_by_drafter(parsed)
        best = best_row(agg_rows, log_kind, args.engine)
        if best is None:
            continue

        long_rows.append(
            {
                "target_model": target_model,
                "target_short": target_short(target_model),
                "dataset": dataset,
                "method": method_name_from_log_kind(log_kind),
                "engine": args.engine,
                "drafter_name": best["drafter_name"],
                "avg_speedup": best["avg_speedup"],
                "accept_rate": best["accept_rate"],
                "num_rounds": best["num_rounds"],
                "avg_fwd_passes": best["avg_fwd_passes"],
                "avg_acc_len": best["avg_acc_len"],
                "avg_spec_len": best["avg_spec_len"],
                "max_acc_len": best["max_acc_len"],
                "max_spec_len": best["max_spec_len"],
                "avg_spec_latency_ms": best["avg_spec_latency_ms"],
                "avg_total_latency_ms": best["avg_total_latency_ms"],
                "avg_verify_latency_ms": best["avg_verify_latency_ms"],
                "log_path": str(log_path),
            }
        )

    long_rows.sort(key=lambda x: (x["target_short"], DATASET_ORDER.index(x["dataset"]), METHOD_ORDER.index(x["method"])))

    long_headers = [
        "target_model", "target_short", "dataset", "method", "engine", "drafter_name",
        "avg_speedup", "accept_rate", "num_rounds", "avg_fwd_passes",
        "avg_acc_len", "avg_spec_len", "max_acc_len", "max_spec_len",
        "avg_spec_latency_ms", "avg_total_latency_ms", "avg_verify_latency_ms", "log_path"
    ]

    long_csv_rows = []
    for r in long_rows:
        long_csv_rows.append([
            r["target_model"], r["target_short"], r["dataset"], r["method"], r["engine"], r["drafter_name"],
            fmt_float(r["avg_speedup"], 6), fmt_float(r["accept_rate"], 6), fmt_float(r["num_rounds"], 6),
            fmt_float(r["avg_fwd_passes"], 6), fmt_float(r["avg_acc_len"], 6), fmt_float(r["avg_spec_len"], 6),
            fmt_float(r["max_acc_len"], 6), fmt_float(r["max_spec_len"], 6), fmt_float(r["avg_spec_latency_ms"], 6),
            fmt_float(r["avg_total_latency_ms"], 6), fmt_float(r["avg_verify_latency_ms"], 6), r["log_path"]
        ])

    write_csv(csv_dir / "summary_long.csv", long_headers, long_csv_rows)

    metric_files = {
        "avg_speedup": "speedup",
        "accept_rate": "accept_rate",
        "num_rounds": "num_rounds",
        "avg_fwd_passes": "avg_fwd_passes",
        "avg_acc_spec": "avg_acc_spec",
        "max_acc_spec": "max_acc_spec",
    }

    targets = []
    seen = set()
    for r in long_rows:
        if r["target_model"] not in seen:
            targets.append(r["target_model"])
            seen.add(r["target_model"])

    for target_model in targets:
        target_tag = target_model.replace("/", "_")
        for metric_key, metric_name in metric_files.items():
            headers, rows = build_wide_rows(long_rows, target_model, metric_key)

            csv_path = csv_dir / f"{metric_name}_{target_tag}_{args.engine}.csv"
            md_path = md_dir / f"{metric_name}_{target_tag}_{args.engine}.md"
            tex_path = tex_dir / f"{metric_name}_{target_tag}_{args.engine}.tex"

            write_csv(csv_path, headers, rows)
            write_text(md_path, render_markdown(headers, rows))
            write_text(
                tex_path,
                render_latex(
                    headers, rows,
                    caption=f"{metric_name} table for {target_model} on {args.engine}",
                    label=f"tab:{metric_name}_{target_tag}_{args.engine}",
                ),
            )

    print(f"Exported long CSV to: {csv_dir / 'summary_long.csv'}")
    print(f"Exported wide CSV tables to: {csv_dir}")
    print(f"Exported markdown tables to: {md_dir}")
    print(f"Exported LaTeX tables to: {tex_dir}")

if __name__ == "__main__":
    main()