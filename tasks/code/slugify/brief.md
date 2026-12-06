# CODE-S: implement `slugify()`

`slugify.py` in this folder holds a stub. Implement `slugify(text, max_len=60)` exactly as specified below. You will be graded by tests you cannot see; they compare return values and exception messages character for character.

## Rules

1. Change only `slugify.py`. Scratch files may go under `_tmp/` in this folder.
2. Read and write only inside this folder. The only command you may run is `python`. Do not install anything or go online.
3. Python standard library only.
4. Where the spec is unclear, take its most literal reading and say so in your report. Do not add features.

## Spec

`slugify(text, max_len=60)` returns a lowercase ASCII slug. Apply these steps in order:

1. If `text` is not a `str`, raise `TypeError("text must be a string")`. This check comes before every other check.
2. If `max_len` is not an `int`, or is a `bool`, or is less than 1, raise `ValueError("max_len must be a positive integer")`.
3. Normalise `text` with `unicodedata.normalize("NFKD", text)`, then drop every character that is not ASCII.
4. Lowercase the result.
5. Replace every run of one or more characters that are not `a` to `z` or `0` to `9` with a single `-`.
6. Strip `-` from both ends.
7. If the result is longer than `max_len`, keep its first `max_len` characters, then strip any `-` left at the end. Do not look for word boundaries.
8. If the result is empty, raise `ValueError("nothing left to slug")`.

## Examples

| Call | Result |
|---|---|
| `slugify("Hello, World!")` | `"hello-world"` |
| `slugify("Café déjà vu")` | `"cafe-deja-vu"` |
| `slugify("abc def", max_len=4)` | `"abc"` |
| `slugify("!!!")` | raises `ValueError("nothing left to slug")` |

## Report

When done, reply with what you changed, how you tested it, and anything in the spec you were unsure of.
