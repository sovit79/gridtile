r"""Store-license gate (Microsoft Store distribution).

The packaged (MSIX) build verifies the Store license at startup:

  licensed    -> run
  trial       -> run, with a notice (user can still buy inside the
                 Store page; the same code path, so no nag loop)
  unlicensed  -> show where to buy, exit
  unpackaged  -> the classic EXE install: no Store identity exists,
                 so licensing cannot apply (free local build)

Implementation: the license lives behind a WinRT async API
(Windows.Services.Store.StoreContext.GetAppLicenseAsync). PowerShell's
WinRT projection runs it natively on every Windows 10/11 box, which avoids
bundling a Python WinRT runtime into the package.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys


def _packaged() -> bool:
    kernel32 = ctypes.windll.kernel32
    length = ctypes.c_uint32(0)
    rc = kernel32.GetCurrentApplicationUserModelId(
        ctypes.byref(length), None)
    # ERROR_INSUFFICIENT_BUFFER(122) -> packaged, id is length long
    return rc == 122 and length.value > 0


def _script_path() -> str:
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        return os.path.join(base, "licensecheck.ps1")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "licensecheck.ps1")


def check(timeout: float = 25.0) -> str:
    """licensed | trial | unlicensed | unpackaged | error"""
    try:
        out = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive",
             "-ExecutionPolicy", "Bypass", "-File", _script_path()],
            capture_output=True, text=True, timeout=timeout,
            creationflags=0x08000000)  # CREATE_NO_WINDOW
        token = (out.stdout or "").strip().splitlines()
        token = token[-1].strip().lower() if token else ""
        if token in ("licensed", "trial", "unlicensed", "unpackaged"):
            return token
        return "error"
    except Exception:
        return "error"


def store_page_uri() -> str:
    """Deep link to our Store product page (works even before launch)."""
    product_id = os.environ.get("GRIDTILE_PRODUCT_ID", "9P6PKGV0WQ3Z")
    return f"ms-windows-store://pdp/?ProductId={product_id}"


def enforce() -> bool:
    """Return False when the app must not run. Never blocks dev/exe builds."""
    if not getattr(sys, "frozen", False) and os.environ.get("GRIDTILE_SKIP_LICENSE") == "1":
        return True
    if not _packaged():
        return True
    state = check()
    if state in ("licensed", "trial", "error", "unpackaged"):
        # 'error' must not lock a paying customer out of a working tool;
        # the Store license API is flaky during sync windows.
        return True
    _show_purchase_needed()
    return False


def _show_purchase_needed() -> None:
    user32 = ctypes.windll.user32
    MB_OK = 0
    MB_ICONINFORMATION = 0x40
    try:
        user32.MessageBoxW(
            None,
            "GridTile requires a Microsoft Store license.\n"
            "이 앱은 Microsoft Store 구매 라이선스가 필요합니다.\n\n"
            "The Store page will open - buy GridTile, then start it again.",
            "GridTile - license required",
            MB_OK | MB_ICONINFORMATION)
    except Exception:
        pass
    try:
        os.startfile(store_page_uri())
    except Exception:
        pass
