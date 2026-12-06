"""Stage a clean promo shot: real apps tiled, everything else untouched.

Run with pythonw.exe so no console window pollutes the frame:
  C:/Python313/pythonw.exe scripts/promo_shots.py
Writes %APPDATA%/GridTile/promo-*.png and appends to promo.txt.

The grid is applied through the same engine the app uses, but scoped to the
staged windows so the operator's consoles never join the picture. GridTile's
own floating button is already on screen and lands in the frame naturally.
"""
import os
import subprocess
import sys
import time

ROOT = r"C:\Users\sovit\Downloads\gridtile"
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import ctypes
from ctypes import wintypes

from gridtile import engine, winutil as w  # noqa: E402
from gridtile.config import load_settings  # noqa: E402

u = ctypes.windll.user32
lines = []

APPS = ["notepad.exe", "calc.exe", "mspaint.exe"]


def log(msg):
    lines.append(str(msg))


def staged_handles():
    """Top-level windows of the promo app classes, by process name.

    calc.exe/mspaint.exe are App Execution Aliases: the real windows belong
    to CalculatorApp.exe/mspaint.exe under different pids, so name matches.
    """
    wanted = {"notepad.exe", "CalculatorApp.exe", "mspaint.exe",
              "PaintStudio.View.exe"}
    found = set()
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def cb(h, _l):
        q = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(q))
        if not u.IsWindowVisible(h):
            return True
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        if r.right - r.left <= 120 or r.bottom - r.top <= 120:
            return True
        buf = ctypes.create_unicode_buffer(256)
        u.GetClassNameW(h, buf, 256)
        name = ""
        try:
            import psutil
            name = psutil.Process(q.value).name().lower()
        except Exception:
            pass
        if name in wanted or buf.value in ("Notepad", "CabinetWClass"):
            found.add(int(h))
        return True

    u.EnumWindows(EnumProc(cb), 0)
    return found


def main():
    w.enable_dpi_awareness()
    settings = load_settings().normalized()
    settings.monitor_scope = "current"
    settings.animate = False
    settings.show_preview = False
    settings.include_minimized = False

    procs = []
    for exe in APPS:
        try:
            procs.append(subprocess.Popen([exe]))
        except OSError as exc:
            log(f"{exe} failed: {exc!r}")
    deadline = time.monotonic() + 25
    staged = set()
    while time.monotonic() < deadline and len(staged) < 3:
        time.sleep(1.0)
        staged = staged_handles()
    log(f"staged hwnds={sorted(staged)}")
    if len(staged) < 3:
        log("staging incomplete; aborting")
        finish(procs)
        return

    # Clear the backdrop: minimize every other normal window on the primary
    # monitor so nothing peeks through the grid gutters; restored afterwards.
    hidden = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def sweep(h, _l):
        if int(h) in staged or not u.IsWindowVisible(h):
            return True
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        if r.left < 0 or r.top < 0 or r.right > 1921 or r.bottom > 1081:
            return True  # other monitors / full desktop surfaces
        buf = ctypes.create_unicode_buffer(256)
        u.GetClassNameW(h, buf, 256)
        cls = buf.value
        if cls.startswith("GridTile") or cls in (
                "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Windows.UI.Composition.DesktopWindowContentBridge",
                "TopLevelWindowForOverflowXamlIsland", "XamlBouncerForExplorer"):
            return True
        style = u.GetWindowLongW(h, -16)  # GWL_STYLE
        if style & 0x800000:  # WS_POPUP: icons, widgets, overlays
            return True
        ex = u.GetWindowLongW(h, -20)  # GWL_EXSTYLE
        if ex & 0x80000 or ex & 0x80 or ex & 0x400:  # TOOLWINDOW|CHILD|NOACTIVATE
            return True
        u.ShowWindow(h, 6)  # SW_MINIMIZE
        hidden.append(int(h))
        return True

    u.EnumWindows(EnumProc(sweep), 0)
    log(f"minimized {len(hidden)} backdrop windows")
    time.sleep(1.2)

    real_for_monitor = engine.windows_for_monitor
    engine.windows_for_monitor = lambda m, s: [
        win for win in real_for_monitor(m, s) if win.hwnd in staged
    ]

    store = []
    state = engine.PressState()

    r1 = engine.tile_press(settings, store, state)
    log(f"press1 {r1.grid} moved={r1.moved}")
    time.sleep(1.4)
    grab("promo-tiled.png")

    r2 = engine.tile_press(settings, store, state)
    log(f"press2 {r2.grid} moved={r2.moved}")
    time.sleep(1.4)
    grab("promo-flipped.png")

    engine.chain_undo(store, state.chain)
    state.reset()
    log("chain undone")

    # another frame from a different count: add one more window, press
    try:
        procs.append(subprocess.Popen(["notepad.exe"]))
    except OSError:
        pass
    time.sleep(3.0)
    staged |= staged_handles()
    r3 = engine.tile_press(settings, store, state)
    log(f"press3 {r3.grid} moved={r3.moved}")
    time.sleep(1.4)
    grab("promo-grid4.png")
    engine.chain_undo(store, state.chain)

    for hwnd in hidden:
        u.ShowWindow(wintypes.HWND(hwnd), 9)  # SW_RESTORE
    log(f"restored {len(hidden)} backdrop windows")
    finish(procs)


def grab(name):
    from PIL import ImageGrab
    shot = ImageGrab.grab(all_screens=True)
    # virtual desktop origin is (-900,-698) on this machine; primary
    # (DISPLAY2) covers shot pixels (900,698)+1920x1080
    crop = shot.crop((900, 698, 900 + 1920, 698 + 1080))
    path = os.path.join(os.path.expandvars("%APPDATA%"), "GridTile", name)
    crop.save(path)
    log(f"saved {path}")


def finish(procs):
    for p in procs:
        try:
            p.terminate()
        except Exception:
            pass
    for exe in ("notepad.exe", "calc.exe", "mspaint.exe"):
        os.system(f"taskkill /IM {exe} /F >nul 2>&1")
    with open(os.path.join(os.path.expandvars("%APPDATA%"), "GridTile", "promo.txt"),
              "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n----\n")


if __name__ == "__main__":
    main()
