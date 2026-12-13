#!/usr/bin/env python3
"""Wait for machine-wide Godot idleness and enough free memory, without terminating any process.

Exit codes: 0 ready, 2 other engines still active, 3 inventory failed, 4 memory still too low.
Codes 2 and 4 mean the run was deferred; they are not test results.
"""
import argparse
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time

QUERY = r"""$ErrorActionPreference='Stop'; $items=@(Get-CimInstance Win32_Process | Where-Object { $_.Name -match $env:GODOT_PROCESS_PATTERN } | Select-Object ProcessId,Name); ConvertTo-Json -InputObject $items -Compress"""
# Override only to isolate regression tests from engines the user has open.
DEFAULT_PATTERN = r"^Godot.*\.exe$" if os.name == "nt" else r"godot"


def process_pattern():
    return os.environ.get("GODOT_PROCESS_PATTERN") or DEFAULT_PATTERN


def inventory():
    if os.name != "nt":
        result = subprocess.run(["ps", "-eo", "pid=,comm="], capture_output=True, text=True, timeout=10, check=True)
        rows = []
        for line in result.stdout.splitlines():
            fields = line.strip().split(None, 1)
            if len(fields) == 2 and re.search(process_pattern(), fields[1], re.IGNORECASE):
                rows.append({"ProcessId": int(fields[0]), "Name": fields[1]})
        return rows
    executable = shutil.which("powershell.exe") or shutil.which("pwsh.exe")
    if not executable:
        raise RuntimeError("Windows process inventory is unavailable")
    environment = dict(os.environ, GODOT_PROCESS_PATTERN=process_pattern())
    result = subprocess.run([executable, "-NoProfile", "-NonInteractive", "-Command", QUERY], env=environment,
                            capture_output=True, text=True, timeout=30, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    rows = json.loads(result.stdout.lstrip("\ufeff").strip())
    if not isinstance(rows, list):
        raise RuntimeError("Invalid Godot process inventory")
    for row in rows:
        if (not isinstance(row, dict) or type(row.get("ProcessId")) is not int
                or row["ProcessId"] <= 0 or not isinstance(row.get("Name"), str)
                or not re.search(process_pattern(), row["Name"], re.IGNORECASE)):
            raise RuntimeError("Invalid Godot process identity")
    return rows


def wait_for_idle(timeout, detect=inventory, now=time.monotonic, pause=time.sleep):
    deadline = now() + timeout
    previous = None
    while True:
        rows = detect()
        if not rows:
            return True
        identities = tuple(sorted(row["ProcessId"] for row in rows))
        if identities != previous:
            print("GODOT_WAIT: existing Godot PIDs " + ",".join(map(str, identities)),
                  file=sys.stderr, flush=True)
            previous = identities
        remaining = deadline - now()
        if remaining <= 0:
            print("GODOT_WAIT_TIMEOUT: existing engines left untouched", file=sys.stderr)
            return False
        pause(min(5, remaining))


def available_megabytes():
    """Physical memory available to new processes, or None where it cannot be measured."""
    if os.name == "nt":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                        ("total_physical", ctypes.c_ulonglong), ("available_physical", ctypes.c_ulonglong),
                        ("total_page", ctypes.c_ulonglong), ("available_page", ctypes.c_ulonglong),
                        ("total_virtual", ctypes.c_ulonglong), ("available_virtual", ctypes.c_ulonglong),
                        ("available_extended", ctypes.c_ulonglong)]
        status = MemoryStatus()
        status.length = ctypes.sizeof(MemoryStatus)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return status.available_physical // (1024 * 1024)
    try:
        with open("/proc/meminfo", encoding="ascii") as stream:
            for line in stream:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def wait_for_memory(minimum, timeout, measure=available_megabytes, now=time.monotonic, pause=time.sleep):
    """Wait until at least `minimum` MB are free; 0 disables the check, unknown memory proceeds."""
    if minimum <= 0:
        return True
    deadline = now() + timeout
    announced = False
    while True:
        available = measure()
        if available is None or available >= minimum:
            return True
        if not announced:
            print(f"GODOT_MEMORY_WAIT: {available} MB free, need {minimum} MB", file=sys.stderr, flush=True)
            announced = True
        remaining = deadline - now()
        if remaining <= 0:
            print(f"GODOT_LOW_MEMORY: {available} MB free, below GODOT_MIN_FREE_MB={minimum}; "
                  "run deferred, not a test result. Close heavy sessions or lower the limit.", file=sys.stderr)
            return False
        pause(min(5, remaining))


def minimum_free_megabytes():
    value = os.environ.get("GODOT_MIN_FREE_MB", "1024")
    if not value.isdigit():
        raise ValueError("GODOT_MIN_FREE_MB must be a nonnegative integer")
    return int(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()
    if args.timeout < 0:
        parser.error("timeout must be nonnegative")
    try:
        minimum = minimum_free_megabytes()
    except ValueError as error:
        parser.error(str(error))
    try:
        if not wait_for_idle(args.timeout):
            return 2
        return 0 if wait_for_memory(minimum, args.timeout) else 4
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print("GODOT_INVENTORY_FAILED: " + str(error), file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
