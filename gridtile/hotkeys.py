"""Global hotkeys via RegisterHotKey on a dedicated pump thread.

RegisterHotKey delivers WM_HOTKEY to the thread that registered it, so one
MessageThread owns both the registration and the dispatch. Bind calls are
marshalled onto that thread through winapi.MessageThread.call, which keeps all
Win32 usage on a single thread.
"""

from __future__ import annotations

import ctypes

from . import winapi as api
from .config import log

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

VIRTUAL_KEYS: dict[str, int] = {}
for _letter in "abcdefghijklmnopqrstuvwxyz":
    VIRTUAL_KEYS[_letter] = ord(_letter.upper())
for _digit in "0123456789":
    VIRTUAL_KEYS[_digit] = ord(_digit)
VIRTUAL_KEYS.update({
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73, "f5": 0x74, "f6": 0x75,
    "f7": 0x76, "f8": 0x77, "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
    "space": 0x20, "enter": 0x0D, "return": 0x0D, "tab": 0x09,
    "esc": 0x1B, "escape": 0x1B, "backspace": 0x08, "delete": 0x2E,
    "insert": 0x2D, "home": 0x24, "end": 0x23,
    "pageup": 0x21, "prior": 0x21, "pagedown": 0x22, "next": 0x22,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "printscreen": 0x2C, "capslock": 0x14, "numlock": 0x90,
    "=": 0xBB, "plus": 0xBB, "-": 0xBD, "_": 0xBD, "[": 0xDB, "]": 0xDD,
    "\\": 0xDC, ";": 0xBA, "'": 0xDE, ",": 0xBC, ".": 0xBE, "/": 0xBF,
    "`": 0xC0,
})

_MODIFIERS = {
    "win": MOD_WIN, "windows": MOD_WIN, "cmd": MOD_WIN, "super": MOD_WIN,
    "ctrl": MOD_CONTROL, "control": MOD_CONTROL,
    "alt": MOD_ALT, "menu": MOD_ALT, "option": MOD_ALT,
    "shift": MOD_SHIFT, "shft": MOD_SHIFT,
}

_PRETTY = {
    0x20: "Space", 0x0D: "Enter", 0x09: "Tab", 0x1B: "Esc", 0x08: "Backspace",
    0x2E: "Delete", 0x24: "Home", 0x23: "End", 0x21: "PageUp", 0x22: "PageDown",
    0x25: "Left", 0x26: "Up", 0x27: "Right", 0x28: "Down",
}


class HotkeyError(ValueError):
    """A hotkey string could not be parsed or could not be registered."""


def parse_spec(spec: str) -> tuple[int, int]:
    """Convert "win+ctrl+g" (or "win-ctrl-g" / "ctrl+alt+-") into (mods, vk)."""
    text = str(spec).strip()
    if "+" in text:
        parts = [p.strip().lower() for p in text.split("+")]
    else:
        parts = [p.strip().lower() for p in text.split("-")]
    parts = [p for p in parts if p]
    if not parts:
        raise HotkeyError("empty hotkey")
    mods = MOD_NOREPEAT
    key: int | None = None
    for part in parts:
        if part in _MODIFIERS:
            mods |= _MODIFIERS[part]
        elif part in VIRTUAL_KEYS:
            key = VIRTUAL_KEYS[part]
        else:
            raise HotkeyError(f"unknown key {part!r}")
    if key is None:
        raise HotkeyError("no ordinary key in spec")
    if not (mods & (MOD_ALT | MOD_CONTROL | MOD_WIN | MOD_SHIFT)):
        raise HotkeyError("at least one modifier is required")
    return (mods, key)


def format_spec(mods: int, vk: int) -> str:
    """Render a registration back into readable form for menus and tooltips."""
    names = []
    if mods & MOD_WIN:
        names.append("Win")
    if mods & MOD_CONTROL:
        names.append("Ctrl")
    if mods & MOD_ALT:
        names.append("Alt")
    if mods & MOD_SHIFT:
        names.append("Shift")
    if vk in _PRETTY:
        names.append(_PRETTY[vk])
    elif 0x41 <= vk <= 0x5A:
        names.append(chr(vk))
    elif 0x70 <= vk <= 0x7B:
        names.append(f"F{vk - 0x6F}")
    elif 0x30 <= vk <= 0x39:
        names.append(chr(vk))
    else:
        names.append(f"vk{vk:02X}")
    return "+".join(names)


def describe(spec: str) -> str:
    """Normalise a user-supplied spec, e.g. "win-ctrl-g" -> "Win+Ctrl+G"."""
    try:
        mods, vk = parse_spec(spec)
    except HotkeyError:
        return spec
    return format_spec(mods, vk)


class HotkeyManager(api.MessageThread):
    """Register hotkeys and dispatch them to Python callbacks."""

    def __init__(self) -> None:
        super().__init__("GridTileHotkeys")
        self._by_id: dict[int, tuple] = {}
        self._idents: dict[str, int] = {}
        self._specs: dict[str, str] = {}
        self._next = 1
        self._host = 0
        self._proc = None

    def on_start(self) -> bool:
        api.user32.RegisterHotKey.argtypes = [api.HWND_T, ctypes.c_int,
                                             api.wintypes.UINT, api.wintypes.UINT]
        api.user32.RegisterHotKey.restype = api.wintypes.BOOL
        api.user32.UnregisterHotKey.argtypes = [api.HWND_T, ctypes.c_int]
        api.user32.UnregisterHotKey.restype = api.wintypes.BOOL
        self._proc = api.WNDPROC(self._message)
        api.register_class("GridTileHotkeyWindow", self._proc, cursor=None)
        # Hotkeys register against a real window so WM_HOTKEY is dispatched
        # through a window procedure we control.
        self._host = api.create_window("GridTileHotkeyWindow", "GridTile hotkeys",
                                      style=0)
        self.hwnd = self._host
        return bool(self._host)

    def on_stop(self) -> None:
        for ident in list(self._by_id):
            api.user32.UnregisterHotKey(api.h(self._host), ident)
        self._by_id.clear()
        api.destroy_window(self._host)
        self._host = 0

    def owns_message(self, msg) -> bool:
        if int(msg.message) == api.WM_HOTKEY:
            self._fire(int(msg.wParam))
            return True
        return False

    def _message(self, hwnd, msg, wparam, lparam):
        msg = int(msg)
        if msg == api.WM_HOTKEY:
            self._fire(int(wparam))
            return 0
        if msg == api.WM_DESTROY:
            return 0
        if msg == api.WM_ERASEBKGND:
            return 1
        return api.user32.DefWindowProcW(api.h(hwnd), msg, wparam, lparam)

    # ----------------------------------------------------------------- api
    def bind(self, name: str, spec: str, callback) -> str:
        """Register *spec* under *name*. Raises HotkeyError on failure."""
        mods, vk = parse_spec(spec)  # validate before touching the thread

        def work() -> int:
            old_ident = self._idents.get(name)
            if old_ident is not None:
                api.user32.UnregisterHotKey(api.h(self._host), old_ident)
                self._by_id.pop(old_ident, None)
                self._idents.pop(name, None)
                self._specs.pop(name, None)
            ident = self._next
            self._next += 1
            ok = api.user32.RegisterHotKey(api.h(self._host), ident, mods, vk)
            if not ok:
                code = ctypes.get_last_error()
                raise HotkeyError(
                    f"{describe(spec)} is already used by another app (os error {code})"
                )
            self._by_id[ident] = (name, callback, spec)
            self._idents[name] = ident
            self._specs[name] = spec
            return ident

        self.call(work)
        return format_spec(mods, vk)

    def bind_any(self, name: str, specs, callback) -> tuple[str, str]:
        """Try each spec in turn until one registers.

        Windows reserves a moving set of Win+ combos and other utilities grab
        the rest, so a default that works on one machine can be blocked on
        another. Returns (bound_spec, readable_form); raises HotkeyError only
        when every candidate is taken.
        """
        errors: list[str] = []
        for spec in specs:
            if not spec:
                continue
            try:
                return (spec, self.bind(name, spec, callback))
            except HotkeyError as exc:
                errors.append(str(exc))
        raise HotkeyError("; ".join(errors) or "no hotkey candidates")

    def rebind(self, name: str, spec: str, callback) -> str:
        """Replace a binding, freeing the old registration first."""
        self.unbind(name)
        return self.bind(name, spec, callback)

    def unbind(self, name: str) -> None:
        ident = self._idents.get(name)
        self._specs.pop(name, None)
        self._idents.pop(name, None)
        if ident is None or not self._host:
            return
        try:
            self.call(lambda: self._drop(ident))
        except RuntimeError:
            pass

    def _drop(self, ident: int) -> None:
        api.user32.UnregisterHotKey(api.h(self._host), ident)
        self._by_id.pop(ident, None)

    def bound(self) -> dict[str, str]:
        return dict(self._specs)

    def _fire(self, ident: int) -> None:
        entry = self._by_id.get(ident)
        if not entry:
            return
        name, callback, spec = entry
        log(f"hotkey {name} ({describe(spec)})")
        try:
            callback()
        except Exception as exc:
            log(f"hotkey {name} handler failed: {exc!r}")
