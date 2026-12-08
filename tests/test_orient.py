"""Geometry tests for the one-button orientation flip (plan_oriented).

Plain asserts so scripts\\test.py can run them without pytest, matching the
house style of tests\\test_layout.py.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gridtile.layout import (  # noqa: E402
    GridOptions,
    flip_orientation,
    plan_grid,
    plan_oriented,
)

AREA = (100, 60, 1920, 1080)
OPTS = GridOptions(gap=8, margin=8)


def _overlap(a, b) -> int:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ox = max(0, min(ax + aw, bx + bw) - max(ax, bx))
    oy = max(0, min(ay + ah, by + bh) - max(ay, by))
    return ox * oy


def _assert_partition(cells, area, label):
    """Cells must not overlap, must sit inside the area, and fill most of it."""
    ax, ay, aw, ah = area
    for cell in cells:
        x, y, w, h = cell
        assert x >= ax - 1 and y >= ay - 1, f"{label}: cell outside {cell}"
        assert x + w <= ax + aw + 1 and y + h <= ay + ah + 1, \
            f"{label}: cell overflow {cell}"
    for i in range(len(cells)):
        for j in range(i + 1, len(cells)):
            assert _overlap(cells[i], cells[j]) == 0, \
                f"{label}: cells {i} and {j} overlap"
    used = sum(c[2] * c[3] for c in cells)
    assert used > 0.80 * aw * ah, f"{label}: grid fills only {used}"


def test_flip_orientation_pairs():
    assert flip_orientation("h") == "v"
    assert flip_orientation("v") == "h"


def test_oriented_h_matches_plan_grid():
    for count in range(1, 8):
        assert plan_oriented(count, AREA, OPTS, "h") == plan_grid(count, AREA, OPTS)


def test_two_windows_flip_sides_to_stacked():
    h = plan_oriented(2, AREA, OPTS, "h")
    v = plan_oriented(2, AREA, OPTS, "v")
    assert len(h) == len(v) == 2
    # h: side by side -> the two cells differ in x, share the y band.
    assert abs(h[0][0] - h[1][0]) > 100
    assert abs(h[0][1] - h[1][1]) <= 1
    # v: stacked -> the two cells share x, differ in y, wide cells.
    assert abs(v[0][0] - v[1][0]) <= 1
    assert abs(v[0][1] - v[1][1]) > 100
    assert v[0][2] > v[0][3]
    _assert_partition(h, AREA, "two-h")
    _assert_partition(v, AREA, "two-v")


def test_four_windows_same_cells_swapped_positions():
    h = plan_oriented(4, AREA, OPTS, "h")
    v = plan_oriented(4, AREA, OPTS, "v")
    assert len(h) == len(v) == 4
    # The 2x2 grid stays exactly where it is...
    assert sorted(h) == sorted(v)
    # ...but the ranks swap across the diagonal: window 2 and 3 change cells.
    assert v[0] == h[0]
    assert v[1] == h[2]
    assert v[2] == h[1]
    assert v[3] == h[3]


def test_five_windows_repartition_on_flip():
    h = plan_oriented(5, AREA, OPTS, "h")
    v = plan_oriented(5, AREA, OPTS, "v")
    assert len(h) == len(v) == 5
    _assert_partition(h, AREA, "five-h")
    _assert_partition(v, AREA, "five-v")
    # h: 3+2 (top row has 3 cells sharing one y); v: columns turned sideways.
    top_row_h = [c for c in h if abs(c[1] - h[0][1]) <= 1]
    assert len(top_row_h) == 3
    assert sorted(h) != sorted(v)


def test_plans_are_deterministic():
    """Pressing h/V again always yields the exact same cells."""
    for count in (2, 4, 5, 7):
        h1 = plan_oriented(count, AREA, OPTS, "h")
        v1 = plan_oriented(count, AREA, OPTS, "v")
        assert h1 == plan_oriented(count, AREA, OPTS, "h")
        assert v1 == plan_oriented(count, AREA, OPTS, "v")
        # A third press (back to h) lands every window where press one did.
        assert h1 == plan_oriented(count, AREA, OPTS, "h")


def test_v_structure_is_the_transposed_shape():
    from gridtile.layout import balanced_rows, grid_shape
    from gridtile.layout import transposed_structure
    for count in (2, 3, 4, 5, 7):
        rows = grid_shape(count, AREA[2] - 16, AREA[3] - 16,
                          OPTS.target_aspect, "balanced")[0]
        sizes = balanced_rows(count, rows)
        vs = transposed_structure(sizes)
        assert sum(vs) == count
        assert vs == sorted(vs, reverse=True)
        assert len(vs) == max(sizes)


def test_five_rank_mapping_is_transposed():
    # h grid 3+2: rank 2 sat in row 0, column 2 -> v row 2, column 0,
    # which is the lone full-width bottom cell of the 2+2+1 flip.
    v = plan_oriented(5, AREA, OPTS, "v")
    ys = sorted({c[1] for c in v})
    bottom = [c for c in v if c[1] == ys[-1]]
    assert len(bottom) == 1
    assert bottom[0] == v[2]
    # rank 0 keeps the top-left corner.
    assert v[0][1] == ys[0]


def test_all_counts_both_orientations_partition():
    for count in range(1, 13):
        for orientation in ("h", "v"):
            cells = plan_oriented(count, AREA, OPTS, orientation)
            assert len(cells) == count, f"count {count} {orientation}"
            _assert_partition(cells, AREA, f"{count}-{orientation}")


def test_count_zero_and_bad_area():
    assert plan_oriented(0, AREA, OPTS, "v") == []
    assert plan_oriented(3, (0, 0, 0, 500), OPTS, "v") == []


def test_uniform_vertical_keeps_width_and_height_in_order():
    uopts = GridOptions(mode="uniform", gap=8, margin=8)
    for count in (2, 3, 4, 6):
        cells = plan_oriented(count, AREA, uopts, "v")
        assert len(cells) == count
        ax, ay, aw, ah = AREA
        for x, y, cw, ch in cells:
            assert x >= ax and y >= ay
            assert x + cw <= ax + aw + 1
            assert y + ch <= ay + ah + 1
        for i in range(len(cells)):
            for j in range(i + 1, len(cells)):
                assert _overlap(cells[i], cells[j]) == 0
    # 2 windows in uniform v must be wide stacked rows, not tall thin strips
    v2 = plan_oriented(2, (0, 0, 1920, 1040), GridOptions(mode="uniform"), "v")
    assert v2 == [(0, 0, 1920, 520), (0, 520, 1920, 520)], v2


def test_min_cell_constraints_reach_plan_grid_and_oriented():
    opts = GridOptions(min_cell_width=1000)
    # 1920 wide with min_cell_width=1000 can only fit 1 column -> 4 stacked rows
    cells = plan_grid(4, (0, 0, 1920, 1040), opts)
    assert len(cells) == 4
    assert all(c[2] == 1920 for c in cells), cells
    cells_h = plan_oriented(4, (0, 0, 1920, 1040), opts, "h")
    assert cells_h == cells


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"FAIL {name}: {exc!r}")
    sys.exit(1 if failed else 0)
