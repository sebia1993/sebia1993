"""Recalculate the supplied score, case counts and latency summaries with the Python standard library."""
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "reference"


def read_table(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def check(condition, explain):
    if not condition:
        raise SystemExit(f"FAIL: {explain}")


def quantiles(times):
    return (round(statistics.median(times) / 1000, 3),
            round(sorted(times)[math.ceil(len(times) * .95) - 1] / 1000, 3))


report = json.loads((DATA / "report.json").read_text(encoding="utf-8"))
fixtures = json.loads((BASE / "cases.json").read_text(encoding="utf-8"))
sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
for name in ("measure.py", "sources.json", "cases.json"):
    check(hashlib.sha256((BASE / name).read_bytes()).hexdigest() == report["hashes"][name], name)
for key, item in sources.items():
    check(all(report["modules"][key][k] == v for k, v in item.items()), key + " revision")

cases = read_table("cases.csv")
times = read_table("times.csv")
control = read_table("hpe_control.csv")
ids = {r["id"] for r in cases}
rounds = report["rounds"]
check(rounds >= 1 and len(times) == 36 * rounds and len(ids) == len(cases) == 36, "sample sizes")
check(len({(r["id"], r["round"]) for r in times}) == len(times), "repeated observation")
check({int(t["round"]) for t in times} == set(range(1, rounds+1)), "round sequence")
check(all(int(t["elapsed_ns"]) > 0 for t in times), "elapsed time")
check(cases == [{k: str(v) for k, v in r.items()} for r in report["results"]], "CSV/JSON")
expected_ids = {
    "tp": {"A01", "A03", "A05", "A11", "H01", "H04", "H05", "H07", "H08", "H10", "H12",
           "P02", "P06", "P09", "P10"},
    "held_correct": {"A09", "A10", "P01", "P04", "P12"}}
expected_ids["tn"] = ids - expected_ids["tp"] - expected_ids["held_correct"]
for cls, labels in expected_ids.items():
    check({r["id"] for r in cases if r["class"] == cls} == labels, cls + " mapping")
for project, inputs in fixtures.items():
    labels = {f["id"]: f["expected"] for f in inputs}
    selected = [r for r in cases if r["project"] == project]
    observations = [x for x in times if x["project"] == project]
    stats = report["summary"][project]
    check({r["id"] for r in selected} == set(labels), project + " IDs")
    check(len(labels) == len(selected) == stats["cases"] == stats["exact"] == 12, project + " cases")
    check(len(observations) == stats["timed_runs"] == 12 * rounds, project + " runs")
    for r in selected:
        ident = r["id"]
        check(r["actual"] == labels[ident] == r["expected"] and r["matched"] == "True", ident)
        ns = [int(x["elapsed_ns"]) for x in observations if x["id"] == ident]
        check(len(ns) == rounds, ident + " rounds")
        check(quantiles(ns) == (float(r["median_us"]), float(r["p95_us"])), ident + " quantiles")
    counts = Counter(r["class"] for r in selected)
    for cls in ("tp", "tn", "held_correct", "fp", "fn", "unneeded_hold", "false_decision"):
        check(counts[cls] == stats[cls], project + " " + cls)
    med, high = quantiles([int(x["elapsed_ns"]) for x in observations])
    check((med, high) == (stats["median_us"], stats["p95_us"]), project + " quantiles")
    print(project, "12/12", f"median={med:.3f} us", f"p95={high:.3f} us")
hpe = {r["id"]: r["actual"] for r in cases if r["project"] == "HPE"}
check(len(control) == 12 and {r["id"] for r in control} == set(hpe), "control size")
check(all(r["configured"] == hpe[r["id"]] == r["expected"] for r in control), "control label")
check(all(str(r["general"] != r["configured"]) == r["changed"] for r in control), "control comparison")
check({r["id"] for r in control if r["changed"] == "True"} == {"H01", "H04", "H05", "H12"},
      "control differences")
print(f"PASS: {len(ids)} unique cases, {len(times)} timing samples, 5 expected holds, 12 controls")
