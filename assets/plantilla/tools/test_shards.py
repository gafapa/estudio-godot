#!/usr/bin/env python3
"""Run a GdUnit4 test directory as parallel headless shards, changed tests first.

Called by tools/test.sh after the project import, while test.sh holds the
machine lease for the whole group. Each shard is a normal guarded, bounded
engine run with its own user data directory and report directory.

1. Tests listed in TEST_FIRST_PATHS (one changed path per line), or named after
   a changed script, run first in one engine; a failure stops the run early.
2. The remaining test files are balanced across shards by recorded durations.

Exit codes: 0 pass, 1 failure, 2 could not run, 75 deferred (not a result).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ElementTree
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Bytecode caches in tools/ would change the import stamp and force a reimport.
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
from parse_test_log import evaluate  # noqa: E402
from wait_for_godot import available_megabytes, minimum_free_megabytes  # noqa: E402

DEFERRED = re.compile(r"GODOT_LOW_MEMORY|GODOT_WAIT_TIMEOUT|LOCK_TIMEOUT")
SUMMARY_KEYS = ("test cases", "errors", "failures", "skipped", "orphans")
MAX_SHARDS = 8


def test_files(target):
    return sorted(path.as_posix() for path in Path(target).rglob("*.gd")
                  if path.name.startswith("test_") or path.name.endswith("_test.gd"))


def first_tests(files, changed):
    """Test files that were changed, or whose name matches a changed script."""
    changed = {line.strip().replace("\\", "/") for line in changed if line.strip()}
    stems = {Path(path).stem for path in changed if path.endswith(".gd")}
    chosen = []
    for path in files:
        stem = Path(path).stem
        subject = stem[5:] if stem.startswith("test_") else stem[:-5] if stem.endswith("_test") else stem
        if path in changed or subject in stems:
            chosen.append(path)
    return chosen


def shard_count(requested, files, cpus=None, free=None, minimum=None, per_engine=None):
    if requested != "auto":
        count = int(requested)
    else:
        cpus = cpus or os.cpu_count() or 1
        count = max(1, min(4, cpus // 3))
        free = available_megabytes() if free is None else free
        if free is not None:
            minimum = minimum_free_megabytes() if minimum is None else minimum
            per_engine = per_engine or int(os.environ.get("GODOT_ENGINE_MB", "768"))
            count = min(count, max(1, (free - minimum) // max(1, per_engine)))
    # A shard costs an engine start; keep several files per shard.
    return max(1, min(count, MAX_SHARDS, len(files) // 3 or 1))


def balance(files, count, timings):
    known = [timings[path] for path in files if path in timings]
    default = sorted(known)[len(known) // 2] if known else 1.0
    shards = [[] for _ in range(count)]
    loads = [0.0] * count
    for path in sorted(files, key=lambda path: (-timings.get(path, default), path)):
        index = loads.index(min(loads))
        shards[index].append(path)
        loads[index] += timings.get(path, default)
    return [sorted(shard) for shard in shards if shard]


def read_timings(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return {str(key): float(value) for key, value in data.items()}
    except (OSError, ValueError, AttributeError):
        return {}


def report_timings(directory):
    """Seconds per test file from GdUnit4 results.xml files under a report directory."""
    timings = {}
    for report in Path(directory).rglob("results.xml"):
        try:
            root = ElementTree.parse(report).getroot()
        except (OSError, ElementTree.ParseError):
            continue
        for suite in root.iter("testsuite"):
            package, name = suite.get("package", ""), suite.get("name", "")
            try:
                timings[f"{package}/{name}.gd".lstrip("/")] = float(suite.get("time", "0"))
            except ValueError:
                pass
    return timings


def save_timings(path, timings):
    path = Path(path)
    merged = read_timings(path)
    merged.update(timings)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(merged, sort_keys=True), encoding="utf-8")
    os.replace(temporary, path)


def summary_values(message):
    values = {}
    for key in SUMMARY_KEYS:
        match = re.search(r"\b(\d+) " + key + r"\b", message)
        values[key] = int(match.group(1)) if match else 0
    return values


def launch(name, files, output, timeout):
    reports = output / f"reports-{name}"
    log = output / f"test-{name}.log"
    command = [sys.executable, str(HERE / "run_bounded.py"), str(timeout), str(HERE / "godot_guarded.sh"),
               "--headless", "--path", ".", "-s", "-d", "res://addons/gdUnit4/bin/GdUnitCmdTool.gd"]
    for path in files:
        command += ["-a", f"res://{path}"]
    command += ["-c", "--ignoreHeadlessMode", "-rd", f"res://{reports.as_posix()}", "-rc", "2"]
    environment = dict(os.environ, GODOT_HOME_SUFFIX=f"-{name}")
    stream = log.open("w", encoding="utf-8")
    process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT, env=environment)
    return {"name": name, "files": files, "process": process, "stream": stream, "log": log, "reports": reports}


def finish(runs):
    results = []
    for run in runs:
        returncode = run["process"].wait()
        run["stream"].close()
        text = run["log"].read_text(encoding="utf-8", errors="replace")
        if returncode != 0 and DEFERRED.search(text):
            results.append((run, "deferred", DEFERRED.search(text).group(0)))
            continue
        success, message = evaluate(text, returncode)
        results.append((run, "ok" if success else "failed", message))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--output", default="tools/out")
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()
    output = Path(args.output)
    files = test_files(args.target)
    if not files:
        print("TESTS_FAILED: no tests found", file=sys.stderr)
        return 1
    requested = os.environ.get("GODOT_TEST_SHARDS", "auto")
    if requested != "auto" and not (requested.isdigit() and 1 <= int(requested) <= MAX_SHARDS):
        print(f"GODOT_TEST_SHARDS must be auto or 1-{MAX_SHARDS}", file=sys.stderr)
        return 2
    changed = []
    if os.environ.get("TEST_FIRST_PATHS"):
        try:
            changed = Path(os.environ["TEST_FIRST_PATHS"]).read_text(encoding="utf-8").splitlines()
        except OSError:
            changed = []
    timings_path = os.environ.get("TEST_TIMINGS_FILE") or str(output / "test-timings.json")
    timings = read_timings(timings_path)
    first = first_tests(files, changed)
    if len(first) == len(files):
        first = []
    rest = [path for path in files if path not in set(first)]
    count = shard_count(requested, rest)
    started = time.monotonic()
    results = []
    if first:
        print(f"TESTS_FIRST: {len(first)} changed or related test files run before the rest", flush=True)
        results += finish([launch("first", first, output, args.timeout)])
        if results[-1][1] != "ok":
            rest = []
    if rest:
        groups = balance(rest, count, timings)
        print(f"TESTS_SHARDS: {len(rest)} test files in {len(groups)} parallel engines", flush=True)
        results += finish([launch(f"shard{index + 1}", group, output, args.timeout)
                           for index, group in enumerate(groups)])
    with (output / "test.log").open("w", encoding="utf-8") as combined:
        for run, status, message in results:
            combined.write(f"=== {run['name']} ({len(run['files'])} files): {status}: {message}\n")
            combined.write(run["log"].read_text(encoding="utf-8", errors="replace"))
    measured = {}
    for run, status, _ in results:
        if status != "deferred":
            measured.update(report_timings(run["reports"]))
    if measured:
        try:
            save_timings(timings_path, measured)
        except OSError as error:
            print(f"WARNING: could not save test timings: {error}", file=sys.stderr)
    totals = dict.fromkeys(SUMMARY_KEYS, 0)
    for run, status, message in results:
        for key, value in summary_values(message).items():
            totals[key] += value
    failed = [(run, message) for run, status, message in results if status == "failed"]
    deferred = [(run, message) for run, status, message in results if status == "deferred"]
    elapsed = time.monotonic() - started
    counts = " | ".join(f"{totals[key]} {key}" for key in SUMMARY_KEYS)
    for run, message in failed:
        print(f"TESTS_FAILED_IN {run['name']}: {message} (log {run['log'].as_posix()})", file=sys.stderr)
    if failed:
        if first and not rest:
            print("TESTS_STOPPED_EARLY: changed tests failed; the remaining suite was not run", file=sys.stderr)
        print(f"TESTS_FAILED: {counts} ({elapsed:.0f}s)")
        return 1
    if deferred:
        print(f"TESTS_DEFERRED: {deferred[0][1]}. Not a pass or a failure; rerun when the machine is free.",
              file=sys.stderr)
        return 75
    slowest = sorted(measured.items(), key=lambda item: -item[1])[:3]
    if slowest:
        print("TESTS_SLOWEST: " + ", ".join(f"{path} {seconds:.1f}s" for path, seconds in slowest))
    print(f"TESTS_OK: {counts} ({len(results)} engine runs, {elapsed:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
