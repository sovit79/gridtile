"""Application orchestrator: wires hotkeys, tray, button and engine together.

Threading model
---------------
* main thread   - starts everything, then waits for a quit signal
* UI thread     - owns the floating button and preview overlays (uiwin)
* tray thread   - owns the tray icon and its native menu (traywin)
* hotkey thread - RegisterHotKey pump (hotkeys)
* worker        - runs tile jobs so the UI pump never blocks on moves

Every user gesture funnels into :meth:`App.tile`, which is serialised by a lock
so two fast clicks cannot interleave snapshots.
"""

from __future__ import annotations

import queue
import threading
import time

from . import engine
from . import winutil as w
from .config import (
    HOTKEY_FALLBACKS, LAYOUT_MODES, ORDER_MODES, Settings, config_path, log,
    load_settings, save_settings, scope_label,
)
from .hotkeys import HotkeyError, HotkeyManager, describe
from .layout import plan_grid
from .uiwin import FloatingButton, UiThread
from .traywin import TrayIcon

CORNERS = ("top-right", "top-left", "bottom-right", "bottom-left")


class SingleInstance:
    """Named mutex so a second launch just exits instead of double-tiling."""

    def __init__(self, name: str = "GridTile") -> None:
        import ctypes

        self._ctypes = ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p,
        ]
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = ctypes.c_int
        self._handle = kernel32.CreateMutexW(None, False, f"Local\\{name}")
        self._already = ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS
        self._kernel32 = kernel32

    @property
    def is_first(self) -> bool:
        return not self._already

    def release(self) -> None:
        try:
            if self._handle:
                self._kernel32.CloseHandle(self._handle)
        except Exception:
            pass
        self._handle = 0


class App:
    def __init__(self, settings: Settings | None = None,
                 instance_lock: SingleInstance | None = None) -> None:
        self.settings = (settings or load_settings()).normalized()
        self._instance_lock = instance_lock
        self.snapshots: list[engine.Snapshot] = []
        self.press = engine.PressState()
        self.hotkeys = HotkeyManager()
        self.ui = UiThread()
        self.tray: TrayIcon | None = None
        self._quit = threading.Event()
        self._tile_lock = threading.Lock()
        self._busy = False
        self._last_rebind = time.time()
        self._worker = threading.Thread(target=self._drain, daemon=True,
                                        name="GridTileWorker")
        self._jobs: "queue.Queue" = queue.Queue()
        self.last_result: engine.TileResult | None = None
        self.started_at = time.time()

    # ------------------------------------------------------------- lifecycle
    def run(self) -> int:
        dpi = w.enable_dpi_awareness()
        log(f"starting (dpi mode: {dpi})")
        if not self.ui.launch(self._make_button, self._make_winbtn_host):
            log("UI thread did not come up; continuing with hotkeys only")
        self.hotkeys.start()
        self._bind_hotkeys()
        self._worker.start()
        self._start_tray()
        self._apply_button_modes()
        self._refresh_count()
        log(f"ready; config at {config_path()}")
        self._warm_tips()
        try:
            while not self._quit.is_set():
                self._quit.wait(0.4)
                self._maybe_follow_monitor()
                self._maybe_rebind()
                self._sync_window_buttons()
        except KeyboardInterrupt:
            pass
        self.shutdown()
        return 0

    def shutdown(self) -> None:
        log("stopping")
        self._jobs.put(None)
        self._quit.set()
        try:
            self.hotkeys.stop()
        except Exception:
            pass
        try:
            self.ui.stop()
        except Exception:
            pass
        try:
            if self.tray:
                self.tray.stop()
        except Exception:
            pass
        save_settings(self.settings)

    def request_quit(self) -> None:
        self._quit.set()

    # ------------------------------------------------------------- bindings
    def _bind_hotkeys(self, only: "list[str] | None" = None) -> dict[str, str]:
        """Bind the requested actions, falling back when one is already owned.

        Returns the specs that actually took effect, which also become the new
        saved settings so the tray tooltip and the config stay truthful.
        """
        configured = {
            "tile": self.settings.tile_hotkey,
            "undo": self.settings.undo_hotkey,
            "cycle": self.settings.cycle_hotkey,
        }
        callbacks = {
            "tile": lambda: self.submit(self.tile),
            "undo": lambda: self.submit(self.undo),
            "cycle": lambda: self.submit(self.cycle),
        }
        already_bound = self.hotkeys.bound()
        targets = only if only is not None else list(configured.keys())
        bound: dict[str, str] = {}
        for name in targets:
            spec = configured.get(name, "")
            if not spec or name in already_bound:
                continue
            # The user's choice first, then the shipped alternates.
            candidates = [spec] + [s for s in HOTKEY_FALLBACKS[name] if s != spec]
            try:
                used, shown = self.hotkeys.bind_any(name, candidates,
                                                   callbacks[name])
            except HotkeyError as exc:
                log(f"hotkey {name}: {exc}")
                self._toast(f"{name}: no free hotkey, use the button", ms=3200)
                continue
            bound[name] = used
            if used != spec:
                log(f"hotkey {name} moved from {spec} to {used}")
                self._toast(f"{name} hotkey -> {describe(used)}", ms=3200)
            log(f"hotkey {name} = {shown}")

        if bound.get("tile"):
            self.settings.tile_hotkey = bound["tile"]
        if bound.get("undo"):
            self.settings.undo_hotkey = bound["undo"]
        if bound.get("cycle"):
            self.settings.cycle_hotkey = bound["cycle"]
        if bound:
            save_settings(self.settings)
        return bound

    def _make_button(self, scale: float) -> FloatingButton:
        return FloatingButton(
            on_click=lambda: self.submit(self.tile),
            on_double=lambda: self.submit(self.undo_chain),
            on_menu=self._announce_button_menu,
            corner=self.settings.button_corner,
            scale=scale,
        )

    def _make_winbtn_host(self, scale: float):
        from .winbuttons import WindowButtonHost
        return WindowButtonHost(
            on_click=lambda target: self.submit(lambda: self.tile(target)),
            on_double=lambda target: self.submit(self.undo_chain),
            on_menu=lambda target: self.submit(self._announce_button_menu),
            scale=scale,
        )

    def _announce_button_menu(self) -> None:
        """Right-click on the button walks through the tunables by toast."""
        modes = ORDER_MODES
        try:
            index = modes.index(self.settings.order)
        except ValueError:
            index = 0
        self.settings.order = modes[(index + 1) % len(modes)]
        self._toast(f"cell order: {self.settings.order}")
        self._sync_tray()
        save_settings(self.settings)

    def _start_tray(self) -> None:
        actions = {
            "tile": lambda: self.submit(self.tile),
            "undo": lambda: self.submit(self.undo),
            "cycle_layout": lambda: self.submit(self.cycle),
            "cycle_order": lambda: self.submit(self.cycle_order),
            "cycle_corner": lambda: self.submit(self.cycle_corner),
            "toggle_preview": lambda: self.submit(self.toggle_preview),
            "toggle_button": lambda: self.submit(self.toggle_button),
            "toggle_winbtn": lambda: self.submit(self.toggle_window_buttons),
            "cycle_scope": lambda: self.submit(self.cycle_monitor_scope),
            "restart": self.restart,
            "quit": self.request_quit,
        }
        self.tray = TrayIcon(actions, tooltip="GridTile - click to tile windows")
        if not self.tray.start():
            log("tray icon unavailable (still usable via hotkey/button)")
        self._sync_tray()

    # ----------------------------------------------------------------- jobs
    def submit(self, job) -> None:
        """Queue a job on the worker thread."""
        self._jobs.put(job)

    def _drain(self) -> None:
        while True:
            job = self._jobs.get()
            if job is None:
                return
            try:
                job()
            except Exception as exc:
                log(f"job {getattr(job, '__name__', job)} failed: {exc!r}")

    # ------------------------------------------------------------- commands
    def tile(self, source_hwnd: int = 0) -> engine.TileResult:
        """One button: tile fresh, or flip the existing grid h <-> v.

        source_hwnd (a caption button's window) scopes the press to that
        window's monitor; 0 follows the configured monitor_scope.
        """
        with self._tile_lock:
            self._set_busy(True)
            try:
                result = engine.tile_press(
                    self.settings, self.snapshots, self.press,
                    preview_cb=self._flash_preview, source_hwnd=source_hwnd)
            finally:
                self._set_busy(False)
        self.last_result = result
        log(f"tile: {result.summary()}")
        self._toast(result.summary())
        self._refresh_count()
        self._sync_tray()
        save_settings(self.settings)
        return result

    def undo(self) -> int:
        count = 0
        if self.press.chain > 0:
            count = engine.chain_undo(self.snapshots, self.press.chain)
        if not count:
            count = engine.undo_last(self.snapshots)
        self.press.reset()
        if count:
            self._toast(f"restored {count} windows")
            log(f"undo restored {count}")
        else:
            self._toast("nothing to undo")
        self._refresh_count()
        self._sync_tray()
        return count

    def undo_chain(self) -> int:
        """Double-click on the button: undo every press of this chain at once."""
        count = engine.chain_undo(self.snapshots, self.press.chain)
        self.press.reset()
        if count:
            self._toast(f"restored {count} windows")
            log(f"chain undo restored {count}")
        else:
            self._toast("nothing to undo")
        self._refresh_count()
        self._sync_tray()
        return count

    def cycle(self) -> engine.TileResult:
        """Second press flips balanced <-> uniform and re-tiles."""
        result = engine.cycle_layout(self.settings, snapshot_store=self.snapshots)
        self.last_result = result
        self._toast(f"{result.grid} ({self.settings.layout_mode})")
        self._refresh_count()
        self._sync_tray()
        save_settings(self.settings)
        return result

    def cycle_order(self) -> str:
        try:
            index = ORDER_MODES.index(self.settings.order)
        except ValueError:
            index = 0
        self.settings.order = ORDER_MODES[(index + 1) % len(ORDER_MODES)]
        self._toast(f"cell order: {self.settings.order}")
        self._sync_tray()
        save_settings(self.settings)
        return self.settings.order

    def cycle_corner(self) -> str:
        try:
            index = CORNERS.index(self.settings.button_corner)
        except ValueError:
            index = 0
        self.settings.button_corner = CORNERS[(index + 1) % len(CORNERS)]
        self.ui.move_button(self.settings.button_corner)
        self._toast(f"button corner: {self.settings.button_corner}")
        self._sync_tray()
        save_settings(self.settings)
        return self.settings.button_corner

    def toggle_preview(self) -> bool:
        self.settings.show_preview = not self.settings.show_preview
        self._toast(f"ghost preview {'on' if self.settings.show_preview else 'off'}")
        self._sync_tray()
        save_settings(self.settings)
        return self.settings.show_preview

    def toggle_button(self) -> bool:
        self.settings.show_floating_button = not self.settings.show_floating_button
        self._apply_button_modes()
        self._toast(
            f"floating button {'on' if self.settings.show_floating_button else 'off'}"
        )
        self._sync_tray()
        save_settings(self.settings)
        return self.settings.show_floating_button

    def cycle_monitor_scope(self) -> str:
        """One press walks: current -> all -> #1 -> #2 ... -> current."""
        try:
            count = len(w.list_monitors(refresh=True))
        except Exception:
            count = 1
        steps = ["current", "all"] + [str(i) for i in range(1, max(1, count) + 1)]
        cur = str(self.settings.monitor_scope)
        try:
            index = steps.index(cur)
        except ValueError:
            index = 0
        self.settings.monitor_scope = steps[(index + 1) % len(steps)]
        self._toast(f"tile on: {scope_label(self.settings.monitor_scope)}")
        self._sync_tray()
        save_settings(self.settings)
        return self.settings.monitor_scope

    def toggle_window_buttons(self) -> bool:
        self.settings.window_buttons = not self.settings.window_buttons
        if not self.settings.window_buttons and self.ui.winbtns:
            self.ui.post(self.ui.winbtns.clear)
        self._apply_button_modes()
        self._toast(
            f"window buttons "
            f"{'on - every caption gets one' if self.settings.window_buttons else 'off'}"
        )
        self._sync_tray()
        save_settings(self.settings)
        return self.settings.window_buttons

    def _apply_button_modes(self) -> None:
        """The floating master button yields when captions carry buttons."""
        visible = (self.settings.show_floating_button
                   and not self.settings.window_buttons)
        log(f"button modes: floating={visible} "
            f"(floating_pref={self.settings.show_floating_button} "
            f"window_buttons={self.settings.window_buttons})")
        self.ui.button_visible(visible)

    def _sync_window_buttons(self) -> None:
        """Re-attach caption buttons to the current window set."""
        if not self.settings.window_buttons or not self.ui.winbtns:
            return
        infos = [x for x in w.list_windows(include_minimized=False)
                 if engine.passes_filter(x, self.settings)]
        self.ui.post(lambda: self.ui.winbtns.sync(infos))

    def restart(self) -> None:
        """Release the single-instance mutex, relaunch a fresh process, then quit."""
        import os
        import subprocess
        import sys

        log("restarting")
        # Release the mutex first so the new process does not think we are
        # still holding the slot and exit immediately.
        if self._instance_lock is not None:
            self._instance_lock.release()
        # Drop our tray icon before the replacement process adds its own. The
        # icon is keyed by a fixed GUID, so a late NIM_DELETE from this process
        # would delete the new instance's icon.
        try:
            if self.tray:
                self.tray.stop()
                self.tray = None
        except Exception:
            pass
        flags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
        try:
            if getattr(sys, "frozen", False):
                subprocess.Popen([sys.executable], creationflags=flags)
            else:
                env = dict(os.environ)
                subprocess.Popen(
                    [sys.executable, "-m", "gridtile"],
                    cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    creationflags=flags,
                    env=env,
                )
        except Exception as exc:
            log(f"restart failed: {exc!r}")
        self.request_quit()

    # -------------------------------------------------------------- helpers
    def _flash_preview(self, cells, area) -> None:
        """Ghost grid for one monitor, queued by the engine before it moves."""
        if self.settings.show_preview and self.ui.overlays:
            self.ui.preview(cells, area, self.settings.preview_ms)

    def _toast(self, text: str, *, ms: int = 1500) -> None:
        if text:
            self.ui.toast(text, ms)

    def _refresh_count(self) -> None:
        """Keep the badge in sync with how many windows would be tiled."""
        if not self.ui.button:
            return
        monitors = engine.monitor_areas(self.settings)
        total = 0
        for monitor in monitors:
            total += len(engine.windows_for_monitor(monitor, self.settings))
        self.ui.tile_count(total)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        if busy:
            self.ui.tile_count(0)

    def _sync_tray(self) -> None:
        if not self.tray:
            return
        hotkey = describe(self.settings.tile_hotkey)
        self.tray.refresh(
            tooltip=f"GridTile - tile windows ({hotkey})",
            state={
                "preview": self.settings.show_preview,
                "button": self.settings.show_floating_button,
                "winbtn": self.settings.window_buttons,
                "scope": scope_label(self.settings.monitor_scope),
                "layout": self.settings.layout_mode,
                "order": self.settings.order,
                "corner": self.settings.button_corner,
            },
        )

    def _maybe_follow_monitor(self) -> None:
        """Re-dock the button when the active monitor changes."""
        if not self.ui.button:
            return
        monitor = w.foreground_monitor()
        if monitor.index != getattr(self, "_monitor_index", None):
            self._monitor_index = monitor.index
            self.ui.move_button()

    def _warm_tips(self) -> None:
        hint = describe(self.settings.tile_hotkey)
        if not getattr(self.settings, "onboarding_shown", False):
            self._toast(
                f"Press {hint} to tile - double-click the button to undo - "
                "the tray menu has every setting",
                ms=6000,
            )
            self.settings.onboarding_shown = True
            save_settings(self.settings)
            return
        self._toast(f"GridTile ready - press {hint}", ms=2200)

    def _maybe_rebind(self) -> None:
        """Retry unclaimed hotkeys occasionally.

        Another app may own the key at startup and release it later, and the
        tray should not be permanently stuck on "no hotkey". Disabled (empty)
        hotkeys and already-bound hotkeys are never touched.
        """
        if time.time() - self._last_rebind < 20:
            return
        self._last_rebind = time.time()
        configured = {
            "tile": self.settings.tile_hotkey,
            "undo": self.settings.undo_hotkey,
            "cycle": self.settings.cycle_hotkey,
        }
        bound = self.hotkeys.bound()
        missing = [n for n, spec in configured.items()
                   if spec and n not in bound]
        if missing:
            self._bind_hotkeys(only=missing)


def main(argv: list[str] | None = None) -> int:
    import argparse

    from . import license as _license
    if not _license.enforce():
        log("license gate: purchase needed, exiting")
        return 2

    parser = argparse.ArgumentParser(
        prog="gridtile",
        description="Tile the windows you have open into a grid, on demand.",
    )
    parser.add_argument("--once", action="store_true",
                        help="tile now, print the result and exit")
    parser.add_argument("--undo", action="store_true",
                        help="undo the last --once tile (same session only)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the plan without moving anything")
    parser.add_argument("--list", action="store_true", help="list tilable windows")
    parser.add_argument("--settings", action="store_true",
                        help="print the effective settings and config path")
    parser.add_argument("--hotkey", help="override the tile hotkey for --once")
    parser.add_argument("--layout", choices=LAYOUT_MODES,
                        help="override the layout mode for --once")
    args = parser.parse_args(argv)

    settings = load_settings()
    if args.layout:
        settings.layout_mode = args.layout
    if args.hotkey:
        settings.tile_hotkey = args.hotkey

    if args.list or args.dry_run:
        w.enable_dpi_awareness()
        windows = [
            win for win in w.list_windows(include_minimized=settings.include_minimized)
            if engine.passes_filter(win, settings)
        ]
        if args.list:
            print(f"{len(windows)} tilable window(s)")
            for win in windows:
                print(f"  {win.hwnd:>10}  {win.label}")
            return 0
        for monitor in engine.monitor_areas(settings):
            mine = engine.windows_for_monitor(monitor, settings)
            cells = plan_grid(len(mine), monitor.work_rect, settings.grid_options())
            print(f"{monitor.name} work={monitor.work_rect} {len(mine)} window(s)")
            for cell in cells:
                print(f"  -> x={cell[0]:>5} y={cell[1]:>5} "
                      f"w={cell[2]:>5} h={cell[3]:>5}")
        return 0

    if args.settings:
        from dataclasses import asdict
        import json

        print(json.dumps(asdict(settings), indent=2, ensure_ascii=False))
        print(config_path())
        return 0

    if args.once:
        w.enable_dpi_awareness()
        store: list[engine.Snapshot] = []
        if args.undo:
            print("undo needs a running session; use the tray or hotkey instead")
            return 2
        result = engine.tile_now(settings, snapshot_store=store)
        print(result.summary())
        return 0 if result.moved else 1

    lock = SingleInstance()
    if not lock.is_first:
        log("another GridTile is already running")
        print("GridTile is already running (check the system tray).")
        return 0
    try:
        return App(settings, instance_lock=lock).run()
    finally:
        lock.release()


def main_once(argv: list[str] | None = None) -> int:
    """``gridtile-once``: tile immediately, print the result, and exit."""
    return main(["--once", *(argv or [])])
