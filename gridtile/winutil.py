"""Win32 helpers built on ctypes only (no pywin32 dependency).

Thin P/Invoke style wrappers plus the few higher level queries the tiling
engine needs: per-monitor geometry, DWM cloak/frame detection and moves.
"""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes
from dataclasses import dataclass

__all__ = [
    "enable_dpi_awareness",
    "list_windows",
    "WindowInfo",
    "MonitorInfo",
    "list_monitors",
    "monitor_for_window",
    "monitor_for_point",
    "foreground_monitor",
    "get_window_rect",
    "as_cell",
    "as_bounds",
    "get_visible_bounds",
    "min_track",
    "set_window_rect",
    "is_maximized",
    "is_minimized",
    "restore",
    "minimize",
    "maximize",
    "show",
    "bring_to_front",
    "get_foreground_window",
    "get_cursor_pos",
    "own_pid",
    "process_name",
    "app_user_model_id",
    "store_package_family",
    "is_microsoft_store_app",
]

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)

# ---------------------------------------------------------------- style bits
GWL_STYLE = -16
GWL_EXSTYLE = -20

WS_VISIBLE = 0x10000000
WS_CAPTION = 0x00C00000
WS_MINIMIZE = 0x20000000
WS_MAXIMIZE = 0x01000000
WS_CHILD = 0x40000000
WS_THICKFRAME = 0x00040000
WS_POPUP = 0x80000000

WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_LAYERED = 0x00080000
WS_EX_TOPMOST = 0x00000008

SW_HIDE = 0
SW_SHOWNORMAL = 1
SW_SHOWMINIMIZED = 2
SW_SHOWMAXIMIZED = 3
SW_RESTORE = 9
SW_SHOW = 5

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
#: Never block waiting for the target window's thread to process the move.
#: Without this, one hung application freezes the whole tiling job (a plain
#: SetWindowPos is a synchronous cross-thread message).
SWP_ASYNCWINDOWPOS = 0x4000

HWND_TOP = 0

MONITOR_DEFAULTTONEAREST = 0x00000002
MONITOR_DEFAULTTOPRIMARY = 0x00000001
MONITOR_DEFAULTTOLASTFOCUS = 0x00000004

DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14

# Shell / infrastructure window classes that must never be tiled.
BLACKLIST_CLASSES = {
    "Progman",
    "WorkerW",
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "XShell",
    "Button",
    "NotifyIconOverflowWindow",
    "TaskListThumbnailWnd",
    "Windows.UI.Core.CoreWindow",
    "Windows.UI.Composition.DesktopWindowContentBridge",
    "TopLevelWindowForOverflowXamlIsland",
    "WidgetWinXamlWindow",
    "Windows.UI.Input.InputSite.WindowClass",
}

BLACKLIST_PROCESSES = {
    "searchui.exe",
    "startmenuexperiencehost.exe",
    "textinputhost.exe",
    "runtimebroker.exe",
    "crossdeviceservice.exe",
    "widgets.exe",
    "widgetservice.exe",
}

BLACKLIST_TITLE_PREFIXES = (
    "Program Manager",
    "Task Switching",
    "Curtains",
)


# --------------------------------------------------------------------- types
@dataclass
class WindowInfo:
    """A candidate user window plus everything needed to place it."""

    hwnd: int
    title: str
    class_name: str
    process_id: int
    process_name: str
    rect: tuple[int, int, int, int]  # (left, top, right, bottom) GetWindowRect
    bounds: tuple[int, int, int, int]  # DWM visible bounds
    minimized: bool = False
    maximized: bool = False

    @property
    def width(self) -> int:
        return self.rect[2] - self.rect[0]

    @property
    def height(self) -> int:
        return self.rect[3] - self.rect[1]

    @property
    def center(self) -> tuple[int, int]:
        return ((self.rect[0] + self.rect[2]) // 2, (self.rect[1] + self.rect[3]) // 2)

    @property
    def area(self) -> int:
        return max(0, self.width) * max(0, self.height)

    @property
    def label(self) -> str:
        title = (self.title or "").strip() or self.class_name
        if len(title) > 42:
            title = title[:41] + "..."
        return f"{title} ({self.process_name or 'unknown'})"


@dataclass(frozen=True)
class MonitorInfo:
    index: int
    left: int
    top: int
    right: int
    bottom: int
    work_left: int
    work_top: int
    work_right: int
    work_bottom: int
    is_primary: bool
    name: str

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top

    @property
    def work_width(self) -> int:
        return self.work_right - self.work_left

    @property
    def work_height(self) -> int:
        return self.work_bottom - self.work_top

    @property
    def work_rect(self) -> tuple[int, int, int, int]:
        """x, y, width, height of the usable area (taskbar excluded)."""
        return (self.work_left, self.work_top, self.work_width, self.work_height)

    @property
    def aspect(self) -> float:
        return self.work_width / max(1, self.work_height)

    @property
    def center(self) -> tuple[int, int]:
        return ((self.left + self.right) // 2, (self.top + self.bottom) // 2)

    def contains(self, x: int, y: int) -> bool:
        return self.left <= x < self.right and self.top <= y < self.bottom


# ----------------------------------------------------------------- prototypes
class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class _MONITORINFOEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", _RECT),
        ("rcWork", _RECT),
        ("dwFlags", wintypes.DWORD),
        ("szDevice", wintypes.WCHAR * 32),
    ]


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


_enum_windows_proc = ctypes.WINFUNCTYPE(
    wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
)
_enum_monitor_proc = ctypes.WINFUNCTYPE(
    wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
    ctypes.POINTER(_RECT), wintypes.LPARAM,
)

user32.GetWindowLongW.restype = wintypes.LONG
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowPos.restype = wintypes.BOOL
user32.SetWindowPos.argtypes = [
    wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, wintypes.UINT,
]
user32.ShowWindow.restype = wintypes.BOOL
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowRect.restype = wintypes.BOOL
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(_RECT)]
user32.MonitorFromWindow.restype = wintypes.HMONITOR
user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.MonitorFromPoint.restype = wintypes.HMONITOR
user32.MonitorFromPoint.argtypes = [_POINT, wintypes.DWORD]
user32.GetMonitorInfoW.restype = wintypes.BOOL
user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_MONITORINFOEXW)]
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetClassNameW.restype = ctypes.c_int
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
dwmapi.DwmGetWindowAttribute.restype = ctypes.HRESULT
dwmapi.DwmGetWindowAttribute.argtypes = [
    wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
]
user32.SendMessageTimeoutW.restype = ctypes.c_size_t
user32.SendMessageTimeoutW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t),
]
user32.EnumChildWindows.restype = wintypes.BOOL
user32.EnumChildWindows.argtypes = [
    wintypes.HWND, _enum_windows_proc, wintypes.LPARAM,
]


# --------------------------------------------------------------- process/misc
def own_pid() -> int:
    return int(kernel32.GetCurrentProcessId())


def enable_dpi_awareness() -> str:
    """Opt this process into real (unscaled) pixel coordinates.

    Without it Windows feeds virtualised coordinates on 125%/150% displays and
    the grid ends up the wrong size. Returns the strategy that succeeded.
    """
    try:  # Windows 10 1703+ : per-monitor v2
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return "pm-v2"
    except Exception:
        pass
    try:  # Windows 10 1604+
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return "pm"
    except Exception:
        pass
    try:  # Windows 7+
        user32.SetProcessDPIAware()
        return "system"
    except Exception:
        return "none"


def get_pid(hwnd: int) -> int:
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
    return int(pid.value)


_NAME_CACHE: dict[int, tuple[float, str]] = {}
_NAME_CACHE_TTL = 5.0
_NAME_CACHE_MAX = 512


def process_name(pid: int) -> str:
    """Executable name for a pid ('' when it cannot be read)."""
    import time

    now = time.monotonic()
    cached = _NAME_CACHE.get(pid)
    if cached is not None and now - cached[0] < _NAME_CACHE_TTL:
        return cached[1]
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    name = ""
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if handle:
        try:
            size = wintypes.DWORD(4096)
            buf = ctypes.create_unicode_buffer(size.value)
            if kernel32.QueryFullProcessImageNameW(
                handle, 0, buf, ctypes.byref(size)
            ):
                name = os.path.basename(buf.value).lower()
        except Exception:
            name = ""
        finally:
            kernel32.CloseHandle(handle)
    if len(_NAME_CACHE) >= _NAME_CACHE_MAX:
        _NAME_CACHE.clear()
    _NAME_CACHE[pid] = (now, name)
    return name


# ------------------------------------------------------------- window queries
def _style(hwnd: int, index: int) -> int:
    return int(user32.GetWindowLongW(wintypes.HWND(hwnd), index)) & 0xFFFFFFFF


def get_window_rect(hwnd: int) -> tuple[int, int, int, int] | None:
    rect = _RECT()
    if not user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect)):
        return None
    return (rect.left, rect.top, rect.right, rect.bottom)


def get_visible_bounds(hwnd: int) -> tuple[int, int, int, int] | None:
    """DWM extended frame bounds - what the user actually sees."""
    rect = _RECT()
    hr = dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(hwnd),
        DWMWA_EXTENDED_FRAME_BOUNDS,
        ctypes.byref(rect),
        ctypes.sizeof(rect),
    )
    if hr != 0 or (rect.right - rect.left) <= 0:
        return None
    return (rect.left, rect.top, rect.right, rect.bottom)


def _is_cloaked(hwnd: int) -> bool:
    """True when DWM hides the window (other virtual desktop / suspended app)."""
    value = wintypes.DWORD()
    hr = dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(hwnd), DWMWA_CLOAKED,
        ctypes.byref(value), ctypes.sizeof(value),
    )
    return hr == 0 and value.value != 0


def _get_text(hwnd: int, cap: int = 512) -> str:
    buf = ctypes.create_unicode_buffer(cap)
    user32.GetWindowTextW(wintypes.HWND(hwnd), buf, cap)
    return buf.value or ""


def _get_class(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(wintypes.HWND(hwnd), buf, 256)
    return buf.value or ""


# ------------------------------------------------------- Store package ids
#: Microsoft Corporation's Store publisher hash.
MICROSOFT_PUBLISHER_HASH = "8wekyb3d8bbwe"

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def _uwp_child_pid(hwnd: int) -> int:
    """For UWP apps hosted inside ApplicationFrameHost.exe, find the real app PID."""
    host_pid = get_pid(hwnd)
    found = [0]

    def _cb(child, _lparam):
        handle = int(ctypes.cast(child, ctypes.c_void_p).value or 0)
        if not handle:
            return True
        cpid = get_pid(handle)
        if cpid and cpid != host_pid:
            found[0] = cpid
            return False
        return True

    try:
        user32.EnumChildWindows(wintypes.HWND(hwnd), _enum_windows_proc(_cb), 0)
    except Exception:
        pass
    return found[0]


def process_image_path(pid: int) -> str:
    """Full executable path of *pid* ("" when unavailable)."""
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ""
    try:
        size = wintypes.DWORD(4096)
        buf = ctypes.create_unicode_buffer(4096)
        if kernel32.QueryFullProcessImageNameW(
                h, 0, buf, ctypes.byref(size)):
            return buf.value
        return ""
    except Exception:
        return ""
    finally:
        kernel32.CloseHandle(h)


def package_family(pid: int) -> str:
    r"""Store package family name for a process running from WindowsApps.

    R:\Program Files\WindowsApps\Microsoft.Paint_11.x.x.x_neutral__8wekyb3d8bbwe
    \PaintApp\mspaint.exe becomes "Microsoft.Paint_8wekyb3d8bbwe". "" for
    unpackaged Win32 processes.
    """
    path = process_image_path(pid)
    if not path:
        return ""
    parts = path.replace("/", chr(92)).split(chr(92))
    try:
        idx = next(i for i, seg in enumerate(parts)
                   if seg.lower() == "windowsapps")
    except StopIteration:
        return ""
    if idx + 1 >= len(parts):
        return ""
    # folder token: Name_x.y.z.w_arch__PublisherHash  (double underscore
    # before neutral/neutral packages, single otherwise)
    token = parts[idx + 1]
    bits = token.split("_")
    if len(bits) >= 3:
        return bits[0] + "_" + bits[-1]
    return ""


def app_user_model_id(hwnd: int) -> str:
    """The packaged app identity of *hwnd* ("Family!App"), "" for Win32."""
    pid = get_pid(hwnd)
    fam = package_family(pid)
    if not fam and process_name(pid) == "applicationframehost.exe":
        child_pid = _uwp_child_pid(hwnd)
        if child_pid:
            fam = package_family(child_pid)
    return (fam + "!App") if fam else ""


def store_package_family(hwnd: int) -> str:
    """Package family name of a Store window ("" for Win32 windows)."""
    return app_user_model_id(hwnd).split("!", 1)[0]


def is_microsoft_store_app(hwnd: int) -> bool:
    """True when the window belongs to a Store package published by
    Microsoft Corporation (publisher hash 8wekyb3d8bbwe)."""
    family = store_package_family(hwnd)
    if not family:
        return False
    parts = family.rsplit("_", 1)
    return len(parts) == 2 and parts[1].lower() == MICROSOFT_PUBLISHER_HASH


def is_tilable(hwnd: int, *, min_width: int = 120, min_height: int = 80,
               include_minimized: bool = True) -> bool:
    """Whether a top-level window looks like an ordinary app window."""
    if not user32.IsWindow(wintypes.HWND(hwnd)):
        return False
    if not user32.IsWindowVisible(wintypes.HWND(hwnd)):
        return False

    style = _style(hwnd, GWL_STYLE)
    exstyle = _style(hwnd, GWL_EXSTYLE)
    pid = get_pid(hwnd)

    if pid == own_pid():
        return False
    if style & WS_CHILD:
        return False
    if exstyle & (WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_TRANSPARENT):
        return False

    minimized = bool(style & WS_MINIMIZE)
    if minimized and not include_minimized:
        return False

    if _is_cloaked(hwnd):
        return False  # different virtual desktop or a suspended app

    title = _get_text(hwnd).strip()
    class_name = _get_class(hwnd)
    if not title:
        return False
    if class_name in BLACKLIST_CLASSES:
        return False
    if any(title.startswith(p) for p in BLACKLIST_TITLE_PREFIXES):
        return False
    name = process_name(pid)
    if name in BLACKLIST_PROCESSES:
        return False
    # Copilot / webview surfaces render as normal looking windows but are not
    # the user's own work, so keep them out unless they are a real browser tab.
    if name in {"msedgewebview2.exe", "widgetservice.exe"}:
        return False

    rect = get_window_rect(hwnd)
    if rect is None:
        return False
    if minimized:
        return True  # off-screen rects are expected for minimized windows

    # Needs a real frame to be worth tiling (a caption plus a resize border).
    if not (style & WS_CAPTION):
        return False
    width, height = rect[2] - rect[0], rect[3] - rect[1]
    if width < min_width or height < min_height:
        return False

    # Skip windows that live entirely off every monitor.
    if not any(m.contains(*_mid(rect)) for m in list_monitors()):
        return False
    return True


def _mid(rect: tuple[int, int, int, int]) -> tuple[int, int]:
    return ((rect[0] + rect[2]) // 2, (rect[1] + rect[3]) // 2)


def list_windows(*, include_minimized: bool = True,
                 min_width: int = 120, min_height: int = 80) -> list[WindowInfo]:
    """All tilable windows, ordered front-to-back by current z-order."""
    out: list[WindowInfo] = []

    def _cb(hwnd, _lparam):
        handle = int(ctypes.cast(hwnd, ctypes.c_void_p).value or 0)
        if not handle or not is_tilable(
            handle, min_width=min_width, min_height=min_height,
            include_minimized=include_minimized,
        ):
            return True
        rect = get_window_rect(handle) or (0, 0, 0, 0)
        out.append(
            WindowInfo(
                hwnd=handle,
                title=_get_text(handle),
                class_name=_get_class(handle),
                process_id=get_pid(handle),
                process_name=process_name(get_pid(handle)),
                rect=rect,
                bounds=get_visible_bounds(handle) or rect,
                minimized=is_minimized(handle),
                maximized=is_maximized(handle),
            )
        )
        return True

    user32.EnumWindows(_enum_windows_proc(_cb), 0)
    return out


def get_foreground_window() -> int:
    return int(ctypes.cast(user32.GetForegroundWindow(), ctypes.c_void_p).value or 0)


def get_cursor_pos() -> tuple[int, int]:
    pt = _POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return (int(pt.x), int(pt.y))


# ----------------------------------------------------------------- monitors
def _wrap_monitor(raw: _MONITORINFOEXW, index: int) -> MonitorInfo:
    return MonitorInfo(
        index=index,
        left=raw.rcMonitor.left,
        top=raw.rcMonitor.top,
        right=raw.rcMonitor.right,
        bottom=raw.rcMonitor.bottom,
        work_left=raw.rcWork.left,
        work_top=raw.rcWork.top,
        work_right=raw.rcWork.right,
        work_bottom=raw.rcWork.bottom,
        is_primary=bool(raw.dwFlags & 1),
        name=raw.szDevice,
    )


def _monitor_from_handle(handle: int, index: int = 0) -> MonitorInfo | None:
    raw = _MONITORINFOEXW()
    raw.cbSize = ctypes.sizeof(raw)
    if not user32.GetMonitorInfoW(wintypes.HMONITOR(handle), ctypes.byref(raw)):
        return None
    return _wrap_monitor(raw, index)


_MONITOR_CACHE: tuple[float, list[MonitorInfo]] = (0.0, [])


def list_monitors(*, refresh: bool = False) -> list[MonitorInfo]:
    """Monitors in device order. Cached for ~0.5 s because EnumDisplayMonitors
    is comparatively expensive and layout queries fire in bursts."""
    import time

    now = time.monotonic()
    if not refresh and now - _MONITOR_CACHE[0] < 0.5:
        return _MONITOR_CACHE[1]

    monitors: list[MonitorInfo] = []

    def _cb(hmon, _hdc, _rect, _data):
        handle = int(ctypes.cast(hmon, ctypes.c_void_p).value or 0)
        info = _monitor_from_handle(handle, len(monitors) + 1)
        if info:
            monitors.append(info)
        return True

    user32.EnumDisplayMonitors(None, None, _enum_monitor_proc(_cb), 0)
    monitors.sort(key=lambda m: (m.left, m.top))
    monitors = [
        MonitorInfo(**{**vars(m), "index": i + 1}) for i, m in enumerate(monitors)
    ]
    globals()["_MONITOR_CACHE"] = (now, monitors)
    return monitors


def _fallback_monitor() -> MonitorInfo:
    """Non-recursive fallback monitor when Win32 monitor lookup returns NULL."""
    monitors = list_monitors()
    if monitors:
        return next((m for m in monitors if m.is_primary), monitors[0])
    return MonitorInfo(1, 0, 0, 1920, 1080, 0, 0, 1920, 1040, True, "DEFAULT")


def _match_monitor_index(info: MonitorInfo) -> MonitorInfo:
    """Attach the canonical 1-based index from list_monitors() to *info*."""
    for m in list_monitors():
        if (m.name and m.name == info.name) or (
            m.left == info.left and m.top == info.top
            and m.right == info.right and m.bottom == info.bottom
        ):
            return MonitorInfo(**{**vars(info), "index": m.index})
    return info


def monitor_for_window(hwnd: int) -> MonitorInfo:
    handle = int(ctypes.cast(
        user32.MonitorFromWindow(wintypes.HWND(hwnd), MONITOR_DEFAULTTONEAREST),
        ctypes.c_void_p,
    ).value or 0)
    info = _monitor_from_handle(handle) if handle else None
    return _match_monitor_index(info) if info else _fallback_monitor()


def monitor_for_point(x: int, y: int) -> MonitorInfo:
    handle = int(ctypes.cast(
        user32.MonitorFromPoint(_POINT(x, y), MONITOR_DEFAULTTONEAREST),
        ctypes.c_void_p,
    ).value or 0)
    info = _monitor_from_handle(handle) if handle else None
    return _match_monitor_index(info) if info else _fallback_monitor()


def foreground_monitor() -> MonitorInfo:
    fg = get_foreground_window()
    if fg:
        return monitor_for_window(fg)
    return monitor_for_point(*get_cursor_pos())


# ------------------------------------------------------------- conversions
def as_cell(rect: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """GetWindowRect (left, top, right, bottom) -> the (x, y, w, h) we place by.

    Mixing the two up is the classic tiling bug: feed left/top/right/bottom into
    a width and height and the window comes back far too large. Everything
    downstream works in (x, y, w, h), so the conversion happens once, at the
    Win32 boundary.
    """
    left, top, right, bottom = rect
    return (int(left), int(top), int(right) - int(left), int(bottom) - int(top))


def as_bounds(cell: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """Inverse of :func:`as_cell`: (x, y, w, h) -> (left, top, right, bottom)."""
    x, y, width, height = cell
    return (int(x), int(y), int(x) + int(width), int(y) + int(height))


# ------------------------------------------------------------- window moves
class MINMAXINFO(ctypes.Structure):
    _fields_ = [("ptReserved", _POINT), ("ptMaxSize", _POINT),
                ("ptMaxPosition", _POINT), ("ptMinTrackSize", _POINT),
                ("ptMaxTrackSize", _POINT)]


def min_track(hwnd: int) -> tuple[int, int]:
    """The smallest width/height this window will accept."""
    info = MINMAXINFO()
    res = ctypes.c_size_t(0)
    ok = bool(user32.SendMessageTimeoutW(
        wintypes.HWND(hwnd), 0x0024,  # WM_GETMINMAXINFO
        0, ctypes.addressof(info),
        0x0002, 100, ctypes.byref(res)))
    if ok and info.ptMinTrackSize.x > 0:
        return (int(info.ptMinTrackSize.x), int(info.ptMinTrackSize.y))
    return (0, 0)


def set_window_rect(hwnd: int, x: int, y: int, width: int, height: int, *,
                    no_activate: bool = True, show: bool = False) -> bool:
    """Place a window using *x, y, width, height*, i.e. a cell not bounds."""
    flags = SWP_NOZORDER | SWP_ASYNCWINDOWPOS
    if no_activate:
        flags |= SWP_NOACTIVATE
    if show:
        flags |= SWP_SHOWWINDOW
    return bool(user32.SetWindowPos(
        wintypes.HWND(hwnd), wintypes.HWND(HWND_TOP),
        int(x), int(y), int(width), int(height), flags,
    ))


def restore(hwnd: int) -> bool:
    """Undo maximized/minimized state so the next move applies cleanly."""
    return bool(user32.ShowWindow(wintypes.HWND(hwnd), SW_RESTORE))


def minimize(hwnd: int) -> bool:
    return bool(user32.ShowWindow(wintypes.HWND(hwnd), SW_SHOWMINIMIZED))


def maximize(hwnd: int) -> bool:
    return bool(user32.ShowWindow(wintypes.HWND(hwnd), SW_SHOWMAXIMIZED))


def show(hwnd: int) -> bool:
    return bool(user32.ShowWindow(wintypes.HWND(hwnd), SW_SHOW))


def bring_to_front(hwnd: int) -> bool:
    return bool(user32.SetForegroundWindow(wintypes.HWND(hwnd)))


def is_maximized(hwnd: int) -> bool:
    return bool(user32.IsZoomed(wintypes.HWND(hwnd)))


def is_minimized(hwnd: int) -> bool:
    return bool(user32.IsIconic(wintypes.HWND(hwnd)))
