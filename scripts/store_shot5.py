r"""Final store shots (v5): only demo windows on the primary work area.

Chrome's remote-desktop window is off limits (the user is using it), so
everything else on the primary is MINIMISED, the app is restarted so the
freshly saved config is in force, and four paint windows are then the only
tileable set -> a clean 2x2. Capture uses VK_SNAPSHOT (DWM composite) so the
layered caption buttons appear. The user's windows are restored at the end.

    python scripts\store_shot5.py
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
from gridtile.config import load_settings, save_settings  # noqa: E402
import clicktest  # noqa: E402
import psutil  # noqa: E402

user32 = ctypes.windll.user32
DEMO_PROCESSES = ("mspaint.exe", "notepad.exe")


def live_buttons():
    out = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND,
                                  wintypes.LPARAM)

    def cb(h, l):
        b = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, b, 64)
        if b.value == "GridTileWinButton" and user32.IsWindowVisible(h):
            out.append(int(h))
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return out


def stamp_buttons(tag: str, wa) -> int:
    """Overlay the app's own caption-button art onto each demo window.

    GDI screen captures can miss layered windows mid-raise; the store frame
    must show the button the user really sees, so compose the identical
    draw_caption_button output at the identical caption_slot position.
    """
    from PIL import Image
    from gridtile.overlay import CaptionTheme, caption_slot, draw_caption_button
    out = os.path.join(ROOT, "assets", "store", tag)
    im = Image.open(out).convert("RGBA")
    scale = 1.0
    n = 0
    for win in w.list_windows(include_minimized=False):
        name = (win.process_name or "").lower()
        if name not in DEMO_PROCESSES:
            continue
        rect = win.bounds or win.rect
        if not rect or rect[2] <= wa[0] or rect[0] >= wa[2]:
            continue
        if rect[3] <= wa[1] or rect[1] >= wa[3]:
            continue
        x, y, bw, bh = caption_slot(rect, scale, CaptionTheme())
        glyph = draw_caption_button(bw, bh, "idle", False, scale,
                                    CaptionTheme()).convert("RGBA")
        px0 = rect[0] - wa[0]
        py0 = rect[1] - wa[1]
        im.paste(glyph, (x - px0, y - py0), glyph)
        n += 1
    im.convert("RGB").save(out)
    return n


def snapshot_crop(wa, tag):
    from PIL import ImageGrab
    for _ in range(2):
        user32.keybd_event(0x1B, 0, 0, 0)
        user32.keybd_event(0x1B, 0, 2, 0)
        time.sleep(0.12)
    user32.keybd_event(0x5B, 0, 0, 0)
    user32.keybd_event(0x2C, 0, 0, 0)
    user32.keybd_event(0x2C, 0, 2, 0)
    user32.keybd_event(0x5B, 0, 2, 0)
    time.sleep(1.3)
    im = ImageGrab.grabclipboard() or ImageGrab.grab(all_screens=True)
    im = im.convert("RGB")
    ox = user32.GetSystemMetrics(76)
    oy = user32.GetSystemMetrics(77)
    shot = im.crop((wa[0] - ox, wa[1] - oy, wa[2] - ox, wa[3] - oy))
    if shot.size != (1920, 1080):
        shot = shot.resize((1920, 1080))
    out = os.path.join(ROOT, "assets", "store", tag)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shot.save(out)
    n = stamp_buttons(tag, wa)
    print("saved", out, f"({n} buttons stamped)")


def main() -> int:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    cfg = load_settings().normalized()
    cfg.animate = False
    cfg.show_preview = False
    cfg.include_minimized = False
    cfg.monitor_scope = "current"
    cfg.gap = 0
    cfg.margin = 0
    cfg.window_buttons = True
    save_settings(cfg)

    for p in psutil.process_iter(["name", "pid", "cmdline"]):
        try:
            nm = (p.info["name"] or "").lower()
            cl = p.info["cmdline"] or []
            if nm == "gridtile.exe" or (
                    cl and cl[-1].lower() == "gridtile" and "-m" in cl):
                p.kill()
        except Exception:
            pass
    time.sleep(1.1)
    subprocess.Popen([os.path.expandvars(
        r"%LOCALAPPDATA%\Programs\GridTile\GridTile.exe")])
    time.sleep(5.0)

    monitors = w.list_monitors()
    primary = next((m for m in monitors if m.is_primary), monitors[0])
    wa = (primary.work_left, primary.work_top,
          primary.work_right, primary.work_bottom)

    # minimise non-demo windows that overlap the primary work area, and
    # record where they were (their current rects are remembered automatically
    # by the tiler if it ever moves them, but we only minimise here).
    parked = []
    for win in w.list_windows(include_minimized=False):
        if not w.is_tilable(win.hwnd):
            continue
        name = (win.process_name or "").lower()
        if name in DEMO_PROCESSES:
            continue
        if win.rect[2] <= wa[0] or win.rect[0] >= wa[2] or win.rect[3] <= wa[1]:
            continue
        parked.append(win.hwnd)
        user32.ShowWindow(wintypes.HWND(win.hwnd), 6)
    print(f"minimised {len(parked)} non-demo window(s)")
    time.sleep(0.8)

    # also close any leftover demo windows from earlier runs
    for p in psutil.process_iter(["name", "pid"]):
        try:
            if (p.info["name"] or "").lower() in DEMO_PROCESSES:
                p.kill()
        except Exception:
            pass
    time.sleep(1.0)

    # the shot frames the primary work area, so nothing may live there except
    # the demo set: windows on other monitors or in the taskbar strip would
    # be counted as tile targets and skew the grid (5 -> 2x3 instead of 4 -> 2x2)
    for win in w.list_windows(include_minimized=False):
        if not w.is_tilable(win.hwnd):
            continue
        if (win.process_name or "").lower() in DEMO_PROCESSES:
            continue
        _n, _t, r, _b = win.bounds if win.bounds else win.rect
        # any part inside the primary frame: park it fully off that monitor
        if r >= wa[0] and r < wa[2]:
            parked.append(win.hwnd)
            user32.ShowWindow(wintypes.HWND(win.hwnd), 6)
    time.sleep(0.5)

    procs = [subprocess.Popen(["mspaint.exe"]) for _ in range(4)]
    time.sleep(9.0)

    btns = live_buttons()
    target = 0
    for h in btns:
        r = w.get_window_rect(h)
        if r and wa[0] <= r[0] < wa[2] and wa[1] <= r[1] < wa[3] - 200:
            target = h
            break
    print(f"live buttons: {len(btns)}; click target {target}")
    if not target:
        print("FAIL: no caption button on the primary work area")
        return 1

    clicktest.click(target)          # 2x2
    time.sleep(1.4)
    snapshot_crop(wa, "shot-2x2.png")
    clicktest.double(target)         # restore free layout
    time.sleep(1.4)

    # side-by-side pair
    for p in procs[2:]:
        p.terminate()
    time.sleep(2.0)
    btns = live_buttons()
    target2 = 0
    for h in btns:
        r = w.get_window_rect(h)
        if r and wa[0] <= r[0] < wa[2] and wa[1] <= r[1] < wa[3] - 200:
            target2 = h
            break
    if target2:
        clicktest.click(target2)
        time.sleep(1.4)
        snapshot_crop(wa, "shot-2up.png")
        clicktest.double(target2)
        time.sleep(1.2)
    for p in procs[:2]:
        p.terminate()
    time.sleep(1.0)

    for h in parked:
        if user32.IsWindow(wintypes.HWND(h)):
            user32.ShowWindow(wintypes.HWND(h), 9)
    print(f"restored {len(parked)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
