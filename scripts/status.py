r"""Report what a running GridTile has actually created.

    python scripts\status.py

The app is a background process with no console, so "is it working?" is hard to
answer by looking at it. This enumerates the windows each component is supposed
to own, reads the log tail, and shows the settings the process is using, so a
broken hotkey thread or a button that failed to create is visible at a glance.

Exit code is 0 when the button and hotkey window both exist.
"""

from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from gridtile import winapi as api      # noqa: E402
from gridtile import winutil as w       # noqa: E402
from gridtile.config import APP_NAME, load_settings  # noqa: E402

EXPECTED = {
    "GridTileButton": ("button", "floating tile button (UI thread)"),
    "GridTileHotkeyWindow": ("hotkey", "RegisterHotKey sink (hotkey thread)"),
    "GridTileTrayWindow": ("tray", "tray icon message window (tray thread)"),
}

#: Present only when the button failed to create, so its absence is the good
#: case and it gets reported separately from the required windows.
FALLBACK = "GridTileUIHost"


def count_windows(class_name: str) -> list[int]:
    handles: list[int] = []
    hwnd = wintypes.HWND(0)
    while True:
        hwnd = api.user32.FindWindowExW(None, hwnd, class_name, None)
        handle = int(ctypes.cast(hwnd, ctypes.c_void_p).value or 0)
        if not handle:
            break
        handles.append(handle)
    return handles


def visible(handle: int) -> bool:
    return bool(api.user32.IsWindowVisible(api.h(handle)))


def log_tail(path: str, lines: int = 12) -> list[str]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read().splitlines()[-lines:]


def main() -> int:
    api.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))

    from gridtile.config import config_dir

    settings = load_settings().normalized()
    print(f"{APP_NAME} status")
    print("=" * 60)

    found: dict[str, list[int]] = {}
    for class_name, (label, description) in EXPECTED.items():
        handles = count_windows(class_name)
        found[class_name] = handles
        state = ", ".join(
            ("visible" if visible(h) else "hidden") for h in handles) or "-"
        print(f"  {label:<7} {class_name:<22} {len(handles)} ({state})")
        if not handles:
            print(f"          ^ {description} is missing")

    fallback = count_windows(FALLBACK)
    found[FALLBACK] = fallback
    print(f"  {'fallback':<9} {FALLBACK:<21} {len(fallback)} "
          f"(expected 0)")

    print()
    print(f"  hotkeys   tile={settings.tile_hotkey}  "
          f"undo={settings.undo_hotkey}  cycle={settings.cycle_hotkey}")
    print(f"  button    corner={settings.button_corner}  "
          f"shown={settings.show_floating_button}  "
          f"preview={settings.show_preview} ({settings.preview_ms}ms)  "
          f"animate={settings.animate}/{settings.animation_steps} steps")
    print(f"  layout    mode={settings.layout_mode}  gap={settings.gap}px  "
          f"margin={settings.margin}px  aspect={settings.target_aspect}  "
          f"scope={settings.monitor_scope}  order={settings.order}  "
          f"pin_focused={settings.pin_focused}")
    print(f"  autostart {settings.autostart}")

    monitors = w.list_monitors()
    print(f"  monitors  {len(monitors)}: " + ", ".join(
        f"{m.name.split(chr(92))[-1]} {m.width}x{m.height}" for m in monitors))

    log_path = os.path.join(config_dir(), "gridtile.log")
    tail = log_tail(log_path, lines=14)
    print(f"\nlast log lines ({log_path}):")
    for line in tail:
        print("  " + line)

    problems = []
    for class_name in EXPECTED:
        if not found[class_name]:
            problems.append(f"no {class_name}")
    if found[FALLBACK]:
        problems.append("UI thread fell back to a message-only window; "
                        "the button creation failed")

    print()
    for problem in problems:
        print("FAIL:", problem)
    if problems:
        return 1
    print("OK: button and hotkeys are live")
    return 0


if __name__ == "__main__":
    sys.exit(main())
