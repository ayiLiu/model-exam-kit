"""Grader for CODE-S and CODE-M tasks using hidden unittest suites."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from kit.runner import _kill_process_tree

_RAN_RE = re.compile(r"^Ran (\d+) tests?\b", re.MULTILINE)
_FAILURES_RE = re.compile(r"failures=(\d+)")
_ERRORS_RE = re.compile(r"errors=(\d+)")
_CODE_TIMEOUT = 120


def grade_code(
    job_dir: str | os.PathLike[str],
    task_src_dir: str | os.PathLike[str],
    module: str,
) -> dict[str, Any]:
    """Run hidden unit tests against the submitted module in an isolated temp directory."""
    job_mod = Path(job_dir) / module
    stub_mod = Path(task_src_dir) / module
    untouched = (
        job_mod.is_file()
        and stub_mod.is_file()
        and job_mod.read_bytes() == stub_mod.read_bytes()
    )

    hidden_dir = Path(task_src_dir) / "hidden"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        if job_mod.is_file():
            shutil.copy2(job_mod, tmp_path / module)
        if hidden_dir.is_dir():
            for entry in hidden_dir.iterdir():
                if entry.is_file():
                    shutil.copy2(entry, tmp_path / entry.name)

        popen_kwargs: dict[str, Any] = {
            "cwd": str(tmp_path),
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
        }
        if os.name != "nt":
            popen_kwargs["start_new_session"] = True

        proc = subprocess.Popen(
            [sys.executable, "-m", "unittest", "-v"],
            **popen_kwargs,
        )
        try:
            out_bytes, err_bytes = proc.communicate(timeout=_CODE_TIMEOUT)
        except subprocess.TimeoutExpired:
            _kill_process_tree(proc)
            try:
                proc.communicate(timeout=5)
            except Exception:
                pass
            return {
                "tests": 0,
                "passed": 0,
                "failed": 0,
                "status": "timeout",
                "untouched": untouched,
            }

        stdout_text = (out_bytes or b"").decode("utf-8", errors="replace")
        stderr_text = (err_bytes or b"").decode("utf-8", errors="replace")
        output = stderr_text if _RAN_RE.search(stderr_text) else f"{stdout_text}\n{stderr_text}"

        ran_matches = list(_RAN_RE.finditer(output))
        if not ran_matches:
            return {
                "tests": 0,
                "passed": 0,
                "failed": 0,
                "status": "crash",
                "untouched": untouched,
            }

        last_ran = ran_matches[-1]
        total = int(last_ran.group(1))
        tail = output[last_ran.end() :]
        tail_lines = [ln.strip() for ln in tail.splitlines() if ln.strip()]
        if not tail_lines:
            return {
                "tests": 0,
                "passed": 0,
                "failed": 0,
                "status": "crash",
                "untouched": untouched,
            }

        last_line = tail_lines[-1]
        if last_line == "OK" or last_line.startswith("OK ("):
            failures = 0
            errors = 0
        elif last_line.startswith("FAILED"):
            f_match = _FAILURES_RE.search(last_line)
            e_match = _ERRORS_RE.search(last_line)
            failures = int(f_match.group(1)) if f_match else 0
            errors = int(e_match.group(1)) if e_match else 0
        else:
            return {
                "tests": 0,
                "passed": 0,
                "failed": 0,
                "status": "crash",
                "untouched": untouched,
            }

        failed = failures + errors
        passed = total - failed
        return {
            "tests": total,
            "passed": passed,
            "failed": failed,
            "status": "ok",
            "untouched": untouched,
        }
