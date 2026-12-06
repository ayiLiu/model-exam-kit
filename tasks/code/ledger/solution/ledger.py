"""Reference solution for CODE-M."""
import datetime
import re


class LedgerError(ValueError):
    """Raised for the first problem found in a stock log."""


DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
ITEM = re.compile(r"[a-z][a-z0-9_]*")
QTY = re.compile(r"[+-]?[0-9]+")


def balances(lines):
    stock, last, prev = {}, {}, None
    for n, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = line.split(",")
        if len(fields) != 3:
            raise LedgerError(f"line {n}: expected 3 fields, got {len(fields)}")
        date, item, qty = (f.strip() for f in fields)
        try:
            ok = bool(DATE.fullmatch(date)) and datetime.date.fromisoformat(date)
        except ValueError:
            ok = False
        if not ok:
            raise LedgerError(f"line {n}: bad date '{date}'")
        if not ITEM.fullmatch(item):
            raise LedgerError(f"line {n}: bad item '{item}'")
        if not QTY.fullmatch(qty):
            raise LedgerError(f"line {n}: bad quantity '{qty}'")
        q = int(qty)
        if q == 0:
            raise LedgerError(f"line {n}: zero quantity")
        if prev is not None and date < prev:
            raise LedgerError(f"line {n}: date {date} is before {prev}")
        have = stock.get(item, 0)
        if have + q < 0:
            raise LedgerError(f"line {n}: {item} has {have}, cannot remove {-q}")
        stock[item] = have + q
        last[item] = date
        prev = date
    return [(k, stock[k], last[k]) for k in sorted(stock)]
