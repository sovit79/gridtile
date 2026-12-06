r"""Is the layered-window paint path working at all?

    python scripts\probe.py

Builds a probe window through the exact helpers the app uses
(winapi.create_layered_window + winapi.blit_image + winapi.set_position), parks
it at a known point on the primary monitor, then samples the screen pixels
there.

The app's own button is hard to read off a screenshot: the wallpaper behind it is
a blue gradient and the sprite is dark and translucent. Sampling a window we
placed ourselves, at coordinates we chose, against colours we know, removes that
ambiguity. It also reports UpdateLayeredWindow's result and error code, because a
layered window whose ULW never succeeded renders as *nothing* rather than as
something wrong-looking -- which is exactly the symptom being chased.
"""

from __future__ import annotations

import ctypes
import os
import sys
import time

from PIL import Image, ImageGrab  # type: ignore

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gridtile import winapi as api                  # noqa: E402
from gridtile import winutil as w                   # noqa: E402
from gridtile.overlay import ButtonTheme, draw_button  # noqa: E402

CLASS = "GridTileProbe"
SIDE = 46


def colour_grid(image: Image.Image, box, cols=8, rows=8) -> list[str]:
    """Average the region into a small grid of hex colours, one line per row."""
    crop = image.crop(box).convert("RGB")
    width, height = crop.size
    rows_out = []
    for r in range(rows):
        cells = []
        for c in range(cols):
            sx = int(c * width / cols)
            ex = max(sx + 1, int((c + 1) * width / cols))
            sy = int(r * height / rows)
            ey = max(sy + 1, int((r + 1) * height / rows))
            pixels = list(crop.crop((sx, sy, ex, ey)).getdata())
            red = sum(p[0] for p in pixels) // len(pixels)
            green = sum(p[1] for p in pixels) // len(pixels)
            blue = sum(p[2] for p in pixels) // len(pixels)
            cells.append(f"{red:02x}{green:02x}{blue:02x}")
        rows_out.append(" ".join(cells))
    return rows_out


def virtual_origin() -> tuple[int, int]:
    user32 = ctypes.windll.user32
    return user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)


def main() -> int:
    api.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))

    primary = next((m for m in w.list_monitors() if m.is_primary),
                   w.list_monitors()[0])
    x = primary.left + primary.width // 2
    y = primary.top + primary.height // 2

    api.register_class(CLASS, api.user32.DefWindowProcW)
    hwnd = api.create_layered_window(CLASS, "GridTileProbe", click_through=True)
    print(f"probe hwnd {hwnd}")

    sprite = draw_button(ButtonTheme(), "idle", 4, 1.0)
    print(f"sprite {sprite.size} {sprite.mode} "
          f"alpha extrema {sprite.getchannel('A').getextrema()}")

    ok = api.blit_image(hwnd, sprite, x, y)
    err = ctypes.get_last_error()
    print(f"blit_image -> {ok} (error {err}: "
          f"{ctypes.FormatError(err) if err else 'none'})")

    api.set_position(hwnd, x, y, SIDE, SIDE, topmost=True, show=True)
    w.user32.ShowWindow(api.h(hwnd), w.SW_SHOW)
    print(f"placed at ({x},{y}) {SIDE}x{SIDE} on {primary.name} "
          f"({primary.left},{primary.top}) {primary.width}x{primary.height}")
    print(f"IsWindowVisible={bool(w.user32.IsWindowVisible(api.h(hwnd)))}")

    time.sleep(0.5)  # give DWM a frame

    image = ImageGrab.grab(all_screens=True)
    origin_x, origin_y = virtual_origin()
    print(f"grab {image.size} virtual origin ({origin_x},{origin_y})")
    box = (x - origin_x, y - origin_y, x - origin_x + SIDE, y - origin_y + SIDE)
    print(f"probe box {box}")
    for line in colour_grid(image, box):
        print("   ", line)

    region = image.crop(box).convert("RGB")
    # The glyph cells are (240,244,250) and the badge (58,130,246); both are
    # brighter or bluer than a typical wallpaper patch, so count them.
    light = sum(1 for px in region.getdata() if min(px) > 150)
    print(f"bright pixels: {light} / {SIDE * SIDE}")

    out = os.path.join(os.environ["APPDATA"], "GridTile", "probe.png")
    region.resize((SIDE * 8, SIDE * 8), Image.NEAREST).save(out)
    print(f"zoom -> {out}")

    # And what the sprite is supposed to look like, for comparison.
    reference = Image.new("RGBA", sprite.size, (90, 90, 90, 255))
    reference.paste(sprite, (0, 0), sprite)
    ref_out = os.path.join(os.environ["APPDATA"], "GridTile", "probe-expected.png")
    reference.resize((SIDE * 8, SIDE * 8), Image.NEAREST).save(ref_out)
    print(f"expected -> {ref_out}")

    api.destroy_window(hwnd)
    if not ok:
        print("FAIL: UpdateLayeredWindow did not succeed")
        return 1
    if light < 40:
        print("FAIL: the probe is not visible on screen")
        return 1
    print("PASS: layered-window paint works")
    return 0


if __name__ == "__main__":
    sys.exit(main())
