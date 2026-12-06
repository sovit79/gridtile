r"""User-journey test: real mouse on the system tray icon, like a human.

    python scripts\traytest.py

Steps, with screenshots as evidence at every stage:
  1. open the hidden-icons flyout with a real cursor click on the chevron
  2. LEFT click the GridTile icon once -> the tiling action fires
  3. RIGHT click it -> the context menu appears
  4. click "Quit GridTile" -> app windows disappear
  5. relaunch the installed exe -> the app comes back and buttons re-attach
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from ctypes import wintypes  # noqa: E402

from gridtile import winutil as w  # noqa: E402
from selfcheck import GRIDTILE_CLASSES, count_by_class  # noqa: E402

u = ctypes.windll.user32
shell32 = ctypes.windll.shell32

INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_void_p)]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def click(x: int, y: int, right: bool = False, double: bool = False) -> None:
    u.SetCursorPos(x, y)
    time.sleep(0.15)
    down = MOUSEEVENTF_RIGHTDOWN if right else MOUSEEVENTF_LEFTDOWN
    up = MOUSEEVENTF_RIGHTUP if right else MOUSEEVENTF_LEFTUP
    pairs = 2 if double else 1
    for _ in range(pairs):
        i = INPUT(type=INPUT_MOUSE)
        i.mi = MOUSEINPUT(x, y, 0, down, 0, None)
        u.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
        time.sleep(0.05)
        i2 = INPUT(type=INPUT_MOUSE)
        i2.mi = MOUSEINPUT(x, y, 0, up, 0, None)
        u.SendInput(1, ctypes.byref(i2), ctypes.sizeof(INPUT))
        time.sleep(0.08)


def tray_button_point() -> tuple[int, int] | None:
    """The chevron: leftmost hit area inside TrayNotifyWnd."""
    tray = u.FindWindowW("Shell_TrayWnd", None)
    if not tray:
        return None
    notify = u.FindWindowExW(tray, None, "TrayNotifyWnd", None)
    target = notify or tray
    r = wintypes.RECT()
    u.GetWindowRect(target, ctypes.byref(r))
    return (r.left + 14, (r.top + r.bottom) // 2)


def icon_point_in_flyout() -> tuple[int, int] | None:
    """Pixel-search the opened overflow flyout for the GridTile badge blue."""
    from PIL import ImageGrab
    box = (1400, 700, 1920, 1035)
    shot_im = ImageGrab.grab(box)
    px = shot_im.load()
    hits = []
    for y in range(shot_im.height):
        for x in range(shot_im.width):
            r, g, b = px[x, y][:3]
            if b > 180 and r < 90 and 60 < g < 150:
                hits.append((x, y))
    if len(hits) < 30:
        return None
    mx = sum(q[0] for q in hits) // len(hits)
    my = sum(q[1] for q in hits) // len(hits)
    return (box[0] + mx, box[1] + my)


def shot(name: str):
    from PIL import ImageGrab
    p = os.path.join(os.path.expandvars("%APPDATA%"), "GridTile", name)
    ImageGrab.grab(all_screens=True).save(p)
    return p


def log_tail(n: int = 4) -> list[str]:
    path = os.path.join(os.path.expandvars("%APPDATA%"), "GridTile",
                        "gridtile.log")
    with open(path, encoding="utf-8", errors="replace") as f:
        return [l.rstrip() for l in f.readlines()][-n:]


def main() -> int:
    w.enable_dpi_awareness()
    ok = count_by_class(GRIDTILE_CLASSES)
    print("before:", ok)
    if not ok.get("GridTileButton"):
        print("FAIL: installed GridTile is not running")
        return 1

    failures: list[str] = []

    point = tray_button_point()
    print("chevron point:", point)
    if not point:
        print("FAIL: cannot find tray chevron")
        return 1
    click(*point)
    time.sleep(0.8)
    icon = icon_point_in_flyout()
    print("gridtile icon in flyout at:", icon)
    if not icon:
        failures.append("GridTile tray icon not found in the flyout")
        shot("traytest-nofind.png")
        press = 0
    else:
        shot("traytest-flyout.png")
        # LEFT click the tray icon: the app should tile (hotkey-equivalent)
        before = log_tail(20)
        click(*icon)
        time.sleep(2.0)
        after = log_tail(20)
        tiled = [l for l in after if "tile:" in l and l not in before]
        print("after LEFT click, new tile log lines:", tiled or "NONE")
        if not tiled:
            failures.append("left click on tray icon did not tile")

        # RIGHT click -> context menu should appear
        click(*icon, right=True)
        time.sleep(0.9)
        menus = []
        EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND,
                                      wintypes.LPARAM)

        def cb(h, l):
            b = ctypes.create_unicode_buffer(256)
            u.GetClassNameW(h, b, 256)
            if b.value == "#32768":  # standard popup menu class
                menus.append(int(h))
            return True

        u.EnumWindows(EnumProc(cb), 0)
        print("context menu open:", bool(menus))
        shot("traytest-menu.png")
        if not menus:
            failures.append("right click did not open the context menu")
            u.keybd_event(0x1B, 0, 0, 0); u.keybd_event(0x1B, 0, 2, 0)
            time.sleep(0.4)
        else:
            # click "Quit GridTile": find the menu item rect by text position
            # menus are bottom-aligned; use keyboard: End -> Up -> Enter path
            # is brittle, so send WM_MENUSELECT? simplest: arrow to Quit.
            # Our menu order: ... Restart, Quit (last two items).
            import string  # noqa: F401
            u.keybd_event(0x27, 0, 0, 0)          # RIGHT (open submenu/no-op)
            time.sleep(0.2)
            u.keybd_event(0x28, 0, 0, 0)          # DOWN -> Restart? safer:
            u.keybd_event(0x28, 0, 0, 2)
            time.sleep(0.15)
            u.keybd_event(0x28, 0, 0, 0)          # DOWN -> Quit
            u.keybd_event(0x28, 0, 0, 2)
            time.sleep(0.15)
            shot("traytest-quit-selected.png")
            u.keybd_event(0x1C, 0, 0, 0)          # ENTER
            u.keybd_event(0x1C, 0, 2, 0)
            time.sleep(2.0)
            gone = count_by_class(GRIDTILE_CLASSES)
            print("windows after quit:", gone)
            if gone.get("GridTileButton") or gone.get("GridTileHotkeyWindow"):
                failures.append("quit menu item did not close the app")

    press = 0
    if failures:
        print("\n" + "\n".join(f"FAIL: {f}" for f in failures))

    # relaunch like the user would (installed exe)
    subprocess.Popen([os.path.expandvars(
        r"%LOCALAPPDATA%\Programs\GridTile\GridTile.exe")])
    time.sleep(6)
    back = count_by_class(GRIDTILE_CLASSES + ("GridTileWinButton",))
    print("after relaunch:", back)
    relaunch_ok = bool(back.get("GridTileButton") and
                       back.get("GridTileHotkeyWindow"))
    if not relaunch_ok:
        failures.append("relaunch did not restore the app")
    if failures:
        print("\n" + "\n".join(f"FAIL: {f}" for f in failures))
        return 1
    print("PASS: tray left-click tiles, right-click menu opens, Quit closes,"
          " relaunch restores")
    return 0


if __name__ == "__main__":
    sys.exit(main())
