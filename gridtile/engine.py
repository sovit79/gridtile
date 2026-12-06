"""The tiling engine: pick windows, plan a grid, move the windows.

State is kept in memory only. A snapshot taken right before each tile makes
undo exact, including windows that were minimized or maximized beforehand.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import winutil as w
from .config import Settings, log
from .layout import Cell, GridOptions, keep_focused_first, order_windows, plan_grid

__all__ = ["TileResult", "Snapshot", "tile_now", "cycle_layout", "monitor_areas"]


@dataclass
class TileResult:
    """What one press of the button did."""

    moved: int = 0
    skipped: int = 0
    windows: int = 0
    cells: list[Cell] = field(default_factory=list)
    message: str = ""
    monitor: str = ""
    grid: str = ""

    @property
    def ok(self) -> bool:
        return self.moved > 0

    def summary(self) -> str:
        if self.message and not self.moved:
            return self.message
        text = f"{self.moved} windows -> {self.grid}"
        if self.skipped:
            text += f" ({self.skipped} skipped)"
        return text


# ------------------------------------------------------------------ snapshots
@dataclass(frozen=True)
class WindowState:
    """hwnd plus its geometry as a (x, y, w, h) cell, not left/top/right/bottom.

    The engine places windows by cell everywhere, so snapshots are stored the
    same way. Restoring a snapshot cannot mix conventions without sizing windows
    by their old right/bottom values, which makes them far too wide.
    """

    hwnd: int
    rect: Cell
    minimized: bool
    maximized: bool


@dataclass
class Snapshot:
    """Enough information to put every touched window back exactly."""

    stamp: float
    states: list[WindowState]
    label: str = ""

    def restore(self, *, bring_forward: bool = True) -> int:
        """Re-apply recorded geometry. Returns how many windows were restored."""
        count = 0
        for state in self.states:
            if not w.user32.IsWindow(w.wintypes.HWND(state.hwnd)):
                continue
            if state.maximized:
                w.maximize(state.hwnd)
                count += 1
                continue
            if state.minimized:
                # Restore first so the rect is valid, then minimize again.
                w.set_window_rect(state.hwnd, *state.rect)
                w.minimize(state.hwnd)
                count += 1
                continue
            w.set_window_rect(state.hwnd, *state.rect)
            count += 1
        return count


# ---------------------------------------------------------------- collection
def monitor_areas(settings: Settings) -> list[w.MonitorInfo]:
    monitors = w.list_monitors(refresh=True)
    if not monitors:
        return []
    if settings.monitor_scope == "all":
        return monitors
    return [w.foreground_monitor()]


def windows_for_monitor(monitor: w.MonitorInfo,
                        settings: Settings) -> list[w.WindowInfo]:
    """Windows whose centre currently sits on *monitor*."""
    out: list[w.WindowInfo] = []
    for win in w.list_windows(include_minimized=settings.include_minimized):
        if win.minimized:
            # A minimized window has no usable position; attach it to the
            # monitor that owns the foreground window so it gets un-hidden.
            if w.get_foreground_window() and w.monitor_for_window(
                w.get_foreground_window()
            ).index == monitor.index:
                out.append(win)
            elif monitor.is_primary:
                out.append(win)
            continue
        cx, cy = win.center
        if monitor.contains(cx, cy):
            out.append(win)
    return out


# --------------------------------------------------------------------- moves
def _ease(step: int, total: int) -> float:
    """Smooth-step interpolation factor for animation frame *step*."""
    if total <= 1:
        return 1.0
    t = step / float(total)
    return t * t * (3.0 - 2.0 * t)


def _place(hwnd: int, cell: Cell, settings: Settings) -> None:
    """Move one window into *cell*, undoing maximize/minimize first."""
    if w.is_maximized(hwnd) or w.is_minimized(hwnd):
        w.restore(hwnd)
        # SW_RESTORE repaints asynchronously; the explicit move below wins.
    x, y, cw, ch = cell
    w.set_window_rect(hwnd, x, y, cw, ch)


def _animate(hwnd: int, start: Cell, target: Cell, steps: int,
             frame_ms: float = 0.008) -> None:
    """Glide a window from *start* to *target* (small, cheap frames)."""
    if steps <= 0:
        w.set_window_rect(hwnd, *target)
        return
    sx, sy, sw, sh = start
    tx, ty, tw, th = target
    for i in range(1, steps + 1):
        t = _ease(i, steps)
        w.set_window_rect(
            hwnd,
            int(sx + (tx - sx) * t),
            int(sy + (ty - sy) * t),
            max(1, int(sw + (tw - sw) * t)),
            max(1, int(sh + (th - sh) * t)),
        )
        time.sleep(frame_ms)
    w.set_window_rect(hwnd, *target)


# ------------------------------------------------------------------ main flow
def tile_now(settings: Settings | None = None, *,
             snapshot_store: "list[Snapshot] | None" = None) -> TileResult:
    """Arrange the currently open windows into a grid sized to their count."""
    settings = (settings or Settings()).normalized()
    opts = settings.grid_options()
    result = TileResult()
    monitors = monitor_areas(settings)
    if not monitors:
        result.message = "No monitor found."
        return result

    foreground = w.get_foreground_window()
    total_moved = 0
    total_skipped = 0
    total_windows = 0
    all_cells: list[Cell] = []
    captured: list[WindowState] = []
    shape_labels: list[str] = []

    for monitor in monitors:
        area = monitor.work_rect
        windows = windows_for_monitor(monitor, settings)
        if not windows:
            continue
        total_windows += len(windows)

        ordered = order_windows(windows, settings.order)
        if settings.pin_focused and foreground:
            ordered = keep_focused_first(ordered, foreground)

        cells = plan_grid(len(ordered), area, opts)
        if len(cells) != len(ordered):
            cells = cells[: len(ordered)]

        rows, cols = _shape_of(len(ordered), area, opts)
        shape_labels.append(f"{rows}x{cols}")
        all_cells.extend(cells)

        for win, cell in zip(ordered, cells):
            captured.append(
                # win.rect is left/top/right/bottom; placement wants a cell.
                WindowState(win.hwnd, w.as_cell(win.rect), win.minimized,
                            win.maximized)
            )
            try:
                if settings.animate and not win.minimized:
                    _animate(win.hwnd, w.as_cell(win.rect), cell,
                             settings.animation_steps)
                else:
                    _place(win.hwnd, cell, settings)
                total_moved += 1
            except Exception as exc:
                total_skipped += 1
                log(f"move failed hwnd={win.hwnd}: {exc!r}")

    result.moved = total_moved
    result.skipped = total_skipped
    result.windows = total_windows
    result.cells = all_cells
    result.monitor = monitors[0].name if monitors else ""
    result.grid = " + ".join(shape_labels) if shape_labels else "-"

    if total_windows == 0:
        result.message = "No tilable windows on this monitor."
    elif snapshot_store is not None and captured:
        snapshot_store.append(Snapshot(time.time(), captured, result.grid))
        del snapshot_store[:-12]  # keep the last twelve layouts

    return result


def _shape_of(count: int, area: Cell, opts: GridOptions) -> tuple[int, int]:
    from .layout import grid_shape

    return grid_shape(
        count,
        max(1, area[2] - 2 * opts.margin),
        max(1, area[3] - 2 * opts.margin),
        opts.target_aspect,
        opts.mode,
    )


LAYOUT_CYCLE = ("balanced", "uniform")
ASPECT_CYCLE = (1.18, 0.85, 1.75, 1.0)


def cycle_layout(settings: Settings, *,
                 snapshot_store: "list[Snapshot] | None" = None) -> TileResult:
    """Flip the layout mode, then retile. Handy for a second press."""
    try:
        index = LAYOUT_CYCLE.index(settings.layout_mode)
    except ValueError:
        index = 0
    settings.layout_mode = LAYOUT_CYCLE[(index + 1) % len(LAYOUT_CYCLE)]
    log(f"layout mode -> {settings.layout_mode}")
    return tile_now(settings, snapshot_store=snapshot_store)


def aspect_step(settings: Settings, direction: int = 1) -> float:
    """Nudge the preferred cell aspect and return the new value."""
    try:
        index = ASPECT_CYCLE.index(round(settings.target_aspect, 2))
    except ValueError:
        index = 0
    settings.target_aspect = ASPECT_CYCLE[
        (index + direction) % len(ASPECT_CYCLE)
    ]
    return settings.target_aspect


def undo_last(store: "list[Snapshot]") -> int:
    """Pop the newest snapshot and put its windows back. Returns the count."""
    if not store:
        return 0
    snapshot = store.pop()
    try:
        return snapshot.restore()
    except Exception as exc:
        log(f"undo failed: {exc!r}")
        return 0
