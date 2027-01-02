r"""User settings, persisted as JSON under %APPDATA%\\GridTile."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields

APP_NAME = "GridTile"

ORDER_MODES = ("zorder", "area", "position", "title")
LAYOUT_MODES = ("balanced", "uniform")

#: Candidates tried in order when a configured hotkey is already owned by
#: another program. Windows reserves a moving set of Win+ combinations, so the
#: first choice is not guaranteed to be free on every machine.
HOTKEY_FALLBACKS = {
    "tile": ("win+ctrl+g", "alt+shift+g", "win+alt+g"),
    "undo": ("win+ctrl+shift+g", "alt+shift+h", "win+alt+shift+g"),
    "cycle": ("win+ctrl+shift+t", "alt+shift+t", "win+alt+t", "win+ctrl+alt+t"),
}


@dataclass
class Settings:
    # --- layout -----------------------------------------------------------
    #: "balanced" fills the screen (rows of equal height, no dead space).
    #: "uniform" makes every cell identical and centers the block.
    layout_mode: str = "balanced"
    #: 1.0 == square cells; larger favours wide cells.
    target_aspect: float = 1.18
    gap: int = 0
    margin: int = 0

    # --- window selection -------------------------------------------------
    #: Which window lands in which cell.
    order: str = "zorder"
    #: Keep the active window in the first (top-left) cell.
    pin_focused: bool = True
    #: Pull minimized windows back onto the grid.
    include_minimized: bool = True
    #: "current" = the monitor with the foreground window, "all" = every
    #: monitor, or a 1-based monitor number ("1", "2", ...) to always tile
    #: that screen no matter where the focus is.
    monitor_scope: str = "current"
    #: Optional process-name filters, e.g. ["chrome.exe", "Code.exe"].
    #: Allow: when non-empty, ONLY these processes are tileable.
    #: Block: these processes are never tiled (wins over allow).
    tile_allow: tuple = ()
    tile_block: tuple = ()

    # --- interaction ------------------------------------------------------
    tile_hotkey: str = "win+ctrl+g"
    undo_hotkey: str = "win+ctrl+shift+g"
    cycle_hotkey: str = "win+ctrl+shift+t"
    #: A grid glyph attached to every window's caption, left of minimise.
    #: When on, the single floating button hides itself so there is no
    #: duplicate on the foreground window.
    window_buttons: bool = True
    show_floating_button: bool = True
    #: "top-right", "top-left", "bottom-right"
    button_corner: str = "top-right"
    show_preview: bool = True
    #: Milliseconds the ghost grid stays on screen.
    preview_ms: int = 550
    animate: bool = True
    #: Steps used to glide a window into place (0 = snap instantly).
    animation_steps: int = 10
    autostart: bool = False
    #: Set once the first-run guidance toast has been shown.
    onboarding_shown: bool = False

    # --- derived ----------------------------------------------------------
    def grid_options(self):
        from .layout import GridOptions

        return GridOptions(
            target_aspect=self.target_aspect,
            mode=self.layout_mode,
            gap=self.gap,
            margin=self.margin,
        )

    def normalized(self) -> "Settings":
        self.layout_mode = (
            self.layout_mode if self.layout_mode in LAYOUT_MODES else "balanced"
        )
        self.order = self.order if self.order in ORDER_MODES else "zorder"
        scope = str(self.monitor_scope).strip().lower()
        if scope.isdigit() and 1 <= int(scope) <= 16:
            scope = str(int(scope))
        elif scope not in ("current", "all"):
            scope = "current"
        self.monitor_scope = scope
        self.button_corner = (
            self.button_corner
            if self.button_corner in ("top-right", "top-left", "bottom-right", "bottom-left")
            else "top-right"
        )
        def _names(value):
            if isinstance(value, str):
                value = [v for v in value.replace(",", " ").split()]
            out = []
            for v in value:
                v = str(v).strip().lower()
                if v and not v.endswith(".exe"):
                    v += ".exe"
                if v:
                    out.append(v)
            return tuple(out)
        self.tile_allow = _names(self.tile_allow)
        self.tile_block = _names(self.tile_block)
        self.gap = max(0, min(64, int(self.gap)))
        self.margin = max(0, min(96, int(self.margin)))
        self.target_aspect = min(3.0, max(0.4, float(self.target_aspect)))
        self.animation_steps = max(0, min(40, int(self.animation_steps)))
        self.preview_ms = max(0, min(4000, int(self.preview_ms)))
        return self


def scope_label(scope: str) -> str:
    """Human wording for a monitor_scope value, for toasts and the tray."""
    scope = str(scope)
    if scope == "current":
        return "the focused screen"
    if scope == "all":
        return "all screens"
    return f"monitor #{scope}"


def config_dir() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def config_path() -> str:
    return os.path.join(config_dir(), "config.json")


_LOG = os.path.join(config_dir(), "gridtile.log")
_LOG_MAX_BYTES = 1024 * 1024  # 1 MiB


def log(message: str) -> None:
    """Append to the log file with simple rotation; the app has no console."""
    try:
        import datetime

        if os.path.exists(_LOG) and os.path.getsize(_LOG) >= _LOG_MAX_BYTES:
            try:
                os.replace(_LOG, _LOG + ".1")
            except OSError:
                pass
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(_LOG, "a", encoding="utf-8") as handle:
            handle.write(f"[{stamp}] {message}\n")
    except Exception:
        pass


def load_settings() -> Settings:
    path = config_path()
    names = {f.name for f in fields(Settings)}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
        known = {k: v for k, v in raw.items() if k in names}
        return Settings(**known).normalized()
    except FileNotFoundError:
        return Settings().normalized()
    except Exception as exc:  # corrupt file should never block startup
        log(f"config load failed: {exc!r}; using defaults")
        return Settings().normalized()


def save_settings(settings: Settings) -> str:
    path = config_path()
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(asdict(settings), handle, indent=2, ensure_ascii=False)
    except Exception as exc:
        log(f"config save failed: {exc!r}")
    return path