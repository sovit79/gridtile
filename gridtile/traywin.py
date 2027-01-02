"""System tray icon on shell32 (no pystray) plus a native context menu.

The icon lives on a message-only window owned by a MessageThread. Left click
tiles immediately; right click opens a real Win32 popup menu so it feels like
every other Windows 11 tray app.
"""

from __future__ import annotations

import ctypes

from PIL import Image

from . import winapi as api
from .config import log

shell32 = ctypes.WinDLL("shell32", use_last_error=True)

WM_TRAY = 0x0800
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_GUID = 0x00000020

# Fixed identity for the tray icon (NIF_GUID). The shell keys a tray entry by
# (hWnd, uID); a process that dies without NIM_DELETE leaves a ghost entry and
# the next launch adds another icon beside it. With a stable GUID the icon
# belongs to the app, so a stale entry can be removed and replaced.
TRAY_GUID = bytes([
    0x2E, 0x0B, 0x4D, 0x8F, 0x1A, 0x6C, 0x57, 0x4A,
    0x9E, 0x2B, 0x2D, 0x5A, 0x71, 0x3D, 0x01, 0xA4,
])

TPM_RETURNCMD = 0x0100
TPM_RIGHTBUTTON = 0x0002
MF_STRING = 0x0000
MF_SEPARATOR = 0x0010
MF_CHECKED = 0x0008
MF_GRAYED = 0x0001

ID_TILE = 1
ID_UNDO = 2
ID_LAYOUT = 3
ID_ORDER = 4
ID_CORNER = 5
ID_PREVIEW = 6
ID_BUTTON = 7
ID_RESTART = 8
ID_QUIT = 9
ID_WINBTN = 10
ID_SCOPE = 11

CLASS = "GridTileTrayWindow"


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", api.wintypes.DWORD),
        ("hWnd", api.HWND_T),
        ("uID", api.wintypes.UINT),
        ("uFlags", api.wintypes.UINT),
        ("uCallbackMessage", api.wintypes.UINT),
        ("hIcon", ctypes.c_void_p),
        ("szTip", api.wintypes.WCHAR * 128),
        ("dwState", api.wintypes.DWORD),
        ("dwStateMask", api.wintypes.DWORD),
        ("szInfo", api.wintypes.WCHAR * 256),
        ("uVersion", api.wintypes.UINT),
        ("szInfoTitle", api.wintypes.WCHAR * 64),
        ("dwInfoFlags", api.wintypes.DWORD),
        ("guidItem", ctypes.c_byte * 16),
        ("hIconBig", ctypes.c_void_p),
    ]


shell32.Shell_NotifyIconW.argtypes = [api.wintypes.DWORD,
                                     ctypes.POINTER(NOTIFYICONDATAW)]
shell32.Shell_NotifyIconW.restype = api.wintypes.BOOL
api.user32.CreateIconFromResourceEx.argtypes = [
    ctypes.c_void_p, api.wintypes.DWORD, api.wintypes.BOOL, api.wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, api.wintypes.UINT,
]
api.user32.CreateIconFromResourceEx.restype = ctypes.c_void_p


def make_icon_image(size: int = 32) -> Image.Image:
    """The tray glyph: a rounded 2x2 tile grid on a blue badge."""
    from PIL import ImageDraw

    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([1, 1, size - 2, size - 2], radius=max(3, size // 5),
                           fill=(37, 99, 235, 255))
    inset = max(4, size // 5)
    gap = max(2, size // 14)
    cell = (size - 2 * inset - gap) / 2
    light = (240, 246, 255, 238)
    for row in range(2):
        for column in range(2):
            x0 = inset + column * (cell + gap)
            y0 = inset + row * (cell + gap)
            draw.rounded_rectangle([x0, y0, x0 + cell, y0 + cell],
                                   radius=max(1, size // 22), fill=light)
    return image


def icon_from_image(image: Image.Image, size: int) -> int:
    """Convert a PIL RGBA image into an HICON (0 on failure).

    Uses CreateIconIndirect with a 32-bpp colour DIB and a 1-bpp AND mask
    derived from the alpha channel. The older CreateIconFromResourceEx
    shortcut silently returned NULL here (bad biPlanes in the hand-rolled
    BITMAPINFOHEADER), which is why the tray showed a blank icon.
    """
    if image.size != (size, size):
        resample = getattr(Image, "Resampling", Image)
        image = image.resize((size, size), resample.LANCZOS)
    rgba = image.convert("RGBA").tobytes("raw", "BGRA")

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", api.wintypes.DWORD), ("biWidth", ctypes.c_long),
            ("biHeight", ctypes.c_long), ("biPlanes", api.wintypes.WORD),
            ("biBitCount", api.wintypes.WORD),
            ("biCompression", api.wintypes.DWORD),
            ("biSizeImage", api.wintypes.DWORD),
            ("biXPelsPerMeter", ctypes.c_long),
            ("biYPelsPerMeter", ctypes.c_long),
            ("biClrUsed", api.wintypes.DWORD),
            ("biClrImportant", api.wintypes.DWORD),
        ]

    class ICONINFO(ctypes.Structure):
        _fields_ = [
            ("fIcon", api.wintypes.BOOL),
            ("xHotspot", api.wintypes.DWORD),
            ("yHotspot", api.wintypes.DWORD),
            ("hbmMask", api.wintypes.HBITMAP),
            ("hbmColor", api.wintypes.HBITMAP),
        ]

    user32 = api.user32
    gdi32 = ctypes.windll.gdi32
    gdi32.CreateDIBSection.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(BITMAPINFOHEADER),
        api.wintypes.UINT, ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_void_p, api.wintypes.UINT,
    ]
    gdi32.CreateDIBSection.restype = api.wintypes.HBITMAP
    gdi32.CreateBitmap.argtypes = [ctypes.c_int, ctypes.c_int,
                                   api.wintypes.UINT, api.wintypes.UINT,
                                   ctypes.c_void_p]
    gdi32.CreateBitmap.restype = api.wintypes.HBITMAP
    gdi32.DeleteObject.argtypes = [ctypes.c_void_p]
    user32.CreateIconIndirect.argtypes = [ctypes.POINTER(ICONINFO)]
    user32.CreateIconIndirect.restype = ctypes.c_void_p

    hdc = user32.GetDC(None)
    try:
        # Top-down 32-bpp colour DIB: BGRA bytes straight from PIL.
        header = BITMAPINFOHEADER()
        header.biSize = ctypes.sizeof(header)
        header.biWidth = size
        header.biHeight = -size          # top-down
        header.biPlanes = 1
        header.biBitCount = 32
        pixels = ctypes.c_void_p()
        hbm_color = gdi32.CreateDIBSection(hdc, ctypes.byref(header), 0,
                                           ctypes.byref(pixels), None, 0)
        if not hbm_color or not pixels:
            return 0
        row_bytes = size * 4
        src = rgba
        base = pixels.value
        if not base:
            gdi32.DeleteObject(hbm_color)
            return 0
        for row in range(size):
            ctypes.memmove(base + row * row_bytes,
                           src[row * row_bytes:(row + 1) * row_bytes],
                           row_bytes)

        # AND mask, bottom-up like CreateBitmap wants it: a bit is set only
        # where the source pixel is fully transparent.
        stride = ((size + 31) // 32) * 4
        mask = bytearray(stride * size)
        for y in range(size):                 # mask row 0 = bottom row
            source_row = size - 1 - y
            for x in range(size):
                alpha = src[(source_row * size + x) * 4 + 3]
                if alpha == 0:
                    mask[y * stride + (x >> 3)] |= 0x80 >> (x & 7)
        hbm_mask = gdi32.CreateBitmap(size, size, 1, 1,
                                      ctypes.cast(ctypes.create_string_buffer(
                                          bytes(mask), len(mask)),
                                          ctypes.c_void_p))
        if not hbm_mask:
            gdi32.DeleteObject(hbm_color)
            return 0

        info = ICONINFO(1, 0, 0, hbm_mask, hbm_color)
        handle = user32.CreateIconIndirect(ctypes.byref(info))
        gdi32.DeleteObject(hbm_mask)
        gdi32.DeleteObject(hbm_color)
        return api.as_handle(handle) or 0
    finally:
        user32.ReleaseDC(None, hdc)


class TrayIcon(api.MessageThread):
    """Tray presence with a native context menu."""

    def __init__(self, actions: dict, *, tooltip: str = "GridTile") -> None:
        super().__init__("GridTileTray")
        self.actions = actions
        self.tooltip = tooltip
        self.icon = 0
        self.added = False
        self.state = {"preview": True, "button": True, "winbtn": True,
                      "scope": "the focused screen", "layout": "balanced",
                      "order": "zorder", "corner": "top-right"}
        self._proc = None
        self._taskbar_created = 0

    # ------------------------------------------------------- MessageThread
    def on_start(self) -> bool:
        self._proc = api.WNDPROC(self._message)
        api.register_class(CLASS, self._proc, cursor=None, style=0)
        # Hidden top-level window (not HWND_MESSAGE) so we receive the
        # TaskbarCreated broadcast when explorer.exe restarts.
        self.hwnd = api.create_window(CLASS, "GridTile tray", style=0)
        self._taskbar_created = int(
            api.user32.RegisterWindowMessageW("TaskbarCreated") or 0
        )
        self.icon = self._make_icon()
        self.added = self._add_icon()
        if not self.added:
            log("Shell_NotifyIcon(NIM_ADD) failed")
        return bool(self.hwnd)

    def on_stop(self) -> None:
        if self.hwnd:
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._data()))
        if self.icon:
            api.user32.DestroyIcon(self.icon)
            self.icon = 0
        api.destroy_window(self.hwnd)

    def owns_message(self, msg) -> bool:
        if int(msg.message) == WM_TRAY:
            self._on_event(int(msg.lParam) & 0xFFFF)
            return True
        return False

    def _message(self, hwnd, msg, wparam, lparam):
        msg = int(msg)
        if msg == WM_TRAY:
            self._on_event(int(lparam) & 0xFFFF)
            return 0
        if self._taskbar_created and msg == self._taskbar_created:
            self.added = self._add_icon()
            return 0
        if msg == api.WM_DESTROY:
            return 0
        return api.user32.DefWindowProcW(api.h(hwnd), msg, wparam, lparam)

    # ---------------------------------------------------------------- icon
    def _make_icon(self) -> int:
        size = api.user32.GetSystemMetrics(api.SM_CXSMICON) or 32
        try:
            return icon_from_image(make_icon_image(size), size)
        except Exception as exc:
            log(f"tray icon creation failed: {exc!r}")
            return 0

    def _add_icon(self) -> bool:
        """Add the tray icon under its fixed GUID.

        A killed or crashed earlier process leaves a ghost entry with the same
        GUID, and NIM_ADD fails while that entry exists. Delete the stale entry
        once and add again so a relaunch never leaves two icons behind.
        """
        data = self._data()
        if shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(data)):
            return True
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(data))
        return bool(shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(data)))

    def _data(self) -> NOTIFYICONDATAW:
        data = NOTIFYICONDATAW()
        data.cbSize = ctypes.sizeof(data)
        data.hWnd = api.h(self.hwnd)
        data.uID = 0
        data.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_GUID
        data.uCallbackMessage = WM_TRAY
        data.hIcon = self.icon
        data.szTip = self.tooltip[:127]
        ctypes.memmove(ctypes.addressof(data.guidItem), TRAY_GUID,
                       len(TRAY_GUID))
        return data

    def refresh(self, *, tooltip: str | None = None, state: dict | None = None) -> None:
        """Update the tip and menu state. Safe from any thread."""
        if tooltip:
            self.tooltip = tooltip
        if state:
            self.state.update(state)
        if self.ok:
            self.post(lambda: shell32.Shell_NotifyIconW(
                NIM_MODIFY, ctypes.byref(self._data())))

    # ------------------------------------------------------------ behaviour
    def _on_event(self, event: int) -> None:
        if event == api.WM_LBUTTONUP:
            self._invoke("tile")
        elif event in (api.WM_RBUTTONUP, api.WM_RBUTTONDBLCLK):
            self._show_menu()

    def _invoke(self, name: str) -> None:
        callback = self.actions.get(name)
        if not callback:
            return
        try:
            callback()
        except Exception as exc:
            log(f"tray action {name} failed: {exc!r}")

    def _show_menu(self) -> None:
        menu = api.as_handle(api.user32.CreatePopupMenu())
        if not menu:
            return

        def item(label: str, ident: int, *, checked=False, enabled=True) -> None:
            flags = MF_STRING
            if checked:
                flags |= MF_CHECKED
            if not enabled:
                flags |= MF_GRAYED
            api.user32.AppendMenuW(api.h(menu), flags, ident, label)

        def divider() -> None:
            api.user32.AppendMenuW(api.h(menu), MF_SEPARATOR, 0, None)

        item("Tile windows now", ID_TILE)
        item("Undo last tile", ID_UNDO,
             enabled=self.actions.get("undo") is not None)
        divider()
        item(f"Layout: {self.state['layout']}  (click to switch)", ID_LAYOUT)
        item(f"Cell order: {self.state['order']}  (click to switch)", ID_ORDER)
        item(f"Tile on: {self.state.get('scope', 'the focused screen')}"
             "  (click to switch)", ID_SCOPE)
        item(f"Button corner: {self.state['corner']}  (click to move)", ID_CORNER)
        item("Ghost grid preview", ID_PREVIEW, checked=bool(self.state["preview"]))
        item("Buttons on every window", ID_WINBTN,
             checked=bool(self.state.get("winbtn", True)))
        item("Floating button", ID_BUTTON, checked=bool(self.state["button"]))
        divider()
        item("Restart GridTile", ID_RESTART)
        item("Quit GridTile", ID_QUIT)

        x, y = api.cursor_pos()
        # TrackPopupMenu needs the owner in the foreground or the menu will not
        # dismiss when the user clicks elsewhere.
        api.user32.SetForegroundWindow(api.h(self.hwnd))
        choice = api.user32.TrackPopupMenu(
            api.h(menu), TPM_RETURNCMD | TPM_RIGHTBUTTON, x, y, 0,
            api.h(self.hwnd), None,
        )
        api.user32.DestroyMenu(api.h(menu))
        api.user32.PostMessageW(api.h(self.hwnd), api.WM_NULL, 0, 0)
        if choice:
            self._dispatch(int(choice))

    def _dispatch(self, choice: int) -> None:
        target = {
            ID_TILE: "tile",
            ID_UNDO: "undo",
            ID_LAYOUT: "cycle_layout",
            ID_ORDER: "cycle_order",
            ID_CORNER: "cycle_corner",
            ID_PREVIEW: "toggle_preview",
            ID_BUTTON: "toggle_button",
            ID_WINBTN: "toggle_winbtn",
            ID_SCOPE: "cycle_scope",
            ID_RESTART: "restart",
            ID_QUIT: "quit",
        }.get(int(choice))
        if target:
            self._invoke(target)
