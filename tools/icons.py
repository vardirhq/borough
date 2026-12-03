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


def clipboard(d):
    box(d, 5, 4, 19, 22, 2)
    box(d, 9, 2, 15, 5, 1)
    for y in (9, 13, 17):
        box(d, 8, y, 16, y + 1.5, 0.6, fill=(0, 0, 0, 0))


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


T = (0, 0, 0, 0)


def zones(d):
    # Four plots on a grid: the zoning category.
    for x0, y0 in ((3, 3), (13, 3), (3, 13), (13, 13)):
        box(d, x0, y0, x0 + 8, y0 + 8, 1.6)


def utilities(d):
    # A bolt and a drop side by side: power and water.
    poly(d, [(8, 2), (3, 13), (7.5, 13), (5, 22), (12, 9.5), (7.5, 9.5), (10.5, 2)])
    poly(d, [(17, 7), (21.5, 15), (12.5, 15)])
    circle(d, 17, 16.5, 4.5)


def services(d):
    # A civic building: pediment, columns, steps.
    poly(d, [(12, 2.5), (22, 8), (2, 8)])
    for x in (4.5, 9, 13.5, 18):
        box(d, x, 9.5, x + 1.8, 18, 0.3)
    box(d, 2.5, 19, 21.5, 21.5, 0.5)


def leisure(d):
    # A bench under a tree.
    circle(d, 12, 8, 6)
    box(d, 11, 10, 13, 15, 0.3)
    box(d, 3, 15.5, 21, 17.5, 0.6)
    box(d, 5, 17.5, 6.8, 21.5, 0.3)
    box(d, 17.2, 17.5, 19, 21.5, 0.3)


def wind(d):
    box(d, 11, 10, 13, 22, 0.5)
    circle(d, 12, 9, 2)
    poly(d, [(11.2, 8.5), (12.8, 8.5), (13.2, 1.5), (10.8, 1.5)])
    poly(d, [(12.8, 9.6), (13.6, 8.2), (20, 12.8), (18.8, 14.8)])
    poly(d, [(11.2, 9.6), (10.4, 8.2), (4, 12.8), (5.2, 14.8)])


def tower(d):
    box(d, 5, 3, 19, 12, 3)
    for x in (6.5, 16):
        line(d, [(x + 0.7, 12), (x + 0.7 + (1.5 if x < 10 else -1.5) * -1, 21.5)], 1.8)
    line(d, [(8, 17), (16, 17)], 1.6)


def clinic(d):
    box(d, 3, 3, 21, 21, 4)
    box(d, 10, 6.5, 14, 17.5, 0.6, fill=T)
    box(d, 6.5, 10, 17.5, 14, 0.6, fill=T)


def school(d):
    # A mortarboard.
    poly(d, [(12, 4), (23, 9.5), (12, 15), (1, 9.5)])
    poly(d, [(6, 12), (18, 12), (18, 18), (12, 20.5), (6, 18)])
    line(d, [(20.5, 10.5), (20.5, 17)], 1.4)


def police(d):
    # A shield with a star.
    poly(d, [(12, 2), (21, 5.5), (20, 14), (12, 22), (4, 14), (3, 5.5)])
    star = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 4.2 if i % 2 == 0 else 1.8
        star.append((12 + r * math.cos(a), 11.5 + r * math.sin(a)))
    poly(d, star, fill=T)


def fire(d):
    # A flame.
    poly(d, [(12, 2), (17.5, 9), (19, 14), (17, 19.5), (12, 22), (7, 19.5), (5, 14), (7, 9.5), (9, 12)])
    poly(d, [(12, 11), (15, 15.5), (14.5, 19), (12, 20.5), (9.5, 19), (9, 16)], fill=T)


def playground(d):
    # A swing: frame, ropes and a seat.
    line(d, [(3, 21), (7, 4), (17, 4), (21, 21)], 2.2)
    line(d, [(10, 4), (10, 15)], 1.3)
    line(d, [(14, 4), (14, 15)], 1.3)
    box(d, 8.5, 15, 15.5, 17.2, 0.6)


def plaza(d):
    # A fountain: a basin and a rising jet.
    box(d, 2.5, 16, 21.5, 21, 2)
    box(d, 6, 12.5, 18, 15, 1)
    box(d, 10.8, 7, 13.2, 13, 0.5)
    for cx, cy in ((12, 4.5), (6.5, 8.5), (17.5, 8.5)):
        circle(d, cx, cy, 1.9)


def tree(d):
    poly(d, [(12, 1.5), (19.5, 12), (15.5, 12), (21, 18.5), (3, 18.5), (8.5, 12), (4.5, 12)])
    box(d, 10.5, 18.5, 13.5, 22.5, 0.4)


def lock(d):
    circle(d, 12, 8.5, 5, fill=None, outline=W, width=2.2)
    box(d, 5, 10, 19, 21.5, 2)
    circle(d, 12, 15, 1.8, fill=T)


def pause(d):
    box(d, 6, 4, 10, 20, 1)
    box(d, 14, 4, 18, 20, 1)


def star(d):
    points = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 10.5 if i % 2 == 0 else 4.4
        points.append((12 + r * math.cos(a), 12.8 + r * math.sin(a)))
    poly(d, points)


def flag(d):
    box(d, 4, 2.5, 6.4, 22, 0.6)
    poly(d, [(6.4, 3.5), (20.5, 3.5), (16.5, 8.5), (20.5, 13.5), (6.4, 13.5)])


def undo(d):
    # A curved arrow turning back to the left.
    d.arc([p(5, 6), p(21, 21)], start=180, end=360 + 90, fill=W, width=int(2.6 * U))
    poly(d, [(1.5, 13.5), (9, 13.5), (5.2, 7.5)])


def hall(d):
    """The council's seal: a hall with a pediment, columns and steps."""
    poly(d, [(3, 9.5), (12, 3.5), (21, 9.5)])
    box(d, 4, 10.5, 20, 12, 0.3)
    for x in (5.5, 9.5, 13.5, 17.5):
        box(d, x - 0.1, 12.5, x + 1.6, 18, 0.3)
    box(d, 3, 18.5, 21, 20.5, 0.4)


def chart(d):
    for x0, top in ((4, 11), (10.5, 5), (17, 14)):
        box(d, x0, top, x0 + 3.5, 19, 0.8)
    box(d, 2.5, 19.5, 21.5, 21.5, 0.6)


def gear(d):
    for i in range(8):
        a = i * math.pi / 4
        cx, cy = 12 + 7.6 * math.cos(a), 12 + 7.6 * math.sin(a)
        d.ellipse([p(cx - 2.3, cy - 2.3), p(cx + 2.3, cy + 2.3)], fill=W)
    circle(d, 12, 12, 7.4)
    cut(d, lambda d, c: circle(d, 12, 12, 3.2, fill=c))


def water(d):
    poly(d, [(12, 2), (18.5, 12.5), (5.5, 12.5)])
    circle(d, 12, 14.5, 6.5)


def sliders(d):
    for y, knob in ((6, 15.5), (12, 8.5), (18, 14)):
        line(d, [(3.5, y), (20.5, y)], 2)
        circle(d, knob, y, 3.1)


def pin(d):
    circle(d, 12, 9.5, 7)
    poly(d, [(6.2, 13.2), (17.8, 13.2), (12, 22)])
    cut(d, lambda d, c: circle(d, 12, 9.5, 2.8, fill=c))


def prev(d):
    line(d, [(15, 4.5), (7.5, 12), (15, 19.5)], 3)


def next_(d):
    line(d, [(9, 4.5), (16.5, 12), (9, 19.5)], 3)


ICONS = {
    "look": look, "clipboard": clipboard, "road": road, "homes": homes, "shops": shops, "works": works,
    "clear": clear, "park": park, "power": power, "fast": fast, "play": play,
    "coin": coin, "people": people, "jobs": jobs, "heart": heart, "ballot": ballot,
    "smoke": smoke, "alert": alert, "close": close, "trend-up": trend_up, "check": check,
    "zones": zones, "utilities": utilities, "services": services, "leisure": leisure,
    "wind": wind, "tower": tower, "clinic": clinic, "school": school, "police": police,
    "fire": fire, "playground": playground, "plaza": plaza, "tree": tree, "lock": lock,
    "pause": pause, "star": star, "flag": flag, "water": water, "undo": undo, "hall": hall, "chart": chart, "gear": gear,
    "sliders": sliders, "pin": pin, "prev": prev, "next": next_,
}


# --- Region pictures --------------------------------------------------------
#
# Small coloured maps for the title menu's region tiles: drawn, not shot, so
# they read at a glance and stay the same on every machine. Drawn at 4x on a
# 280x112 grid and reduced.

PICTURE = (280, 112)
GRASS, GRASS_DARK, RIVER, SEA, SAND, ROOF, WALL, ROAD = (
    (140, 194, 116), (98, 158, 86), (61, 143, 208), (52, 128, 196), (232, 215, 166),
    (200, 85, 77), (255, 248, 234), (110, 112, 118))


class Scaled:
    """An ImageDraw that takes coordinates on the picture's own grid."""

    def __init__(self, draw):
        self.d = draw

    def _pts(self, points):
        return [(x * SCALE, y * SCALE) for x, y in points]

    def ellipse(self, box, fill):
        self.d.ellipse([c * SCALE for c in box], fill=fill)

    def rectangle(self, box, fill):
        self.d.rectangle([c * SCALE for c in box], fill=fill)

    def polygon(self, points, fill):
        self.d.polygon(self._pts(points), fill=fill)

    def line(self, points, fill, width):
        self.d.line(self._pts(points), fill=fill, width=width * SCALE, joint="curve")
        r = width * SCALE / 2
        for x, y in (points[0], points[-1]):
            self.d.ellipse([x * SCALE - r, y * SCALE - r, x * SCALE + r, y * SCALE + r], fill=fill)


def house(d, x, y, size=1.0):
    w, h = 12 * size, 9 * size
    d.rectangle([x, y, x + w, y + h], fill=WALL)
    d.polygon([(x - 1.5 * size, y), (x + w / 2, y - 6 * size), (x + w + 1.5 * size, y)], fill=ROOF)


def valley(d):
    w, h = PICTURE
    for x0, y0, r in ((10, 4, 40), (236, 92, 46), (130, -14, 30)):
        d.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=GRASS_DARK)
    points = [(x, 60 + 18 * math.sin(x / 34.0) + 5 * math.sin(x / 11.0)) for x in range(-8, w + 9, 4)]
    d.line(points, fill=SAND, width=22)
    d.line(points, fill=RIVER, width=14)
    for x, y in ((150, 20), (168, 24), (186, 20)):
        house(d, x, y)


def coast(d):
    w, h = PICTURE
    edge = [(150 + 22 * math.sin(y / 18.0), y) for y in range(-4, h + 5, 4)]
    d.polygon([(w, -4), *edge, (w, h + 4)], fill=SEA)
    d.line(edge, fill=SAND, width=12)
    d.ellipse([212, 24, 258, 56], fill=SAND)
    d.ellipse([217, 28, 253, 52], fill=GRASS)
    d.ellipse([20, 68, 74, 102], fill=GRASS_DARK)
    for x, y in ((60, 26), (80, 30)):
        house(d, x, y)


def lakes(d):
    for x0, y0, x1, y1 in ((24, 18, 110, 60), (150, 54, 238, 98), (188, 10, 238, 38)):
        d.ellipse([x0 - 5, y0 - 5, x1 + 5, y1 + 5], fill=SAND)
        d.ellipse([x0, y0, x1, y1], fill=RIVER)
    for x, y in ((132, 20), (146, 30), (126, 38), (60, 84), (76, 92), (92, 80), (254, 72)):
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=GRASS_DARK)


def original(d):
    w, h = PICTURE
    d.rectangle([-2, 50, w + 2, 62], fill=ROAD)
    d.rectangle([124, -2, 136, h + 2], fill=ROAD)
    for x, y in ((40, 30), (70, 30), (160, 30), (192, 30), (40, 76), (160, 76), (222, 76)):
        house(d, x, y, 1.4)
    d.ellipse([84, 72, 110, 98], fill=GRASS_DARK)


PICTURES = {"valley": valley, "coast": coast, "lakes": lakes, "original": original}


def picture(fn):
    w, h = PICTURE
    image = Image.new("RGBA", (w * SCALE, h * SCALE), GRASS + (255,))
    fn(Scaled(ImageDraw.Draw(image)))
    return image.resize((w, h), Image.LANCZOS)


def render(fn):
    image = Image.new("RGBA", (SIZE * SCALE, SIZE * SCALE), (0, 0, 0, 0))
    fn(ImageDraw.Draw(image))
    return image.resize((SIZE, SIZE), Image.LANCZOS)


def build(out=OUT):
    (out / "icons").mkdir(parents=True, exist_ok=True)
    for name, fn in ICONS.items():
        render(fn).save(out / "icons" / f"{name}.png", optimize=True)
    Image.new("RGBA", (8, 8), W).save(out / "white.png")
    (out / "regions").mkdir(parents=True, exist_ok=True)
    for name, fn in PICTURES.items():
        picture(fn).save(out / "regions" / f"{name}.png", optimize=True)
    return sorted(ICONS)


if __name__ == "__main__":
    names = build()
    print(f"wrote {len(names)} icons to {OUT / 'icons'}")
