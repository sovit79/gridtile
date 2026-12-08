"""The UI thread: floating button window + transient preview/toast overlays.

Built on winapi.MessageThread so every overlay window is created, painted and
destroyed on one thread that pumps their messages. Interaction is reported
through Python callbacks; the app runs the actual tiling on its own worker so
this pump never blocks on window moves.
"""

from __future__ import annotations

import threading

from . import winapi as api
from . import winutil as w
from .config import log
from .overlay import ButtonTheme, PreviewTheme, draw_button, draw_preview, draw_toast

BUTTON_CLASS = "GridTileButton"
OVERLAY_CLASS = "GridTileOverlay"


class FloatingButton:
    """The clickable tile button, parked in a screen corner."""

    def __init__(self, on_click, on_double, on_menu, *,
                 theme: ButtonTheme | None = None, corner: str = "top-right",
                 scale: float = 1.0) -> None:
        self.theme = theme or ButtonTheme()
        self.corner = corner
        self.on_click = on_click
        self.on_double = on_double
        self.on_menu = on_menu
        self.scale = scale
        self.hwnd = 0
        self.count = 0
        self.state = "idle"
        self.hovered = False
        self.dragging = False
        self.drag_last = (0, 0)
        self.press_origin = (0, 0)
        self.moved = False
        self.pending_up = False
        self.side = max(28, int(self.theme.size * scale))
        self.position = (0, 0)

    # -------------------------------------------------------------- create
    def create(self) -> int:
        api.register_class(BUTTON_CLASS, self._message)
        self.hwnd = api.create_layered_window(
            BUTTON_CLASS, "GridTile", click_through=False
        )
        self.reposition(self.corner)
        self.paint()
        return self.hwnd

    def destroy(self) -> None:
        if self.hwnd:
            api.destroy_window(self.hwnd)
            self.hwnd = 0

    # ----------------------------------------------------------- placement
    def reposition(self, corner: str | None = None) -> None:
        """Dock to a screen corner, clear of the caption buttons."""
        if corner:
            self.corner = corner
        monitor = w.foreground_monitor()
        ax, ay, aw, ah = monitor.work_rect
        self.side = max(28, int(self.theme.size * self.scale))
        offset = max(6, int(self.theme.top_offset * self.scale))
        if self.corner == "top-left":
            x, y = ax + offset, ay + offset
        elif self.corner == "bottom-left":
            x = ax + offset
            y = ay + ah - self.side - offset
        elif self.corner == "bottom-right":
            x = ax + aw - self.side - offset
            y = ay + ah - self.side - offset
        else:  # top-right, but clear of minimise/maximise/close
            clear = int(self.theme.clear_of_window_controls * self.scale)
            x = max(ax + offset, ax + aw - self.side - clear)
            y = ay + offset
        self.position = (int(x), int(y))
        self._place()

    def _place(self) -> None:
        if not self.hwnd:
            return
        x, y = self.position
        api.set_position(self.hwnd, x, y, self.side, self.side, topmost=True)

    # -------------------------------------------------------------- paint
    def paint(self) -> None:
        if not self.hwnd:
            return
        image = draw_button(self.theme, self.state, self.count, self.scale)
        api.blit_image(self.hwnd, image, *self.position)

    def set_count(self, count: int) -> None:
        if count != self.count:
            self.count = count
            self.paint()

    def set_corner(self, corner: str) -> None:
        self.reposition(corner)

    def set_visible(self, visible: bool) -> None:
        if not self.hwnd:
            return
        api.user32.ShowWindow(api.h(self.hwnd), 5 if visible else 0)
        if visible:
            self.reposition()
            self.paint()

    # ------------------------------------------------------------- messages
    def _message(self, hwnd, msg, wparam, lparam):
        msg = int(msg)
        if msg == api.WM_LBUTTONDOWN:
            self._begin_drag(lparam)
            return 0
        if msg == api.WM_MOUSEMOVE:
            self._on_move(lparam)
            return 0
        if msg == api.WM_LBUTTONUP:
            if self.pending_up:
                # The tail of a double click: consume it silently.
                self.pending_up = False
                if self.dragging:
                    api.user32.ReleaseCapture()
                    self.dragging = False
                    self.state = "hover" if self.hovered else "idle"
                    self.paint()
                return 0
            self._end_drag()
            return 0
        if msg == api.WM_LBUTTONDBLCLK:
            # The button DOWN of the second press already began a drag; close
            # it out and swallow the matching UP so a double click never also
            # counts as an extra single click.
            if self.dragging:
                api.user32.ReleaseCapture()
                self.dragging = False
            self.pending_up = True
            self._click(self.on_double)
            return 0
        if msg == api.WM_RBUTTONUP:
            self._fire(self.on_menu)
            return 0
        if msg == api.WM_MOUSELEAVE:
            self.hovered = False
            if not self.dragging:
                self.state = "idle"
                self.paint()
            return 0
        if msg == api.WM_SETCURSOR:
            api.set_hand_cursor()
            return 1
        if msg == api.WM_ERASEBKGND:
            return 1
        if msg == api.WM_PAINT:
            api.user32.ValidateRect(api.h(hwnd), None)
            self.paint()
            return 0
        if msg == api.WM_DESTROY:
            self.hwnd = 0
            return 0
        return api.user32.DefWindowProcW(api.h(hwnd), msg, wparam, lparam)

    def _begin_drag(self, lparam) -> None:
        sx, sy = api.cursor_pos()
        self.dragging = True
        self.moved = False
        self.press_origin = (sx, sy)
        self.drag_last = (sx, sy)
        self.state = "press"
        self.paint()
        api.user32.SetCapture(api.h(self.hwnd))

    def _on_move(self, lparam) -> None:
        if self.dragging:
            sx, sy = api.cursor_pos()
            if abs(sx - self.press_origin[0]) + abs(sy - self.press_origin[1]) > 6:
                self.moved = True
            px, py = self.position
            self.position = (px + sx - self.drag_last[0], py + sy - self.drag_last[1])
            self.drag_last = (sx, sy)
            self._place()
            self.paint()
            return
        if not self.hovered:
            self.hovered = True
            self.state = "hover"
            self.paint()
            api.start_mouse_leave_tracking(self.hwnd)

    def _end_drag(self) -> None:
        if self.dragging:
            api.user32.ReleaseCapture()
            self.dragging = False
            self.state = "hover" if self.hovered else "idle"
            self.paint()
        if not self.moved:
            self._click(self.on_click)

    def _click(self, callback) -> None:
        self.state = "idle"
        self.paint()
        self._fire(callback)

    @staticmethod
    def _fire(callback) -> None:
        if not callback:
            return
        try:
            callback()
        except Exception as exc:
            log(f"button callback failed: {exc!r}")


class OverlayHost:
    """Ghost grid and toast pill: click-through, self-destructing windows."""

    def __init__(self, theme: PreviewTheme | None = None, scale: float = 1.0) -> None:
        self.theme = theme or PreviewTheme()
        self.scale = scale
        self.live: set[int] = set()
        self._lock = threading.Lock()
        self._procs: dict[int, object] = {}

    def create(self) -> None:
        api.register_class(OVERLAY_CLASS, self._message)

    def show_cells(self, cells, area, ms: int = 550) -> None:
        """Flash the planned grid over *area* for *ms* ms."""
        if ms <= 0 or not cells:
            return
        ax, ay, aw, ah = area
        try:
            image = draw_preview(list(cells), tuple(area), self.theme, self.scale)
        except Exception as exc:
            log(f"preview draw failed: {exc!r}")
            return
        self._spawn(image, ax, ay, image.width, image.height, ms)

    def show_toast(self, text: str, ms: int = 1500, anchor: str = "top") -> None:
        if ms <= 0 or not text:
            return
        try:
            image = draw_toast(text, self.theme, self.scale)
        except Exception as exc:
            log(f"toast draw failed: {exc!r}")
            return
        monitor = w.foreground_monitor()
        ax, ay, aw, ah = monitor.work_rect
        x = ax + (aw - image.width) // 2
        if anchor == "bottom":
            y = ay + ah - image.height - int(32 * self.scale)
        else:
            y = ay + int(64 * self.scale)
        self._spawn(image, x, y, image.width, image.height, ms)

    def dismiss_all(self) -> None:
        with self._lock:
            handles, self.live = list(self.live), set()
            self._procs.clear()
        for hwnd in handles:
            api.destroy_window(hwnd)

    # ------------------------------------------------------------ internals
    def _spawn(self, image, x, y, width, height, ms) -> None:
        hwnd = api.create_layered_window(OVERLAY_CLASS, "GridTile preview",
                                        click_through=True)
        with self._lock:
            self.live.add(hwnd)
        api.set_position(hwnd, int(x), int(y), int(width), int(height),
                         topmost=True, show=True)
        api.blit_image(hwnd, image, x, y)
        api.user32.SetTimer(api.h(hwnd), 1, max(50, int(ms)), None)

    def _message(self, hwnd, msg, wparam, lparam):
        msg = int(msg)
        if msg == api.WM_TIMER:
            handle = api.as_handle(hwnd)
            api.user32.KillTimer(api.h(handle), wparam)
            with self._lock:
                self.live.discard(handle)
            api.destroy_window(handle)
            return 0
        if msg == api.WM_NCHITTEST:
            return api.HTTRANSPARENT
        if msg == api.WM_ERASEBKGND:
            return 1
        if msg == api.WM_DESTROY:
            with self._lock:
                self.live.discard(api.as_handle(hwnd))
            return 0
        return api.user32.DefWindowProcW(api.h(hwnd), msg, wparam, lparam)


class UiThread(api.MessageThread):
    """Owns the floating button, the overlays and the caption buttons."""

    def __init__(self) -> None:
        super().__init__("GridTileUI")
        self.button: FloatingButton | None = None
        self.overlays: OverlayHost | None = None
        self.winbtns = None
        self._factory = None
        self._winbtn_factory = None

    def launch(self, button_factory, winbtn_factory=None,
               timeout: float = 5.0) -> bool:
        self._factory = button_factory
        self._winbtn_factory = winbtn_factory
        return self.start(timeout)

    # ---------------------------------------------------- MessageThread hooks
    def on_start(self) -> bool:
        scale = api.dpi_scale()
        self.overlays = OverlayHost(scale=scale)
        self.overlays.create()
        try:
            self.button = self._factory(scale)
            self.hwnd = self.button.create()
        except Exception as exc:
            log(f"floating button unavailable: {exc!r}")
            self.button = None
            # Fall back to a message-only window so post()/call() still work.
            api.register_class("GridTileUIHost", self._host_message)
            self.hwnd = api.create_window("GridTileUIHost", "GridTile UI",
                                         style=0, message_only=True)
        if self._winbtn_factory:
            try:
                self.winbtns = self._winbtn_factory(scale)
            except Exception as exc:
                log(f"caption buttons unavailable: {exc!r}")
                self.winbtns = None
        return bool(self.hwnd)

    def on_stop(self) -> None:
        if self.winbtns:
            self.winbtns.clear()
        if self.button:
            self.button.destroy()
        if self.overlays:
            self.overlays.dismiss_all()

    def owns_message(self, msg) -> bool:
        # WM_TIMER for overlays is dispatched by DefWindowProc to their own
        # window procedures, so nothing extra is needed here.
        return False

    def _host_message(self, hwnd, msg, wparam, lparam):
        msg = int(msg)
        if msg in (api.WM_DESTROY, api.WM_TIMER):
            return 0
        if msg == api.WM_ERASEBKGND:
            return 1
        return api.user32.DefWindowProcW(api.h(hwnd), msg, wparam, lparam)

    # ------------------------------------------------------------ public api
    def tile_count(self, count: int) -> None:
        if self.button:
            self.post(lambda: self.button.set_count(count))

    def preview(self, cells, area, ms: int) -> None:
        if self.overlays:
            self.post(lambda: self.overlays.show_cells(cells, area, ms))

    def toast(self, text: str, ms: int = 1500) -> None:
        if self.overlays:
            self.post(lambda: self.overlays.show_toast(text, ms))

    def move_button(self, corner: str | None = None) -> None:
        if self.button:
            self.post(lambda: self.button.reposition(corner))

    def button_visible(self, visible: bool) -> None:
        if self.button:
            self.post(lambda: self.button.set_visible(visible))
