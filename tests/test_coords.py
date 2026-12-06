"""Coordinate-convention tests.

The engine places windows by (x, y, w, h) while GetWindowRect returns
(left, top, right, bottom). Confusing the two sizes a window by its own right
and bottom edges, so it comes back grossly oversized. That happened in undo,
which is exactly what these tests make impossible to repeat quietly.
"""

from __future__ import annotations

import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

if sys.platform != "win32":
    # winutil is pure ctypes/Win32; nothing to test elsewhere.
    print("skipped: Windows only")
    raise SystemExit(0)

from gridtile import winutil as w  # noqa: E402
from gridtile.engine import Snapshot, WindowState  # noqa: E402

PASS = 0
FAIL = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  ok   {name}")
    else:
        FAIL += 1
        print(f"  FAIL {name}: {detail}")


def test_cell_bounds_round_trip():
    for bounds in [(0, 0, 640, 480), (1920, -15, 2560, 1017), (-8, -8, 8, 8)]:
        cell = w.as_cell(bounds)
        back = w.as_bounds(cell)
        check(f"round trip {bounds}", back == bounds, f"got {back} via {cell}")


def test_as_cell_subtracts():
    # A window from x=100 to x=700 is 600 wide, not 700.
    cell = w.as_cell((100, 50, 700, 450))
    check("as_cell width is a delta", cell[2] == 600, f"{cell}")
    check("as_cell height is a delta", cell[3] == 400, f"{cell}")
    check("as_cell keeps the origin", cell[:2] == (100, 50), f"{cell}")


def test_snapshot_restores_cells():
    """A snapshot must hand set_window_rect a size, not right/bottom edges."""
    calls: list[tuple] = []
    real_set = w.set_window_rect
    real_is_window = w.user32.IsWindow
    real_is_max = w.is_maximized
    real_is_min = w.is_minimized

    w.set_window_rect = lambda hwnd, x, y, cw, ch, **k: calls.append((x, y, cw, ch)) or True
    w.user32.IsWindow = lambda _hwnd: True
    w.is_maximized = lambda _hwnd: False
    w.is_minimized = lambda _hwnd: False
    try:
        bounds = (100, 50, 700, 450)  # what GetWindowRect reports
        state = WindowState(1234, w.as_cell(bounds), False, False)
        Snapshot(0.0, [state], "test").restore()
        check("restore called once", len(calls) == 1, f"{calls}")
        if calls:
            check("restore passes the cell unchanged",
                  calls[0] == w.as_cell(bounds), f"{calls[0]}")
    finally:
        w.set_window_rect = real_set
        w.user32.IsWindow = real_is_window
        w.is_maximized = real_is_max
        w.is_minimized = real_is_min


def test_tile_now_records_cells_not_bounds():
    """The snapshot store is the only thing undo has; it must be in cell form."""
    from gridtile import engine

    captured: list[tuple] = []
    real_windows = engine.windows_for_monitor
    real_monitors = engine.monitor_areas
    real_set = w.set_window_rect
    real_is_window = w.user32.IsWindow
    real_is_max = w.is_maximized
    real_is_min = w.is_minimized
    real_foreground = w.get_foreground_window
    real_dpi = w.enable_dpi_awareness

    fake = types.SimpleNamespace(
        hwnd=99, rect=(200, 100, 800, 500), minimized=False, maximized=False,
        center=(500, 300), area=600 * 400, title="fake",
    )
    monitor = types.SimpleNamespace(
        index=1, name="fake", work_rect=(0, 0, 1920, 1040),
        contains=lambda x, y: True, is_primary=True,
    )

    engine.windows_for_monitor = lambda _m, _s: [fake]
    engine.monitor_areas = lambda _s, _h=0: [monitor]
    w.set_window_rect = lambda hwnd, x, y, cw, ch, **k: captured.append((x, y, cw, ch)) or True
    w.user32.IsWindow = lambda _h: True
    w.is_maximized = lambda _h: False
    w.is_minimized = lambda _h: False
    w.get_foreground_window = lambda: 0
    try:
        from gridtile.config import Settings

        store: list = []
        settings = Settings(monitor_scope="current", animate=False)
        engine.tile_now(settings, snapshot_store=store)
        check("engine moved the window", len(captured) == 1, f"{captured}")
        check("snapshot taken", bool(store), "no snapshot recorded")
        if store:
            state = store[0].states[0]
            x, y, cw, ch = state.rect
            check("snapshot stores width as delta", cw == 600, f"{state.rect}")
            check("snapshot stores height as delta", ch == 400, f"{state.rect}")
            check("snapshot origin preserved", (x, y) == (200, 100), f"{state.rect}")
    finally:
        engine.windows_for_monitor = real_windows
        engine.monitor_areas = real_monitors
        w.set_window_rect = real_set
        w.user32.IsWindow = real_is_window
        w.is_maximized = real_is_max
        w.is_minimized = real_is_min
        w.get_foreground_window = real_foreground
        w.enable_dpi_awareness = real_dpi


def main() -> int:
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_") and callable(v)]
    for test in tests:
        try:
            test()
        except Exception as exc:
            global FAIL
            FAIL += 1
            print(f"  ERR  {test.__name__}: {exc!r}")
    print(f"\n{PASS} checks passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
