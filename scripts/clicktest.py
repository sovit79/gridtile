r"""Drive the real floating button and prove the one-button chain end to end.

    python scripts\clicktest.py [window_count]

Unlike flipcheck (which calls the engine directly) this test sends mouse
messages to the actual GridTileButton window, so it covers the whole path:
button -> UI thread -> worker queue -> engine -> Win32 moves. It also proves
the double click restores the whole chain.
"""

from __future__ import annotations

import ctypes
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from gridtile import winutil as w  # noqa: E402
from gridtile.config import config_dir, load_settings  # noqa: E402
from selfcheck import (TOLERANCE, TestHost, find_gridtile_windows,  # noqa: E402
                       on_planned, parse_count, rects)

user32 = ctypes.WinDLL("user32", use_last_error=True)
WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_LBUTTONUP = 0x200, 0x201, 0x202
WM_LBUTTONDBLCLK, WM_RBUTTONUP = 0x203, 0x205
MAF_ACTIVATE = 1

user32.SendMessageW.restype = ctypes.c_ssize_t


def lp(x: int, y: int) -> int:
    return (y << 16) | (x & 0xFFFF)


def click(hwnd: int) -> None:
    user32.SendMessageW(hwnd, WM_LBUTTONDOWN, 0, lp(20, 20))
    time.sleep(0.03)
    user32.SendMessageW(hwnd, WM_LBUTTONUP, MAF_ACTIVATE, lp(20, 20))


def double(hwnd: int) -> None:
    # Real-world sequence Windows delivers for a double click:
    # DOWN UP (first click fires) DOWN DBLCLK UP (swallowed tail).
    click(hwnd)
    time.sleep(0.05)
    user32.SendMessageW(hwnd, WM_LBUTTONDOWN, 0, lp(20, 20))
    time.sleep(0.02)
    user32.SendMessageW(hwnd, WM_LBUTTONDBLCLK, 0, lp(20, 20))
    time.sleep(0.02)
    user32.SendMessageW(hwnd, WM_LBUTTONUP, MAF_ACTIVATE, lp(20, 20))


def wait_jobs(seconds: float = 2.5) -> None:
    # The app runs tile jobs on a worker; give it a beat, then a settle.
    time.sleep(seconds)


def button_rect(hwnd: int) -> tuple[int, int, int, int]:
    from ctypes import wintypes
    r = wintypes.RECT()
    user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def main() -> int:
    count = max(2, parse_count(sys.argv[1:]))
    w.enable_dpi_awareness()
    settings = load_settings().normalized()
    settings.animate = False
    settings.show_preview = False

    own = find_gridtile_windows()
    buttons = own.get("GridTileButton", 0)
    print(f"resident GridTile windows: {own}")
    if not buttons:
        print("FAIL: no GridTileButton window; start `python -m gridtile` first")
        return 1

    from selfcheck import windows_of_class
    button_hwnd = windows_of_class("GridTileButton")[0]
    left, top, right, bottom = button_rect(button_hwnd)
    print(f"button hwnd={button_hwnd} rect=({left},{top},{right},{bottom}) "
          f"size={right-left}x{bottom-top}")
    monitors = w.list_monitors(refresh=True)
    primary = next((m for m in monitors if m.is_primary), monitors[0])
    ax, ay, aw, ah = primary.work_rect
    print(f"primary work area {(ax, ay, aw, ah)}")
    gap_from_minimise = (ax + aw) - right
    print(f"dock clearance from right edge: {gap_from_minimise}px "
          f"(caption controls reserve ~{int(144 * (right-left)/46)}px scaled)")

    print(f"\nstarting host with {count} windows...")
    host = TestHost(count)
    host.__enter__()
    failures: list[str] = []
    with host:
        ours = [hwnd for hwnd in host.handles if hwnd in rects()]
        if len(ours) != count:
            print(f"FAIL: only {len(ours)}/{count} windows visible")
            return 1
        original = rects()

        print("\nCLICK 1 (tile h)")
        click(button_hwnd)
        wait_jobs()
        a1 = rects()
        for hwnd in ours:
            if a1[hwnd] == original[hwnd]:
                failures.append(f"click1: hwnd {hwnd} did not move")
        snap1 = {hwnd: a1[hwnd] for hwnd in ours}
        shot("click1")

        print("\nCLICK 2 (flip v)")
        click(button_hwnd)
        wait_jobs()
        a2 = rects()
        if all(a2[h] == snap1[h] for h in ours):
            failures.append("click2: nothing moved (no flip)")
        shot("click2")

        print("\nCLICK 3 (flip back h)")
        click(button_hwnd)
        wait_jobs()
        a3 = rects()
        for hwnd in ours:
            got, want = a3[hwnd], snap1[hwnd]
            if any(abs(x - y) > TOLERANCE for x, y in zip(got, want)):
                failures.append(f"click3: {hwnd} at {got}, expected {want}")
        shot("click3")

        print("\nDOUBLE CLICK (chain undo)")
        double(button_hwnd)
        wait_jobs()
        a4 = rects()
        for hwnd in ours:
            got, want = a4[hwnd], original[hwnd]
            if any(abs(x - y) > TOLERANCE for x, y in zip(got, want)):
                failures.append(f"undo: {hwnd} at {got}, want {want}")
        shot("undo")

    print()
    if failures:
        for line in failures:
            print(f"FAIL: {line}")
        return 1
    print(f"PASS: {count} live windows driven through the real button: "
          f"tile -> flip -> flip back -> double-click restore")
    return 0


def planned(after, ours):
    return [after[h] for h in ours]


def shot(tag: str) -> None:
    try:
        from PIL import ImageGrab
        ImageGrab.grab(all_screens=True).save(
            os.path.join(config_dir(), f"click-{tag}.png"))
    except Exception as exc:
        print(f"  screenshot skipped: {exc!r}")


if __name__ == "__main__":
    sys.exit(main())
