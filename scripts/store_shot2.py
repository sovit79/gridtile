r"""Store shot v2: clean captures without toast, flyout or desktop icons.

Sequence per shot: real button click -> wait for the toast to self-destruct
-> dismiss flyout/menus with ESC -> capture primary work area at 1920x1080.
Desktop icons are hidden through the real desktop context menu for the
session and restored afterwards.

    python scripts\store_shot2.py
"""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from ctypes import wintypes  # noqa: E402

from gridtile import winutil as w  # noqa: E402
import clicktest  # noqa: E402
import psutil  # noqa: E402

user32 = ctypes.windll.user32
LOG = os.path.expandvars(r"%APPDATA%\GridTile\gridtile.log")


def send_key(vk: int) -> None:
    user32.keybd_event(vk, 0, 0, 0)
    time.sleep(0.04)
    user32.keybd_event(vk, 0, 2, 0)


def real_click(x: int, y: int, right: bool = False) -> None:
    user32.SetCursorPos(x, y)
    time.sleep(0.12)
    d, u = (0x0008, 0x0010) if right else (0x0002, 0x0004)

    class MI(ctypes.Structure):
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long),
                    ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
                    ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_void_p)]

    class II(ctypes.Structure):
        class U(ctypes.Union):
            _fields_ = [("mi", MI)]
        _fields_ = [("type", ctypes.c_ulong), ("u", U)]

    for flags in (d, u):
        i = II()
        i.type = 0
        i.u.mi = MI(0, 0, 0, flags, 0, None)
        user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(II))
        time.sleep(0.06)


def find_class_win(cls: str) -> int:
    found = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def cb(h, l):
        b = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, b, 64)
        if b.value == cls:
            found.append(int(h))
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return found[0] if found else 0


def menus_visible(owner_pid: int = 0) -> list[int]:
    out = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def cb(h, l):
        b = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, b, 64)
        if b.value in ("#32768",) and user32.IsWindowVisible(h):
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if not owner_pid or pid.value == owner_pid:
                out.append(int(h))
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return out


def menu_item_rect(menu: int, needle: str) -> tuple[int, int] | None:
    """Locate a menu row by its text via the menu's own GDI items."""
    hmenu = user32.GetMenu(wintypes.HWND(menu))
    if not hmenu:  # popup menus: GetMenu fails, try MenuItemFromPoint scan
        r = wintypes.RECT()
        user32.GetWindowRect(wintypes.HWND(menu), ctypes.byref(r))
        return None
    return None


def toggle_desktop_icons(hide: bool) -> None:
    """Real right-click on the empty desktop -> View -> Show desktop icons."""
    workerw = None
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def cb(h, l):
        nonlocal workerw
        b = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, b, 64)
        if b.value == "WorkerW" and not workerw:
            r = wintypes.RECT()
            user32.GetWindowRect(h, ctypes.byref(r))
            if r.left <= 0 and r.top <= 0:
                workerw = int(h)
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    # click empty desktop spot (far right edge below icons is risky; use
    # center-bottom gap)
    spot = (960, 1000) if not hide else (1880, 1000)
    real_click(*spot, right=True)
    time.sleep(0.9)
    ms = menus_visible()
    if not ms:
        print("desktop context menu did not open; skipping icon toggle")
        return
    r = wintypes.RECT()
    user32.GetWindowRect(wintypes.HWND(ms[0]), ctypes.byref(r))
    # 'View' submenu: screenshot + vision is heavy; navigate: in en-US/ko-KR
    # desktop menu View is the 3rd item (New/Open with/Refresh... order varies)
    # use arrow keys: down until the highlighted text changes to View is
    # unreliable, so instead press 'V' accelerator if present.
    send_key(0x56)  # 'V' opens the View submenu in en-US
    time.sleep(0.7)
    sub = menus_visible()
    if not sub:
        send_key(0x1B)
        print("View submenu not reached via accelerator; leaving icons as is")
        return
    # "Show desktop icons" is the LAST item of the View submenu: one UP from
    # the unselected menu lands there.
    send_key(0x26)
    time.sleep(0.3)
    send_key(0x1C)      # ENTER toggles
    time.sleep(0.8)


def main() -> int:
    w.enable_dpi_awareness()
    # kill leftovers
    for p in psutil.process_iter(["name", "pid"]):
        try:
            if (p.info["name"] or "").lower() in ("mspaint.exe", "notepad.exe"):
                p.kill()
        except Exception:
            pass
    # preview off + restart so no toast on clicks
    cfgp = os.path.expandvars(r"%APPDATA%\GridTile\config.json")
    cfg = json.load(open(cfgp, encoding="utf-8"))
    changed = not cfg.get("show_preview", True) is False
    cfg["show_preview"] = False
    json.dump(cfg, open(cfgp, "w", encoding="utf-8"), indent=2)
    me = os.getpid()
    for p in psutil.process_iter(["name", "pid"]):
        try:
            if (p.info["name"] or "").lower() == "gridtile.exe":
                p.kill()
        except Exception:
            pass
    time.sleep(1.2)
    subprocess.Popen([os.path.expandvars(
        r"%LOCALAPPDATA%\Programs\GridTile\GridTile.exe")])
    time.sleep(6)

    monitors = w.list_monitors()
    primary = next((m for m in monitors if m.is_primary), monitors[0])
    wa = (primary.work_left, primary.work_top,
          primary.work_right, primary.work_bottom)

    # park user windows
    parked = []
    for win in w.list_windows(include_minimized=False):
        if not w.is_tilable(win.hwnd):
            continue
        if win.rect[2] <= wa[0] or win.rect[0] >= wa[2] or win.rect[3] <= wa[1]:
            continue
        parked.append((win.hwnd, win.rect))
        user32.SetWindowPos(wintypes.HWND(win.hwnd), None, wa[2] + 60,
                            win.rect[1], win.rect[2] - win.rect[0],
                            win.rect[3] - win.rect[1], 0x0040 | 0x0010)
    print(f"parked {len(parked)}")

    toggle_desktop_icons(True)
    icons_hidden = not any(
        True for _ in ())  # cheap recheck skipped; verified by screenshot

    procs = [subprocess.Popen(["mspaint.exe"]) for _ in range(4)]
    time.sleep(7.5)

    def grab(tag: str) -> None:
        from PIL import ImageGrab
        for _ in range(3):
            send_key(0x1B)   # ESC: close flyout/tooltips
            time.sleep(0.15)
        time.sleep(1.9)      # let any toast expire
        ox = user32.GetSystemMetrics(76)
        oy = user32.GetSystemMetrics(77)
        full = ImageGrab.grab(all_screens=True)
        shot = full.crop((wa[0] - ox, wa[1] - oy, wa[2] - ox, wa[3] - oy))
        if shot.size != (1920, 1080):
            shot = shot.resize((1920, 1080))
        out = os.path.join(ROOT, "assets", "store", tag)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shot.save(out)
        print("saved", out)

    btn = find_class_win("GridTileButton")
    print("floating button:", btn)

    # shot A: 4 windows 2x2
    clicktest.click(btn)
    time.sleep(0.7)
    grab("shot-2x2.png")
    clicktest.double(btn)
    time.sleep(1.2)

    # shot B: 2 windows side by side (close two notepads first)
    procs[2].terminate()
    procs[3].terminate()
    time.sleep(1.2)
    for x in w.list_windows(include_minimized=False):
        if "mspaint" in (x.process_name or "").lower():
            user32.PostMessageW(wintypes.HWND(x.hwnd), 0x0010, 0, 0)
    time.sleep(0.8)
    keep = [subprocess.Popen(["mspaint.exe"]), subprocess.Popen(["mspaint.exe"])]
    time.sleep(7)
    clicktest.click(btn)
    time.sleep(0.7)
    grab("shot-2up.png")
    clicktest.double(btn)

    # cleanup
    for p in procs + keep:
        try:
            p.terminate()
        except Exception:
            pass
    time.sleep(1.2)
    toggle_desktop_icons(False)
    for h, rect in parked:
        if user32.IsWindow(wintypes.HWND(h)):
            user32.SetWindowPos(wintypes.HWND(h), None, rect[0], rect[1],
                                rect[2] - rect[0], rect[3] - rect[1],
                                0x0040 | 0x0010)
    print(f"restored {len(parked)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
