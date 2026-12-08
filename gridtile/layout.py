"""Pure layout maths for the grid engine.

No Win32 calls in here: everything is (count, rect) in / cells out, so the
interesting behaviour is unit-testable without touching a desktop.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

Cell = tuple[int, int, int, int]  # x, y, width, height

#: Mild preference for shapes that divide the count evenly, so all cells match.
UNEVEN_PENALTY = 0.12

#: Weight for how close a cell's shape is to the target aspect.
ASPECT_WEIGHT = 0.8

#: Weight for straying from the rows a count "should" have. Charged almost
#: entirely for having *too few* rows, which is what turns four windows into
#: four tall strips on an ultrawide. Too many rows is left to the aspect cost:
#: a portrait screen genuinely wants three stacked rows for three windows.
ROW_DEFICIT_WEIGHT = 0.5
ROW_EXCESS_WEIGHT = 0.05

#: Rows per count that people recognise as "the" grid for that many windows.
#: Side-by-side up to three (the old Windows "show windows side by side"),
#: 2x2 at four, then roughly square overall shapes.
NICE_ROWS = {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 2, 7: 2, 8: 2, 9: 3, 10: 3,
             11: 3, 12: 3, 13: 3, 14: 3, 15: 4, 16: 4}


def nice_rows(count: int) -> int:
    """The row count a layout of *count* windows is normally expected to have."""
    if count <= 0:
        return 0
    if count in NICE_ROWS:
        return NICE_ROWS[count]
    return max(1, math.ceil(math.sqrt(count)))


@dataclass(frozen=True)
class GridOptions:
    """Tuning knobs for :func:`plan_grid`."""

    #: 1.0 == square cells. Above 1 favours wide cells (browsers, video).
    target_aspect: float = 1.18
    #: "balanced" gives rows of equal height and fills the area completely.
    #: "uniform" makes every cell exactly the same size and centers the block.
    mode: str = "balanced"
    #: Pixels between neighbouring cells.
    gap: int = 0
    #: Pixels of empty space around the whole grid.
    margin: int = 0
    #: Smallest cell width/height the windows can actually take (min track).
    #: Shapes whose cells would be smaller are avoided when possible.
    min_cell_width: int = 0
    min_cell_height: int = 0


# --------------------------------------------------------------------- shapes
def balanced_rows(count: int, rows: int) -> list[int]:
    """Spread *count* items over *rows* rows, widest row first, no holes."""
    if count <= 0 or rows <= 0:
        return []
    rows = min(rows, count)
    base, extra = divmod(count, rows)
    return [base + 1] * extra + [base] * (rows - extra)


def _aspect_cost(cell_w: float, cell_h: float, target: float) -> float:
    if cell_w <= 0 or cell_h <= 0:
        return 99.0
    return abs(math.log((cell_w / cell_h) / target))


def grid_shape(count: int, area_w: int, area_h: int,
               target_aspect: float = 1.18, mode: str = "balanced",
               min_cell_width: int = 0,
               min_cell_height: int = 0) -> tuple[int, int]:
    """Choose (rows, cols) for *count* windows inside an area.

    Two things are scored. How square the cells come out relative to
    *target_aspect*, and how far the shape is from the rows that count "should"
    have, so four windows land on 2x2 instead of four tall strips even on an
    ultrawide. "balanced" scores the layout that will actually be drawn (each
    row gets the full width divided between its own windows); "uniform" scores a
    strict rows x cols matrix and charges for the empty cells it leaves behind.
    """
    if count <= 0:
        return (0, 0)
    if count == 1:
        return (1, 1)
    if area_w <= 0 or area_h <= 0:
        return (1, count)

    wanted = nice_rows(count)
    best: tuple[float, int, int] | None = None
    for rows in range(1, count + 1):
        deficit = max(0, wanted - rows)
        excess = max(0, rows - wanted)
        row_pref = (ROW_DEFICIT_WEIGHT * deficit * deficit
                    + ROW_EXCESS_WEIGHT * excess * excess)
        if mode == "uniform":
            cols = math.ceil(count / rows)
            if min_cell_width and area_w / cols < min_cell_width:
                continue
            if min_cell_height and area_h / rows < min_cell_height:
                continue
            cost = ASPECT_WEIGHT * _aspect_cost(area_w / cols, area_h / rows,
                                                target_aspect)
            cost += 0.35 * (rows * cols - count)  # dead cells in the matrix
            cost += row_pref
        else:
            sizes = balanced_rows(count, rows)
            cols = max(sizes)
            if min_cell_width and area_w / cols < min_cell_width:
                continue
            if min_cell_height and area_h / rows < min_cell_height:
                continue
            aspect = 0.0
            for size in sizes:
                # Weight by how many cells actually look like this.
                aspect += _aspect_cost(area_w / size, area_h / rows,
                                       target_aspect) * size
            cost = ASPECT_WEIGHT * (aspect / count)
            cost += UNEVEN_PENALTY * (cols - min(sizes))
            cost += row_pref
        key = (round(cost, 6), rows, cols)
        if best is None or key < best:
            best = key
    if best is None:
        # Nothing satisfies the minimums in this area; fall back unconstrained.
        return grid_shape(count, area_w, area_h, target_aspect, mode)
    return (best[1], best[2])


# ------------------------------------------------------------------ splitting
def _split_track(total: int, parts: int, gap: int) -> list[tuple[int, int]]:
    """Divide *total* pixels into *parts* slots that share *parts-1* gutters."""
    if parts <= 0:
        return []
    usable = total - gap * (parts - 1)
    if usable < parts:
        return [(0, 0)] * parts
    size, remainder = divmod(usable, parts)
    out: list[tuple[int, int]] = []
    offset = 0
    for i in range(parts):
        width = size + (1 if i < remainder else 0)
        out.append((offset, width))
        offset += width + gap
    return out


# ---------------------------------------------------------------------- plan
def plan_grid(count: int, area: Cell, opts: GridOptions | None = None) -> list[Cell]:
    """Return *count* cell rectangles tiling *area* (x, y, w, h)."""
    opts = opts or GridOptions()
    if count <= 0:
        return []
    ax, ay, aw, ah = area
    if aw <= 0 or ah <= 0:
        return []
    if count == 1:
        return [_single_cell(ax, ay, aw, ah, opts)]

    if opts.mode == "uniform":
        return _uniform_cells(count, ax, ay, aw, ah, opts)
    return _balanced_cells(count, ax, ay, aw, ah, opts)


def _single_cell(x: int, y: int, w: int, h: int, opts: GridOptions) -> Cell:
    return (x + opts.margin, y + opts.margin,
            max(1, w - 2 * opts.margin), max(1, h - 2 * opts.margin))


def _balanced_cells(count: int, ax: int, ay: int, aw: int, ah: int,
                    opts: GridOptions) -> list[Cell]:
    inner_x = ax + opts.margin
    inner_y = ay + opts.margin
    inner_w = max(1, aw - 2 * opts.margin)
    inner_h = max(1, ah - 2 * opts.margin)
    rows, _cols = grid_shape(count, inner_w, inner_h,
                             opts.target_aspect, "balanced",
                             opts.min_cell_width, opts.min_cell_height)
    sizes = balanced_rows(count, rows)

    heights = _split_track(inner_h, len(sizes), opts.gap)
    cells: list[Cell] = []
    for per_row, (dy, row_h) in zip(sizes, heights):
        spans = _split_track(inner_w, per_row, opts.gap)
        for dx, col_w in spans:
            cells.append((inner_x + dx, inner_y + dy, col_w, row_h))
    return cells


def _uniform_cells(count: int, ax: int, ay: int, aw: int, ah: int,
                   opts: GridOptions) -> list[Cell]:
    inner_w = max(1, aw - 2 * opts.margin)
    inner_h = max(1, ah - 2 * opts.margin)
    rows, cols = grid_shape(count, inner_w, inner_h, opts.target_aspect,
                            "uniform", opts.min_cell_width,
                            opts.min_cell_height)
    col_w = (inner_w - opts.gap * (cols - 1)) // cols
    row_h = (inner_h - opts.gap * (rows - 1)) // rows
    if col_w < 1 or row_h < 1:
        return _balanced_cells(count, ax, ay, aw, ah, opts)
    block_w = col_w * cols + opts.gap * (cols - 1)
    block_h = row_h * rows + opts.gap * (rows - 1)
    origin_x = ax + opts.margin + (inner_w - block_w) // 2
    origin_y = ay + opts.margin + (inner_h - block_h) // 2
    cells: list[Cell] = []
    for i in range(count):
        r, c = divmod(i, cols)
        cells.append((origin_x + c * (col_w + opts.gap),
                      origin_y + r * (row_h + opts.gap), col_w, row_h))
    return cells


# ------------------------------------------------------------- orientation
#: One-button semantics live here: "h" is the natural (horizontal-leaning)
#: grid; "v" is the SAME grid with its structure turned through 90 degrees -
#: rows become columns and columns become rows - inside the very same monitor
#: area. Two windows flip side-by-side <-> stacked; four windows keep their
#: 2x2 cells exactly where they are and only swap which window sits in which;
#: five windows get their 3+2 rows turned into 2+2+1 columns' worth of rows.
#: (Same trick as Winland's "flip the split direction", spacewin's
#: "flip root split axis" and Tessera's "arrange columns <-> rows".)
ORIENTATIONS = ("h", "v")


def flip_orientation(orientation: str) -> str:
    return "v" if orientation == "h" else "h"


def transposed_structure(sizes: list[int]) -> list[int]:
    """Turn jagged ROW sizes into the jagged row sizes of the 90-degree grid.

    ``[3, 2]`` (two rows of 3 and 2) becomes ``[2, 2, 1]``: every column of
    the original becomes a row of the flipped grid, longest first, so the
    result is again a valid balanced shape with no holes.
    """
    cols = max(sizes, default=0)
    return [sum(1 for s in sizes if s > j) for j in range(cols)]


def plan_oriented(count: int, area: Cell, opts: GridOptions | None = None,
                  orientation: str = "h") -> list[Cell]:
    """Plan *count* cells in *area*; "v" transposes the grid structure.

    The grid always fills the same rectangle. Window rank *k* keeps its
    transposed seat: a window that was in row r, column c moves to row c,
    column r, which is exactly the "keep the cells, swap the positions"
    behaviour for 2x2 and the "sides become stacked" behaviour for pairs.
    """
    opts = opts or GridOptions()
    if count <= 0:
        return []
    ax, ay, aw, ah = area
    if aw <= 0 or ah <= 0:
        return []
    if orientation not in ORIENTATIONS or orientation == "h":
        return plan_grid(count, area, opts)

    inner_x = ax + opts.margin
    inner_y = ay + opts.margin
    inner_w = max(1, aw - 2 * opts.margin)
    inner_h = max(1, ah - 2 * opts.margin)

    if opts.mode == "uniform":
        rows, cols = grid_shape(count, inner_w, inner_h,
                                opts.target_aspect, "uniform",
                                opts.min_cell_width, opts.min_cell_height)
        new_rows, new_cols = cols, rows
        col_w = (inner_w - opts.gap * (new_cols - 1)) // new_cols
        row_h = (inner_h - opts.gap * (new_rows - 1)) // new_rows
        if col_w < 1 or row_h < 1:
            return _balanced_cells(count, ax, ay, aw, ah, opts)
        block_w = col_w * new_cols + opts.gap * (new_cols - 1)
        block_h = row_h * new_rows + opts.gap * (new_rows - 1)
        ox = inner_x + (inner_w - block_w) // 2
        oy = inner_y + (inner_h - block_h) // 2
        cells: list[Cell] = []
        for k in range(count):
            r, c = divmod(k, cols)
            cells.append((ox + r * (col_w + opts.gap),
                          oy + c * (row_h + opts.gap), col_w, row_h))
        return cells

    rows, _cols = grid_shape(count, inner_w, inner_h,
                             opts.target_aspect, "balanced",
                             opts.min_cell_width, opts.min_cell_height)
    sizes = balanced_rows(count, rows)
    vsizes = transposed_structure(sizes)
    heights = _split_track(inner_h, len(vsizes), opts.gap)
    vcells: list[Cell] = []
    row_start: list[int] = []
    for per_row, (dy, row_h) in zip(vsizes, heights):
        row_start.append(len(vcells))
        for dx, col_w in _split_track(inner_w, per_row, opts.gap):
            vcells.append((inner_x + dx, inner_y + dy, col_w, row_h))

    # Walk the horizontal grid in rank order; rank k sits at (row r, col c)
    # and takes the cell at (row c, col r) of the transposed grid.
    cells = []
    index = 0
    for r, per_row in enumerate(sizes):
        for c in range(per_row):
            cells.append(vcells[row_start[c] + r])
        index += per_row
    return cells


def layout_report(count: int, area: Cell, opts: GridOptions | None = None) -> str:
    """Human readable summary of a plan, used for HUD text and tests."""
    opts = opts or GridOptions()
    cells = plan_grid(count, area, opts)
    if not cells:
        return "0 windows -> nothing to do"
    rows, cols = grid_shape(count, area[2] - 2 * opts.margin,
                            area[3] - 2 * opts.margin, opts.target_aspect,
                            opts.mode, opts.min_cell_width,
                            opts.min_cell_height)
    widths = sorted({c[2] for c in cells})
    heights = sorted({c[3] for c in cells})
    return (f"{count} windows -> {rows}x{cols} grid "
            f"(cell {widths[-1]}x{heights[-1]}, {len(widths)}x{len(heights)} sizes)")


# ------------------------------------------------------------------- ordering
def bounds_of(win) -> tuple[int, int, int, int]:
    return getattr(win, "bounds", None) or getattr(win, "rect", (0, 0, 0, 0))


def order_windows(windows: list, mode: str = "zorder") -> list:
    """Decide which window takes which cell.

    zorder   : keep current stacking, front-most window first (default).
    area     : biggest first, mirrors how much screen each one used.
    position : reading order, top-to-bottom then left-to-right.
    title    : alphabetical by window title.
    """
    if mode == "area":
        return sorted(windows, key=lambda win: -getattr(win, "area", 0))
    if mode == "position":
        return sorted(windows, key=lambda win: (bounds_of(win)[1], bounds_of(win)[0]))
    if mode == "title":
        return sorted(windows, key=lambda win: (win.title or "").lower())
    return list(windows)


def keep_focused_first(windows: list, foreground: int) -> list:
    """Pull the active window to the front of the assignment order.

    The first cell is the top-left one, which is where the eye lands first, so
    the window you were just using should keep that spot instead of sliding
    under the stack.
    """
    if not foreground:
        return list(windows)
    head = [w for w in windows if getattr(w, "hwnd", None) == foreground]
    tail = [w for w in windows if getattr(w, "hwnd", None) != foreground]
    return head + tail


def clamp_cell(cell: Cell, minimum: int = 60) -> Cell:
    x, y, w, h = cell
    return (x, y, max(minimum, w), max(minimum, h))
