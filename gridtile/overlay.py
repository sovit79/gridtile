"""Sprite drawing for the floating button, ghost grid and toast pill.

Pure Pillow -> RGBA images; the actual Win32 presenting lives in winapi.blit_image.
"""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

Cell = tuple[int, int, int, int]


@dataclass(frozen=True)
class ButtonTheme:
    """Colours and metrics for the floating button (logical pixels at 100%)."""

    size: int = 46
    radius: int = 14
    idle_fill: tuple = (24, 26, 32, 210)
    hover_fill: tuple = (46, 92, 196, 238)
    press_fill: tuple = (30, 68, 150, 250)
    stroke: tuple = (255, 255, 255, 70)
    glyph: tuple = (240, 244, 250, 235)
    badge: tuple = (29, 78, 216, 255)
    #: Horizontal space reserved for the caption buttons of a maximized window.
    #: Docking clearance from the right edge so the button sits just LEFT of
    #: the caption minimise button (Win11 caption buttons are ~46 logical px,
    #: three of them plus a small gutter).
    clear_of_window_controls: int = 144
    #: Vertical offset: hugs the caption row so the button lines up with the
    #: minimise button it docks beside.
    top_offset: int = 2


@dataclass(frozen=True)
class PreviewTheme:
    fill: tuple = (60, 130, 246, 44)
    #: deep blue clears 3:1 on light desktops (5.17:1 on white, 3.15:1 on
    #: #202020); the white halo carries the outline on dark desktops (16.3:1).
    stroke: tuple = (37, 99, 235, 235)
    halo: tuple = (255, 255, 255, 215)
    label: tuple = (255, 255, 255, 238)
    label_bg: tuple = (22, 24, 30, 208)
    width: int = 3
    corner: int = 12


def _font(size: int):
    """Load the first available UI font, falling back to Pillow's bitmap one."""
    for name in ("segoeui.ttf", "seguisb.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    return ImageFont.load_default()


def draw_button(theme: ButtonTheme, state: str, count: int, scale: float) -> Image.Image:
    """Rounded tile glyph with a live window-count badge."""
    side = max(24, int(theme.size * scale))
    pad = max(2, int(4 * scale))
    image = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    fill = {
        "idle": theme.idle_fill,
        "hover": theme.hover_fill,
        "press": theme.press_fill,
    }.get(state, theme.idle_fill)
    radius = max(4, int(theme.radius * scale))
    draw.rounded_rectangle([pad, pad, side - pad - 1, side - pad - 1],
                           radius=radius, fill=fill, outline=theme.stroke,
                           width=max(1, int(round(scale))))

    # A 2x2 grid: the "arrange my windows" metaphor, readable at 46 px.
    glyph = side - 2 * pad - max(6, int(10 * scale))
    gx = (side - glyph) / 2
    gy = (side - glyph) / 2
    gap = max(2, glyph * 0.14)
    cell = (glyph - gap) / 2
    for row in range(2):
        for column in range(2):
            x0 = gx + column * (cell + gap)
            y0 = gy + row * (cell + gap)
            draw.rounded_rectangle([x0, y0, x0 + cell, y0 + cell],
                                   radius=max(1, int(cell * 0.2)),
                                   fill=theme.glyph)

    if count > 0:
        badge = max(8, int(side * 0.24))
        cx = side - badge - int(3 * scale)
        cy = badge + int(2 * scale)
        draw.ellipse([cx - badge, cy - badge, cx + badge, cy + badge],
                     fill=theme.badge, outline=(255, 255, 255, 210),
                     width=max(1, int(scale)))
        text = str(count) if count < 10 else "9+"
        font = _font(max(10, int(badge * 1.2)))
        box = draw.textbbox((0, 0), text, font=font)
        draw.text((cx - (box[0] + box[2]) / 2, cy - (box[1] + box[3]) / 2),
                  text, font=font, fill=(255, 255, 255, 255))
    return image


@dataclass(frozen=True)
class CaptionTheme:
    """Metrics for the per-window caption button (native Win11 look).

    No plate, no circle: just a thin 4-pane window glyph, like the glyphs
    Windows itself paints between the caption icons.
    """

    width: int = 46
    height: int = 31
    #: Caption buttons before this one (minimise, maximise, close).
    buttons_right_of_it: int = 3
    glyph_light: tuple = (252, 252, 254, 225)   # on dark title bars
    glyph_dark: tuple = (28, 30, 36, 215)       # on light title bars
    hover_light: tuple = (255, 255, 255, 34)
    hover_dark: tuple = (0, 0, 0, 26)
    press_boost: int = 26
    stroke: int = 2  # glyph stroke width in logical px at 100%


def caption_slot(rect: Cell, scale: float, theme: CaptionTheme | None = None
                 ) -> Cell:
    """Where the button sits for a window whose visible bounds are *rect*.

    *rect* is (left, top, right, bottom) physical pixels. The button takes
    one caption-button slot directly left of the minimise button.
    """
    theme = theme or CaptionTheme()
    bw = max(20, int(round(theme.width * scale)))
    bh = max(16, int(round(theme.height * scale)))
    x = rect[2] - bw * (theme.buttons_right_of_it + 1)
    y = rect[1]
    # never leave the window itself
    x = max(x, rect[0] + int(4 * scale))
    return (int(x), int(y), bw, bh)


def draw_caption_button(w: int, h: int, state: str, dark_title: bool,
                        scale: float,
                        theme: CaptionTheme | None = None) -> Image.Image:
    """Flat, native-feeling caption glyph: a window split into four panes."""
    theme = theme or CaptionTheme()
    image = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    if state in ("hover", "press"):
        base = theme.hover_light if dark_title else theme.hover_dark
        alpha = base[3] + (theme.press_boost if state == "press" else 0)
        fill = base[:3] + (min(255, alpha),)
        r = max(3, int(4 * scale))
        # Windows paints the hover plate inset like the caption buttons.
        m = int(3 * scale)
        draw.rounded_rectangle([m, m, w - m - 1, h - m - 1], radius=r, fill=fill)

    glyph = min(int(16 * scale), w - int(10 * scale), h - int(9 * scale))
    glyph = max(9, glyph)
    gx0 = (w - glyph) / 2
    gy0 = (h - glyph) / 2
    stroke = max(1, int(round(theme.stroke * scale)))
    colour = theme.glyph_light if dark_title else theme.glyph_dark
    x1, y1 = gx0, gy0
    x2, y2 = gx0 + glyph, gy0 + glyph
    # outer frame
    draw.rounded_rectangle([x1, y1, x2 - 1, y2 - 1],
                           radius=max(2, int(2.5 * scale)),
                           outline=colour, width=stroke)
    # inner split: one vertical, one horizontal -> four panes
    mid_x = int((x1 + x2) / 2) - stroke // 2
    mid_y = int((y1 + y2) / 2) - stroke // 2
    inset = stroke * 2
    draw.line([mid_x, y1 + inset, mid_x, y2 - 1 - inset], fill=colour,
              width=stroke)
    draw.line([x1 + inset, mid_y, x2 - 1 - inset, mid_y], fill=colour,
              width=stroke)
    return image


def draw_preview(cells: list[Cell], area: Cell, theme: PreviewTheme,
                 scale: float) -> Image.Image:
    """Ghost outline of the grid that is about to happen, inside *area*."""
    ax, ay, aw, ah = area
    if aw < 2 or ah < 2:
        return Image.new("RGBA", (2, 2), (0, 0, 0, 0))
    image = Image.new("RGBA", (int(aw), int(ah)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    line = max(1, int(round(theme.width * scale)))
    radius = max(3, int(theme.corner * scale))
    for x, y, cw, ch in cells:
        box = [x - ax + line, y - ay + line, x - ax + cw - line, y - ay + ch - line]
        draw.rounded_rectangle(box, radius=radius, fill=theme.fill,
                               outline=theme.halo, width=line + 2)
        draw.rounded_rectangle(box, radius=radius, outline=theme.stroke,
                               width=line)
    return image


def draw_toast(text: str, theme: PreviewTheme, scale: float) -> Image.Image:
    """Small centred pill reporting the result of an action."""
    font = _font(max(12, int(15 * scale)))
    scratch = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    box = scratch.textbbox((0, 0), text, font=font)
    width = int(box[2] - box[0]) + int(34 * scale)
    height = int(box[3] - box[1]) + int(20 * scale)
    image = Image.new("RGBA", (max(24, width), max(24, height)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([0, 0, image.width - 1, image.height - 1],
                           radius=image.height // 2, fill=theme.label_bg,
                           outline=(125, 185, 255, 130), width=1)
    draw.text((int(17 * scale) - box[0], (image.height - (box[3] - box[1])) / 2 - box[1]),
              text, font=font, fill=theme.label)
    return image