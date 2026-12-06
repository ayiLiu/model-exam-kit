"""Fake model CLI for testing kit.runner and exam.py."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path


def main() -> int:
    mode = os.environ.get("FAKE_MODE", "ok")
    if mode == "ok":
        print("Task completed successfully.")
        print("```json")
        print(json.dumps([{"id": "Q1", "answer": "1", "date": "2026-01-05", "quote": "x"}]))
        print("```")
        return 0
    if mode == "sleep":
        time.sleep(30)
        return 0
    if mode == "write_outside":
        Path("stray.txt").write_text("stray\n", encoding="utf-8", newline="\n")
        print("done")
        return 0
    if mode == "json":
        print(json.dumps({"result": "report text", "finished_reason": "print_timeout"}))
        return 0
    if mode == "exit3":
        print("bad")
        return 3
    if mode == "edit_slugify":
        Path("slugify.py").write_text(
            "def slugify(text, max_len=60):\n    return 'x'\n",
            encoding="utf-8",
            newline="\n",
        )
        print("done")
        return 0
    if mode == "echo_stdin":
        data = sys.stdin.read()
        print(f"STDIN:{data}")
        return 0
    print(f"unknown FAKE_MODE: {mode}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
