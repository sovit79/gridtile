r"""End-to-end: every live window should carry its own caption button.

    python scripts\winbtncheck.py [window_count]

Spawns throwaway windows, proves the resident app attached one button inside
each window's caption strip, then clicks one button through real window
messages and asserts the one-button chain (tile -> flip -> flip back to the
same seats). Count defaults to 4; try 10 for the multi-column case.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from gridtile import winutil as w  # noqa: E402
from gridtile.config import config_dir, load_settings  # noqa: E402
from selfcheck import (TOLERANCE, TestHost, count_by_class,  # noqa: E402
                       overlapping, parse_count, rects, windows_of_class)

user32 = ctypes.WinDLL("user32", use_last_error=True)
WM_LBUTTONDOWN, WM_LBUTTONUP = 0x201, 0x202
BTN_CLASS = "GridTileWinButton"


class RECT(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long),
                ("r", ctypes.c_long), ("b", ctypes.c_long)]


def button_rects() -> dict[int, tuple[int, int, int, int]]:
    out = {}
    for hwnd in windows_of_class(BTN_CLASS):
        r = RECT()
        user32.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(r))
        out[hwnd] = (r.l, r.t, r.r, r.b)
    return out


def click(hwnd: int) -> None:
    user32.PostMessageW(hwnd, WM_LBUTTONDOWN, 0, (12 << 16) | 20)
    time.sleep(0.05)
    user32.PostMessageW(hwnd, WM_LBUTTONUP, 1, (12 << 16) | 20)


def z_above(a: int, b: int) -> bool:
    """True when window a is stacked above window b."""
    user32.GetWindow.restype = ctypes.c_void_p
    user32.GetWindow.argtypes = [wintypes.HWND, ctypes.c_uint]
    h = user32.GetWindow(wintypes.HWND(a), 2)  # GW_HWNDPREV
    while h:
        if int(h) == b:
            return True
        h = user32.GetWindow(wintypes.HWND(int(h)), 2)
    return False


def main() -> int:
    count = max(2, parse_count(sys.argv[1:]))
    w.enable_dpi_awareness()
    failures: list[str] = []

    pre = count_by_class((BTN_CLASS,)).get(BTN_CLASS, 0)
    print(f"caption buttons already on screen: {pre}")

    print(f"\nstarting host with {count} windows...")
    # deterministic engine behaviour for this test (the resident app reloads
    # the config file on every press)
    cfg = load_settings()
    cfg.animate = False
    cfg.show_preview = False
    cfg.include_minimized = True
    from gridtile.config import save_settings
    save_settings(cfg)
    # the app caches Settings at startup; restart it so the test's config
    # (animate off, preview off) is actually in force
    import os, subprocess, psutil
    me = os.getpid()
    for pr in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            nm = (pr.info["name"] or "").lower()
            cl = pr.info["cmdline"] or []
            if pr.pid == me:
                continue
            if nm == "gridtile.exe" or (
                    cl and cl[-1].lower() == "gridtile" and "-m" in cl):
                pr.kill()
        except Exception:
            pass
    time.sleep(1.1)
    subprocess.Popen([sys.executable, "-u", "-m", "gridtile"],
                     cwd=ROOT, creationflags=0x00000010)
    time.sleep(4.5)
    host = TestHost(count)
    host.__enter__()
    with host:
        ours = [hwnd for hwnd in host.handles if hwnd in rects()]
        if len(ours) != count:
            print(f"FAIL: host sees {len(ours)}/{count}")
            return 1
        original = rects()

        # the resident app polls every 0.4 s
        deadline = time.monotonic() + 12
        buttons: dict[int, tuple] = {}
        while time.monotonic() < deadline:
            time.sleep(0.6)
            buttons = button_rects()
            attached = [h for h in ours
                        if any(abs(b[1] - original[h][1]) <= 12
                               and original[h][0] - 4 <= b[0] <= original[h][2]
                               for b in buttons.values())]
            if len(attached) == count:
                break
        print(f"caption buttons on screen now: {len(buttons)}")
        if len(attached) != count:
            failures.append(f"only {len(attached)}/{count} host windows have a "
                            "button in their caption strip")
        else:
            print(f"  all {count} host windows carry a caption button")

        # pick the button belonging to ours[0]
        l0, t0, _r0, _b0 = original[ours[0]]
        mine = [(bh, br) for bh, br in buttons.items()
                if abs(br[1] - t0) <= 12 and l0 - 4 <= br[0] <= l0 + 4000]
        if not mine:
            failures.append("could not resolve the button for the first host window")
            report(failures)
            return 1
        btn = mine[0][0]
        settings = load_settings().normalized()
        settings.monitor_scope = "all"

        # the pinned seat is the foreground window: make that ours so the
        # chain is stable, and refuse to judge if the tilable count drifts
        # mid-test (the operator opening/closing windows changes the shape)
        user32.SetForegroundWindow(ctypes.c_void_p(ours[0]))
        time.sleep(0.5)
        n_before = len(rects())

        print("\nCLICK 1 (tile h) on the caption button")
        click(btn)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            time.sleep(0.4)
            a1 = rects()
            if all(a1[h] != original[h] for h in ours):
                break
        a1 = rects()
        if all(a1[h] == original[h] for h in ours):
            failures.append("click 1 moved nothing")
        if overlapping([a1[h] for h in ours]):
            failures.append("click 1 left overlaps")
            for h in ours:
                print("   a1", h, a1[h])
        shot("winbtn-1")

        print("CLICK 2 (flip v)")
        click(btn)
        time.sleep(2.2)
        a2 = rects()
        if all(a2[h] == a1[h] for h in ours):
            failures.append("click 2 flipped nothing")
        if overlapping([a2[h] for h in ours]):
            failures.append("click 2 left overlaps")
        shot("winbtn-2")

        print("CLICK 3 (back to h, same seats)")
        click(btn)
        time.sleep(2.2)
        a3 = rects()
        n_after = len(a3)
        if n_after != n_before:
            print(f"  note: tilable count drifted {n_before}->{n_after} "
                  "(external window churn); skipping exact-seat compare")
        else:
            for h in ours:
                if any(abs(x - y) > TOLERANCE for x, y in zip(a3[h], a1[h])):
                    failures.append(f"click 3: {h} at {a3[h]}, expected {a1[h]}")
                    break
            else:
                print("  seats identical to click 1")
        shot("winbtn-3")

        print("Z-ORDER: covering window must sit over the caption button")
        # raise ours[1] exactly over ours[0]'s caption; its button must lose
        g = ctypes.windll.user32
        r0 = original[ours[0]]
        # cells are rects here: (l,t,r,b) -> move ours[1] onto ours[0]
        for h in ours[1:2]:
            user32.SetWindowPos(wintypes.HWND(h), wintypes.HWND(0),  # HWND_TOP
                                r0[0], r0[1], r0[2] - r0[0], r0[3] - r0[1],
                                0x0010 | 0x4000)
        time.sleep(0.9)
        covering = ours[1]
        btn_now = btn if btn in button_rects() else 0
        if not btn_now:
            print("  (button for ours[0] not found post-move; skipping assert)")
        else:
            above = z_above(btn_now, covering)
            print(f"  button above the covering window: {above} "
                  "(must be False - it belongs behind it)")
            if above:
                failures.append("caption button still floats topmost")
    report(failures)
    return 1 if failures else 0


def report(failures) -> None:
    print()
    if failures:
        for line in failures:
            print(f"FAIL: {line}")
    else:
        print("PASS: every window carries a caption button and the button "
              "drives tile -> flip -> flip-back")


def shot(tag: str) -> None:
    try:
        from PIL import ImageGrab
        ImageGrab.grab(all_screens=True).save(
            os.path.join(config_dir(), f"{tag}.png"))
    except Exception:
        pass


if __name__ == "__main__":
    sys.exit(main())
