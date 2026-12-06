"""Subprocess runner for executing model CLIs against task workspaces."""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from kit.snapshot import diff, snapshot

_ALLOWED_CHANGES: dict[str, list[str]] = {
    "CODE-S": ["slugify.py"],
    "CODE-M": ["ledger.py"],
}


def _lookup_dot_path(obj: Any, dot_path: str) -> tuple[bool, Any]:
    """Traverse a dot-separated path in nested dicts."""
    cur = obj
    for part in dot_path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return False, None
        cur = cur[part]
    return True, cur


def _kill_process_tree(proc: subprocess.Popen[bytes]) -> None:
    """Terminate a subprocess and its entire process tree."""
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        try:
            proc.kill()
        except OSError:
            pass
    else:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
        except OSError:
            try:
                proc.kill()
            except OSError:
                pass


def run_job(
    task: str,
    runner_name: str,
    runner_cfg: dict[str, Any],
    template_dir: str | os.PathLike[str],
    job_dir: str | os.PathLike[str],
    out_dir: str | os.PathLike[str],
    default_timeout: int | float,
) -> dict[str, Any]:
    """Copy template workspace, invoke runner CLI, capture outputs, and write run.json."""
    template_path = Path(template_dir)
    job_path = Path(job_dir)
    out_path = Path(out_dir)

    shutil.copytree(template_path, job_path, dirs_exist_ok=True)
    out_path.mkdir(parents=True, exist_ok=True)

    workdir = str(job_path.resolve())
    out_abs = out_path.resolve()
    prompt_file_path = out_abs / "prompt.txt"
    prompt_file_str = str(prompt_file_path)

    prompt = (
        f"Your working folder is {workdir}. "
        "Read brief.md in that folder and do the task it describes. Follow its rules."
    )
    prompt_file_path.write_text(prompt, encoding="utf-8", newline="\n")

    before = snapshot(job_path)

    env = os.environ.copy()
    cfg_env = runner_cfg.get("env")
    if isinstance(cfg_env, dict):
        for k, v in cfg_env.items():
            env[str(k)] = str(v)

    raw_cmd = [str(part) for part in runner_cfg["cmd"]]
    use_stdin = not any(("{prompt}" in part or "{prompt_file}" in part) for part in raw_cmd)

    sub_cmd: list[str] = []
    masked_cmd: list[str] = []
    for part in raw_cmd:
        sub_part = (
            part.replace("{workdir}", workdir)
            .replace("{prompt_file}", prompt_file_str)
            .replace("{prompt}", prompt)
        )
        masked_part = (
            part.replace("{workdir}", workdir)
            .replace("{prompt_file}", prompt_file_str)
            .replace("{prompt}", "<prompt>")
        )
        sub_cmd.append(sub_part)
        masked_cmd.append(masked_part)

    started = datetime.now(timezone.utc).isoformat()
    resolved = shutil.which(sub_cmd[0], path=env.get("PATH")) if sub_cmd else None

    stdout_text = ""
    stderr_text = ""
    report_text = ""
    exit_code: int | None = None
    seconds = 0.0

    if resolved is None:
        recorded_cmd = masked_cmd
        status = "not_found"
    else:
        if os.name == "nt" and resolved.lower().endswith((".cmd", ".bat")):
            exec_cmd = ["cmd", "/c", resolved, *sub_cmd[1:]]
            recorded_cmd = ["cmd", "/c", resolved, *masked_cmd[1:]]
        else:
            exec_cmd = [resolved, *sub_cmd[1:]]
            recorded_cmd = [resolved, *masked_cmd[1:]]

        timeout = runner_cfg["timeout"] if runner_cfg.get("timeout") is not None else default_timeout
        t0 = time.monotonic()
        popen_kwargs: dict[str, Any] = {
            "cwd": workdir,
            "env": env,
            "stdin": subprocess.PIPE if use_stdin else subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
        }
        if os.name != "nt":
            popen_kwargs["start_new_session"] = True

        proc = subprocess.Popen(exec_cmd, **popen_kwargs)
        timed_out = False
        try:
            stdin_bytes = prompt.encode("utf-8") if use_stdin else None
            out_bytes, err_bytes = proc.communicate(input=stdin_bytes, timeout=timeout)
            exit_code = proc.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            exit_code = None
            _kill_process_tree(proc)
            try:
                out_bytes, err_bytes = proc.communicate(timeout=5)
            except Exception:
                out_bytes, err_bytes = b"", b""

        seconds = round(time.monotonic() - t0, 1)
        stdout_text = (out_bytes or b"").decode("utf-8", errors="replace")
        stderr_text = (err_bytes or b"").decode("utf-8", errors="replace")

        stdout_json: Any = None
        try:
            stdout_json = json.loads(stdout_text)
        except (json.JSONDecodeError, TypeError, ValueError):
            stdout_json = None

        report_from = str(runner_cfg.get("report_from", "stdout"))
        if report_from.startswith("json:") and stdout_json is not None:
            jpath = report_from[len("json:") :]
            found, val = _lookup_dot_path(stdout_json, jpath)
            if found and isinstance(val, str):
                report_text = val
            else:
                report_text = stdout_text
        else:
            report_text = stdout_text

        fail_path = runner_cfg.get("fail_json_path")
        cli_fail_val: Any = None
        cli_failed = False
        if fail_path and stdout_json is not None:
            found_fail, fval = _lookup_dot_path(stdout_json, str(fail_path))
            if found_fail and fval is not None and fval != "" and fval != [] and fval != {} and fval is not False:
                cli_failed = True
                cli_fail_val = fval

        if timed_out:
            status = "timeout"
        elif cli_failed:
            status = f"cli_reported:{cli_fail_val}"
        elif exit_code != 0:
            status = "failed"
        else:
            status = "ok"

    after = snapshot(job_path)
    changes = diff(before, after)
    allowed_changes = list(_ALLOWED_CHANGES.get(task, []))
    all_changed = set(changes["added"]) | set(changes["removed"]) | set(changes["modified"])
    unexpected_changes = sorted(all_changed - set(allowed_changes))

    (out_abs / "stdout.txt").write_text(stdout_text, encoding="utf-8", newline="\n")
    (out_abs / "stderr.txt").write_text(stderr_text, encoding="utf-8", newline="\n")
    (out_abs / "report.md").write_text(report_text, encoding="utf-8", newline="\n")

    run_info: dict[str, Any] = {
        "task": task,
        "runner": runner_name,
        "cmd": recorded_cmd,
        "started": started,
        "seconds": seconds,
        "exit_code": exit_code,
        "status": status,
        "changes": changes,
        "allowed_changes": allowed_changes,
        "unexpected_changes": unexpected_changes,
    }
    (out_abs / "run.json").write_text(json.dumps(run_info, indent=2), encoding="utf-8", newline="\n")
    return run_info
