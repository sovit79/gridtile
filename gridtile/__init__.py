"""GridTile - tile your open windows into a grid, only when you ask for it.

Press one button or one hotkey and every visible window on the current monitor
is arranged into a grid sized to match the window count: 3 windows -> 3 cells,
4 windows -> 4 cells. Nothing is tiled automatically, so ordinary overlapping
window use is untouched.
"""

from __future__ import annotations

__version__ = "1.3.7"
__app_name__ = "GridTile"

from .config import (  # noqa: E402
    Settings,
    config_path,
    load_settings,
    save_settings,
)
from .engine import (  # noqa: E402
    PressState,
    Snapshot,
    TileResult,
    chain_undo,
    cycle_layout,
    tile_now,
    tile_press,
    undo_last,
)
from .layout import (  # noqa: E402
    GridOptions,
    grid_shape,
    plan_grid,
    plan_oriented,
)

__all__ = [
    "__app_name__",
    "__version__",
    "Settings",
    "load_settings",
    "save_settings",
    "config_path",
    "tile_now",
    "tile_press",
    "chain_undo",
    "PressState",
    "cycle_layout",
    "undo_last",
    "TileResult",
    "Snapshot",
    "plan_grid",
    "plan_oriented",
    "grid_shape",
    "GridOptions",
    "main",
]


def main(argv: list[str] | None = None) -> int:
    """Entry point used by ``python -m gridtile`` and the console script."""
    from .app import main as _main

    return _main(argv)
