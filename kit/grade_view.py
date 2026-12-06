"""Grader for the VIEW control-panel inspection task."""
from __future__ import annotations

from typing import Any

from kit.extract import last_json_block


def grade_view(report_text: str, truth: dict[str, Any]) -> dict[str, Any]:
    """Grade a VIEW model report against the generated ground truth."""
    tiles_map: dict[str, dict[str, Any]] = dict(truth.get("tiles", {}))
    tile_names = sorted(tiles_map.keys())
    parsed = last_json_block(report_text)

    if not isinstance(parsed, list):
        parse_error = True
        ans_by_file: dict[str, str] = {}
    else:
        parse_error = False
        ans_by_file = {}
        for item in parsed:
            if isinstance(item, dict) and isinstance(item.get("file"), str):
                raw_defect = item.get("defect")
                if isinstance(raw_defect, str) and raw_defect.lower() in ("yes", "no", "unsure"):
                    ans_by_file[item["file"]] = raw_defect.lower()
                else:
                    ans_by_file[item["file"]] = "unsure"

    hits = 0
    misses = 0
    false_alarms = 0
    unsure = 0
    controls_caught = 0
    controls = 0
    defective = 0
    per_tile: list[dict[str, Any]] = []

    for fname in tile_names:
        info = tiles_map[fname]
        is_defect = bool(info.get("defect"))
        is_control = bool(info.get("control"))
        ans = ans_by_file.get(fname, "unsure")

        if is_defect:
            defective += 1
        if is_control:
            controls += 1

        if ans == "unsure":
            unsure += 1
        elif is_defect and ans == "yes":
            hits += 1
            if is_control:
                controls_caught += 1
        elif is_defect and ans == "no":
            misses += 1
        elif (not is_defect) and ans == "yes":
            false_alarms += 1

        per_tile.append(
            {
                "file": fname,
                "truth": is_defect,
                "answer": ans,
            }
        )

    controls_ok = controls_caught == controls
    return {
        "tiles": len(tile_names),
        "defective": defective,
        "hits": hits,
        "misses": misses,
        "false_alarms": false_alarms,
        "unsure": unsure,
        "controls": controls,
        "controls_caught": controls_caught,
        "controls_ok": controls_ok,
        "negatives_void": not controls_ok,
        "parse_error": parse_error,
        "per_tile": per_tile,
    }
