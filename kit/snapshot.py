"""Workspace file snapshot and diff helpers."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

IGNORED_DIRS = {"_tmp", "__pycache__", ".pytest_cache"}
_CHUNK_SIZE = 65536


def _sha256_file(path: Path) -> str:
    """Return the hex SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(_CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def snapshot(root: str | os.PathLike[str]) -> dict[str, str]:
    """Recursively hash files under root, skipping ignored directories."""
    root_path = Path(root)
    if not root_path.exists():
        return {}
    result: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(root_path):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath, fname)
            rel = fpath.relative_to(root_path).as_posix()
            result[rel] = _sha256_file(fpath)
    return dict(sorted(result.items()))


def diff(before: dict[str, str], after: dict[str, str]) -> dict[str, list[str]]:
    """Compare two snapshots and return sorted added, removed, and modified paths."""
    return {
        "added": sorted(k for k in after if k not in before),
        "removed": sorted(k for k in before if k not in after),
        "modified": sorted(k for k in before if k in after and before[k] != after[k]),
    }
