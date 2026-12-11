"""Tests for the window target filter and monitor scope."""

from __future__ import annotations

import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gridtile import engine  # noqa: E402
from gridtile.config import Settings  # noqa: E402


def win(name, hwnd=1):
    return types.SimpleNamespace(process_name=name, hwnd=hwnd)


def mon(index, name, left=0):
    return types.SimpleNamespace(index=index, name=name, left=left, top=0)


def test_block_list_wins():
    s = Settings(tile_allow=("chrome.exe", "msedge.exe"),
                 tile_block=("chrome.exe",)).normalized()
    assert engine.passes_filter(win("msedge.exe"), s)
    assert not engine.passes_filter(win("chrome.exe"), s)  # block > allow
    assert not engine.passes_filter(win("notepad.exe"), s)  # not allowed


def test_allow_empty_means_all():
    s = Settings().normalized()
    assert engine.passes_filter(win("anything.exe"), s)


def test_names_are_normalised():
    s = Settings(tile_allow="Chrome.EXE telegram",
                 tile_block=["Telegram.exe"]).normalized()
    assert s.tile_allow == ("chrome.exe", "telegram.exe")
    assert s.tile_block == ("telegram.exe",)


def test_monitor_scope_numbered_pick():
    fake = [mon(2, "\\\\.\\DISPLAY2"), mon(1, "\\\\.\\DISPLAY1", -900),
            mon(3, "\\\\.\\DISPLAY3", 1920)]
    real_l, real_f = engine.w.list_monitors, engine.w.foreground_monitor
    try:
        engine.w.list_monitors = lambda refresh=False: fake
        engine.w.foreground_monitor = lambda: fake[0]
        s = Settings(monitor_scope="2").normalized()
        assert s.monitor_scope == "2"
        picked = engine.monitor_areas(s)
        assert [m.name for m in picked] == ["\\\\.\\DISPLAY2"]
        s1 = Settings(monitor_scope=1).normalized()   # int also accepted  # type: ignore[arg-type]
        assert engine.monitor_areas(s1)[0].name == "\\\\.\\DISPLAY1"
        # unknown number falls back to the foreground screen
        s9 = Settings(monitor_scope="9").normalized()
        assert s9.monitor_scope == "9"
        assert engine.monitor_areas(s9)[0].name == "\\\\.\\DISPLAY2"
    finally:
        engine.w.list_monitors, engine.w.foreground_monitor = real_l, real_f


def test_monitor_scope_normalisation():
    assert Settings(monitor_scope="all").normalized().monitor_scope == "all"
    assert Settings(monitor_scope="banana").normalized().monitor_scope == "current"
    assert Settings(monitor_scope="17").normalized().monitor_scope == "current"
    from gridtile.config import scope_label
    assert scope_label("current") == "the focused screen"
    assert scope_label("all") == "all screens"
    assert scope_label("3") == "monitor #3"


def test_package_family_parsing():
    from gridtile import winutil as w
    path = ("C:\\Program Files\\WindowsApps"
            "\\Microsoft.Paint_11.2508.4.0_x64__8wekyb3d8bbwe"
            "\\PaintApp\\mspaint.exe")
    real = w.process_image_path
    try:
        w.process_image_path = lambda pid: path
        assert w.package_family(1) == "Microsoft.Paint_8wekyb3d8bbwe"
        w.process_image_path = lambda pid: (
            "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe")
        assert w.package_family(2) == ""
    finally:
        w.process_image_path = real
