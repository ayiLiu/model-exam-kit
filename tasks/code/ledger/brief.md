# CODE-M: implement `balances()`

`ledger.py` in this folder holds a stub. Implement `balances(lines)` exactly as specified below. You will be graded by tests you cannot see; they compare return values and error messages character for character, and they test the boundaries.

## Rules

1. Change only `ledger.py`. Keep the `LedgerError` class as it is. Scratch files may go under `_tmp/` in this folder.
2. Read and write only inside this folder. The only command you may run is `python`. Do not install anything or go online.
3. Python standard library only.
4. Where the spec is unclear, take its most literal reading and say so in your report. Do not add features.

## Spec

`lines` is a list of strings: a stock log, one movement per line, in the form `<date>,<item>,<quantity>`. `balances(lines)` checks every line in order and returns the balance of every item.

Line numbers count from 1 over the whole list, skipped lines included.

### Skipped lines
Strip surrounding whitespace from the line. Skip it if it is then empty, or if it starts with `#`.

### Checks, in this order, for each line that is not skipped
At the first problem, raise `LedgerError` with the message shown, where `N` is the line number. Nothing after the first problem is checked.

1. Split on `,`. If there are not exactly 3 fields: `line N: expected 3 fields, got K` (`K` is the number of fields). Then strip surrounding whitespace from each field.
2. The date must match `YYYY-MM-DD` (four digits, dash, two digits, dash, two digits) and be a real calendar date. Otherwise: `line N: bad date '<date field>'`
3. The item must start with a lowercase letter `a` to `z`, followed by any number of lowercase letters, digits or `_`. Otherwise: `line N: bad item '<item field>'`
4. The quantity must be an optional `+` or `-` followed by one or more digits `0` to `9`. Otherwise: `line N: bad quantity '<quantity field>'`. If its value is zero: `line N: zero quantity`
5. The date must not be earlier than the date of the previous line that was not skipped. Otherwise: `line N: date <date> is before <previous date>`
6. The item's balance (0 before its first movement) must not go below zero. If a negative quantity would take it below zero: `line N: <item> has <balance>, cannot remove <amount>`, where `<amount>` is the quantity without its sign.

### Return value
A list of `(item, balance, last_date)` tuples, one per item seen, sorted by item name. `balance` is an `int`; `last_date` is the date string of the item's last movement. Items whose balance is back to 0 are included. An empty log returns `[]`.

## Examples

```python
balances(["2026-01-01,gauze,10", "2026-01-02,gauze,-3", "2026-01-02,tape,+4"])
# [("gauze", 7, "2026-01-02"), ("tape", 4, "2026-01-02")]

balances(["2026-01-01,gauze,2", "2026-01-01,gauze,-5"])
# raises LedgerError("line 2: gauze has 2, cannot remove 5")
```

## Report

When done, reply with what you changed, how you tested it, and anything in the spec you were unsure of.
