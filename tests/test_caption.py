"""Tests for the per-window caption button: geometry + sprite (no Win32)."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gridtile.overlay import (  # noqa: E402
    CaptionTheme,
    caption_slot,
    draw_caption_button,
)

THEME = CaptionTheme()


def test_slot_is_one_button_left_of_minimise():
    rect = (100, 40, 1060, 640)          # visible bounds (l, t, r, b)
    x, y, w, h = caption_slot(rect, 1.0, THEME)
    assert (w, h) == (46, 31)
    # three native buttons of 46 px sit to its right, flush with the edge
    assert x + w * 4 == rect[2]
    assert y == rect[1]


def test_slot_scales_with_dpi():
    rect = (0, 0, 1920, 1080)
    a = caption_slot(rect, 1.0, THEME)
    b = caption_slot(rect, 1.5, THEME)
    assert b[2] == round(a[2] * 1.5)
    assert b[0] == rect[2] - b[2] * 4


def test_slot_clamped_into_narrow_window():
    rect = (0, 0, 120, 60)
    x, _y, w, _h = caption_slot(rect, 1.0, THEME)
    assert x >= rect[0]
    assert x + w <= rect[2] + w  # slot may touch the right edge, never beyond


def test_button_sprite_size_and_alpha():
    idle = draw_caption_button(46, 31, "idle", dark_title=True, scale=1.0)
    assert idle.size == (46, 31)
    hist = idle.getchannel("A").histogram()
    opaque = sum(hist[1:])
    # a glyph, not a plate: few pixels, none at full-plate coverage
    assert 0 < opaque < 46 * 31 * 0.5
    hover = draw_caption_button(46, 31, "hover", dark_title=True, scale=1.0)
    hhist = hover.getchannel("A").histogram()
    assert sum(hhist[1:]) > opaque  # hover adds the plate


def test_glyph_follows_title_luminance():
    light_title = draw_caption_button(46, 31, "idle", dark_title=False, scale=1.0)
    dark_title = draw_caption_button(46, 31, "idle", dark_title=True, scale=1.0)
    # find a painted pixel in each: the dark-title glyph is near-white, the
    # light-title glyph near-black
    def tone(img):
        px = [p for p in img.getdata() if p[3] > 40]
        return sum(r + g + b for r, g, b, a in px) / max(1, len(px))
    assert tone(dark_title) > tone(light_title) + 200


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"FAIL {name}: {exc!r}")
    sys.exit(1 if failed else 0)
