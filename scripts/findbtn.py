"""Report the physical monitor layout and where the button sits in it.

    python scripts\findbtn.py

PrintWindow already proved the button paints. This answers the other question:
is it fully on screen, on the right monitor, and clear of the caption buttons?
Everything here is printed in *physical* pixels by a per-monitor-v2 aware
process, which is the same space the app itself uses.
"""

from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes

from PIL import Image, ImageGrab  # type: ignore

user32 = ctypes.windll.user32


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT),
                ("rcWork", RECT), ("dwFlags", wintypes.DWORD),
                ("szDevice", wintypes.WCHAR * 32)]


POINT = type("POINT", (ctypes.Structure,),
             {"_fields_": [("x", ctypes.c_long), ("y", ctypes.c_long)]})


def rect_of(hwnd: int) -> tuple[int, int, int, int]:
    rect = RECT()
    user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect))
    return rect.left, rect.top, rect.right, rect.bottom


def main() -> int:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))

    monitors: list[tuple[tuple[int, int, int, int], tuple[int, int, int, int],
                         str, int]] = []
    cb = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
        ctypes.POINTER(RECT), wintypes.LPARAM)

    def each(hmon, _dc, _rect, _data) -> int:
        info = MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(info)
        user32.GetMonitorInfoW(hmon, ctypes.byref(info))
        dpi_x = wintypes.UINT()
        dpi_y = wintypes.UINT()
        # GetDpiForMonitor hands the values back through out-params and returns
        # an HRESULT, so the return value is not the DPI.
        ctypes.windll.shcore.GetDpiForMonitor(hmon, 0,
                                              ctypes.byref(dpi_x), ctypes.byref(dpi_y))
        monitors.append((
            (info.rcMonitor.left, info.rcMonitor.top,
             info.rcMonitor.right, info.rcMonitor.bottom),
            (info.rcWork.left, info.rcWork.top,
             info.rcWork.right, info.rcWork.bottom),
            info.szDevice, dpi_x.value))
        return 1

    user32.EnumDisplayMonitors(None, None, cb(each), 0)
    print("monitors (physical px):")
    for full, work, name, dpi in monitors:
        print(f"  {name:<16} dpi={dpi:<4} full={full} "
              f"{full[2] - full[0]}x{full[3] - full[1]}  work={work}")

    origin_x = min(m[0][0] for m in monitors)
    origin_y = min(m[0][1] for m in monitors)
    extent_x = max(m[0][2] for m in monitors)
    extent_y = max(m[0][3] for m in monitors)
    print(f"virtual bounds: ({origin_x},{origin_y})-({extent_x},{extent_y}) "
          f"{extent_x - origin_x}x{extent_y - origin_y}")

    hwnd = int(ctypes.cast(user32.FindWindowW("GridTileButton", None),
                           ctypes.c_void_p).value or 0)
    if not hwnd:
        print("no button window")
        return 1
    left, top, right, bottom = rect_of(hwnd)
    print(f"button: ({left},{top})-({right},{bottom}) {right - left}x{bottom - top}")

    # Which monitor is it on, and is it fully inside that monitor?
    for full, work, name, _dpi in monitors:
        if full[0] <= left < full[2] and full[1] <= top < full[3]:
            inside = (full[0] <= left and top >= full[1]
                      and right <= full[2] and bottom <= full[3])
            print(f"  on {name}: fully inside={inside}")
            if top < full[1]:
                print(f"  clipped {full[1] - top}px above {name}")
            if right > full[2]:
                print(f"  clipped {right - full[2]}px right of {name}")
            if left < full[0]:
                print(f"  clipped {full[0] - left}px left of {name}")
            if bottom > full[3]:
                print(f"  clipped {bottom - full[3]}px below {name}")
            # Gap to the window beneath it, if any.
            below = int(ctypes.cast(user32.WindowFromPoint(POINT(left + 4, top + 4)),
                                    ctypes.c_void_p).value or 0)
            if below and below != hwnd:
                bl, bt, br, bb = rect_of(below)
                buf = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(wintypes.HWND(below), buf, 255)
                print(f"  window beneath: '{buf.value}' ({bl},{bt})-({br},{bb})")
                print(f"  button right edge {right} vs window right {br} "
                      f"-> gap {br - right}px")
            break

    image = ImageGrab.grab(all_screens=True)
    print(f"grab: {image.size[0]}x{image.size[1]}")
    box = (left - origin_x - 16, top - origin_y - 16,
           right - origin_x + 16, bottom - origin_y + 16)
    print(f"crop box (image space): {box}")
    if 0 <= box[0] and box[2] <= image.width and 0 <= box[1] and box[3] <= image.height:
        crop = image.crop(box)
        colours = len(crop.convert("RGB").getcolors(maxcolors=1 << 16) or [])
        print(f"crop colours: {colours}")
        scale = max(1, 520 // max(1, crop.width))
        crop.resize((crop.width * scale, crop.height * scale), Image.LANCZOS).save(
            os.path.join(os.environ["APPDATA"], "GridTile", "button-screen.png"))
        print(f"-> {os.environ['APPDATA']}\\GridTile\\button-screen.png")
    else:
        print("crop box falls outside the grab")

    # Show the neighbourhood too: the point of the offset is to clear the caption
    # buttons, so the wide crop is the interesting picture.
    wide = (right - origin_x - 260, top - origin_y - 10,
            right - origin_x + 60, bottom - origin_y + 10)
    wide = tuple(max(0, v) for v in wide[:2]) + (
        min(image.width, wide[2]), min(image.height, wide[3]))
    neighbourhood = image.crop(wide)
    scale = max(1, 700 // max(1, neighbourhood.width))
    neighbourhood.resize((neighbourhood.width * scale,
                          neighbourhood.height * scale), Image.LANCZOS).save(
        os.path.join(os.environ["APPDATA"], "GridTile", "button-corner.png"))
    print(f"corner view -> {os.environ['APPDATA']}\\GridTile\\button-corner.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
