r"""Print the shape GridTile produces for each window count.

Used to keep the README table honest, and handy when tuning the layout weights.

    python scripts\\shapes.py [width height]
"""

from __future__ import annotations

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gridtile.config import load_settings  # noqa: E402
from gridtile.layout import grid_shape, plan_grid  # noqa: E402


def main() -> int:
    width = int(sys.argv[1]) if len(sys.argv) > 1 else 1920
    height = int(sys.argv[2]) if len(sys.argv) > 2 else 1040
    settings = load_settings().normalized()
    opts = settings.grid_options()
    area = (0, 0, width, height)
    inner_w = max(1, width - 2 * opts.margin)
    inner_h = max(1, height - 2 * opts.margin)

    print(f"area {width}x{height}  mode={opts.mode} aspect={opts.target_aspect} "
          f"gap={opts.gap} margin={opts.margin}\n")
    print(f"{'n':>3}  {'rows':>4}  {'cols':>4}  per-row  cell sizes")
    for count in range(1, 17):
        rows, cols = grid_shape(count, inner_w, inner_h, opts.target_aspect,
                                opts.mode)
        cells = plan_grid(count, area, opts)
        per_row = sorted(Counter(cell[1] for cell in cells).values(), reverse=True)
        sizes = sorted({(cell[2], cell[3]) for cell in cells})
        compact = " ".join(f"{w}x{h}" for w, h in sizes[:3])
        if len(sizes) > 3:
            compact += " ..."
        print(f"{count:>3}  {rows:>4}  {cols:>4}  {str(per_row):<9} {compact}")

    print("\nportrait 1080x1920:")
    for count in (2, 3, 4, 5, 6):
        rows, cols = grid_shape(count, 1080 - 16, 1920 - 16, opts.target_aspect,
                                opts.mode)
        print(f"  {count} windows -> {rows}x{cols}")

    print("\nultrawide 3440x1440:")
    for count in (2, 3, 4, 5, 6, 8):
        rows, cols = grid_shape(count, 3440 - 16, 1440 - 16, opts.target_aspect,
                                opts.mode)
        print(f"  {count} windows -> {rows}x{cols}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
