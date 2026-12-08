"""Regression tests for engine, hotkeys, Win32 helpers, assets, and site."""

from __future__ import annotations

import inspect
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PIL import Image  # noqa: E402

from gridtile import engine, hotkeys, winapi, winutil  # noqa: E402
from gridtile.config import Settings  # noqa: E402


def test_clamp_to_monitor_does_not_teleport_left_window():
    real_min_track = engine.w.min_track
    try:
        engine.w.min_track = lambda _hwnd: (500, 400)
        area = (0, 0, 1920, 1040)
        settings = Settings()
        # Left cell narrower than min_w, but x + min_w (500) <= 1920 -> x stays 0
        got = engine._clamp_to_monitor(1, (0, 0, 400, 500), area, settings)
        assert got == (0, 0, 400, 500), got
        # Rightmost cell would overflow right edge (1520 + 500 = 2020 > 1920)
        got_r = engine._clamp_to_monitor(1, (1520, 0, 400, 500), area, settings)
        assert got_r == (1420, 0, 400, 500), got_r
        # Bottom cell would overflow bottom edge (740 + 400 = 1140 > 1040)
        got_b = engine._clamp_to_monitor(1, (0, 740, 600, 300), area, settings)
        assert got_b == (0, 640, 600, 300), got_b
    finally:
        engine.w.min_track = real_min_track


def test_minimized_window_not_duplicated_across_monitors():
    m1 = types.SimpleNamespace(
        index=1, is_primary=True, contains=lambda x, y: 0 <= x < 1920,
    )
    m2 = types.SimpleNamespace(
        index=2, is_primary=False, contains=lambda x, y: 1920 <= x < 3840,
    )
    min_win = types.SimpleNamespace(
        hwnd=10, process_name="notepad.exe", minimized=True, center=(-32000, -32000),
    )
    real_list = engine.w.list_windows
    real_fg = engine.w.get_foreground_window
    real_for = engine.w.monitor_for_window
    try:
        engine.w.list_windows = lambda **_kw: [min_win]
        engine.w.get_foreground_window = lambda: 99
        engine.w.monitor_for_window = lambda _h: m2  # foreground on secondary
        settings = Settings(monitor_scope="all", include_minimized=True)
        w1 = engine.windows_for_monitor(m1, settings)
        w2 = engine.windows_for_monitor(m2, settings)
        assert w1 == [], w1
        assert w2 == [min_win], w2
    finally:
        engine.w.list_windows = real_list
        engine.w.get_foreground_window = real_fg
        engine.w.monitor_for_window = real_for


def test_parse_spec_supports_minus_key_and_hyphen_separator():
    mods, vk = hotkeys.parse_spec("ctrl+alt+-")
    assert mods & hotkeys.MOD_CONTROL
    assert mods & hotkeys.MOD_ALT
    assert vk == 0xBD
    mods2, vk2 = hotkeys.parse_spec("win-ctrl-g")
    assert mods2 & hotkeys.MOD_WIN
    assert mods2 & hotkeys.MOD_CONTROL
    assert vk2 == ord("G")


def test_premultiply_bgra_scales_rgb_by_alpha():
    img = Image.new("RGBA", (1, 1), (255, 128, 64, 128))
    raw = winapi.premultiply_bgra(img)
    assert len(raw) == 4
    b, g, r, a = raw[0], raw[1], raw[2], raw[3]
    assert a == 128
    assert 126 <= r <= 130, r
    assert 62 <= g <= 66, g
    assert 30 <= b <= 34, b


def test_register_class_enables_double_clicks_by_default():
    sig = inspect.signature(winapi.register_class)
    assert sig.parameters["style"].default == winapi.CS_DBLCLKS


def test_match_monitor_index_resolves_canonical_index():
    m1 = winutil.MonitorInfo(1, 0, 0, 1920, 1080, 0, 0, 1920, 1040, True, r"\\.\DISPLAY1")
    m2 = winutil.MonitorInfo(2, 1920, 0, 3840, 1080, 1920, 0, 3840, 1040, False, r"\\.\DISPLAY2")
    raw = winutil.MonitorInfo(0, 1920, 0, 3840, 1080, 1920, 0, 3840, 1040, False, r"\\.\DISPLAY2")
    real_list = winutil.list_monitors
    try:
        winutil.list_monitors = lambda **_kw: [m1, m2]
        resolved = winutil._match_monitor_index(raw)
        assert resolved.index == 2, resolved
    finally:
        winutil.list_monitors = real_list


def test_wide_store_logo_dimensions():
    path = os.path.join(ROOT, "assets", "gridtile-310x150.png")
    assert os.path.exists(path), "missing gridtile-310x150.png"
    with Image.open(path) as img:
        assert img.size == (310, 150), img.size


def test_site_i18n_links_and_seo_tags():
    site = os.path.join(ROOT, "site")
    for code in ("ko", "ja", "zh", "de", "fr", "es"):
        html = open(os.path.join(site, f"index.{code}.html"), encoding="utf-8").read()
        assert f'<link rel="canonical" href="https://gridtile.xyz/index.{code}.html">' in html, code
        assert '<link rel="alternate" hreflang="ko" href="https://gridtile.xyz/index.ko.html">' in html, code
        assert '<a href="/">English</a>' in html, code
        assert "get-it-from-ms.svg" in html, code
    en_html = open(os.path.join(site, "index.html"), encoding="utf-8").read()
    assert '<link rel="alternate" hreflang="ko" href="https://gridtile.xyz/index.ko.html">' in en_html
    assert '<div class="wrap"><nav class="lang-switch"' not in en_html
