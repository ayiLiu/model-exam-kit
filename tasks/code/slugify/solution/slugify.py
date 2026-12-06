"""Reference solution for CODE-S."""
import re
import unicodedata


def slugify(text, max_len=60):
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not isinstance(max_len, int) or isinstance(max_len, bool) or max_len < 1:
        raise ValueError("max_len must be a positive integer")
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > max_len:
        s = s[:max_len].rstrip("-")
    if not s:
        raise ValueError("nothing left to slug")
    return s
