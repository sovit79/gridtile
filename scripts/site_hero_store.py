"""Render a clean, deterministic GridTile hero image (no live desktop).

A dark Windows-11 style desktop with a 2x3 window grid; each window carries
the caption button glyph left of minimize. Output: site/assets/hero.png
plus a compact icon version. Pure PIL, no external assets.
"""
from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont


def font(px, bold=False):
    for name in ("segoeui%s.ttf" % ("bd" if bold else ""),
                 "arial%s.ttf" % ("bd" if bold else "")):
        try:
            return ImageFont.truetype(os.path.join("C:/Windows/Fonts", name), px)
        except OSError:
            continue
    return ImageFont.load_default()

W, H = 1920, 1080
BG_TOP = (13, 17, 23)
BG_BOT = (24, 32, 46)
ACCENT = (76, 194, 255)
TITLEBAR = (43, 50, 61)
TITLEBAR_A = (52, 62, 78)
WIN_BODY = (30, 36, 46)
WIN_BODY_A = (36, 44, 58)
TEXT = (212, 220, 232)
DIM = (140, 150, 166)

TITLES = [
    ("Explorer", "Documents"),
    ("msedge", "GridTile - one button"),
    ("Code", "engine.py"),
    ("Paint", "hero.png"),
    ("Music", "Now playing"),
    ("Mail", "Inbox (3)"),
]


def vgrad(draw: ImageDraw.ImageDraw, w: int, h: int, c1, c2):
    for y in range(h):
        t = y / max(h - 1, 1)
        col = tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))
        draw.line([(0, y), (w, y)], fill=col)


def rr(draw, box, rad, **kw):
    draw.rounded_rectangle(box, radius=rad, **kw)


def caption_glyph(draw, cx, cy, s, color=ACCENT):
    """2x2 snap glyph (the button icon), centered at (cx, cy)."""
    g = max(1, s // 6)
    x0, y0 = cx - s // 2, cy - s // 2
    hw = (s - g) // 2
    for dx in (0, hw + g):
        for dy in (0, hw + g):
            draw.rectangle([x0 + dx, y0 + dy, x0 + dx + hw, y0 + dy + hw],
                           outline=color, width=2)


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    outdir = os.path.join(here, "site", "assets")
    os.makedirs(outdir, exist_ok=True)

    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vgrad(d, W, H, BG_TOP, BG_BOT)

    # soft glow blobs
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W // 2 - 700, -350, W // 2 + 700, 400], fill=(30, 70, 110))
    gd.ellipse([-300, H - 420, 500, H + 250], fill=(70, 40, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img = Image.blend(img, Image.blend(img, glow, 0.9).filter(
        ImageFilter.GaussianBlur(0)), 0.55)
    d = ImageDraw.Draw(img)

    # window grid 3 cols x 2 rows
    cols, rows = 3, 2
    mx, my = 70, 120          # margins (leave room for a taskbar strip)
    gap = 18
    ww = (W - 2 * mx - (cols - 1) * gap) // cols
    wh = (H - 2 * my - (rows - 1) * gap) // rows
    bar = 44

    for i in range(cols * rows):
        r, c = divmod(i, cols)
        x = mx + c * (ww + gap)
        y = my + r * (wh + gap)
        active = i == 1
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        rr(sd, [x + 6, y + 14, x + ww + 6, y + wh + 18], 12, fill=(0, 0, 0, 130))
        shadow = shadow.filter(ImageFilter.GaussianBlur(12))
        img.paste(shadow, (0, 0), shadow)
        d = ImageDraw.Draw(img)

        rr(d, [x, y, x + ww, y + wh], 12, fill=(WIN_BODY_A if active else WIN_BODY),
           outline=(90, 110, 140) if active else (58, 66, 80), width=2)
        # title bar
        d.rounded_rectangle([x + 2, y + 2, x + ww - 2, y + bar], radius=10,
                            fill=TITLEBAR_A if active else TITLEBAR)
        d.rectangle([x + 2, y + bar - 12, x + ww - 2, y + bar],
                    fill=TITLEBAR_A if active else TITLEBAR)
        app, doc = TITLES[i]
        d.text((x + 18, y + 11), doc, fill=TEXT, font=font(17))

        # caption buttons right side: gridtile glyph, minimize, maximize, close
        cy = y + bar // 2
        bx = x + ww - 130
        caption_glyph(d, bx + 10, cy, 16, ACCENT if active else DIM)
        d.line([bx + 44, cy, bx + 60, cy], fill=DIM, width=2)          # min
        d.rectangle([bx + 78, cy - 7, bx + 92, cy + 7], outline=DIM, width=2)  # max
        d.line([bx + 108, cy - 7, bx + 122, cy + 7], fill=(230, 90, 90), width=2)
        d.line([bx + 122, cy - 7, bx + 108, cy + 7], fill=(230, 90, 90), width=2)

        # fake content lines
        for k in range(5):
            lw = int(ww * (0.72 - 0.09 * (k % 3)))
            yy = y + bar + 26 + k * 30
            rr(d, [x + 20, yy, x + 20 + lw, yy + 12], 6,
               fill=(48, 57, 72) if active else (42, 49, 62))

    # taskbar strip
    rr(d, [0, H - 56, W, H], 0, fill=(18, 23, 31))
    d.ellipse([W // 2 - 180, H - 40, W // 2 - 156, H - 16], outline=ACCENT, width=3)
    for j in range(5):
        rr(d, [W // 2 - 110 + j * 54, H - 42, W // 2 - 86 + j * 54, H - 18], 6,
           fill=(60, 70, 88))

    # headline strip on top margin
    d.text((mx, 34), "GridTile", fill=TEXT, font=font(46, bold=True))
    d.text((mx + 258, 58), "one click. perfect grid.", fill=DIM, font=font(22))
    img.save(os.path.join(outdir, "hero-store.png"), optimize=True)

    # icon 512
    ic = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    idr = ImageDraw.Draw(ic)
    rr(idr, [36, 36, 476, 476], 96, fill=(22, 28, 38))
    rr(idr, [150, 150, 246, 246], 14, outline=ACCENT, width=14)
    rr(idr, [266, 150, 362, 246], 14, outline=ACCENT, width=14)
    rr(idr, [150, 266, 246, 362], 14, outline=ACCENT, width=14)
    rr(idr, [266, 266, 362, 362], 14, fill=ACCENT)
    ic.save(os.path.join(outdir, "icon-512.png"), optimize=True)
    ic.resize((64, 64), Image.Resampling.LANCZOS).save(os.path.join(outdir, "icon-64.png"),
                                            optimize=True)
    print("wrote", outdir)


if __name__ == "__main__":
    main()
