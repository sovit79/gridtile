"""Per-window caption buttons: one GridTile glyph in every window's caption.

The floating master button docks at one corner; this module attaches a small
flat button to EVERY tilable window, positioned exactly one caption-button
slot left of that window's minimise button, painted to match the native
Win11 caption glyphs (thin four-pane window outline, hover plate only).

The host lives on the UI thread: ``sync(targets)`` is called periodically
with the current window list; it creates, moves, restyles and destroys
buttons to match. Clicking any button runs the same one-button chain
(press = tile, press again = flip, double = restore).
"""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

from . import winapi as api
from .config import log
from .overlay import CaptionTheme, caption_slot, draw_caption_button

WINBTN_CLASS = "GridTileWinButton"
MAX_BUTTONS = 48

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_ASYNCWINDOWPOS = 0x4000

# Win32 event ids we mirror in z-order (window-level object events).
EVENT_SYSTEM_FOREGROUND = 0x0003
EVENT_OBJECT_SHOW = 0x8002
EVENT_OBJECT_HIDE = 0x8003
EVENT_OBJECT_REORDER = 0x8004
EVENT_OBJECT_FOCUS = 0x8005
EVENT_OBJECT_LOCATIONCHANGE = 0x8007

WINEVENTPROC = ctypes.WINFUNCTYPE(
    None, ctypes.c_void_p, wintypes.DWORD, wintypes.HWND, ctypes.c_long,
    ctypes.c_long, wintypes.DWORD, wintypes.DWORD)

user32 = api.user32
user32.SetWinEventHook.restype = ctypes.c_void_p
user32.SetWinEventHook.argtypes = [
    wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, WINEVENTPROC,
    wintypes.DWORD, wintypes.DWORD, wintypes.DWORD]
user32.UnhookWinEvent.argtypes = [ctypes.c_void_p]

_DARK_SAMPLE_INTERVAL = 4.0


class _Button:
    """One layered caption button bound to a target window."""

    __slots__ = ("target", "hwnd", "slot", "scale", "state", "dark",
                 "dark_checked_at", "hover_tracked", "host", "pending_up")

    def __init__(self, host: "WindowButtonHost", target: int,
                 scale: float) -> None:
        self.host = host
        self.target = target
        self.hwnd = 0
        self.slot = (0, 0, 0, 0)
        self.scale = scale
        self.state = "idle"
        self.dark = False
        self.dark_checked_at = 0.0
        self.hover_tracked = False
        self.pending_up = False

    def create(self) -> bool:
        # NOT topmost: stack immediately above its target window so any
        # window raised in front of the target also covers this button.
        self.hwnd = api.create_layered_window(
            WINBTN_CLASS, "GridTile", click_through=False, topmost=False)
        if not self.hwnd:
            return False
        self.restack()
        self.paint()
        return True

    def restack(self) -> None:
        """Keep the button immediately above its target in the normal z band.

        In SetWindowPos, hWndInsertAfter is the window *above* the moved
        window. Passing the target itself hides the button behind it; passing
        GetWindow(target, GW_HWNDPREV) places the button directly above the
        target while staying behind any window raised in front of the target.
        """
        if not self.hwnd or not api.user32.IsWindow(api.h(self.target)):
            return
        x, y, w, h = self.slot
        prev = api.as_handle(api.user32.GetWindow(api.h(self.target),
                                                  api.GW_HWNDPREV))
        flags = SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS
        if prev == self.hwnd:
            flags |= SWP_NOZORDER
            insert = None
        else:
            insert = api.h(prev) if prev else None
        user32.SetWindowPos(api.h(self.hwnd), insert, x, y, w, h, flags)

    def destroy(self) -> None:
        if self.hwnd:
            api.destroy_window(self.hwnd)
            self.hwnd = 0

    def move(self, slot) -> None:
        if not self.hwnd:
            return
        if slot != self.slot:
            self.slot = slot
            self.restack()
        self.paint()

    def paint(self) -> None:
        if not self.hwnd:
            return
        _x, _y, wpx, hpx = self.slot
        image = draw_caption_button(wpx, hpx, self.state, self.dark,
                                    self.scale, self.host.theme)
        if not api.blit_image(self.hwnd, image, self.slot[0], self.slot[1]):
            log(f"caption blit failed hwnd={self.hwnd} slot={self.slot} "
                f"gle={ctypes.get_last_error()}")

    # ---------------------------------------------------------------- input
    def message(self, hwnd, msg, wparam, lparam) -> int:
        msg = int(msg)
        if msg == 0x0113:  # WM_TIMER: second chance at the first paint
            api.user32.KillTimer(api.h(hwnd), 1)
            self.paint()
            return 0
        if msg == api.WM_MOUSEMOVE:
            if self.state != "hover":
                self.state = "hover"
                self.paint()
            if not self.hover_tracked:
                self.hover_tracked = True
                api.start_mouse_leave_tracking(self.hwnd)
            return 0
        if msg == api.WM_MOUSELEAVE:
            self.hover_tracked = False
            if self.state != "idle":
                self.state = "idle"
                self.paint()
            return 0
        if msg == api.WM_LBUTTONDOWN:
            if self.state != "press":
                self.state = "press"
                self.paint()
            return 0
        if msg == api.WM_LBUTTONUP:
            if self.pending_up:  # trailing UP of a double click
                self.pending_up = False
                self.state = "hover"
                self.paint()
                return 0
            self.state = "hover"
            self.paint()
            self.host.on_click(self.target)
            return 0
        if msg == api.WM_LBUTTONDBLCLK:
            self.pending_up = True
            self.state = "hover"
            self.paint()
            self.host.on_double(self.target)
            return 0
        if msg == api.WM_RBUTTONUP:
            self.host.on_menu(self.target)
            return 0
        return api.user32.DefWindowProcW(api.h(hwnd), msg, wparam, lparam)


class WindowButtonHost:
    """Owns every caption button; call sync() from the UI thread."""

    def __init__(self, on_click, on_double, on_menu, scale: float,
                 theme: CaptionTheme | None = None) -> None:
        self.on_click = on_click
        self.on_double = on_double
        self.on_menu = on_menu
        self.scale = max(1.0, float(scale))
        self.theme = theme or CaptionTheme()
        self.buttons: dict[int, _Button] = {}
        self._proc = None
        self._evt = None
        self._hooks: list[int] = []
        self.enabled = True

    # --------------------------------------------------------- z-order hooks
    def _install_hooks(self) -> None:
        if self._hooks:
            return
        self._evt = WINEVENTPROC(self._on_win_event)
        flags = 0x0 | 0x2  # OUTOFCONTEXT | SKIPOWNPROCESS
        for lo, hi in ((EVENT_SYSTEM_FOREGROUND, EVENT_SYSTEM_FOREGROUND),
                       (EVENT_OBJECT_SHOW, EVENT_OBJECT_LOCATIONCHANGE)):
            handle = user32.SetWinEventHook(lo, hi, None, self._evt, 0, 0, flags)
            if handle:
                self._hooks.append(handle)

    def _remove_hooks(self) -> None:
        for handle in self._hooks:
            user32.UnhookWinEvent(handle)
        self._hooks.clear()

    def _on_win_event(self, _hook, event, hwnd, obj, child, _thread, _time):
        # Runs on this (UI) thread between messages. Ignore child/caret events.
        if obj != 0 or child != 0:
            return
        try:
            target = int(hwnd or 0)
            if event == EVENT_OBJECT_LOCATIONCHANGE:
                btn = self.buttons.get(target)
                if btn:
                    btn.restack()
            elif event in (EVENT_SYSTEM_FOREGROUND, EVENT_OBJECT_REORDER,
                           EVENT_OBJECT_SHOW, EVENT_OBJECT_FOCUS):
                btn = self.buttons.get(target)
                if btn:
                    btn.restack()
                elif event in (EVENT_SYSTEM_FOREGROUND, EVENT_OBJECT_REORDER):
                    for b in self.buttons.values():
                        b.restack()
        except Exception:
            pass

    def _ensure_class(self) -> None:
        if self._proc is None:
            self._proc = api.WNDPROC(self._message)
            api.register_class(WINBTN_CLASS, self._proc, cursor=None)

    def _message(self, hwnd, msg, wparam, lparam):
        # Route to the button that owns this layered window.
        key = api.as_handle(hwnd)
        for btn in self.buttons.values():
            if btn.hwnd == key:
                return btn.message(hwnd, msg, wparam, lparam)
        return api.user32.DefWindowProcW(api.h(hwnd), msg, wparam, lparam)

    # ------------------------------------------------------------------ sync
    def sync(self, windows: list) -> None:
        """Match the live buttons to *windows* (a list of WindowInfo)."""
        if not self.enabled:
            self.clear()
            return
        self._ensure_class()
        self._install_hooks()
        now = time.monotonic()
        wanted: dict[int, tuple[tuple, float]] = {}
        for win in windows[:MAX_BUTTONS]:
            if win.minimized or win.width < 200 or win.height < 120:
                continue
            bounds = win.bounds or win.rect
            scale = api.dpi_scale_for_window(win.hwnd)
            wanted[win.hwnd] = (caption_slot(bounds, scale, self.theme), scale)

        for hwnd, btn in list(self.buttons.items()):
            if hwnd not in wanted:
                btn.destroy()
                del self.buttons[hwnd]

        for hwnd, (slot, scale) in wanted.items():
            btn = self.buttons.get(hwnd)
            if btn is None:
                if not api.user32.IsWindow(api.h(hwnd)):
                    continue
                btn = _Button(self, hwnd, scale)
                btn.slot = slot
                btn.dark = self._sample_dark_title(slot)
                btn.dark_checked_at = now
                if btn.create():
                    self.buttons[hwnd] = btn
                    # A layered window is not repainted on the screen DC by
                    # GDI BitBlt until it settles; paint twice so DWM and any
                    # screen capture agree on the final content.
                    self._repaint_later(btn)
                else:
                    btn.destroy()
                    continue
            else:
                slot_changed = slot != btn.slot or scale != btn.scale
                btn.scale = scale
                if slot_changed or (now - btn.dark_checked_at >= _DARK_SAMPLE_INTERVAL):
                    btn.dark = self._sample_dark_title(slot)
                    btn.dark_checked_at = now
                btn.move(slot)

    def _repaint_later(self, btn) -> None:
        try:
            api.user32.SetTimer(api.h(btn.hwnd), 1, 60, None)
        except Exception:
            pass

    def clear(self) -> None:
        self._remove_hooks()
        for btn in self.buttons.values():
            btn.destroy()
        self.buttons.clear()

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def _sample_dark_title(slot) -> bool:
        """True when the caption behind the button is dark -> light glyph."""
        x, y, _w, _h = slot
        gdi = ctypes.windll.gdi32
        gdi.GetPixel.restype = wintypes.DWORD
        gdi.GetPixel.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        hdc = api.user32.GetDC(None)
        try:
            colour = gdi.GetPixel(hdc, int(x) - 14, int(y) + 15)
        finally:
            api.user32.ReleaseDC(None, hdc)
        if colour in (-1, 0xFFFFFFFF):  # GetPixel failure: assume dark
            return True
        r, g, b = colour & 0xFF, (colour >> 8) & 0xFF, (colour >> 16) & 0xFF
        return (0.299 * r + 0.587 * g + 0.114 * b) < 128
