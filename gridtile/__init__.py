"""GridTile - tile your open windows into a grid, only when you ask for it.

Press one button or one hotkey and every visible window on the current monitor
is arranged into a grid sized to match the window count: 3 windows -> 3 cells,
4 windows -> 4 cells. Nothing is tiled automatically, so ordinary overlapping
window use is untouched.
"""

from __future__ import annotations

__version__ = "1.0.0"
__app_name__ = "GridTile"

from .config import (  # noqa: E402
    Settings,
    config_path,
    load_settings,
    save_settings,
)
from .engine import (  # noqa: E402
    Snapshot,
    TileResult,
    cycle_layout,
    tile_now,
    undo_last,
)
from .layout import GridOptions, grid_shape, plan_grid  # noqa: E402

__all__ = [
    "__app_name__",
    "__version__",
    "Settings",
    "load_settings",
    "save_settings",
    "config_path",
    "tile_now",
    "cycle_layout",
    "undo_last",
    "TileResult",
    "Snapshot",
    "plan_grid",
    "grid_shape",
    "GridOptions",
    "main",
]


def main(argv: list[str] | None = None) -> int:
    """Entry point used by ``python -m gridtile`` and the console script."""
    from .app import main as _main

    return _main(argv)
