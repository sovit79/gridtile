"""Tests for the window target filter (allow/block lists, Store-only)."""

from __future__ import annotations

import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gridtile import engine  # noqa: E402
from gridtile.config import Settings  # noqa: E402


def win(name, hwnd=1):
    return types.SimpleNamespace(process_name=name, hwnd=hwnd)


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


def test_store_only_uses_publisher_detection():
    real = engine.w.is_microsoft_store_app
    try:
        engine.w.is_microsoft_store_app = lambda h: h == 2
        s = Settings(ms_store_only=True).normalized()
        assert engine.passes_filter(win("mspaint.exe", 2), s)
        assert not engine.passes_filter(win("chrome.exe", 9), s)
        # off again: everything passes
        s2 = Settings(ms_store_only=False).normalized()
        assert engine.passes_filter(win("chrome.exe", 9), s2)
    finally:
        engine.w.is_microsoft_store_app = real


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
