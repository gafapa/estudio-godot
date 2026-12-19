#!/usr/bin/env python3
"""Fingerprint the files Godot imports so an unchanged checkout can skip reimport.

Covers every path, size and modification time outside hidden directories and
directories marked with .gdignore, so added, removed, renamed or edited
resources and project settings all change the stamp.
"""
import hashlib
import os
import sys
from pathlib import Path


def stamp(root):
    digest = hashlib.sha256()
    for directory, subdirectories, files in os.walk(root):
        if (Path(directory) / ".gdignore").exists() and Path(directory) != root:
            subdirectories[:] = []
            continue
        # Python bytecode caches are not Godot resources.
        subdirectories[:] = sorted(name for name in subdirectories
                                   if not name.startswith(".") and name != "__pycache__")
        for name in sorted(files):
            if name.startswith("."):
                continue
            path = Path(directory) / name
            info = path.stat()
            digest.update(f"{path.relative_to(root).as_posix()}\0{info.st_size}\0{info.st_mtime_ns}\n".encode())
    return digest.hexdigest()


if __name__ == "__main__":
    print(stamp(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()))
