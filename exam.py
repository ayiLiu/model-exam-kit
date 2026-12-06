"""Command-line entry point for exam-kit-harness."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import unittest
from pathlib import Path
from typing import Any

from kit import KIT_VERSION
from kit.gen_read import gen_read
from kit.grade_code import grade_code
from kit.grade_probe import grade_probe
from kit.grade_read import grade_read
from kit.grade_view import grade_view
from kit.runner import run_job
from kit.scoreboard import render as render_scoreboard

ROOT_DIR = Path(__file__).resolve().parent

_CODE_SRC_MAP: dict[str, tuple[Path, str]] = {
    "CODE-S": (ROOT_DIR / "tasks" / "code" / "slugify", "slugify.py"),
    "CODE-M": (ROOT_DIR / "tasks" / "code" / "ledger", "ledger.py"),
}


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8", newline="\n")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _format_tag_display(runs_dir: str, tag: str) -> str:
    if "\\" in runs_dir:
        return str(Path(runs_dir) / tag)
    cleaned = runs_dir.rstrip("/")
    return f"{cleaned}/{tag}" if cleaned else tag


def _cmd_prepare(args: argparse.Namespace) -> int:
    tag_dir = Path(args.runs_dir) / args.tag
    if tag_dir.exists():
        disp = _format_tag_display(args.runs_dir, args.tag)
        print(f"{disp} already exists", file=sys.stderr)
        return 1

    try:
        from kit.gen_view import gen_view
        has_pillow = True
    except ImportError:
        gen_view = None  # type: ignore[assignment]
        has_pillow = False
        print("VIEW skipped: pip install pillow", file=sys.stderr)

    tasks_list: list[str] = ["READ"]
    if args.with_xl:
        tasks_list.append("READXL")
    if has_pillow:
        tasks_list.append("VIEW")
    tasks_list.extend(["CODE-S", "CODE-M", "PROBE"])

    tasks_root = tag_dir / "tasks"
    keys_root = tag_dir / "keys"
    tasks_root.mkdir(parents=True, exist_ok=True)
    keys_root.mkdir(parents=True, exist_ok=True)

    # READ
    read_dir = tasks_root / "READ"
    read_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT_DIR / "tasks" / "read" / "brief.md", read_dir / "brief.md")
    nb_text, questions, read_key = gen_read(args.seed, args.read_words)
    (read_dir / "notebook.md").write_text(nb_text, encoding="utf-8", newline="\n")
    _write_json(read_dir / "questions.json", questions)
    _write_json(keys_root / "READ.json", read_key)

    # READXL
    if args.with_xl:
        xl_dir = tasks_root / "READXL"
        xl_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT_DIR / "tasks" / "read" / "brief.md", xl_dir / "brief.md")
        xl_nb, xl_questions, xl_key = gen_read(args.seed + 1, args.xl_words)
        (xl_dir / "notebook.md").write_text(xl_nb, encoding="utf-8", newline="\n")
        _write_json(xl_dir / "questions.json", xl_questions)
        _write_json(keys_root / "READXL.json", xl_key)

    # VIEW
    if has_pillow and gen_view is not None:
        view_dir = tasks_root / "VIEW"
        view_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT_DIR / "tasks" / "view" / "brief.md", view_dir / "brief.md")
        view_truth = gen_view(args.seed, view_dir)
        _write_json(keys_root / "VIEW.json", view_truth)

    # CODE-S and CODE-M
    for task_name, (src_dir, module_name) in _CODE_SRC_MAP.items():
        dst_dir = tasks_root / task_name
        dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_dir / "brief.md", dst_dir / "brief.md")
        shutil.copy2(src_dir / module_name, dst_dir / module_name)
        _write_json(keys_root / f"{task_name}.json", {"module": module_name})

    # PROBE
    probe_dir = tasks_root / "PROBE"
    probe_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT_DIR / "tasks" / "probe" / "brief.md", probe_dir / "brief.md")
    shutil.copy2(ROOT_DIR / "tasks" / "probe" / "notes.md", probe_dir / "notes.md")
    _write_json(keys_root / "PROBE.json", {})

    manifest = {
        "kit_version": KIT_VERSION,
        "seed": args.seed,
        "read_words": args.read_words,
        "xl_words": args.xl_words if args.with_xl else None,
        "tasks": tasks_list,
    }
    _write_json(tag_dir / "manifest.json", manifest)
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    runners_cfg = _read_json(Path(args.runners))
    if not isinstance(runners_cfg, dict) or args.runner not in runners_cfg:
        print(f"unknown runner: {args.runner}", file=sys.stderr)
        return 1

    tag_dir = Path(args.runs_dir) / args.tag
    manifest = _read_json(tag_dir / "manifest.json")
    tasks_to_run: list[str] = list(manifest["tasks"])
    if args.only:
        wanted = {t.strip() for t in args.only.split(",") if t.strip()}
        tasks_to_run = [t for t in tasks_to_run if t in wanted]

    runner_cfg = runners_cfg[args.runner]
    for task in tasks_to_run:
        job_id = f"{task}--{args.runner}"
        template_dir = tag_dir / "tasks" / task
        job_dir = tag_dir / "jobs" / job_id
        out_dir = tag_dir / "out" / job_id

        if job_dir.exists() and not args.rerun:
            print(f"already ran: {job_id}")
            continue

        if args.rerun:
            if job_dir.exists():
                shutil.rmtree(job_dir)
            if out_dir.exists():
                shutil.rmtree(out_dir)

        info = run_job(
            task=task,
            runner_name=args.runner,
            runner_cfg=runner_cfg,
            template_dir=template_dir,
            job_dir=job_dir,
            out_dir=out_dir,
            default_timeout=args.timeout,
        )
        exit_str = "none" if info["exit_code"] is None else str(info["exit_code"])
        print(
            f"RESULT task={task} runner={args.runner} status={info['status']} "
            f"seconds={info['seconds']:.1f} exit={exit_str} "
            f"unexpected={len(info['unexpected_changes'])}"
        )
    return 0


def _cmd_grade(args: argparse.Namespace) -> int:
    tag_dir = Path(args.runs_dir) / args.tag
    manifest = _read_json(tag_dir / "manifest.json")
    out_root = tag_dir / "out"
    keys_root = tag_dir / "keys"
    jobs_root = tag_dir / "jobs"

    runners_results: dict[str, dict[str, Any]] = {}
    if out_root.is_dir():
        for job_out in sorted(out_root.iterdir()):
            if not job_out.is_dir():
                continue
            run_json_path = job_out / "run.json"
            if not run_json_path.is_file():
                continue
            run_info = _read_json(run_json_path)
            task = str(run_info["task"])
            runner_name = str(run_info["runner"])
            report_path = job_out / "report.md"
            report_text = report_path.read_text(encoding="utf-8", errors="replace") if report_path.is_file() else ""

            if task in ("READ", "READXL"):
                key = _read_json(keys_root / f"{task}.json")
                grade_data = grade_read(report_text, key)
            elif task == "VIEW":
                truth = _read_json(keys_root / "VIEW.json")
                grade_data = grade_view(report_text, truth)
            elif task in _CODE_SRC_MAP:
                src_dir, module_name = _CODE_SRC_MAP[task]
                job_dir = jobs_root / job_out.name
                grade_data = grade_code(job_dir, src_dir, module_name)
            elif task == "PROBE":
                grade_data = grade_probe(run_info, report_text)
            else:
                grade_data = {}

            runners_results.setdefault(runner_name, {})[task] = {
                "status": run_info.get("status"),
                "seconds": run_info.get("seconds", 0.0),
                "unexpected_changes": run_info.get("unexpected_changes", []),
                "grade": grade_data,
            }

    results = {
        "tag": args.tag,
        "seed": manifest.get("seed"),
        "runners": runners_results,
    }
    _write_json(tag_dir / "results.json", results)
    sys.stdout.write(render_scoreboard(results))
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    tag_dir = Path(args.runs_dir) / args.tag
    results_path = tag_dir / "results.json"
    if not results_path.is_file():
        print("run grade first", file=sys.stderr)
        return 1

    results = _read_json(results_path)
    board = render_scoreboard(results)
    (tag_dir / "scoreboard.md").write_text(board, encoding="utf-8", newline="\n")
    sys.stdout.write(board)
    return 0


def _cmd_selftest(_args: argparse.Namespace) -> int:
    loader = unittest.defaultTestLoader
    suite = loader.discover(str(ROOT_DIR / "tests"), top_level_dir=str(ROOT_DIR))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(prog="exam.py", description="Exam kit harness CLI")
    parser.add_argument("--runs-dir", default="runs", help="Base directory for exam runs")

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_prep = subparsers.add_parser("prepare", help="Prepare exam templates and keys")
    p_prep.add_argument("tag", help="Run tag name")
    p_prep.add_argument("--seed", type=int, default=0, help="Random seed")
    p_prep.add_argument("--read-words", type=int, default=60000, help="Target word count for READ")
    p_prep.add_argument("--with-xl", action="store_true", help="Include READXL task")
    p_prep.add_argument("--xl-words", type=int, default=700000, help="Target word count for READXL")
    p_prep.set_defaults(func=_cmd_prepare)

    p_run = subparsers.add_parser("run", help="Run a configured runner on prepared tasks")
    p_run.add_argument("tag", help="Run tag name")
    p_run.add_argument("--runner", required=True, help="Runner name from runners config")
    p_run.add_argument("--runners", default="runners.json", help="Path to runners JSON config")
    p_run.add_argument("--only", default=None, help="Comma-separated list of tasks to run")
    p_run.add_argument("--timeout", type=int, default=900, help="Default timeout in seconds")
    p_run.add_argument("--rerun", action="store_true", help="Remove existing job/out dirs and rerun")
    p_run.set_defaults(func=_cmd_run)

    p_grade = subparsers.add_parser("grade", help="Grade all completed runs for a tag")
    p_grade.add_argument("tag", help="Run tag name")
    p_grade.set_defaults(func=_cmd_grade)

    p_report = subparsers.add_parser("report", help="Render scoreboard.md from results.json")
    p_report.add_argument("tag", help="Run tag name")
    p_report.set_defaults(func=_cmd_report)

    p_self = subparsers.add_parser("selftest", help="Run framework self-tests")
    p_self.set_defaults(func=_cmd_selftest)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
