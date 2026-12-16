"""Pair trace timings and collect SVG hashes for the fixed 512ss sample."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile
import time

parser = argparse.ArgumentParser()
parser.add_argument("--root", type=Path, default=Path.cwd())
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--exe", action="append", required=True, metavar="LABEL=PATH")
parser.add_argument("--runs", type=int, default=3)
parser.add_argument("--mode", choices=("quality", "fast"), default="fast")
args = parser.parse_args()
executables = {key: Path(exe).resolve() for key, exe in (v.split("=", 1) for v in args.exe)}
env = dict(os.environ, RAYON_NUM_THREADS="1")
icons = []
for family in sorted((args.root / "bench/data/corpus_raster").iterdir()):
    files = sorted((family / "512ss").glob("*.png"))
    if len(files) >= 5:
        icons.extend(files[(len(files) - 1) * i // 4] for i in range(5))
if len(icons) != 35:
    raise ValueError(f"expected 35 icons, found {len(icons)}")

args.out.parent.mkdir(parents=True, exist_ok=True)
records = []
with tempfile.TemporaryDirectory() as folder:
    svg = Path(folder) / "trace.svg"
    def trace(label, icon, mode):
        cmd = [executables[label], icon, "--mode", mode, "--restore", "off", "--sr", "off", "-q", "-o", svg]
        started = time.perf_counter_ns()
        subprocess.run(cmd, env=env, check=True, stdout=subprocess.DEVNULL)
        elapsed_ns = time.perf_counter_ns() - started
        data = svg.read_bytes()
        svg.unlink()
        return {"ns": elapsed_ns, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    labels = list(executables)
    for mode in (args.mode,):
        for label in labels:
            trace(label, icons[0], mode)
        for index, icon in enumerate(icons):
            runs = {label: [] for label in labels}
            for repetition in range(args.runs):
                start = (repetition + index) % len(labels)
                order = labels[start:] + labels[:start]
                for label in order:
                    runs[label].append(trace(label, icon, mode))
            item = {"icon": icon.relative_to(args.root).as_posix(), "mode": mode, "runs": runs}
            records.append(item)
            args.out.write_text(json.dumps({"platform": platform.platform(), "records": records}, indent=2) + "\n", encoding="utf-8")
            print(mode, item["icon"], {label: round(min(r["ns"] for r in values) / 1e6, 2) for label, values in runs.items()}, flush=True)

if "main" in labels:
    for mode in (args.mode,):
        rows = [row for row in records if row["mode"] == mode]
        times = {label: [min(r["ns"] for r in row["runs"][label]) for row in rows] for label in labels}
        for label in labels:
            ratios = [v / b for v, b in zip(times[label], times["main"])]
            worst = max(range(len(ratios)), key=ratios.__getitem__)
            print(mode, label, json.dumps({
                "total_delta_pct": 100 * (sum(times[label]) / sum(times["main"]) - 1),
                "geomean_delta_pct": 100 * (statistics.geometric_mean(ratios) - 1),
                "worst_delta_pct": 100 * (ratios[worst] - 1), "worst_icon": rows[worst]["icon"],
                "total_seconds": sum(times[label]) / 1e9,
                "repetition_hash_differences": sum(len({r["sha256"] for r in row["runs"][label]}) != 1 for row in rows),
            }), flush=True)
