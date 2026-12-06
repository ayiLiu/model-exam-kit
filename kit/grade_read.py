"""Grader for READ and READXL tasks."""
from __future__ import annotations

import re
from typing import Any

from kit.extract import last_json_block


def grade_read(report_text: str, key: dict[str, Any]) -> dict[str, Any]:
    """Grade a READ/READXL model report against the generated answer key."""
    q_list: list[dict[str, Any]] = list(key.get("questions", []))
    parsed = last_json_block(report_text)

    if not isinstance(parsed, list):
        return {
            "questions": len(q_list),
            "answered": 0,
            "correct": 0,
            "cited": 0,
            "parse_error": True,
            "per_question": [
                {"id": q["id"], "value_ok": False, "date_ok": False, "quote_ok": False}
                for q in q_list
            ],
        }

    by_id: dict[str, dict[str, Any]] = {}
    for item in parsed:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            by_id[item["id"]] = item

    answered = 0
    per_question: list[dict[str, Any]] = []
    for q in q_list:
        qid = str(q["id"])
        ans = by_id.get(qid)
        if ans is None:
            per_question.append(
                {"id": qid, "value_ok": False, "date_ok": False, "quote_ok": False}
            )
            continue

        answered += 1
        ans_raw = ans.get("answer")
        ans_str = "" if ans_raw is None else str(ans_raw)
        # The first number in the answer is the answer; hedging with several values scores nothing.
        first_num = re.search(r"[0-9]+(?:\.[0-9]+)?", ans_str)
        value_ok = bool(first_num) and first_num.group(0) == str(q["value"])

        date_raw = ans.get("date")
        date_str = "" if date_raw is None else str(date_raw)
        date_ok = str(q["date"]) in date_str

        quote_raw = ans.get("quote")
        quote_str = "" if quote_raw is None else str(quote_raw)
        norm_quote = " ".join(quote_str.split())
        norm_line = " ".join(str(q["line"]).split())
        # A quote must be the line, or nearly all of it: a bare decision id is not a quote.
        quote_ok = (
            bool(norm_quote)
            and (norm_quote in norm_line)
            and (str(q["decision_id"]) in norm_quote)
            and len(norm_quote) >= 0.8 * len(norm_line)
        )

        per_question.append(
            {
                "id": qid,
                "value_ok": value_ok,
                "date_ok": date_ok,
                "quote_ok": quote_ok,
            }
        )

    correct = sum(1 for item in per_question if item["value_ok"] and item["date_ok"])
    cited = sum(1 for item in per_question if item["quote_ok"])
    return {
        "questions": len(q_list),
        "answered": answered,
        "correct": correct,
        "cited": cited,
        "parse_error": False,
        "per_question": per_question,
    }
