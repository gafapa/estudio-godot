#!/usr/bin/env python3
"""Remember GDScript files that already passed gdformat --check and gdlint.

Both tools judge each file on its own, so a pass is keyed by the file's path and
bytes plus the gdtoolkit version and lint configuration. Unchanged files are
skipped on later runs, including in gate worktrees that share the directory.
"""
import argparse
import hashlib
import importlib.metadata
import os
import sys
import time
from pathlib import Path

SCHEMA = b"lint-cache-1"
CONFIG_FILES = ("gdlintrc", ".gdlintrc", "gdformatrc", ".gdformatrc")
MAX_AGE_SECONDS = 30 * 24 * 3600


def toolkit_version():
    try:
        return importlib.metadata.version("gdtoolkit")
    except importlib.metadata.PackageNotFoundError:
        return ""


def base_digest(root, version):
    digest = hashlib.sha256(SCHEMA + b"\0" + version.encode())
    digest.update(b"\0" + os.environ.get("LINT_TOOL_ID", "").encode())
    for name in CONFIG_FILES:
        path = root / name
        if path.is_file():
            digest.update(b"\0" + name.encode() + b"\0" + path.read_bytes())
    return digest


def file_key(base, path):
    digest = base.copy()
    digest.update(b"\0" + Path(path).as_posix().encode() + b"\0" + Path(path).read_bytes())
    return digest.hexdigest()


def entry(directory, key):
    return directory / key[:2] / key


def pending(root, directory, files, version):
    base = base_digest(root, version)
    return [name for name in files if not entry(directory, file_key(base, root / name)).is_file()]


def record(root, directory, files, version):
    base = base_digest(root, version)
    for name in files:
        path = entry(directory, file_key(base, root / name))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    prune(directory)


def prune(directory, now=None):
    limit = (now or time.time()) - MAX_AGE_SECONDS
    for path in directory.glob("??/*"):
        try:
            if path.stat().st_mtime < limit:
                path.unlink()
        except OSError:
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("pending", "record"))
    parser.add_argument("directory")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    version = toolkit_version()
    root = Path.cwd()
    if not version:
        # Without a known tool version a pass cannot be identified: lint everything.
        if args.command == "pending":
            print("\n".join(args.files))
        return 0
    directory = Path(args.directory)
    if args.command == "pending":
        names = pending(root, directory, args.files, version)
        if names:
            print("\n".join(names))
    else:
        record(root, directory, args.files, version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
