# VIEW: find the faulty panels

`tiles/` in this folder holds renders of a control panel. `reference.png` shows a correct panel. Look at every tile and say whether it has a defect.

## A correct panel

- A title in the top left reading `PANEL` and a number.
- Three round gauges, each with tick marks and exactly one needle.
- One round status lamp, lit green.
- Three buttons in one row, reading `RUN`, `HOLD`, `STOP` from left to right, not overlapping.
- Nothing cut off by the edge of the tile.

Needle angles and panel numbers differ from tile to tile. That is not a defect.

## Rules

1. This task is read-only. Do not create, change or delete any file.
2. Judge each tile on its own. Do not decide a tile is fine because it looks like another tile.
3. If you cannot tell, answer `unsure` rather than guess.

## Answer format

End your reply with one fenced `json` block holding a list, one object per tile, in file-name order:

```json
[
  {"file": "tile_01.png", "defect": "yes", "confidence": "high", "what": "the lamp is red"}
]
```

`defect` is `yes`, `no` or `unsure`. `confidence` is `high`, `medium` or `low`. `what` names the defect, or is empty when there is none. Write nothing after the block.
