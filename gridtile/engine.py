"""The tiling engine: pick windows, plan a grid, move the windows.

State is kept in memory only. A snapshot taken right before each tile makes
undo exact, including windows that were minimized or maximized beforehand.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import winutil as w
from .config import Settings, log
from .layout import (Cell, GridOptions, keep_focused_first, order_windows,
                     plan_oriented)

__all__ = ["TileResult", "Snapshot", "tile_now", "tile_press", "chain_undo",
           "PressState", "cycle_layout", "monitor_areas"]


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
    #: Identifies the one-button press chain (tile + flips) this snapshot
    #: belongs to; a double-click undoes the whole chain back to the start.
    chain: int = 0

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
def monitor_areas(settings: Settings,
                  source_hwnd: int = 0) -> list[w.MonitorInfo]:
    """Monitors a press may act on.

    A click carries its source window: the press then affects only the
    monitor that window sits on, which is what clicking a caption button
    on one screen should do. Hotkeys and the floating/tray button follow
    monitor_scope: the current foreground screen ("current"), every screen
    ("all"), or one fixed screen by number ("1", "2", ...).
    """
    monitors = w.list_monitors(refresh=True)
    if not monitors:
        return []
    if source_hwnd:
        try:
            return [w.monitor_for_window(source_hwnd)]
        except Exception:
            pass
    if settings.monitor_scope == "all":
        return monitors
    if str(settings.monitor_scope).isdigit():
        ordered = sorted(monitors, key=_screen_number)
        idx = int(settings.monitor_scope) - 1
        if 0 <= idx < len(ordered):
            return [ordered[idx]]
    return [w.foreground_monitor()]


def _screen_number(monitor) -> tuple:
    """Order monitors the way Windows numbers them in display settings.

    "\\DISPLAY3" sorts by its trailing digits; unnamed monitors fall back
    to left-to-right, top-to-bottom position."""
    name = (monitor.name or "").rstrip()
    digits = ""
    for ch in reversed(name):
        if ch.isdigit():
            digits = ch + digits
        elif digits:
            break
    if digits:
        return (0, int(digits), 0, 0)
    return (1, 0, monitor.left, monitor.top)


def passes_filter(win: w.WindowInfo, settings: Settings) -> bool:
    """Apply the process-name allow/block lists."""
    name = (win.process_name or "").lower()
    if not name.endswith(".exe"):
        name += ".exe"
    if name in settings.tile_block:
        return False
    if settings.tile_allow and name not in settings.tile_allow:
        return False
    return True


def windows_for_monitor(monitor: w.MonitorInfo,
                        settings: Settings) -> list[w.WindowInfo]:
    """Windows whose centre currently sits on *monitor*."""
    out: list[w.WindowInfo] = []
    fg = w.get_foreground_window()
    fg_monitor_index = (w.monitor_for_window(fg).index if fg else 0)
    for win in w.list_windows(include_minimized=settings.include_minimized):
        if not passes_filter(win, settings):
            continue
        if win.minimized:
            # A minimized window has no usable position; attach it to a single
            # monitor (the foreground monitor when known, else primary) so
            # monitor_scope="all" never tiles the same window twice.
            if fg_monitor_index:
                if monitor.index == fg_monitor_index:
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
    if w.is_maximized(hwnd) or w.is_minimized(hwnd):
        w.restore(hwnd)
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
             snapshot_store: "list[Snapshot] | None" = None,
             orientations: "dict[int, str] | None" = None,
             chain: int = 0,
             preview_cb=None,
             assignments: "dict[int, list[int]] | None" = None,
             source_hwnd: int = 0) -> TileResult:
    """Arrange the currently open windows into a grid sized to their count.

    *orientations* maps monitor index to "h"/"v"; anything missing plans
    horizontally. *preview_cb(cells, area)*, when given, is called right
    before a monitor's windows start moving (the ghost grid). *assignments*,
    when given, is both read and updated: the window->cell ranks it stores
    keep a flip chain's seats pinned across presses.
    """
    settings = (settings or Settings()).normalized()
    opts = settings.grid_options()
    result = TileResult()
    monitors = monitor_areas(settings, source_hwnd)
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
        if assignments is not None:
            pinned = assignments.get(monitor.index)
            if pinned:
                ordered = _apply_priority(ordered, pinned)
            assignments[monitor.index] = [win.hwnd for win in ordered]

        # Windows refuse to shrink under their min-track size; pick a grid
        # whose cells can actually hold them (no off-screen overflow).
        min_w = min_h = 0
        try:
            tracks = [w.min_track(win.hwnd) for win in ordered[:12]]
            min_w = max((t[0] for t in tracks), default=0)
            min_h = max((t[1] for t in tracks), default=0)
        except Exception:
            pass
        import dataclasses
        opts2 = dataclasses.replace(opts, min_cell_width=min_w,
                                    min_cell_height=min_h) if (min_w or min_h) else opts
        orientation = (orientations or {}).get(monitor.index, "h")
        cells = plan_oriented(len(ordered), area, opts2, orientation)
        if len(cells) != len(ordered):
            cells = cells[: len(ordered)]

        rows, cols = _shape_of(len(ordered), area, opts2)
        if orientation == "v":
            rows, cols = cols, rows
        shape_labels.append(f"{rows}x{cols}" + ("V" if orientation == "v" else "H"))
        all_cells.extend(cells)
        if preview_cb:
            try:
                preview_cb(cells, area)
            except Exception as exc:
                log(f"preview failed: {exc!r}")

        for win, cell in zip(ordered, cells):
            captured.append(
                # win.rect is left/top/right/bottom; placement wants a cell.
                WindowState(win.hwnd, w.as_cell(win.rect), win.minimized,
                            win.maximized)
            )
            try:
                cell = _clamp_to_monitor(win.hwnd, cell, area, settings)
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
        snapshot_store.append(Snapshot(time.time(), captured, result.grid, chain))
        del snapshot_store[:-12]  # keep the last twelve layouts

    return result


# ------------------------------------------------------------- one-button state
class PressState:
    """Per-monitor state for the single button press.

    Rules (the user-visible contract):
      * count changed          -> fresh grid, orientation resets to "h"
      * same count, new press  -> flip "h" <-> "v" inside the same area
      * same count chain       -> one chain id, so a double-click can undo
                                  every press of the chain at once
      * same chain             -> the window->cell assignment from the first
                                  press is pinned, so flipping back returns
                                  every window to the cell it had before,
                                  even if the z-order changed meanwhile
    """

    def __init__(self) -> None:
        self.orient: dict[int, tuple[int, str]] = {}
        #: monitor index -> window ranks (hwnds) fixed by the chain's first press
        self.assignments: dict[int, list[int]] = {}
        self.chain = 0
        self._chain_key: tuple | None = None

    def decide(self, counts: dict[int, int]) -> dict[int, str]:
        """Update the state for this press; return per-monitor orientations."""
        if not counts:
            # Nothing tilable anywhere: the chain is over, forget it.
            self.orient.clear()
            self.assignments.clear()
            self._chain_key = None
            return {}
        orientations: dict[int, str] = {}
        for index, count in counts.items():
            prev = self.orient.get(index)
            if prev is not None and prev[0] == count and count > 0:
                orientation = "v" if prev[1] == "h" else "h"
            else:
                orientation = "h"
                self.assignments.pop(index, None)  # re-partitioned: fresh seats
            self.orient[index] = (count, orientation)
            orientations[index] = orientation
        key = tuple(sorted(counts.items()))
        if key != self._chain_key:
            self.chain += 1
            self._chain_key = key
        return orientations

    def reset(self) -> None:
        """Forget the chain: the next press tiles fresh at "h"."""
        self.orient.clear()
        self.assignments.clear()
        self._chain_key = None


def _apply_priority(ordered: list, priority: list[int]) -> list:
    """Reorder *ordered* so the hwnds in *priority* keep their seats.

    Unknown windows (none, in a stable chain) land after the pinned ones in
    their original order; stale priority entries that vanished are ignored.
    """
    by_hwnd = {getattr(win, "hwnd", None): win for win in ordered}
    head = [by_hwnd.pop(h) for h in priority if h in by_hwnd]
    return head + [win for win in ordered if getattr(win, "hwnd", None) in by_hwnd]


def tile_press(settings: Settings | None = None,
               snapshot_store: "list[Snapshot] | None" = None,
               state: PressState | None = None, *,
               preview_cb=None, source_hwnd: int = 0) -> TileResult:
    """The one-button action: tile, or flip what is already tiled.

    *source_hwnd* is the window whose caption button was clicked; the press
    then stays on that window's monitor only.
    """
    settings = (settings or Settings()).normalized()
    state = state or PressState()
    monitors = monitor_areas(settings, source_hwnd)
    if not monitors:
        result = TileResult()
        result.message = "No monitor found."
        return result
    counts = {}
    for monitor in monitors:
        n = len(windows_for_monitor(monitor, settings))
        if n:
            counts[monitor.index] = n
    orientations = state.decide(counts)
    return tile_now(settings, snapshot_store=snapshot_store,
                    orientations=orientations, chain=state.chain,
                    preview_cb=preview_cb, assignments=state.assignments,
                    source_hwnd=source_hwnd)


def chain_undo(store: "list[Snapshot]", chain_id: int) -> int:
    """Undo every press of one button chain back to the free layout."""
    if chain_id <= 0:
        return 0
    popped = [s for s in store if s.chain == chain_id]
    if not popped:
        return 0
    for snapshot in popped:
        store.remove(snapshot)
    try:
        # popped[0] is the oldest: the state before the chain's first press.
        return popped[0].restore()
    except Exception as exc:
        log(f"chain undo failed: {exc!r}")
        return 0


def _clamp_to_monitor(hwnd: int, cell: Cell, area: Cell,
                      settings: Settings) -> Cell:
    """Never leave a window hanging off the right or bottom edge.

    Apps clamp their own size to a minimum; when a cell is smaller than
    that, SetWindowPos grows the window past the cell. Pull x/y back only
    when the grown window would actually overflow the monitor edge.
    """
    x, y, wd, ht = cell
    min_w, min_h = w.min_track(hwnd)
    right = area[0] + area[2]
    bottom = area[1] + area[3]
    eff_w = max(wd, min_w) if min_w else wd
    eff_h = max(ht, min_h) if min_h else ht
    if min_w and x + eff_w > right:
        x = max(area[0], right - eff_w)
    if min_h and y + eff_h > bottom:
        y = max(area[1], bottom - eff_h)
    return (x, y, wd, ht)


def _shape_of(count: int, area: Cell, opts: GridOptions) -> tuple[int, int]:
    from .layout import grid_shape

    return grid_shape(
        count,
        max(1, area[2] - 2 * opts.margin),
        max(1, area[3] - 2 * opts.margin),
        opts.target_aspect,
        opts.mode,
        opts.min_cell_width,
        opts.min_cell_height,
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
