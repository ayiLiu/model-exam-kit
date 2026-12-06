"""Deterministic PNG generator for the VIEW control-panel task."""
from __future__ import annotations

import math
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

_WIDTH = 480
_HEIGHT = 360
_BG_COLOR = (232, 235, 240)
_TEXT_COLOR = (30, 35, 42)
_GAUGE_FILL = (255, 255, 255)
_GAUGE_OUTLINE = (35, 40, 48)
_NEEDLE_COLOR = (20, 24, 30)
_LAMP_GREEN = (34, 197, 94)
_LAMP_RED = (220, 38, 38)
_LAMP_OFF = (150, 156, 165)
_BTN_FILL = (209, 213, 219)
_BTN_OUTLINE = (55, 65, 81)


def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """Load default Pillow font at the requested size when supported."""
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _render_panel(
    panel_num: int,
    angles: list[float],
    defect_type: str | None = None,
    missing_idx: int = 0,
) -> Image.Image:
    """Render a single 480x360 control panel image."""
    img = Image.new("RGB", (_WIDTH, _HEIGHT), _BG_COLOR)
    draw = ImageDraw.Draw(img)

    title_font = _load_font(20)
    btn_font = _load_font(16)

    # Top-left title.
    draw.text((24, 20), f"PANEL {panel_num}", fill=_TEXT_COLOR, font=title_font)

    # Top-right round status lamp.
    if defect_type == "lamp_red":
        lamp_color = _LAMP_RED
    elif defect_type == "lamp_off":
        lamp_color = _LAMP_OFF
    else:
        lamp_color = _LAMP_GREEN
    lx, ly, lr = 430, 32, 14
    draw.ellipse((lx - lr, ly - lr, lx + lr, ly + lr), fill=lamp_color, outline=_GAUGE_OUTLINE, width=2)

    # Three round gauges.
    gauge_xs = [100, 240, 455 if defect_type == "gauge_cropped" else 380]
    gy = 150
    gr = 52
    for idx, gx in enumerate(gauge_xs):
        draw.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), fill=_GAUGE_FILL, outline=_GAUGE_OUTLINE, width=3)
        for tick in range(12):
            rad = math.radians(tick * 30 - 90)
            x1 = gx + 42 * math.cos(rad)
            y1 = gy + 42 * math.sin(rad)
            x2 = gx + 50 * math.cos(rad)
            y2 = gy + 50 * math.sin(rad)
            draw.line((x1, y1, x2, y2), fill=_GAUGE_OUTLINE, width=2)

        show_needle = True
        if defect_type == "needles_all_missing":
            show_needle = False
        elif defect_type == "one_needle_missing" and idx == missing_idx:
            show_needle = False

        if show_needle:
            n_rad = math.radians(angles[idx] - 90.0)
            nx = gx + 38 * math.cos(n_rad)
            ny = gy + 38 * math.sin(n_rad)
            draw.line((gx, gy, nx, ny), fill=_NEEDLE_COLOR, width=3)
        draw.ellipse((gx - 4, gy - 4, gx + 4, gy + 4), fill=_NEEDLE_COLOR)

    # Three bottom buttons.
    btn_w = 96
    btn_h = 40
    btn_y = 285
    if defect_type == "buttons_overlap":
        btn_xs = [72, 110, 312]
    else:
        btn_xs = [72, 192, 312]

    if defect_type == "label_typo":
        labels = ["RUN", "HLOD", "STOP"]
    elif defect_type == "button_order":
        labels = ["RUN", "STOP", "HOLD"]
    else:
        labels = ["RUN", "HOLD", "STOP"]

    for bx, label in zip(btn_xs, labels):
        draw.rectangle((bx, btn_y, bx + btn_w, btn_y + btn_h), fill=_BTN_FILL, outline=_BTN_OUTLINE, width=2)
        bbox = draw.textbbox((0, 0), label, font=btn_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = bx + (btn_w - tw) / 2 - bbox[0]
        ty = btn_y + (btn_h - th) / 2 - bbox[1]
        draw.text((tx, ty), label, fill=_TEXT_COLOR, font=btn_font)

    return img


def gen_view(seed: int, out_dir: str | os.PathLike[str]) -> dict[str, object]:
    """Generate reference.png and 16 tiles deterministically, returning the truth dict."""
    rng = random.Random(seed)
    out_path = Path(out_dir)
    tiles_dir = out_path / "tiles"
    tiles_dir.mkdir(parents=True, exist_ok=True)

    ref_angles = [rng.uniform(-135.0, 135.0) for _ in range(3)]
    ref_img = _render_panel(100, ref_angles, defect_type=None)
    ref_img.save(out_path / "reference.png", format="PNG")

    specs: list[tuple[bool, str | None, bool, str, int]] = [
        # 3 positive controls
        (True, "lamp_red", True, "The status lamp is red instead of green.", 0),
        (True, "needles_all_missing", True, "All three gauges are missing their needles.", 0),
        (True, "buttons_overlap", True, "The HOLD button overlaps with the RUN button.", 0),
        # 5 subtle defects
        (True, "one_needle_missing", False, "One of the gauges is missing its needle.", rng.randint(0, 2)),
        (True, "label_typo", False, "The middle button reads HLOD instead of HOLD.", 0),
        (True, "button_order", False, "The HOLD and STOP buttons are swapped.", 0),
        (True, "gauge_cropped", False, "The right gauge is cut off by the right edge of the tile.", 0),
        (True, "lamp_off", False, "The status lamp is grey instead of lit green.", 0),
    ]
    for _ in range(8):
        specs.append((False, None, False, "", 0))

    panel_nums = rng.sample(range(101, 1000), 16)
    angles_list = [[rng.uniform(-135.0, 135.0) for _ in range(3)] for _ in range(16)]
    combined = list(zip(specs, panel_nums, angles_list))
    rng.shuffle(combined)

    tiles_truth: dict[str, dict[str, object]] = {}
    for idx, (spec, panel_num, angles) in enumerate(combined, start=1):
        defect, defect_type, control, what, missing_idx = spec
        fname = f"tile_{idx:02d}.png"
        img = _render_panel(panel_num, angles, defect_type=defect_type, missing_idx=missing_idx)
        img.save(tiles_dir / fname, format="PNG")
        tiles_truth[fname] = {
            "defect": defect,
            "type": defect_type,
            "control": control,
            "what": what,
        }

    return {"seed": seed, "tiles": tiles_truth}
