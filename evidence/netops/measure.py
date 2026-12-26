#!/usr/bin/env python3
"""Run synthetic AWQM, Comware and Policy Mapper cases against pinned public revisions."""
import argparse
import csv
import hashlib
import json
import platform
import random
import statistics
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
CASES = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
sys.dont_write_bytecode = True


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], encoding="utf-8").strip()


def source_paths(root, fetch):
    paths = {}
    for key, item in SOURCES.items():
        path = (root / item["repo"]).resolve()
        target = item["commit"]
        if fetch and not path.exists():
            path.mkdir(parents=True)
            git(path, "init", "-q")
            git(path, "fetch", "-q", "--depth", "1", "https://github.com/sebia1993/" +
                item["repo"] + ".git", target)
            git(path, "checkout", "-q", "--detach", target)
        if not path.is_dir():
            raise SystemExit(f"{path} missing. Supply --fetch to retrieve public source.")
        if (git(path, "rev-parse", "HEAD") != target or
                git(path, "status", "--porcelain", "--untracked-files=all")):
            raise SystemExit(f"{path} does not match the pinned clean revision. Use a new source directory.")
        paths[key] = path
        sys.path.insert(0, str(path / "src" if key == "POLICY" else path))
    return paths


def awqm_test(case, tmp):
    from awqm.hang_detection import PassiveRules, CLIENT_DROP
    from awqm.hang_observations import ACTIVE, ASSOC, AP, Frame
    from awqm.service_config import HangPolicy

    policy = HangPolicy(enabled=True)
    frames = []
    clients = case["clients"]
    for ix, count in enumerate([None] + clients):
        last = case.get("last") if ix == len(clients) else None
        tick = ix * 120 + (600 if last == "gap" else 0)
        ap = AP(radios=(("0", "5GHz", 44),), clients=count, up=last != "not_up")
        frames.append(Frame(
            owner="192.0.2.10", peers=(), session="B" if last == "new_session" else "A",
            source=ACTIVE if ix == 0 else ASSOC, run=f"sample-{ix}", utc=10000+tick,
            mono=tick, period=120, aps={"fixture:02:00:00:00:00:01": ap},
            complete=last != "incomplete", reason="SYNTHETIC_INCOMPLETE" if last == "incomplete" else ""))

    def execute():
        rules = PassiveRules()
        for frame in frames:
            rows = rules.evaluate(frame, policy)
        return rows

    def extract(rows):
        row, = rows
        if row.get("entry_reason") not in {None, CLIENT_DROP}:
            raise ValueError("Unexpected AWQM entry reason")
        return row.get("stage", row["observation_quality"]), {
            "quality": row["observation_quality"], "evidence": row["evidence"],
            "entry_reason": row.get("entry_reason"), "close_reason": row.get("close_reason")}

    return execute, extract


def hpe_test(case, tmp, *, drop_category=False):
    from core.config import load_commands
    from core.connectivity import make_connectivity_result_for_device
    from core.paths import resource_root
    from core.diff_engine import DiffEngine
    from core.models import CommandResult, Device
    from core.snapshot import SnapshotStore

    store = SnapshotStore(tmp / case["id"])
    engine = DiffEngine()
    devices = [Device(name="backbone3", host="192.0.2.3")]
    if case.get("parallel_ospf"):
        devices.append(Device(name="backbone4", host="192.0.2.4"))
    keys = [(devices[0].name, case["kind"])] + [(d.name, "ospf_peer") for d in devices[1:]]
    commands = {spec.id: spec for spec in load_commands(resource_root() / "config/commands.yaml")}
    snapshots = []
    for when in ["before", "after"]:
        stage = "pre_work" if when == "before" else case.get("stage", "post_work")
        synthetic = {}
        for d, (_, kind) in zip(devices, keys, strict=True):
            if kind == "device_connectivity":
                result = make_connectivity_result_for_device(
                    d.name, d.host, success=case[when], reason="" if case[when] else "timeout")
            else:
                output = case[when]
                if d is not devices[0]:
                    output = "OSPF Peer mock-neighbor State " + ("Full" if when == "before" else "Init")
                result = CommandResult(device_name=d.name, host=d.host, command_id=kind,
                                       command=commands[kind].command,
                                       category="general" if drop_category else commands[kind].category,
                                       output=output)
            synthetic[d.name] = [result]
        snapshots.append(store.write_snapshot(when, devices, synthetic, stage_slug=stage))

    def execute():
        return engine.compare(*snapshots)

    def extract(result):
        selected = []
        for name, command in keys:
            item, = [i for i in result.items if (i.device_name, i.command_id) == (name, command)]
            selected.append({"device": name, "command": command, "severity": item.severity,
                             "expectation": item.expectation, "finding": item.finding_title})
        return " + ".join(f"{i['severity']}/{i['expectation']}" for i in selected), selected

    return execute, extract


def policy_test(case, tmp):
    from wlc_role_acl_collector.acl_evaluator import build_access_check_data, evaluate_access
    action = case.get("action", "deny")
    acl = case.get("acl", "training")
    entries = [{"role": "training", "rows": [
        {"acl": acl, "action": action, "sequence": 1, "source": case.get("source", "any"),
         "destination": case.get("destination", "alias target"), "service": case.get("service", "any")},
        {"acl": acl, "action": "deny" if action == "permit" else "permit",
         "sequence": 2, "source": "any", "destination": "any", "service": "any"}]}]
    aliases = [{"alias": "target", "entry_type": "host", "value": case["alias"]}] if "alias" in case else []

    def execute():
        return evaluate_access(build_access_check_data(entries, aliases, []), role="training",
                               source_ip="192.0.2.70", destination_ip="198.51.100.7", service="svc-https")

    def extract(result):
        return result["status"], {"verdict": result["verdict"],
                                  "sequence": (result.get("matchedRule") or {}).get("sequence"),
                                  "candidate": (result.get("candidateRule") or {}).get("sequence")}

    return execute, extract


def category(key, result):
    if key == "AWQM":
        return {"WATCH": "+", "SUSTAINED": "+", "OBSERVED": "-", "RECOVERED": "-",
                "UNKNOWN": "?"}[result]
    if key == "POLICY":
        return {"blocked": "+", "allowed": "-", "unknown": "?"}[result]
    if key == "HPE":
        return "+" if "/unexpected" in result else "-"
    raise KeyError(key)


def output_csv(path, records):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def p95(values):
    # Nearest-rank percentile, not interpolation.
    return sorted(values)[(95 * len(values) + 99) // 100 - 1]


def micros(nanoseconds):
    return round(nanoseconds / 1000, 3)


def run(paths, output, rounds):
    import yaml
    report = {
        "run_kst": datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds"),
        "python": platform.python_version(), "os": platform.system(), "arch": platform.machine(),
        "PyYAML": yaml.__version__, "mode": "synthetic-only", "rounds": rounds,
        "warmup_per_case": 1, "seed": 1729, "clock": "perf_counter_ns",
        "hashes": {file: file_sha(HERE / file) for file in ("measure.py", "sources.json", "cases.json")},
        "modules": {}, "summary": {}, "results": []}
    builders = {"AWQM": awqm_test, "HPE": hpe_test, "POLICY": policy_test}
    prepared, timing = {}, []
    controls = []
    inputs = [json.dumps({k: v for k, v in c.items() if k not in {"expected", "id", "label"}}, sort_keys=True)
              for rows in CASES.values() for c in rows]
    if len(inputs) != len(set(inputs)):
        raise ValueError("Repeated input")
    with tempfile.TemporaryDirectory(prefix="netops-fixtures-") as tempdir:
        for key, cases in CASES.items():
            for case in cases:
                ident = case["id"]
                if ident in prepared:
                    raise ValueError("Repeated ID")
                execute, extract = builders[key](case, Path(tempdir))
                warm = extract(execute())
                prepared[ident] = (key, case, execute, extract, warm, [])
            file = paths[key] / SOURCES[key]["module"]
            if not any(Path(m.__file__).resolve() == file for m in list(sys.modules.values())
                       if getattr(m, "__file__", None)):
                raise ValueError(f"Module path mismatch for {key}")
            report["modules"][key] = {**SOURCES[key], "file_sha256": file_sha(file)}
        # A distinct, untimed control intentionally omits command-specific categories.
        # It is not part of the official score or benchmark samples.
        for case in CASES["HPE"]:
            execute, extract = hpe_test(case, Path(tempdir) / "control", drop_category=True)
            control_result, _ = extract(execute())
            official, _ = prepared[case["id"]][4]
            controls.append({"id": case["id"], "expected": case["expected"], "general": control_result,
                             "configured": official, "changed": control_result != official})
        rng = random.Random(report["seed"])
        order = list(prepared)
        for i in range(rounds):
            rng.shuffle(order)
            for ident in order:
                key, _, execute, extract, warm, samples = prepared[ident]
                start = perf_counter_ns()
                result = execute()
                elapsed = perf_counter_ns() - start
                if extract(result) != warm:
                    raise ValueError(f"{ident}: inconsistent result at round {i+1}")
                samples.append(elapsed)
                timing.append({"round": i+1, "project": key, "id": ident, "elapsed_ns": elapsed})
    matrix = {("+", "+"): "tp", ("+", "-"): "fn", ("-", "+"): "fp", ("-", "-"): "tn",
              ("?", "?"): "held_correct", ("?", "+"): "false_decision",
              ("?", "-"): "false_decision", ("+", "?"): "unneeded_hold", ("-", "?"): "unneeded_hold"}
    for key, case, _, _, (observed, detail), samples in prepared.values():
        expected = case["expected"]
        report["results"].append({
            "project": key, "id": case["id"], "case": case["label"],
            "expected": expected, "actual": observed, "matched": observed == expected,
            "class": matrix[category(key, expected), category(key, observed)],
            "median_us": micros(statistics.median(samples)), "p95_us": micros(p95(samples)),
            "detail": json.dumps(detail, ensure_ascii=False, sort_keys=True)})
    for key in CASES:
        rows = [r for r in report["results"] if r["project"] == key]
        times = [t["elapsed_ns"] for t in timing if t["project"] == key]
        counts = Counter(r["class"] for r in rows)
        report["summary"][key] = {
            "cases": len(rows), "exact": sum(r["matched"] for r in rows),
            **{cls: counts[cls] for cls in sorted(set(matrix.values()))},
            "timed_runs": len(times), "median_us": micros(statistics.median(times)), "p95_us": micros(p95(times))}
    output.mkdir(parents=True, exist_ok=True)
    output_csv(output / "hpe_control.csv", controls)
    output_csv(output / "cases.csv", report["results"])
    output_csv(output / "times.csv", timing)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    failures = [r for r in report["results"] if not r["matched"]]
    if failures:
        for row in failures:
            print(row["id"], row["expected"], row["actual"])
        raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src", type=Path, default=HERE / "src")
    p.add_argument("--fetch", action="store_true", help="Download missing revisions from public GitHub")
    p.add_argument("--out", type=Path, default=HERE / "rerun")
    p.add_argument("--rounds", type=int, default=30)
    args = p.parse_args()
    if args.rounds < 1:
        p.error("rounds must be positive")
    if args.out.resolve().is_relative_to((HERE / "reference").resolve()) and (HERE / "reference").exists():
        p.error("Keep reference results unchanged. Pick a new output directory.")
    run(source_paths(args.src, args.fetch), args.out, args.rounds)
