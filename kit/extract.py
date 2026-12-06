"""Extract structured JSON answers from model report text."""
from __future__ import annotations

import json
import re
from typing import Any

_FENCE_RE = re.compile(r"```([a-zA-Z0-9_-]*)[ \t]*\r?\n?(.*?)```", re.DOTALL)


def last_json_block(text: str | None) -> Any:
    """Return parsed JSON from the last ```json block, or last ``` block if none."""
    if not isinstance(text, str) or not text:
        return None
    matches = list(_FENCE_RE.finditer(text))
    if not matches:
        return None
    json_blocks = [m.group(2) for m in matches if m.group(1).lower() == "json"]
    candidate = json_blocks[-1] if json_blocks else matches[-1].group(2)
    try:
        return json.loads(candidate.strip())
    except (json.JSONDecodeError, TypeError, ValueError):
        return None
