r"""End-to-end check against the live desktop.

Starts scripts\\testhost.py, which creates throwaway top-level windows in its own
process, asks the engine to tile them, then asserts each one landed exactly on
its planned cell, that none of them overlap, and that undo restores the original
rectangles. It also enumerates a resident GridTile's windows so you can confirm
the app really came up, and writes a screenshot into %APPDATA%\\GridTile.

The test windows live in a helper process on purpose: GridTile refuses to tile
windows owned by its own process, which is correct behaviour that would make an
in-process check vacuous.

    python scripts\\selfcheck.py [window_count]
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from gridtile import engine, winutil as w  # noqa: E402
from gridtile.config import config_dir, load_settings  # noqa: E402
from gridtile.layout import plan_grid  # noqa: E402

#: SetWindowPos is exact; this only absorbs DWM frame rounding.
TOLERANCE = 8

TEST_CLASS = "GridTileSelfCheckWindow"
GRIDTILE_CLASSES = ("GridTileButton", "GridTileOverlay", "GridTileTrayWindow",
                    "GridTileHotkeyWindow", "GridTileUIHost")

user32 = ctypes.WinDLL("user32", use_last_error=True)
ENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, ctypes.c_void_p)
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.EnumWindows.argtypes = [ENUMPROC, ctypes.c_void_p]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.IsWindowVisible.argtypes = [wintypes.HWND]


def windows_of_class(class_name: str) -> list[int]:
    """Every top-level window created with *class_name*, whatever its process."""
    found: list[int] = []

    def callback(hwnd, _):
        buffer = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, buffer, 256)
        if buffer.value == class_name:
            found.append(int(ctypes.cast(hwnd, ctypes.c_void_p).value))
        return True

    user32.EnumWindows(ENUMPROC(callback), None)
    return found


def count_by_class(class_names) -> dict[str, int]:
    """How many top-level windows exist for each of *class_names*."""
    wanted = set(class_names)
    found: dict[str, int] = {}

    def callback(hwnd, _):
        buffer = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, buffer, 256)
        if buffer.value in wanted:
            found[buffer.value] = found.get(buffer.value, 0) + 1
        return True

    user32.EnumWindows(ENUMPROC(callback), None)
    return found


class TestHost:
    """The helper process that owns the sacrificial windows."""

    def __init__(self, count: int) -> None:
        self.count = count
        self.proc: subprocess.Popen | None = None
        self.handles: list[int] = []

    def __enter__(self) -> "TestHost":
        if self.handles:
            return self
        host = os.path.join(ROOT, "scripts", "testhost.py")
        self.proc = subprocess.Popen(
            [sys.executable, host, str(self.count)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            self.handles = windows_of_class(TEST_CLASS)
            if len(self.handles) >= self.count:
                return self
            if self.proc.poll() is not None:
                output = (self.proc.stdout.read() if self.proc.stdout else "")
                raise RuntimeError(f"testhost exited early: {output.strip()}")
            time.sleep(0.2)
        raise RuntimeError(f"testhost never created {self.count} windows "
                           f"(saw {len(self.handles)})")

    def __exit__(self, *_exc) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        # Belt and braces: the host may have been left from a crashed run.
        for _ in range(10):
            if not windows_of_class(TEST_CLASS):
                break
            time.sleep(0.2)


def rects() -> dict[int, tuple[int, int, int, int]]:
    """hwnd -> (left, top, right, bottom) for every tilable window."""
    return {win.hwnd: win.rect for win in w.list_windows(include_minimized=True)}


def find_gridtile_windows() -> dict[str, int]:
    """Class-name -> count for a resident GridTile's windows.

    Proves the app registered its classes and created the floating button
    instead of dying quietly inside a background thread.
    """
    return count_by_class(GRIDTILE_CLASSES)


def planned_cells(settings) -> list[tuple[int, int, int, int]]:
    """Every cell the engine will use right now, across the monitors it covers.

    Only useful for a quick look; the assertions compare against the cells the
    tile call actually applied, since the window set can change in between.
    """
    opts = settings.grid_options()
    cells: list[tuple[int, int, int, int]] = []
    for monitor in engine.monitor_areas(settings):
        mine = engine.windows_for_monitor(monitor, settings)
        cells.extend(plan_grid(len(mine), monitor.work_rect, opts))
    return cells


def on_planned(rect, cells) -> bool:
    """Rects are (left, top, right, bottom); cells are (x, y, w, h)."""
    left, top, right, bottom = rect
    width, height = right - left, bottom - top
    return any(
        abs(cell[0] - left) <= TOLERANCE
        and abs(cell[1] - top) <= TOLERANCE
        and abs(cell[2] - width) <= TOLERANCE
        and abs(cell[3] - height) <= TOLERANCE
        for cell in cells
    )


def overlapping(boxes) -> int:
    """Count intersecting pairs among (left, top, right, bottom) boxes."""
    pairs = 0
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            ax0, ay0, ar, ab = boxes[i]
            bx0, by0, br, bb = boxes[j]
            aw, ah = ar - ax0, ab - ay0
            bw, bh = br - bx0, bb - by0
            if (ax0 < bx0 + bw - TOLERANCE and bx0 < ax0 + aw - TOLERANCE
                    and ay0 < by0 + bh - TOLERANCE and by0 < ay0 + ah - TOLERANCE):
                pairs += 1
    return pairs


def size_note(cells) -> str:
    widths = sorted({c[2] for c in cells})
    heights = sorted({c[3] for c in cells})
    return f"cell widths {widths}, heights {heights}"


def parse_count(argv: list[str]) -> int:
    """Accept `selfcheck.py 4` and `selfcheck.py --windows 4` alike."""
    for index, arg in enumerate(argv):
        if arg in ("--windows", "-n"):
            if index + 1 < len(argv):
                try:
                    return max(1, min(12, int(argv[index + 1])))
                except ValueError:
                    pass
        if arg.startswith("--windows="):
            try:
                return max(1, min(12, int(arg.split("=", 1)[1])))
            except ValueError:
                pass
    for arg in argv:
        if arg.isdigit():
            return max(1, min(12, int(arg)))
    return 3


def main() -> int:
    count = parse_count(sys.argv[1:])
    w.enable_dpi_awareness()
    settings = load_settings().normalized()
    failures: list[str] = []
    notes: list[str] = []

    own = find_gridtile_windows()
    print("resident GridTile windows visible:")
    for name, seen in sorted(own.items()):
        print(f"  {name}: {seen}")
    if not own.get("GridTileButton"):
        notes.append("no GridTileButton window; run `python -m gridtile` first "
                     "to exercise the button, tray and hotkeys")

    print(f"\nstarting a host process with {count} test windows...")
    # Tile every monitor so the check does not depend on which one happens to
    # hold the foreground window while the console has focus.
    settings.monitor_scope = "all"
    host = TestHost(count)
    try:
        host.__enter__()
    except RuntimeError as exc:
        print(f"FAIL: {exc}")
        host.__exit__()
        return 1
    with host:
        print(f"monitors: {[m.name for m in engine.monitor_areas(settings)]}")

        tilable = set(rects())
        ours = [hwnd for hwnd in host.handles if hwnd in tilable]
        if len(ours) != count:
            missed = [hwnd for hwnd in host.handles if hwnd not in tilable]
            failures.append(f"engine saw {len(ours)}/{count} of our windows; "
                            f"filtered: {missed}")

        store: list[engine.Snapshot] = []
        before = rects()

        print("\nTILING")
        result = engine.tile_now(settings, snapshot_store=store)
        cells = result.cells
        print(f"  {result.summary()} (grid={result.grid}, {len(cells)} cells)")
        print(f"  {size_note(cells)}")
        if not result.moved:
            failures.append("tile_now moved nothing")

        after = rects()
        placed = 0
        for hwnd in ours:
            got = after.get(hwnd)
            if got is None:
                failures.append(f"our hwnd {hwnd} disappeared during tiling")
                continue
            if on_planned(got, cells):
                placed += 1
            else:
                failures.append(f"hwnd {hwnd} at {got}, not a planned cell")
        print(f"  {placed}/{len(ours)} windows on planned cells")
        if placed != len(ours):
            failures.append("not every window reached its cell")

        pairs = overlapping([after[h] for h in ours if h in after])
        print(f"  {pairs} overlapping pairs")
        if pairs:
            failures.append(f"{pairs} tiled windows still overlap")

        shot = os.path.join(config_dir(), "selfcheck-tiled.png")
        try:
            from PIL import ImageGrab

            ImageGrab.grab(all_screens=True).save(shot)
            print(f"  screenshot -> {shot}")
        except Exception as exc:
            notes.append(f"screenshot skipped: {exc!r}")

        print("\nUNDO")
        restored = engine.undo_last(store)
        print(f"  restored {restored} window(s)")
        time.sleep(0.5)
        back = rects()
        exact = 0
        for hwnd in ours:
            was, now = before.get(hwnd), back.get(hwnd)
            if was and now and all(abs(a - b) <= TOLERANCE
                                   for a, b in zip(was, now)):
                exact += 1
        print(f"  {exact}/{len(ours)} windows back at their original rect")
        if exact != len(ours):
            failures.append(f"undo was imprecise for {len(ours) - exact} window(s)")
        if store:
            failures.append("undo did not pop the snapshot")

    print()
    for line in notes:
        print(f"note: {line}")
    if failures:
        print("FAILURES:")
        for line in failures:
            print(f"  - {line}")
        return 1
    print("all runtime checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
