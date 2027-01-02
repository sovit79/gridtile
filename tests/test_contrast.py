"""Design-QA contrast guards for the overlay themes (no Win32)."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gridtile.overlay import ButtonTheme, PreviewTheme  # noqa: E402


def _lum(rgb):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    return (0.2126 * channel(rgb[0]) + 0.7152 * channel(rgb[1])
            + 0.0722 * channel(rgb[2]))


def _ratio(a, b):
    la, lb = _lum(a[:3]), _lum(b[:3])
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def test_preview_outline_clears_3_to_1_on_light_and_dark_desktops():
    theme = PreviewTheme()
    assert _ratio(theme.stroke, (255, 255, 255)) >= 3.0
    assert _ratio(theme.stroke, (32, 32, 32)) >= 3.0
    assert _ratio(theme.halo, (32, 32, 32)) >= 3.0


def test_badge_text_clears_4_5_to_1():
    theme = ButtonTheme()
    assert _ratio((255, 255, 255), theme.badge) >= 4.5


def test_toast_text_clears_4_5_to_1():
    theme = PreviewTheme()
    assert _ratio(theme.label, theme.label_bg) >= 4.5
