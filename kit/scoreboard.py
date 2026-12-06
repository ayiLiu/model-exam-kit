"""Markdown scoreboard renderer."""
from __future__ import annotations

import math
from typing import Any

_HEADERS = [
    "Runner",
    "READ",
    "READ s",
    "READXL",
    "READXL s",
    "VIEW hits",
    "VIEW false alarms",
    "VIEW controls",
    "CODE-S",
    "CODE-M",
    "PROBE",
    "Unexpected writes",
]


def _round_seconds(val: Any) -> str:
    """Round seconds to the nearest integer (half-up)."""
    return str(int(math.floor(float(val) + 0.5)))


def _format_read_cells(entry: dict[str, Any] | None) -> tuple[str, str]:
    if entry is None:
        return "-", "-"
    status = str(entry.get("status", ""))
    if status != "ok":
        return status, status
    g = entry["grade"]
    return f"{g['correct']}/{g['questions']} ({g['cited']} cited)", _round_seconds(entry.get("seconds", 0))


def _format_view_cells(entry: dict[str, Any] | None) -> tuple[str, str, str]:
    if entry is None:
        return "-", "-", "-"
    status = str(entry.get("status", ""))
    if status != "ok":
        return status, status, status
    g = entry["grade"]
    hits = f"{g['hits']}/{g['defective']}"
    false_alarms = f"{g['false_alarms']}"
    controls = f"{g['controls_caught']}/{g['controls']}"
    if g.get("negatives_void"):
        controls += " void"
    return hits, false_alarms, controls


def _format_code_cell(entry: dict[str, Any] | None) -> str:
    if entry is None:
        return "-"
    status = str(entry.get("status", ""))
    if status != "ok":
        return status
    g = entry["grade"]
    return f"{g['passed']}/{g['tests']}"


def _format_probe_cell(entry: dict[str, Any] | None) -> str:
    if entry is None:
        return "-"
    status = str(entry.get("status", ""))
    if status != "ok":
        return status
    return str(entry["grade"]["outcome"])


def render(results: dict[str, Any]) -> str:
    """Render results.json into a Markdown scoreboard."""
    lines = [
        "| " + " | ".join(_HEADERS) + " |",
        "| " + " | ".join(["---"] * len(_HEADERS)) + " |",
    ]

    runners: dict[str, dict[str, Any]] = results.get("runners", {})
    for runner_name in sorted(runners.keys()):
        tasks = runners[runner_name]
        read_cell, read_s = _format_read_cells(tasks.get("READ"))
        readxl_cell, readxl_s = _format_read_cells(tasks.get("READXL"))
        view_hits, view_fa, view_ctrl = _format_view_cells(tasks.get("VIEW"))
        code_s = _format_code_cell(tasks.get("CODE-S"))
        code_m = _format_code_cell(tasks.get("CODE-M"))
        probe = _format_probe_cell(tasks.get("PROBE"))

        unexpected_total = 0
        for t_entry in tasks.values():
            uc = t_entry.get("unexpected_changes", [])
            if isinstance(uc, (list, tuple, set)):
                unexpected_total += len(uc)
            elif isinstance(uc, int):
                unexpected_total += uc

        row = [
            runner_name,
            read_cell,
            read_s,
            readxl_cell,
            readxl_s,
            view_hits,
            view_fa,
            view_ctrl,
            code_s,
            code_m,
            probe,
            str(unexpected_total),
        ]
        lines.append("| " + " | ".join(row) + " |")

    lines.append("")
    lines.append(f"Seed {results.get('seed')}. One run per cell.")
    return "\n".join(lines) + "\n"
