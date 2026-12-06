"""Unit tests for the pure layout engine (no Win32, no display needed).

Run: python -m pytest tests -q     (or)  python tests/test_layout.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gridtile.layout import (  # noqa: E402
    GridOptions, balanced_rows, grid_shape, keep_focused_first, order_windows,
    plan_grid,
)

FHD = (0, 0, 1920, 1040)


def approx(value, expected, tol=0.25):
    return abs(value - expected) <= tol


# ------------------------------------------------------------------ coverage
def test_every_count_gets_exactly_that_many_cells():
    for count in range(1, 25):
        for mode in ("balanced", "uniform"):
            cells = plan_grid(count, FHD, GridOptions(mode=mode))
            assert len(cells) == count, (count, mode, len(cells))


def test_five_windows_avoid_one_absurdly_thin_strip():
    rows, cols = grid_shape(5, 1904, 1024, 1.18, "balanced")
    assert rows >= 2


def test_cells_have_positive_area():
    for count in range(1, 25):
        for mode in ("balanced", "uniform"):
            for x, y, w, h in plan_grid(count, FHD, GridOptions(mode=mode)):
                assert w > 0 and h > 0, (count, mode, x, y, w, h)


def test_cells_stay_inside_the_area():
    for count in range(1, 20):
        for mode in ("balanced", "uniform"):
            for x, y, w, h in plan_grid(count, FHD, GridOptions(mode=mode)):
                assert x >= FHD[0] and y >= FHD[1]
                assert x + w <= FHD[0] + FHD[2] + 1
                assert y + h <= FHD[1] + FHD[3] + 1, (count, mode, x, y, w, h)


def test_balanced_mode_leaves_no_dead_space():
    """Balanced rows must tile the whole width and height."""
    opts = GridOptions(mode="balanced")
    for count in (2, 3, 4, 6, 8, 9, 12):
        cells = plan_grid(count, FHD, opts)
        right = max(x + w for x, y, w, h in cells)
        bottom = max(y + h for x, y, w, h in cells)
        assert right == FHD[0] + FHD[2] - opts.margin, (count, right)
        assert bottom == FHD[1] + FHD[3] - opts.margin, (count, bottom)


def test_no_overlap_between_cells():
    for count in range(2, 16):
        for mode in ("balanced", "uniform"):
            cells = plan_grid(count, FHD, GridOptions(mode=mode))
            for i, a in enumerate(cells):
                for b in cells[i + 1:]:
                    overlap_w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
                    overlap_h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
                    assert overlap_w <= 0 or overlap_h <= 0, (count, mode, a, b)


# -------------------------------------------------------------------- shapes
def test_count_drives_the_shape():
    """The headline promise: n windows -> n cells, no wasted slots."""
    assert balanced_rows(3, 2) == [2, 1]
    assert balanced_rows(5, 2) == [3, 2]
    assert balanced_rows(7, 3) == [3, 2, 2]
    assert balanced_rows(4, 4) == [1, 1, 1, 1]
    assert balanced_rows(6, 4) == [2, 2, 1, 1]


def test_two_windows_split_side_by_side_on_wide_screen():
    rows, cols = grid_shape(2, 1904, 1024, 1.18, "balanced")
    assert (rows, cols) == (1, 2)


def test_three_windows_split_three_equal_ways_on_a_wide_screen():
    """The point of the tool: 3 windows -> 3 equal cells, not a lopsided grid."""
    rows, cols = grid_shape(3, 1904, 1024, 1.18, "balanced")
    assert (rows, cols) == (1, 3)
    cells = plan_grid(3, FHD, GridOptions())
    widths = [w for x, y, w, h in cells]
    # Integer division can leave a single pixel of slack on the last cell.
    assert max(widths) - min(widths) <= 1, widths
    assert len({h for x, y, w, h in cells}) == 1


def test_three_windows_stack_on_a_portrait_screen():
    rows, cols = grid_shape(3, 1064, 1904, 1.18, "balanced")
    assert (rows, cols) == (3, 1)


def test_four_windows_make_a_square_matrix():
    rows, cols = grid_shape(4, 1904, 1024, 1.18, "balanced")
    assert (rows, cols) == (2, 2)


def test_single_window_fills_the_screen():
    (x, y, w, h), = plan_grid(1, FHD, GridOptions())
    assert (x, y) == FHD[:2]
    assert (w, h) == (FHD[2] - FHD[0], FHD[3] - FHD[1])


def test_margin_option_offsets_the_grid():
    (x, y, w, h), = plan_grid(1, FHD, GridOptions(gap=0, margin=8))
    assert (x, y) == (FHD[0] + 8, FHD[1] + 8)
    assert (w, h) == (FHD[2] - 16, FHD[3] - 16)


def test_ultrawide_prefers_columns():
    rows, cols = grid_shape(4, 3440, 1440, 1.18, "balanced")
    assert cols >= rows


def test_tall_portrait_prefers_rows():
    rows, cols = grid_shape(4, 1080, 1920, 1.18, "balanced")
    assert rows >= cols


def test_gap_and_margin_are_respected():
    opts = GridOptions(gap=20, margin=40)
    cells = plan_grid(2, FHD, opts)
    left, right = cells
    assert left[0] == 40
    assert right[0] + right[2] == 1920 - 40
    assert right[0] - (left[0] + left[2]) >= 0  # never negative spacing


def test_uniform_cells_are_identical():
    cells = plan_grid(6, FHD, GridOptions(mode="uniform"))
    sizes = {(w, h) for x, y, w, h in cells}
    assert len(sizes) == 1, sizes


def test_degenerate_inputs_are_safe():
    assert plan_grid(0, FHD) == []
    assert plan_grid(-3, FHD) == []
    assert plan_grid(4, (0, 0, 0, 0)) == []
    assert grid_shape(0, 100, 100) == (0, 0)


# ------------------------------------------------------------------ ordering
class FakeWindow:
    def __init__(self, hwnd, title, area=0, top=0, left=0):
        self.hwnd = hwnd
        self.title = title
        self.area = area
        self.bounds = (left, top, left + 100, top + 100)


def test_order_modes():
    windows = [FakeWindow(1, "beta", area=10), FakeWindow(2, "Alpha", area=99),
               FakeWindow(3, "gamma", area=50, top=-5)]
    assert [w.hwnd for w in order_windows(windows, "zorder")] == [1, 2, 3]
    assert [w.hwnd for w in order_windows(windows, "area")] == [2, 3, 1]
    assert [w.hwnd for w in order_windows(windows, "position")] == [3, 1, 2]
    assert [w.hwnd for w in order_windows(windows, "title")] == [2, 1, 3]


def test_focused_window_keeps_the_first_cell():
    windows = [FakeWindow(1, "a"), FakeWindow(2, "b"), FakeWindow(3, "c")]
    ordered = keep_focused_first(windows, 3)
    assert ordered[0].hwnd == 3
    assert len(ordered) == 3


def test_keep_focused_first_is_stable_without_a_foreground():
    windows = [FakeWindow(1, "a"), FakeWindow(2, "b")]
    assert keep_focused_first(windows, 0) == windows


def test_layout_report_mentions_the_grid():
    from gridtile.layout import layout_report

    text = layout_report(4, FHD)
    assert "4 windows" in text and "2x2" in text


def test_four_windows_are_two_by_two_even_on_ultrawide():
    """The complaint about the old Windows snap was 4 into 4 tall strips."""
    from gridtile.layout import grid_shape

    assert grid_shape(4, 3440, 1400) == (2, 2)
    assert grid_shape(4, 1920, 1040) == (2, 2)


def test_up_to_three_windows_stay_side_by_side():
    """Three windows get three equal columns, like the old "side by side"."""
    from gridtile.layout import grid_shape

    assert grid_shape(2, 1920, 1040) == (1, 2)
    assert grid_shape(3, 1920, 1040) == (1, 3)
    assert grid_shape(3, 2560, 1032) == (1, 3)


def test_portrait_still_stacks():
    from gridtile.layout import grid_shape

    assert grid_shape(3, 1080, 1920) == (3, 1)


def test_shapes_are_sensible_for_every_count():
    """No count should produce a single absurd row past four windows."""
    from gridtile.layout import grid_shape

    for count in range(4, 17):
        rows, cols = grid_shape(count, 1920, 1040)
        assert rows >= 2, f"{count} windows got {rows}x{cols}"
        assert rows * cols >= count
        assert cols <= count


def test_nice_rows_matches_the_documented_table():
    from gridtile.layout import nice_rows

    assert [nice_rows(n) for n in range(1, 13)] == [1, 1, 1, 2, 2, 2, 2, 2, 3,
                                                    3, 3, 3]


def main() -> int:
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_") and callable(v)]
    failures = 0
    for test in tests:
        try:
            test()
            print(f"  ok   {test.__name__}")
        except AssertionError as exc:
            failures += 1
            print(f"  FAIL {test.__name__}: {exc}")
        except Exception as exc:  # pragma: no cover
            failures += 1
            print(f"  ERR  {test.__name__}: {exc!r}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
