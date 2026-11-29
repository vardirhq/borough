#!/usr/bin/env python3
"""Borough's interface icons: white glyphs on transparent, drawn in code.

    python3 tools/icons.py      # writes assets/textures/icons/*.png and white.png

White so Weave can colour them with `tint`, the way a web page colours an
icon font: one picture serves every state. Drawn at 4x and reduced, so edges
stay smooth at phone sizes. Each icon is a few primitives on a 24-unit grid,
the convention icon sets use, so they read as one family.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "textures"
SIZE = 96          # written size, pixels
SCALE = 4          # drawn at this multiple, then reduced
U = SIZE * SCALE / 24.0   # one grid unit in drawing pixels
W = (255, 255, 255, 255)


def p(x, y):
    return (x * U, y * U)


def box(d, x0, y0, x1, y1, r=0.0, fill=W):
    d.rounded_rectangle([p(x0, y0), p(x1, y1)], radius=r * U, fill=fill)


def line(d, points, width=2.0):
    d.line([p(x, y) for x, y in points], fill=W, width=int(width * U), joint="curve")
    for x, y in (points[0], points[-1]):
        r = width * U / 2
        d.ellipse([x * U - r, y * U - r, x * U + r, y * U + r], fill=W)


def circle(d, cx, cy, r, fill=W, outline=None, width=2.0):
    d.ellipse([p(cx - r, cy - r), p(cx + r, cy + r)], fill=fill,
              outline=outline, width=int(width * U) if outline else 0)


def poly(d, points, fill=W):
    d.polygon([p(x, y) for x, y in points], fill=fill)


def cut(d, draw_fn):
    """Draws in transparency: holes in what is already there."""
    draw_fn(d, (0, 0, 0, 0))


# --- The icons ------------------------------------------------------------

def look(d):
    circle(d, 10, 10, 6.5, fill=None, outline=W, width=2.4)
    line(d, [(15, 15), (20.5, 20.5)], 3)


def road(d):
    poly(d, [(8, 3), (16, 3), (21, 21), (3, 21)])
    for y0, y1 in ((5, 8), (10.5, 13.5), (16, 19.5)):
        box(d, 11.2, y0, 12.8, y1, 0.4, fill=(0, 0, 0, 0))


def homes(d):
    poly(d, [(12, 3), (22, 11.5), (19.5, 11.5), (19.5, 21), (4.5, 21), (4.5, 11.5), (2, 11.5)])
    box(d, 10, 14, 14, 21, 0.6, fill=(0, 0, 0, 0))


def shops(d):
    box(d, 4, 10, 20, 21, 1)
    poly(d, [(3, 4), (21, 4), (22, 10), (2, 10)])
    for x in (6.5, 11, 15.5):
        poly(d, [(x - 0.9, 4), (x + 0.9, 4), (x + 1.1, 10), (x - 1.1, 10)], fill=(0, 0, 0, 0))
    box(d, 7, 13, 11.5, 18, 0.5, fill=(0, 0, 0, 0))
    box(d, 13.5, 13, 17, 21, 0.5, fill=(0, 0, 0, 0))


def works(d):
    poly(d, [(2, 21), (2, 11), (8, 14), (8, 11), (14, 14), (14, 4), (18, 4), (18, 14), (22, 14), (22, 21)])
    for x in (5, 10, 15.5):
        box(d, x, 16.5, x + 2.5, 18.5, 0.3, fill=(0, 0, 0, 0))


def clear(d):
    # A bin: the lid, its handle, and a ribbed body.
    box(d, 3, 5, 21, 7.5, 1)
    box(d, 9, 2.5, 15, 5.5, 1)
    box(d, 10.5, 3.6, 13.5, 5, 0.3, fill=(0, 0, 0, 0))
    poly(d, [(5, 8.5), (19, 8.5), (17.6, 21.5), (6.4, 21.5)])
    for x in (9, 12, 15):
        box(d, x - 0.8, 11, x + 0.8, 19, 0.6, fill=(0, 0, 0, 0))


def park(d):
    circle(d, 12, 9, 6.5)
    circle(d, 7.5, 12.5, 4)
    circle(d, 16.5, 12.5, 4)
    box(d, 10.8, 13, 13.2, 21.5, 0.6)


def power(d):
    poly(d, [(13.5, 2), (5, 13.5), (11, 13.5), (9.5, 22), (19, 9.5), (13, 9.5)])


def fast(d):
    poly(d, [(3, 5), (12, 12), (3, 19)])
    poly(d, [(12, 5), (21, 12), (12, 19)])


def play(d):
    poly(d, [(7, 4), (19, 12), (7, 20)])


def coin(d):
    circle(d, 12, 12, 10)
    font = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "AlegreyaSans-Bold.ttf"), int(16 * U))
    d.text(p(12, 12.6), "$", font=font, anchor="mm", fill=(0, 0, 0, 0))


def people(d):
    circle(d, 9, 7.5, 3.6)
    d.pieslice([p(3, 12), p(15, 24)], 180, 360, fill=W)
    circle(d, 16.5, 8.5, 2.9)
    d.pieslice([p(12.5, 13.5), p(21.5, 22.5)], 180, 360, fill=W)


def jobs(d):
    box(d, 3, 8, 21, 20, 2)
    box(d, 8.5, 4, 15.5, 9, 1.5)
    box(d, 10.5, 5.8, 13.5, 8.5, 0.5, fill=(0, 0, 0, 0))
    box(d, 3, 12.5, 21, 13.8, 0, fill=(0, 0, 0, 0))


def heart(d):
    circle(d, 8, 9, 5)
    circle(d, 16, 9, 5)
    poly(d, [(3.2, 10.5), (20.8, 10.5), (12, 21)])


def ballot(d):
    # A paper going into a box, ticked.
    box(d, 6, 2, 18, 13, 1)
    line_cut = [(9, 7.5), (11.2, 9.8), (15.2, 5)]
    d.line([p(x, y) for x, y in line_cut], fill=(0, 0, 0, 0), width=int(1.8 * U), joint="curve")
    box(d, 2.5, 11, 21.5, 21.5, 1.6)
    box(d, 5, 11.6, 19, 13.4, 0.5, fill=(0, 0, 0, 0))


def smoke(d):
    circle(d, 8, 15, 5)
    circle(d, 14, 12, 6)
    circle(d, 17.5, 16, 4.5)
    box(d, 5, 15, 20, 20.5, 2.5)


def alert(d):
    poly(d, [(12, 2.5), (22.5, 21), (1.5, 21)])
    box(d, 10.8, 8.5, 13.2, 15, 0.8, fill=(0, 0, 0, 0))
    circle(d, 12, 17.8, 1.4, fill=(0, 0, 0, 0))


def close(d):
    line(d, [(6, 6), (18, 18)], 2.6)
    line(d, [(18, 6), (6, 18)], 2.6)


def check(d):
    circle(d, 12, 12, 10)
    d.line([p(7, 12.5), p(10.5, 16), p(17, 8.5)], fill=(0, 0, 0, 0), width=int(2.6 * U), joint="curve")


def trend_up(d):
    line(d, [(3, 18), (9, 12), (13, 15), (20, 7)], 2.4)
    poly(d, [(15, 5), (22, 5), (22, 12)])


ICONS = {
    "look": look, "road": road, "homes": homes, "shops": shops, "works": works,
    "clear": clear, "park": park, "power": power, "fast": fast, "play": play,
    "coin": coin, "people": people, "jobs": jobs, "heart": heart, "ballot": ballot,
    "smoke": smoke, "alert": alert, "close": close, "trend-up": trend_up, "check": check,
}


def render(fn):
    image = Image.new("RGBA", (SIZE * SCALE, SIZE * SCALE), (0, 0, 0, 0))
    fn(ImageDraw.Draw(image))
    return image.resize((SIZE, SIZE), Image.LANCZOS)


def build(out=OUT):
    (out / "icons").mkdir(parents=True, exist_ok=True)
    for name, fn in ICONS.items():
        render(fn).save(out / "icons" / f"{name}.png", optimize=True)
    Image.new("RGBA", (8, 8), W).save(out / "white.png")
    return sorted(ICONS)


if __name__ == "__main__":
    names = build()
    print(f"wrote {len(names)} icons to {OUT / 'icons'}")
