r"""Generate the app icon family from the same visual language as the button.

    python scripts\make_icon.py

Writes assets/gridtile.ico (16..256) plus the store/ installer PNGs:
  assets/gridtile-44.png   Store square logo
  assets/gridtile-150.png  Store medium logo
  assets/gridtile-50.png   Store wide small logo
  assets/gridtile-310.png  Store medium-wide logo
  assets/setup-logo.png    Inno wizard bitmap (164x314 equivalent)
"""

from __future__ import annotations

import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

BG = (24, 28, 36, 255)
TILE = (240, 244, 250, 235)
ACCENT = (58, 130, 246, 255)


def render(size: int) -> Image.Image:
    """Rounded dark tile with a 2x2 grid glyph, matching the floating button."""
    s = max(16, int(size))
    scale = s / 48.0
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = max(1.0, 2.0 * scale)
    radius = max(2, int(10 * scale))
    d.rounded_rectangle([pad, pad, s - pad, s - pad], radius=radius, fill=BG)
    gap = 3.5 * scale
    inset = 12.0 * scale
    w = (s - 2 * inset - gap) / 2.0
    r2 = max(1, int(2.5 * scale))
    for i in range(2):
        for j in range(2):
            x0 = inset + i * (w + gap)
            y0 = inset + j * (w + gap)
            fill = ACCENT if (i, j) == (1, 0) else TILE
            d.rounded_rectangle([x0, y0, x0 + w, y0 + w], radius=r2, fill=fill)
    return img


def main() -> int:
    os.makedirs(ASSETS, exist_ok=True)
    sizes = [16, 24, 32, 48, 64, 128, 256]
    imgs = [render(s) for s in sizes]
    ico = os.path.join(ASSETS, "gridtile.ico")
    imgs[-1].save(ico, sizes=[(s, s) for s in sizes])
    print("wrote", ico)
    for name, size in (("gridtile-44.png", 44), ("gridtile-150.png", 150),
                       ("gridtile-50.png", 50), ("gridtile-310.png", 310)):
        img = render(size)
        path = os.path.join(ASSETS, name)
        img.save(path)
        print("wrote", path)
    # MSIX Wide310x150Logo: true 310x150 wide banner with centered glyph.
    wide = Image.new("RGBA", (310, 150), (0, 0, 0, 0))
    wide_glyph = render(112)
    wide.paste(wide_glyph, ((310 - 112) // 2, (150 - 112) // 2), wide_glyph)
    wide_path = os.path.join(ASSETS, "gridtile-310x150.png")
    wide.save(wide_path)
    print("wrote", wide_path)
    # Inno wizard image: tall canvas with the glyph centered near the top.
    wiz = Image.new("RGBA", (164, 314), (16, 19, 26, 255))
    glyph = render(120)
    wiz.paste(glyph, ((164 - 120) // 2, 60), glyph)
    path = os.path.join(ASSETS, "setup-logo.png")
    wiz.convert("RGB").save(path)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
