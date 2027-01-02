"""Shared Win32 plumbing: correct ctypes prototypes, window classes, layered
windows and a reusable message-pump thread.

Centralised because three different threads (hotkeys, tray, overlays) all need
the same registration/pump dance, and getting a single argtype wrong turns into
an OverflowError deep in a background thread at runtime.
"""

from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes

# LRESULT / WPARAM / LPARAM are pointer-sized on x64; using c_long truncates
# handles and the -1 returned by WM_NCHITTEST.
LRESULT = ctypes.c_ssize_t
WPARAM_T = ctypes.c_size_t
LPARAM_T = ctypes.c_ssize_t
HWND_T = ctypes.c_void_p
HINSTANCE_T = ctypes.c_void_p

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WNDPROC = ctypes.WINFUNCTYPE(
    LRESULT, HWND_T, wintypes.UINT, WPARAM_T, LPARAM_T
)

# ----------------------------------------------------------------- constants
CS_DBLCLKS = 0x0008
GW_HWNDPREV = 3

WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
WS_CHILD = 0x40000000

WS_EX_LAYERED = 0x00080000
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TRANSPARENT = 0x00000020

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040

HWND_TOP = 0
HWND_TOPMOST = -1
HWND_MESSAGE = -3

WM_NULL = 0x0000
WM_DESTROY = 0x0002
WM_QUIT = 0x0012
WM_CLOSE = 0x0010
WM_COMMAND = 0x0111
WM_TIMER = 0x0113
WM_PAINT = 0x000F
WM_ERASEBKGND = 0x0014
WM_NCHITTEST = 0x0084
WM_SETCURSOR = 0x0321
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_RBUTTONDBLCLK = 0x0206
WM_MOUSELEAVE = 0x02A3
WM_HOTKEY = 0x0312
WM_APP_TASK = 0x8001
WM_APP_SHUTDOWN = 0x8002

HTTRANSPARENT = -1
TME_LEAVE = 0x0002

IDC_HAND = 32649
SM_CXSMICON = 49
LOGPIXELSX = 88

AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
ULW_ALPHA = 0x00000002
DIB_RGB_COLORS = 0
BI_RGB = 0


# ---------------------------------------------------------------- prototypes
class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class POINTL(POINT):
    pass


class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_ubyte),
        ("BlendFlags", ctypes.c_ubyte),
        ("SourceConstantAlpha", ctypes.c_ubyte),
        ("AlphaFormat", ctypes.c_ubyte),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", HINSTANCE_T),
        ("hIcon", ctypes.c_void_p),
        ("hCursor", ctypes.c_void_p),
        ("hbrBackground", ctypes.c_void_p),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", ctypes.c_void_p),
    ]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", HWND_T),
        ("message", wintypes.UINT),
        ("wParam", WPARAM_T),
        ("lParam", LPARAM_T),
        ("time", wintypes.DWORD),
        ("pt", POINT),
    ]


class TRACKMOUSEEVENT(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("hwndTrack", HWND_T),
        ("dwHoverTime", wintypes.DWORD),
    ]


def _declare() -> None:
    """Set every prototype we rely on. Ints convert to handles correctly only
    once argtypes say the parameter is a pointer."""
    u, g = user32, gdi32

    u.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
    u.RegisterClassExW.restype = wintypes.USHORT
    u.UnregisterClassW.argtypes = [wintypes.LPCWSTR, HINSTANCE_T]
    u.CreateWindowExW.argtypes = [
        wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        HWND_T, HWND_T, HINSTANCE_T, ctypes.c_void_p,
    ]
    u.CreateWindowExW.restype = HWND_T
    u.DefWindowProcW.argtypes = [HWND_T, wintypes.UINT, WPARAM_T, LPARAM_T]
    u.DefWindowProcW.restype = LRESULT
    u.DestroyWindow.argtypes = [HWND_T]
    u.PostQuitMessage.argtypes = [ctypes.c_int]

    u.SetWindowPos.argtypes = [
        HWND_T, HWND_T, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.UINT,
    ]
    u.SetWindowPos.restype = wintypes.BOOL
    u.ShowWindow.argtypes = [HWND_T, ctypes.c_int]
    u.IsWindow.argtypes = [HWND_T]
    u.SetForegroundWindow.argtypes = [HWND_T]
    u.GetForegroundWindow.restype = HWND_T
    u.GetWindow.argtypes = [HWND_T, wintypes.UINT]
    u.GetWindow.restype = HWND_T
    u.ValidateRect.argtypes = [HWND_T, ctypes.POINTER(RECT)]
    u.ValidateRect.restype = wintypes.BOOL
    u.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
    u.RegisterWindowMessageW.restype = wintypes.UINT
    if hasattr(u, "GetDpiForWindow"):
        u.GetDpiForWindow.argtypes = [HWND_T]
        u.GetDpiForWindow.restype = wintypes.UINT

    # Careful with the order here: UpdateLayeredWindow takes the BLENDFUNCTION
    # pointer *before* dwFlags. Swapping them hands GDI a small integer where it
    # expects a pointer, which fails with ERROR_INVALID_USER_BUFFER (998) and
    # leaves every layered window we own blank.
    u.UpdateLayeredWindow.argtypes = [
        HWND_T, ctypes.c_void_p, ctypes.POINTER(POINTL), ctypes.POINTER(SIZE),
        ctypes.c_void_p, ctypes.POINTER(POINTL), wintypes.DWORD,
        ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD,
    ]
    u.UpdateLayeredWindow.restype = wintypes.BOOL

    u.GetMessageW.argtypes = [ctypes.POINTER(MSG), HWND_T, wintypes.UINT,
                              wintypes.UINT]
    u.GetMessageW.restype = ctypes.c_int
    u.PeekMessageW.argtypes = [ctypes.POINTER(MSG), HWND_T, wintypes.UINT,
                               wintypes.UINT, wintypes.UINT]
    u.PeekMessageW.restype = wintypes.BOOL
    u.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
    u.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
    u.PostMessageW.argtypes = [HWND_T, wintypes.UINT, WPARAM_T, LPARAM_T]
    u.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, WPARAM_T,
                                     LPARAM_T]

    u.SetTimer.argtypes = [HWND_T, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
    u.SetTimer.restype = ctypes.c_size_t
    u.KillTimer.argtypes = [HWND_T, ctypes.c_size_t]

    u.LoadCursorW.argtypes = [HINSTANCE_T, ctypes.c_void_p]
    u.LoadCursorW.restype = ctypes.c_void_p
    u.SetCursor.argtypes = [ctypes.c_void_p]
    u.TrackMouseEvent.argtypes = [ctypes.POINTER(TRACKMOUSEEVENT)]
    u.SetCapture.argtypes = [HWND_T]
    u.SetCapture.restype = HWND_T
    u.ReleaseCapture.restype = wintypes.BOOL
    u.GetSystemMetrics.argtypes = [ctypes.c_int]
    u.GetSystemMetrics.restype = ctypes.c_int
    u.GetDC.argtypes = [HWND_T]
    u.GetDC.restype = ctypes.c_void_p
    u.ReleaseDC.argtypes = [HWND_T, ctypes.c_void_p]
    u.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    u.CreatePopupMenu.restype = ctypes.c_void_p
    u.CreateMenu.restype = ctypes.c_void_p
    u.AppendMenuW.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_size_t,
                              wintypes.LPCWSTR]
    u.TrackPopupMenu.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_int,
                                 ctypes.c_int, ctypes.c_int, HWND_T,
                                 ctypes.c_void_p]
    u.TrackPopupMenu.restype = ctypes.c_int
    u.DestroyMenu.argtypes = [ctypes.c_void_p]
    u.CreateIconFromResourceEx.argtypes = [ctypes.c_void_p, wintypes.DWORD,
                                          wintypes.BOOL, wintypes.DWORD,
                                          ctypes.c_int, ctypes.c_int,
                                          wintypes.UINT]
    u.CreateIconFromResourceEx.restype = ctypes.c_void_p
    u.DestroyIcon.argtypes = [ctypes.c_void_p]

    g.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
    g.CreateCompatibleDC.restype = ctypes.c_void_p
    g.CreateDIBSection.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
        ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p, wintypes.UINT,
    ]
    g.CreateDIBSection.restype = ctypes.c_void_p
    g.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    g.SelectObject.restype = ctypes.c_void_p
    g.DeleteObject.argtypes = [ctypes.c_void_p]
    g.DeleteDC.argtypes = [ctypes.c_void_p]
    g.GetDeviceCaps.argtypes = [ctypes.c_void_p, ctypes.c_int]
    g.GetDeviceCaps.restype = ctypes.c_int

    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = HINSTANCE_T
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD


_declare()


# ---------------------------------------------------------------- handle care
def as_handle(value) -> int:
    """Turn anything Win32 hands back for a handle into a plain int."""
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    try:
        return int(ctypes.cast(value, ctypes.c_void_p).value or 0)
    except (TypeError, ValueError):
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0


def h(value) -> ctypes.c_void_p:
    """Coerce an int handle back into a pointer for an argtype'd call."""
    return ctypes.c_void_p(as_handle(value))


def instance() -> int:
    return as_handle(kernel32.GetModuleHandleW(None))


def unpack_lparam(lparam) -> tuple[int, int]:
    """Split LPARAM into signed (x, y) mouse coordinates."""
    value = int(lparam) & 0xFFFFFFFF
    x = value & 0xFFFF
    y = (value >> 16) & 0xFFFF
    if x >= 0x8000:
        x -= 0x10000
    if y >= 0x8000:
        y -= 0x10000
    return (x, y)


# ------------------------------------------------------------------- classes
_registered: dict[str, WNDPROC] = {}


def register_class(class_name: str, wndproc, *, cursor: int | None = IDC_HAND,
                   style: int = CS_DBLCLKS) -> None:
    """Register a window class once per process.

    *wndproc* is a Python callable; the WNDPROC wrapper is kept alive in
    ``_registered`` for the life of the process, as the class cannot be
    unregistered while windows of it exist.
    """
    if class_name in _registered:
        return
    proc = wndproc if isinstance(wndproc, WNDPROC) else WNDPROC(wndproc)
    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(wc)
    wc.style = style
    wc.lpfnWndProc = proc
    wc.hInstance = instance()
    wc.hCursor = as_handle(user32.LoadCursorW(None, cursor)) if cursor else None
    wc.lpszClassName = class_name
    if not user32.RegisterClassExW(ctypes.byref(wc)):
        raise RuntimeError(f"RegisterClassExW({class_name}) failed "
                           f"(os error {ctypes.get_last_error()})")
    _registered[class_name] = proc


def create_window(class_name: str, title: str, *, style: int = WS_POPUP | WS_VISIBLE,
                  exstyle: int = 0, x: int = 0, y: int = 0, width: int = 1,
                  height: int = 1, parent=None, menu=None,
                  message_only: bool = False) -> int:
    if message_only:
        parent = ctypes.c_void_p(HWND_MESSAGE)
    handle = user32.CreateWindowExW(
        exstyle, class_name, title, style, x, y, width, height,
        h(parent) if parent is not None else None,
        h(menu) if menu is not None else None,
        instance(), None,
    )
    result = as_handle(handle)
    if not result:
        raise RuntimeError(f"CreateWindowExW({class_name}) failed "
                           f"(os error {ctypes.get_last_error()})")
    return result


def create_layered_window(class_name: str, title: str, *, click_through: bool,
                          topmost: bool = True) -> int:
    """A per-pixel-alpha popup owned by *class_name*."""
    exstyle = WS_EX_LAYERED | WS_EX_TOOLWINDOW
    if click_through:
        exstyle |= WS_EX_TRANSPARENT
    hwnd = create_window(class_name, title, exstyle=exstyle)
    if topmost:
        set_position(hwnd, topmost=True, move=False, size=False)
    return hwnd


def set_position(hwnd, x=None, y=None, width=None, height=None, *,
                 topmost: bool = False, move: bool = True, size: bool = True,
                 no_activate: bool = True, show: bool = False) -> bool:
    flags = 0
    if not move:
        flags |= SWP_NOMOVE
    if not size:
        flags |= SWP_NOSIZE
    if no_activate:
        flags |= SWP_NOACTIVATE
    if show:
        flags |= SWP_SHOWWINDOW
    if topmost:
        flags &= ~0  # z-order handled by hwndInsertBelow
    insert = HWND_TOPMOST if topmost else HWND_TOP
    return bool(user32.SetWindowPos(h(hwnd), ctypes.c_void_p(insert),
                                    int(x or 0), int(y or 0),
                                    int(width or 0), int(height or 0), flags))


def destroy_window(hwnd) -> None:
    if as_handle(hwnd):
        user32.DestroyWindow(h(hwnd))


def post_quit(hwnd=None) -> None:
    if hwnd is None:
        user32.PostQuitMessage(0)
    else:
        user32.PostMessageW(h(hwnd), WM_QUIT, 0, 0)


def cursor_pos() -> tuple[int, int]:
    point = POINT()
    user32.GetCursorPos(ctypes.byref(point))
    return (int(point.x), int(point.y))


def start_mouse_leave_tracking(hwnd) -> None:
    track = TRACKMOUSEEVENT()
    track.cbSize = ctypes.sizeof(track)
    track.dwFlags = TME_LEAVE
    track.hwndTrack = h(hwnd)
    user32.TrackMouseEvent(ctypes.byref(track))


def set_hand_cursor() -> None:
    user32.SetCursor(as_handle(user32.LoadCursorW(None, IDC_HAND)))


def dpi_scale() -> float:
    """Primary-monitor DPI scale so overlays match the desktop chrome."""
    dc = user32.GetDC(None)
    try:
        dpi = gdi32.GetDeviceCaps(dc, LOGPIXELSX) or 96
    finally:
        user32.ReleaseDC(None, dc)
    return max(1.0, dpi / 96.0)


def dpi_scale_for_window(hwnd: int) -> float:
    """Per-window DPI scale (falls back to primary monitor scale)."""
    if hwnd and hasattr(user32, "GetDpiForWindow"):
        try:
            dpi = int(user32.GetDpiForWindow(h(hwnd)) or 0)
            if dpi > 0:
                return max(1.0, dpi / 96.0)
        except Exception:
            pass
    return dpi_scale()


# ------------------------------------------------------- layered window paint
def premultiply_bgra(image) -> bytes:
    """Convert a PIL image to premultiplied BGRA bytes for UpdateLayeredWindow.

    Win32 AC_SRC_ALPHA requires RGB channels to be pre-multiplied by alpha;
    passing straight RGBA causes overbright halos and milky translucent plates.
    """
    if image.mode != "RGBA":
        image = image.convert("RGBA")
    return image.convert("RGBa").tobytes("raw", "BGRa")


def blit_image(hwnd, image, x: int, y: int) -> bool:
    """Push an RGBA PIL image onto a layered window at physical coordinates."""
    if image.mode != "RGBA":
        image = image.convert("RGBA")
    width, height = image.size
    if width < 1 or height < 1:
        return False

    screen_dc = user32.GetDC(None)
    mem_dc = gdi32.CreateCompatibleDC(screen_dc)
    info = BITMAPINFO()
    info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    info.bmiHeader.biWidth = width
    info.bmiHeader.biHeight = -height  # top-down DIB
    info.bmiHeader.biPlanes = 1
    info.bmiHeader.biBitCount = 32
    info.bmiHeader.biCompression = BI_RGB
    bits = ctypes.c_void_p()
    bitmap = gdi32.CreateDIBSection(
        mem_dc, ctypes.byref(info), DIB_RGB_COLORS, ctypes.byref(bits), None, 0
    )
    if not bitmap or not bits:
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(None, screen_dc)
        return False
    original = gdi32.SelectObject(mem_dc, bitmap)
    try:
        raw = premultiply_bgra(image)
        ctypes.memmove(bits, raw, len(raw))
        size = SIZE(width, height)
        source = POINTL(0, 0)
        destination = POINTL(int(x), int(y))
        blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
        ok = user32.UpdateLayeredWindow(
            h(hwnd), screen_dc, ctypes.byref(destination), ctypes.byref(size),
            mem_dc, ctypes.byref(source), 0, ctypes.byref(blend), ULW_ALPHA,
        )
    except Exception:
        ok = 0
    finally:
        if original:
            gdi32.SelectObject(mem_dc, original)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(None, screen_dc)
    return bool(ok)


# ------------------------------------------------------------ message thread
class MessageThread:
    """A thread that owns window messages and can run callables on itself.

    Subclasses implement :meth:`on_start` (register classes, create windows)
    and may override :meth:`on_stop`. Anything posted with :meth:`post` runs on
    the thread between messages, which is how the UI and hotkey code avoid
    touching Win32 objects from foreign threads.
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self.tid = 0
        self.ok = False
        self.hwnd = 0
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._tasks: list = []
        self._lock = threading.Lock()
        self._proc = None
        self._stop = threading.Event()

    # ----------------------------------------------------------------- life
    def start(self, timeout: float = 5.0) -> bool:
        if self._thread and self._thread.is_alive():
            return self.ok
        self._stop.clear()
        self._ready.clear()
        self.ok = False
        self._thread = threading.Thread(target=self._bootstrap, daemon=True,
                                        name=self.name)
        self._thread.start()
        if not self._ready.wait(timeout):
            return False
        return self.ok

    def stop(self, timeout: float = 2.0) -> None:
        self._stop.set()
        if self.hwnd:
            self.post(self._quit_pump)
        elif self.tid:
            user32.PostThreadMessageW(self.tid, WM_QUIT, 0, 0)
        # A thread may stop itself (the tray menu’s Restart calls
        # TrayIcon.stop() on the tray thread); joining the current thread
        # raises RuntimeError, so skip the join in that case.
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout)

    def _quit_pump(self) -> None:
        user32.PostQuitMessage(0)

    # ------------------------------------------------------------------ api
    def post(self, action) -> None:
        """Queue *action* to run on the thread. Never blocks."""
        with self._lock:
            self._tasks.append(action)
        if self.hwnd:
            user32.PostMessageW(h(self.hwnd), WM_APP_TASK, 0, 0)
        elif self.tid:
            user32.PostThreadMessageW(self.tid, WM_APP_TASK, 0, 0)

    def call(self, action, timeout: float = 3.0):
        """Run *action* on the thread and wait for its result.

        Raises RuntimeError if the thread never answers.
        """
        box: list = []
        self.post(lambda: self._run_and_record(action, box))
        deadline = time.monotonic() + timeout
        while not box and time.monotonic() < deadline:
            time.sleep(0.004)
        if not box:
            raise RuntimeError(f"{self.name} thread did not respond")
        ok, value = box[0]
        if not ok:
            raise value
        return value

    @staticmethod
    def _run_and_record(action, box) -> None:
        try:
            box.append((True, action()))
        except Exception as exc:
            box.append((False, exc))

    # ------------------------------------------------------------ internals
    def on_start(self) -> None:
        """Create windows here. Return True when the thread is usable."""

    def on_stop(self) -> None:
        """Destroy windows here."""

    def owns_message(self, msg) -> bool:
        """Return True if the message was handled here (skip dispatch)."""
        return False

    def _bootstrap(self) -> None:
        self.tid = kernel32.GetCurrentThreadId()
        try:
            self.ok = bool(self.on_start())
        except Exception:
            self.ok = False
        finally:
            self._ready.set()

        message = MSG()
        try:
            while not self._stop.is_set():
                got = user32.GetMessageW(ctypes.byref(message), None, 0, 0)
                if got in (0, -1):
                    break
                if message.message == WM_APP_TASK:
                    self._drain()
                    continue
                if message.message == WM_QUIT:
                    break
                if self.owns_message(message):
                    continue
                user32.TranslateMessage(ctypes.byref(message))
                user32.DispatchMessageW(ctypes.byref(message))
            self._drain()
        finally:
            try:
                self.on_stop()
            except Exception:
                pass
            self.hwnd = 0
            self.tid = 0
            self.ok = False

    def _drain(self) -> None:
        while True:
            with self._lock:
                if not self._tasks:
                    return
                action, self._tasks = self._tasks[0], self._tasks[1:]
            try:
                action()
            except Exception as exc:
                self._report(action, exc)

    @staticmethod
    def _report(action, exc) -> None:
        from .config import log

        log(f"{getattr(action, '__name__', 'task')} failed on pump: {exc!r}")
