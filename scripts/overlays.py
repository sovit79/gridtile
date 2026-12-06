r"""Show the ghost grid and toast for real, then capture them.

    python scripts\overlays.py            # 4-cell grid + a toast
    python scripts\overlays.py --cells 3

Both overlays go through the same layered-window path as the button, so this is
also the regression check for the UpdateLayeredWindow argument order: before it
was fixed, every overlay was invisible and nothing here would have shown up.

The overlays are spawned with a long lifetime so a screenshot can catch them,
and they are dismissed on the way out rather than left to their timers.
"""

from __future__ import annotations

import argparse
import ctypes
import os
import sys
import time

from PIL import Image, ImageGrab  # type: ignore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from gridtile import layout                    # noqa: E402
from gridtile import winapi as api             # noqa: E402
from gridtile import winutil as w              # noqa: E402
from gridtile.overlay import (                 # noqa: E402
    ButtonTheme, PreviewTheme, draw_preview, draw_toast)
from gridtile.uiwin import FloatingButton, UiThread  # noqa: E402

OUT = os.path.join(os.environ["APPDATA"], "GridTile")


def make_button(scale: float) -> FloatingButton:
    """A real button, landed exactly on top of the resident one.

    UiThread logs "floating button unavailable" when the factory returns
    nothing, which is misleading in the shared log file. Passing a genuine
    button keeps the thread honest; it sits at the same corner as the running
    app's button and disappears when this script exits.
    """
    return FloatingButton(on_click=None, on_double=None, on_menu=None,
                         theme=ButtonTheme(), scale=scale)


def region_stats(image: Image.Image, box, label: str) -> tuple[int, int]:
    crop = image.crop(box).convert("RGB")
    colours = len(crop.getcolors(maxcolors=1 << 16) or [])
    # The preview stroke is (125,185,255): distinctly light blue.
    light_blue = sum(1 for r, g, b in crop.getdata()
                     if b > 200 and b - r > 60 and g > 140)
    print(f"  {label}: {box} colours={colours} light-blue={light_blue}")
    return colours, light_blue


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=4)
    parser.add_argument("--ms", type=int, default=4000)
    args = parser.parse_args()

    api.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    os.makedirs(OUT, exist_ok=True)

    monitor = next((m for m in w.list_monitors() if m.is_primary),
                   w.list_monitors()[0])
    area = monitor.work_rect
    cells = layout.plan_grid(args.cells, area)
    print(f"planning {len(cells)} cells inside {area}: "
          f"{layout.layout_report(args.cells, area)}")

    # Offline first: the sprites themselves, composited over a mid grey so the
    # alpha is visible as shape rather than as "did the screen capture work".
    preview = draw_preview(cells, area, PreviewTheme(), 1.0)
    toast = draw_toast(f"Tiled {len(cells)} windows", PreviewTheme(), 1.0)
    canvas = Image.new("RGBA", (preview.width, preview.height + toast.height + 40),
                       (70, 74, 80, 255))
    canvas.paste(preview, (0, 0), preview)
    canvas.paste(toast, ((canvas.width - toast.width) // 2, preview.height + 20),
                 toast)
    scale = max(1, 1400 // max(1, canvas.width))
    if scale > 1:
        canvas = canvas.resize((canvas.width * scale, canvas.height * scale),
                               Image.LANCZOS)
    sprite_path = os.path.join(OUT, "overlays-sprites.png")
    canvas.save(sprite_path)
    print(f"sprites -> {sprite_path} ({canvas.size})")

    # Live: real windows on the real desktop.
    host = UiThread()
    if not host.launch(make_button, timeout=5.0):
        print("FAIL: could not start a UI thread")
        return 1
    try:
        host.call(lambda: host.overlays.show_cells(cells, area, args.ms))
        host.call(lambda: host.overlays.show_toast(f"Tiled {len(cells)} windows",
                                                  30000))
        time.sleep(0.6)  # let DWM composite

        image = ImageGrab.grab(all_screens=True)
        origin_x = w.list_monitors()[0].left
        for mon in w.list_monitors():
            origin_x = min(origin_x, mon.left)
        origin_y = min(m.top for m in w.list_monitors())

        ax, ay, aw, ah = area
        print(f"grab {image.size} origin ({origin_x},{origin_y})")
        preview_box = (ax - origin_x, ay - origin_y,
                       ax - origin_x + aw, ay - origin_y + ah)
        _, preview_blue = region_stats(image, preview_box, "live preview")

        sprite = draw_toast(f"Tiled {len(cells)} windows", PreviewTheme(), 1.0)
        mon = w.foreground_monitor()
        toast_w, toast_h = sprite.size
        tx = mon.work_left + (mon.work_width - toast_w) // 2
        ty = mon.work_top + 64
        toast_box = (tx - origin_x, ty - origin_y,
                     tx - origin_x + toast_w, ty - origin_y + toast_h)
        toast_colours, _ = region_stats(image, toast_box, "live toast")

        crop = image.crop(toast_box)
        crop.resize((crop.width * 4, crop.height * 4), Image.LANCZOS) \
            .save(os.path.join(OUT, "overlays-toast.png"))
        print(f"toast crop -> {os.path.join(OUT, 'overlays-toast.png')}")

        # A downscaled slice of the live grid: tall enough to see the shape,
        # small enough to actually look at.
        top_slice = image.crop(preview_box)
        factor = max(1, top_slice.width // 1100)
        top_slice = top_slice.crop((0, 0, top_slice.width,
                                   min(top_slice.height, 760)))
        top_slice.resize((top_slice.width // factor, top_slice.height // factor),
                         Image.LANCZOS).save(os.path.join(OUT, "overlays-live.png"))
        print(f"live crop -> {os.path.join(OUT, 'overlays-live.png')}")

        host.call(host.overlays.dismiss_all)
    finally:
        host.stop()

    failures = []
    if preview_blue < 200:
        failures.append("the ghost grid is not on screen")
    if toast_colours < 6:
        failures.append("the toast is not on screen")
    for problem in failures:
        print("FAIL:", problem)
    if failures:
        return 1
    print("PASS: preview and toast render on the live desktop")
    return 0


if __name__ == "__main__":
    sys.exit(main())
