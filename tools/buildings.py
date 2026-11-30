#!/usr/bin/env python3
"""Borough's building generator: every building, road and lot as a GLB.

Nothing here is modelled by hand. A building is a zone (homes, shops,
works), a density (1 small, 2 middling, 3 big) and a variant; the same
seed always gives the same model, so the output is reproducible and the
models are not committed by accident of taste.

    python3 tools/buildings.py            # writes assets/models and assets/prefabs

One grid cell is one world unit. A model stands on y = 0, centred on its
cell, and faces -Z (north, towards the top of the screen at the start); the
game turns it to face the road it was built beside. Keep every building
inside the cell's 0.86 footprint so neighbours never touch.

Roads are drawn once per neighbour mask (N=1, E=2, S=4, W=8), sixteen tiles,
so the game never has to rotate one: it picks `road-<mask>` and places it.

Why a fixed catalogue instead of a unique model per lot: the engine does not
instance or batch 3D draws yet (see the engine's docs/parity.md, 3D view
culling). A small set of repeated models is what instancing will make cheap,
so the catalogue stays small on purpose.
"""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb import Material, Mesh  # noqa: E402
import textures  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FOOT = 0.86          # the widest a building may be
ZONES = ("homes", "shops", "works")
DENSITIES = (1, 2, 3)
VARIANTS = 2

# --- Palette ----------------------------------------------------------------
# Soft, readable colours that stay apart from each other at phone size. A new
# colour goes here, never inline in a builder.
MATERIALS = {
    "grass": Material("#86b86b", 0.95),
    "grass-edge": Material("#5f8a4c", 0.95),
    "soil": Material("#8a6a4f", 0.95),
    "lot-homes": Material("#b9e0a5", 0.9),
    "lot-shops": Material("#a9cdf0", 0.9),
    "lot-works": Material("#f3d48f", 0.9),
    "asphalt": Material("#4b4f58", 0.9),
    "kerb": Material("#c9c4b8", 0.9),
    "paint": Material("#efe8d4", 0.7),
    "wall-cream": Material("#f2e6cc", 0.85),
    "wall-sand": Material("#e4cfa8", 0.85),
    "wall-rose": Material("#efc9b8", 0.85),
    "wall-brick": Material("#b5654a", 0.9),
    "wall-white": Material("#eef1f3", 0.8),
    "wall-stone": Material("#d5d0c4", 0.85),
    "timber-red": Material("#ac483d", 0.88),
    "timber-ochre": Material("#deb166", 0.88),
    "timber-sage": Material("#729791", 0.88),
    "timber-trim": Material("#f8eddc", 0.82),
    "garden-berry": Material("#db7280", 0.88),
    "concrete": Material("#b8b2a6", 0.9),
    "concrete-dark": Material("#8f877b", 0.9),
    "metal": Material("#9aa3ab", 0.5, 0.4),
    "roof-terracotta": Material("#c65a3f", 0.9),
    "roof-slate": Material("#5d6f86", 0.85),
    "roof-plum": Material("#8a5a5e", 0.85),
    "roof-flat": Material("#7b7b78", 0.9),
    # Windows glow faintly warm: lost in daylight, lit when the sun goes down.
    "glass": Material("#3e5f7c", 0.25, 0.1, "#ffc56b", 0.75),
    "glass-light": Material("#8fbcd9", 0.2, 0.1),
    "door": Material("#6b4a36", 0.8),
    "awning-red": Material("#e0705a", 0.8),
    "awning-blue": Material("#3f86c4", 0.8),
    "awning-green": Material("#4f9a6b", 0.8),
    "sign": Material("#f4d35e", 0.6, 0.0, "#f4d35e", 0.4),
    "tree": Material("#4f8f4a", 0.95),
    "trunk": Material("#7a5a3e", 0.95),
    "cursor": Material("#ffffff", 0.5, 0.0, "#ffffff", 1.2),
    "cursor-bad": Material("#e05a4f", 0.5, 0.0, "#e05a4f", 1.2),
    "map-covered": Material("#36b567", 0.5, 0.0, "#36b567", 0.7),
    "map-new": Material("#3ba8ed", 0.5, 0.0, "#3ba8ed", 0.7),
    "mark-red": Material("#e0473c", 0.4, 0.0, "#e0473c", 0.6),
    "mark-white": Material("#ffffff", 0.4, 0.0, "#ffffff", 0.5),
    "mark-smoke": Material("#8a8f96", 0.9),
    "mark-smoke-dark": Material("#5d636b", 0.9),
    "mark-power": Material("#f5c23a", 0.4, 0.0, "#f5c23a", 0.8),
    "mark-dot": Material("#6c7684", 0.6),
    "mark-water": Material("#4aa3e8", 0.3, 0.0, "#4aa3e8", 0.7),
    "park-grass": Material("#6fb35a", 0.95),
    "path": Material("#e6d6b0", 0.95),
    "bench": Material("#8a5a3a", 0.85),
    "pond": Material("#5ba3d0", 0.2, 0.1),
    "plant-wall": Material("#c9c3b8", 0.85),
    "plant-stripe": Material("#d0503f", 0.8),
    "water": Material("#4f9fd1", 0.15, 0.1),
    "water-deep": Material("#3b84b8", 0.15, 0.1),
    "sand": Material("#e8d9a8", 0.95),
    "forest-floor": Material("#679f52", 0.95),
    "tree-dark": Material("#3f7a3e", 0.95),
    "car-red": Material("#d6453d", 0.35, 0.2),
    "car-blue": Material("#3c74c4", 0.35, 0.2),
    "car-yellow": Material("#f0b631", 0.35, 0.2),
    "tyre": Material("#2a2d33", 0.8),
    "smoke": Material("#d9d6d0", 0.95),
    "tank": Material("#d9dde0", 0.45, 0.3),
    "turbine": Material("#f1f3f4", 0.4, 0.1),
    "tower-tank": Material("#7fb2d6", 0.45, 0.25),
    "tower-legs": Material("#6f7a85", 0.6, 0.4),
    "clinic-cross": Material("#e0473c", 0.5, 0.0, "#e0473c", 0.5),
    "police-blue": Material("#3b5f9e", 0.7),
    "police-light": Material("#6fa8ff", 0.4, 0.0, "#6fa8ff", 0.9),
    "fire-red": Material("#c9392f", 0.7),
    "fire-door": Material("#e9e1d0", 0.6),
    "school-roof": Material("#3f6e5a", 0.85),
    "play-red": Material("#e0574a", 0.6),
    "play-yellow": Material("#f2c14b", 0.6),
    "play-blue": Material("#4a8fd1", 0.6),
    "play-sand": Material("#ead8a4", 0.95),
    "plaza-stone": Material("#d8cfbd", 0.9),
    "fountain": Material("#bfc6cc", 0.7),
}

WALLS = {
    "homes": ["wall-cream", "wall-sand", "wall-rose", "wall-brick"],
    "shops": ["wall-white", "wall-stone", "wall-sand"],
    "works": ["concrete", "concrete-dark", "wall-brick"],
}
ROOFS = ["roof-terracotta", "roof-slate", "roof-plum"]
AWNINGS = ["awning-red", "awning-blue", "awning-green"]


def rng_for(name):
    """A random stream fixed by a name, so a model never changes by accident."""
    seed = int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "little")
    return random.Random(seed)


# --- Details ----------------------------------------------------------------

def windows(mesh, cx, cz, w, d, y, h, count, *, faces="NESW", material="glass", size=0.09):
    """A row of windows at height `y` on the named faces of a w x d block."""
    t = 0.012  # how far a window stands proud of the wall
    for face in faces:
        along = w if face in "NS" else d
        n = count if face in "NS" else max(1, round(count * d / w))
        for i in range(n):
            u = -along / 2 + along * (i + 0.5) / n
            if face == "N":
                mesh.box(material, (cx + u, y, cz - d / 2 - t / 2), (size, h, t))
            elif face == "S":
                mesh.box(material, (cx + u, y, cz + d / 2 + t / 2), (size, h, t))
            elif face == "E":
                mesh.box(material, (cx + w / 2 + t / 2, y, cz + u), (t, h, size))
            else:
                mesh.box(material, (cx - w / 2 - t / 2, y, cz + u), (t, h, size))


def door(mesh, cx, cz, d, width=0.1, height=0.16):
    mesh.box("door", (cx, height / 2, cz - d / 2 - 0.008), (width, height, 0.016))


def tree(mesh, x, z, scale=1.0):
    mesh.cylinder("trunk", (x, 0.06 * scale, z), 0.02 * scale, 0.12 * scale, segments=5)
    mesh.sphere("tree", (x, 0.2 * scale, z), 0.09 * scale, rings=3, segments=6, squash=1.2)


# --- Homes ------------------------------------------------------------------

def timber_gable(mesh, wall, roof, x, z, width, depth, eaves, rise, *, base=0):
    """Painted boards continue into the gable under two thin roof slopes."""
    mesh.box(wall, (x, (base + eaves) / 2, z), (width, eaves - base, depth), bevel=0.006)
    mesh.wedge(wall, (x, eaves + rise / 2, z), (width, rise, depth))
    run = width / 2
    extra = 0.024
    pitch = math.degrees(math.atan2(rise, run))
    length = (run + extra) / math.cos(math.radians(pitch))
    for side in (-1, 1):
        mesh.box(roof, (x + side * (run + extra) / 2,
                        eaves + rise / 2 - rise * extra / (2 * run) + 0.007, z),
                 (length + 0.008, 0.025, depth + 0.05), rotation=(0, 0, -side * pitch))


def timber_front(mesh, x, z, width, depth, eaves, *, floors=1):
    """Cream frames and warm windows give even a small frontage a clear face."""
    front = z - depth / 2
    height = 0.155 if floors == 1 else 0.21
    mesh.box("timber-trim", (x, height / 2, front - 0.008), (0.112, height, 0.016))
    mesh.box("door", (x, (height - 0.018) / 2, front - 0.018), (0.079, height - 0.018, 0.009))
    mesh.box("kerb", (x, 0.019, front - 0.038), (0.13, 0.038, 0.061))
    for side in (-1, 1):
        wx = x + side * width * 0.29
        for floor in range(floors):
            y = eaves * (0.55 if floors == 1 else (0.31 + 0.36 * floor))
            mesh.box("timber-trim", (wx, y, front - 0.006), (0.094, 0.105, 0.012))
            mesh.box("glass", (wx, y + 0.003, front - 0.014), (0.070, 0.075, 0.008))
    windows(mesh, x, z, width, depth, eaves * 0.58, 0.077, 2, faces="ESW", size=0.068)


def garden_box(mesh, x, z, width):
    mesh.box("bench", (x, 0.022, z), (width, 0.044, 0.087))
    mesh.box("tree-dark", (x, 0.054, z), (width - 0.016, 0.028, 0.067), bevel=0.008)
    for offset in (-0.26, 0.0, 0.26):
        mesh.sphere("garden-berry", (x + width * offset, 0.075, z), 0.016, rings=2, segments=5)


def home_1(mesh, r, variant):
    """A steep red cottage or a broader ochre home with a side porch."""
    if variant == 1:
        x, z, width, depth, eaves, rise = -0.05, 0.035, 0.41, 0.40, 0.28, 0.24
        wall, roof = "timber-red", "roof-slate"
        mesh.box("wall-brick", (0.035, 0.414, 0.115), (0.060, 0.19, 0.06))
        tree(mesh, 0.31, 0.26, r.uniform(0.8, 1.04))
    else:
        x, z, width, depth, eaves, rise = -0.055, 0.03, 0.52, 0.35, 0.32, 0.135
        wall, roof = "timber-ochre", "roof-terracotta"
        mesh.box("timber-trim", (0.284, 0.103, 0.011), (0.145, 0.206, 0.22))
        mesh.box(roof, (0.285, 0.214, 0.011), (0.197, 0.023, 0.27), rotation=(0, 0, -12))
        mesh.box("glass", (0.284, 0.13, -0.104), (0.079, 0.076, 0.008))
        tree(mesh, -0.315, 0.266, r.uniform(0.8, 1.04))
    timber_gable(mesh, wall, roof, x, z, width, depth, eaves, rise)
    timber_front(mesh, x, z, width, depth, eaves)
    mesh.box("path", (x, 0.005, -0.29), (0.105, 0.010, 0.25))
    garden_box(mesh, 0.26, -0.289, 0.19)


def home_2(mesh, _r, variant):
    """Two colorful timber homes, stepped for a broken street roofline."""
    colors = ("timber-red", "timber-ochre") if variant == 1 else ("timber-sage", "timber-red")
    heights = (0.52, 0.43) if variant == 1 else (0.44, 0.56)
    for i, x in enumerate((-0.201, 0.201)):
        wall = colors[i]
        roof, rise = ("roof-slate", 0.15) if wall != "timber-ochre" else ("roof-terracotta", 0.12)
        z = 0.04 + 0.04 * i
        timber_gable(mesh, wall, roof, x, z, 0.348, 0.48, heights[i], rise)
        timber_front(mesh, x, z, 0.348, 0.48, heights[i], floors=2)
        mesh.box("path", (x, 0.006, -0.31), (0.105, 0.012, 0.2))
    garden_box(mesh, 0.0, -0.27, 0.17)


def home_3(mesh, r):
    """A block of flats: floors of windows, a flat roof with its plant."""
    floors = r.randint(5, 7)
    floor = 0.22
    w, d = r.uniform(0.62, 0.78), r.uniform(0.5, 0.62)
    h = floors * floor
    wall = r.choice(["wall-cream", "wall-brick", "wall-stone"])
    mesh.box(wall, (0, h / 2, 0), (w, h, d), bevel=0.01)
    mesh.box("roof-flat", (0, h + 0.02, 0), (w + 0.02, 0.04, d + 0.02))
    mesh.box("concrete", (w * 0.2, h + 0.08, 0), (0.14, 0.1, 0.12))
    for f in range(floors):
        windows(mesh, 0, 0, w, d, floor * (f + 0.55), 0.1, 4 if w > 0.7 else 3)
    if r.random() < 0.5:
        for f in range(1, floors):
            mesh.box("concrete", (0, floor * f, -d / 2 - 0.03), (w * 0.7, 0.015, 0.06))
    door(mesh, 0, 0, d, width=0.14)
    tree(mesh, -0.36, -0.34, 0.8)


# --- Shops ------------------------------------------------------------------

def awning(mesh, colour, cx, w, d, y):
    mesh.box(colour, (cx, y, -d / 2 - 0.05), (w, 0.02, 0.1), rotation=(-15, 0, 0))


def shop_1(mesh, r):
    """A corner shop: one storey, a shopfront, an awning and a sign."""
    w, d, h = r.uniform(0.5, 0.62), r.uniform(0.42, 0.5), r.uniform(0.28, 0.34)
    mesh.box(r.choice(WALLS["shops"]), (0, h / 2, 0.04), (w, h, d), bevel=0.008)
    mesh.box("roof-flat", (0, h + 0.015, 0.04), (w + 0.02, 0.03, d + 0.02))
    mesh.box("glass-light", (0, 0.11, 0.04 - d / 2 - 0.006), (w * 0.7, 0.14, 0.012))
    awning(mesh, r.choice(AWNINGS), 0, w * 0.85, d - 0.08, 0.21)
    mesh.box("sign", (0, h + 0.07, 0.04 - d / 2 + 0.02), (w * 0.5, 0.08, 0.02))


def shop_2(mesh, r):
    """A parade: shops on the ground, offices above."""
    w, d, h = FOOT - r.uniform(0, 0.06), r.uniform(0.46, 0.56), r.uniform(0.52, 0.62)
    mesh.box(r.choice(WALLS["shops"]), (0, h / 2, 0), (w, h, d), bevel=0.008)
    mesh.box("roof-flat", (0, h + 0.015, 0), (w + 0.02, 0.03, d + 0.02))
    fronts = 2
    for i in range(fronts):
        x = -w / 2 + w * (i + 0.5) / fronts
        mesh.box("glass-light", (x, 0.1, -d / 2 - 0.006), (w / fronts * 0.75, 0.13, 0.012))
        awning(mesh, r.choice(AWNINGS), x, w / fronts * 0.85, d, 0.2)
    windows(mesh, 0, 0, w, d, h * 0.72, 0.1, 5, faces="NEW")
    mesh.box("sign", (-w * 0.25, h + 0.06, -d / 2 + 0.02), (w * 0.3, 0.07, 0.02))


def shop_3(mesh, r):
    """An office tower: a glass shaft, stepped back at the top."""
    floors = r.randint(8, 11)
    floor = 0.2
    w, d = r.uniform(0.5, 0.62), r.uniform(0.5, 0.62)
    h = floors * floor
    mesh.box("wall-stone", (0, 0.1, 0), (w + 0.06, 0.2, d + 0.06))
    mesh.box("glass", (0, h / 2 + 0.1, 0), (w, h, d))
    for f in range(1, floors + 1):
        mesh.box("wall-white", (0, 0.1 + f * floor, 0), (w + 0.012, 0.02, d + 0.012))
    mesh.box("glass", (0, h + 0.22, 0), (w * 0.6, 0.24, d * 0.6))
    mesh.box("wall-white", (0, h + 0.35, 0), (w * 0.62, 0.02, d * 0.62))
    mesh.cylinder("metal", (w * 0.15, h + 0.5, 0), 0.008, 0.3, segments=4)
    door(mesh, 0, 0, d + 0.06, width=0.16, height=0.14)


# --- Works ------------------------------------------------------------------

def sawtooth(mesh, material, cx, cz, w, d, y, teeth):
    """A north-light roof: a row of wedges, steep face to the north."""
    tooth = d / teeth
    for i in range(teeth):
        z = cz - d / 2 + tooth * (i + 0.5)
        mesh.wedge(material, (cx, y + 0.05, z), (tooth, 0.1, w), rotation=(0, 90, 0))


def works_1(mesh, r):
    """A workshop: a shed with a north-light roof, a flue and a yard."""
    w, d, h = r.uniform(0.5, 0.62), r.uniform(0.46, 0.56), r.uniform(0.24, 0.3)
    wall = r.choice(WALLS["works"])
    mesh.box(wall, (0, h / 2, -0.06), (w, h, d))
    sawtooth(mesh, "roof-flat", 0, -0.06, w, d, h, 3)
    mesh.box("metal", (0, 0.11, -0.06 - d / 2 - 0.006), (w * 0.4, 0.2, 0.012))
    mesh.box("kerb", (0, 0.005, 0.32), (w, 0.01, 0.18))
    mesh.cylinder("metal", (0.18, 0.39, 0.08), 0.032, 0.32, segments=8)
    for i in range(r.randint(1, 3)):
        mesh.box("door", (-w / 3 + i * 0.12, 0.04, 0.3), (0.08, 0.08, 0.08))


def works_2(mesh, r):
    """A factory: a long hall, an office end and a chimney."""
    w, d, h = FOOT - 0.04, r.uniform(0.5, 0.6), r.uniform(0.38, 0.46)
    wall = r.choice(WALLS["works"])
    mesh.box(wall, (0, h / 2, 0), (w, h, d))
    sawtooth(mesh, "roof-flat", 0.05, 0, w * 0.75, d, h, 4)
    mesh.box("wall-stone", (-w / 2 + 0.11, h / 2 + 0.06, 0), (0.22, h + 0.12, d + 0.02))
    windows(mesh, -w / 2 + 0.11, 0, 0.22, d + 0.02, h * 0.75, 0.08, 2, faces="NS")
    mesh.box("metal", (0.1, 0.13, -d / 2 - 0.006), (0.22, 0.24, 0.012))
    mesh.cylinder("wall-brick", (0.31, 0.69, 0.18), 0.05, 0.9, top=0.04, segments=8)


def works_3(mesh, r):
    """A plant: a tall hall, storage tanks, twin stacks and a gantry."""
    w, d, h = r.uniform(0.44, 0.52), FOOT - 0.04, r.uniform(0.62, 0.74)
    mesh.box("concrete-dark", (-0.17, h / 2, 0), (w, h, d))
    mesh.box("roof-flat", (-0.17, h + 0.02, 0), (w + 0.02, 0.04, d + 0.02))
    windows(mesh, -0.17, 0, w, d, h * 0.8, 0.06, 4, faces="NE", material="glass-light")
    for z in (-0.2, 0.18):
        mesh.cylinder("tank", (0.27, 0.17, z), 0.13, 0.34, segments=10)
        mesh.cylinder("metal", (0.27, 0.35, z), 0.13, 0.02, top=0.08, segments=10)
    for x in (-0.3, -0.08):
        mesh.cylinder("concrete", (x, 1.1, 0.22), 0.045, 0.84, top=0.035, segments=8)
    mesh.box("metal", (0.06, h * 0.7, 0), (0.24, 0.02, 0.04))


BUILDERS = {
    ("homes", 1): home_1, ("homes", 2): home_2, ("homes", 3): home_3,
    ("shops", 1): shop_1, ("shops", 2): shop_2, ("shops", 3): shop_3,
    ("works", 1): works_1, ("works", 2): works_2, ("works", 3): works_3,
}


# --- Roads, lots, ground ----------------------------------------------------

ROAD = 0.56       # the carriageway's width
KERB = 0.06


def road(mesh, mask):
    """One road tile joined towards each set bit: N=1, E=2, S=4, W=8."""
    half, inner = 0.5, ROAD / 2
    mesh.box("kerb", (0, 0.01, 0), (1.0, 0.02, 1.0))
    mesh.box("asphalt", (0, 0.022, 0), (ROAD, 0.02, ROAD))
    arms = {1: (0, -1), 2: (1, 0), 4: (0, 1), 8: (-1, 0)}
    for bit, (dx, dz) in arms.items():
        if not mask & bit:
            continue
        length = half - inner
        centre = (dx * (inner + length / 2), 0.022, dz * (inner + length / 2))
        size = (length if dx else ROAD, 0.02, length if dz else ROAD)
        mesh.box("asphalt", centre, size)
        # A dash of centre line on each arm, so direction reads at a glance.
        dash = (0.12 if dx else 0.025, 0.004, 0.12 if dz else 0.025)
        mesh.box("paint", (dx * 0.36, 0.034, dz * 0.36), dash)
    if mask == 0:
        mesh.box("paint", (0, 0.034, 0), (0.1, 0.004, 0.1))
    # Trees on the corners of the kerb that no arm crosses, for a street feel.
    for sx, sz, bits in ((-1, -1, 9), (1, -1, 3), (1, 1, 6), (-1, 1, 12)):
        if mask & bits == 0:
            tree(mesh, sx * 0.4, sz * 0.4, 0.7)


def lot(mesh, zone):
    mesh.box(f"lot-{zone}", (0, 0.006, 0), (0.94, 0.012, 0.94))
    for sx in (-1, 1):
        mesh.box("paint", (sx * 0.45, 0.014, 0), (0.02, 0.004, 0.9))
        mesh.box("paint", (0, 0.014, sx * 0.45), (0.9, 0.004, 0.02))


def cursor(mesh, material="cursor"):
    """A frame round one cell: where a tool will land, or (red) where it cannot."""
    for sx in (-1, 1):
        mesh.box(material, (sx * 0.46, 0.04, 0), (0.06, 0.05, 0.98))
        mesh.box(material, (0, 0.04, sx * 0.46), (0.98, 0.05, 0.06))


def mark_road(mesh):
    """A map pin: this lot needs a road. Stands on y = 0; the game floats it."""
    mesh.cone("mark-red", (0, 0.11, 0), 0.07, 0.22, segments=10, rotation=(180, 0, 0))
    mesh.sphere("mark-red", (0, 0.28, 0), 0.11, rings=5, segments=10)
    mesh.sphere("mark-white", (0, 0.29, 0), 0.045, rings=3, segments=8)


def mark_power(mesh):
    """A lightning bolt: these lots need a power plant within reach."""
    t = 0.03
    # A bolt is not convex, so it is two convex pieces, each a prism.
    for piece in ([(-0.02, 0.36), (0.1, 0.36), (0.03, 0.2), (-0.09, 0.2)],
                  [(-0.09, 0.2), (0.09, 0.2), (-0.03, 0.0), (0.0, 0.17)]):
        front = [(x, y, t) for x, y in piece]
        back = [(x, y, -t) for x, y in piece]
        mesh.polygon("mark-power", front, (0, 0.18, 0))
        mesh.polygon("mark-power", back, (0, 0.18, 0))
        for i in range(len(piece)):
            a, b = piece[i], piece[(i + 1) % len(piece)]
            mesh.polygon("mark-power", [(a[0], a[1], t), (b[0], b[1], t), (b[0], b[1], -t), (a[0], a[1], -t)],
                         (sum(x for x, _ in piece) / 4, sum(y for _, y in piece) / 4, 0))


def mark_wait(mesh):
    """A speech bubble with three dots: this lot is waiting to be wanted."""
    mesh.cylinder("mark-white", (0, 0.3, 0), 0.2, 0.07, segments=16, rotation=(90, 0, 0))
    mesh.cone("mark-white", (-0.09, 0.12, 0), 0.06, 0.12, segments=6, rotation=(180, 0, 0))
    for x in (-0.09, 0.0, 0.09):
        mesh.sphere("mark-dot", (x, 0.3, 0.04), 0.034, rings=3, segments=6)
        mesh.sphere("mark-dot", (x, 0.3, -0.04), 0.034, rings=3, segments=6)


def mark_smoke(mesh):
    """A smoke cloud: works nearby are spoiling these homes."""
    for x, y, r, m in ((-0.1, 0.12, 0.1, "mark-smoke"), (0.05, 0.17, 0.13, "mark-smoke"),
                       (0.17, 0.1, 0.09, "mark-smoke-dark"), (0.0, 0.07, 0.1, "mark-smoke-dark")):
        mesh.sphere(m, (x, y, 0), r, rings=4, segments=8)


def smoke_puff(mesh):
    """A lightweight cloudlet to animate above chimneys in world space."""
    mesh.sphere("smoke", (0, 0, 0), 0.17, rings=3, segments=7)
    mesh.sphere("smoke", (0.13, 0.06, 0.02), 0.13, rings=3, segments=7)


def park(mesh, r):
    """A small park: lawn, a crossing path, trees, a pond and a bench."""
    mesh.box("park-grass", (0, 0.015, 0), (0.9, 0.03, 0.9), bevel=0.01)
    mesh.box("path", (0, 0.034, 0), (0.9, 0.006, 0.12))
    mesh.box("path", (0, 0.034, 0), (0.12, 0.006, 0.9))
    mesh.cylinder("pond", (0.24, 0.035, -0.24), 0.14, 0.01, segments=12)
    for x, z, s in ((-0.26, -0.26, 1.2), (-0.3, 0.27, 1.0), (0.27, 0.29, 1.1), (0.1, -0.36, 0.8)):
        tree(mesh, x, z, s * r.uniform(0.9, 1.1))
    mesh.box("bench", (-0.14, 0.06, 0.15), (0.16, 0.03, 0.05))
    mesh.box("bench", (-0.14, 0.09, 0.175), (0.16, 0.04, 0.01))


def power_plant(mesh, r):
    """A power plant: a turbine hall, a cooling tower and a stack."""
    mesh.box("plant-wall", (-0.14, 0.2, 0.1), (0.5, 0.4, 0.5), bevel=0.01)
    mesh.box("roof-flat", (-0.14, 0.41, 0.1), (0.52, 0.02, 0.52))
    mesh.box("plant-stripe", (-0.14, 0.33, 0.1), (0.505, 0.05, 0.505))
    windows(mesh, -0.14, 0.1, 0.5, 0.5, 0.16, 0.08, 4, faces="NE", material="glass-light")
    # A cooling tower: waisted, wider at the foot.
    mesh.cylinder("concrete", (0.24, 0.2, -0.2), 0.19, 0.4, top=0.13, segments=14)
    mesh.cylinder("concrete", (0.24, 0.5, -0.2), 0.13, 0.2, top=0.15, segments=14)
    mesh.cylinder("wall-brick", (-0.32, 0.55, -0.2), 0.04, 1.1, top=0.03, segments=8)
    mesh.cylinder("plant-stripe", (-0.32, 1.02, -0.2), 0.034, 0.06, segments=8)


# --- Utilities, services and leisure ----------------------------------------

def wind_turbine(mesh, r):
    """A wind turbine: a tapering white mast, a nacelle and three blades."""
    mesh.box("concrete", (0, 0.02, 0), (0.3, 0.04, 0.3), bevel=0.01)
    mesh.cylinder("turbine", (0, 0.62, 0), 0.04, 1.2, top=0.022, segments=10)
    mesh.box("turbine", (0, 1.24, 0.02), (0.06, 0.06, 0.14), bevel=0.01)
    mesh.sphere("turbine", (0, 1.24, -0.06), 0.03, rings=3, segments=8)
    # Blades in the plane facing -Z, at 120 degrees apart.
    for angle in (0, 120, 240):
        a = math.radians(angle)
        cx, cy = math.sin(a) * 0.19, 1.24 + math.cos(a) * 0.19
        mesh.box("turbine", (cx, cy, -0.075), (0.035, 0.38, 0.012), rotation=(0, 0, -angle))


def water_tower(mesh, r):
    """A water tower: a round tank on four legs, a ladder and a pump house."""
    for sx in (-1, 1):
        for sz in (-1, 1):
            mesh.box("tower-legs", (sx * 0.13, 0.3, sz * 0.13), (0.035, 0.6, 0.035))
    mesh.box("tower-legs", (0, 0.3, 0.13), (0.26, 0.02, 0.02))
    mesh.box("tower-legs", (0, 0.3, -0.13), (0.26, 0.02, 0.02))
    mesh.cylinder("tower-tank", (0, 0.76, 0), 0.22, 0.32, segments=16)
    mesh.cone("tower-tank", (0, 0.98, 0), 0.23, 0.12, segments=16)
    mesh.box("wall-stone", (0.25, 0.09, 0.27), (0.22, 0.18, 0.16), bevel=0.01)
    mesh.wedge("roof-slate", (0.25, 0.22, 0.27), (0.24, 0.08, 0.18), rotation=(0, 90, 0))


def clinic(mesh, r):
    """A clinic: a white two-storey block, a red cross on its front."""
    mesh.box("wall-white", (0, 0.24, 0.04), (0.7, 0.48, 0.5), bevel=0.01)
    mesh.box("roof-flat", (0, 0.49, 0.04), (0.72, 0.02, 0.52))
    windows(mesh, 0, 0.04, 0.7, 0.5, 0.14, 0.1, 5, faces="NEW", material="glass-light")
    windows(mesh, 0, 0.04, 0.7, 0.5, 0.34, 0.1, 5, faces="NESW")
    door(mesh, 0, 0.04, 0.5, width=0.16)
    mesh.box("clinic-cross", (0, 0.4, -0.22), (0.14, 0.04, 0.012))
    mesh.box("clinic-cross", (0, 0.4, -0.22), (0.04, 0.14, 0.012))
    mesh.box("wall-white", (0, 0.2, -0.3), (0.3, 0.02, 0.12))


def school(mesh, r):
    """A school: a brick hall with a clock gable, and a playground at the side."""
    mesh.box("play-sand", (0, 0.012, 0), (0.86, 0.024, 0.86))
    mesh.box("wall-brick", (-0.08, 0.17, 0.06), (0.66, 0.34, 0.42), bevel=0.01)
    mesh.wedge("school-roof", (-0.08, 0.42, 0.06), (0.7, 0.16, 0.46), rotation=(0, 90, 0))
    windows(mesh, -0.08, 0.06, 0.66, 0.42, 0.18, 0.14, 6, faces="NS", material="glass-light", size=0.07)
    mesh.box("wall-cream", (-0.08, 0.36, -0.17), (0.18, 0.2, 0.06))
    mesh.wedge("school-roof", (-0.08, 0.5, -0.17), (0.2, 0.08, 0.08), rotation=(0, 0, 0))
    mesh.cylinder("wall-white", (-0.08, 0.38, -0.205), 0.05, 0.01, segments=12, rotation=(90, 0, 0))
    door(mesh, -0.08, 0.06, 0.42, width=0.12)
    mesh.box("metal", (0.36, 0.08, 0.3), (0.012, 0.16, 0.012))
    mesh.box("play-red", (0.36, 0.17, 0.3), (0.1, 0.03, 0.06))


def police(mesh, r):
    """A police station: a stone block, a blue band, a lamp at the door."""
    mesh.box("wall-stone", (0, 0.2, 0.05), (0.7, 0.4, 0.5), bevel=0.01)
    mesh.box("police-blue", (0, 0.36, 0.05), (0.705, 0.06, 0.505))
    mesh.box("roof-flat", (0, 0.41, 0.05), (0.72, 0.02, 0.52))
    windows(mesh, 0, 0.05, 0.7, 0.5, 0.18, 0.12, 4, faces="NESW")
    door(mesh, 0, 0.05, 0.5, width=0.14)
    mesh.sphere("police-light", (0, 0.26, -0.22), 0.035, rings=3, segments=8)
    for x in (-0.25, 0.25):
        car(mesh, "police-blue", offset=(x, 0, -0.36), rotate=True)


def fire_station(mesh, r):
    """A fire station: a red hall with two tall doors and a hose tower."""
    mesh.box("fire-red", (-0.06, 0.2, 0.05), (0.62, 0.4, 0.52), bevel=0.01)
    mesh.box("roof-flat", (-0.06, 0.41, 0.05), (0.64, 0.02, 0.54))
    for x in (-0.2, 0.08):
        mesh.box("fire-door", (x, 0.13, -0.215), (0.2, 0.26, 0.012))
    windows(mesh, -0.06, 0.05, 0.62, 0.52, 0.33, 0.06, 4, faces="N")
    mesh.box("wall-brick", (0.32, 0.33, 0.22), (0.14, 0.66, 0.14))
    mesh.wedge("roof-slate", (0.32, 0.7, 0.22), (0.16, 0.08, 0.16), rotation=(0, 90, 0))


def playground(mesh, r):
    """A playground: soft sand, a slide, swings and a climbing frame."""
    mesh.box("park-grass", (0, 0.015, 0), (0.9, 0.03, 0.9), bevel=0.01)
    mesh.box("play-sand", (0, 0.034, 0), (0.62, 0.008, 0.62))
    # Swings: a frame with two seats.
    for x in (-0.28, 0.02):
        mesh.box("play-blue", (x, 0.16, -0.18), (0.02, 0.28, 0.02))
    mesh.box("play-blue", (-0.13, 0.3, -0.18), (0.34, 0.02, 0.02))
    for x in (-0.2, -0.06):
        mesh.box("metal", (x, 0.2, -0.18), (0.006, 0.18, 0.006))
        mesh.box("play-red", (x, 0.11, -0.18), (0.06, 0.012, 0.04))
    # A slide: a platform and a chute.
    mesh.box("play-yellow", (0.2, 0.12, 0.12), (0.12, 0.24, 0.12))
    mesh.box("play-red", (0.2, 0.25, 0.12), (0.14, 0.02, 0.14))
    mesh.box("play-blue", (0.2, 0.11, -0.04), (0.08, 0.016, 0.26), rotation=(-40, 0, 0))
    tree(mesh, -0.32, 0.3, 1.1)
    tree(mesh, 0.32, -0.33, 0.9)
    mesh.box("bench", (-0.12, 0.06, 0.32), (0.16, 0.03, 0.05))


def plaza(mesh, r):
    """A plaza: paved square, a fountain in the middle, benches and trees."""
    mesh.box("plaza-stone", (0, 0.015, 0), (0.9, 0.03, 0.9), bevel=0.01)
    mesh.cylinder("fountain", (0, 0.05, 0), 0.2, 0.05, segments=16)
    mesh.cylinder("pond", (0, 0.07, 0), 0.17, 0.012, segments=16)
    mesh.cylinder("fountain", (0, 0.13, 0), 0.03, 0.14, segments=8)
    mesh.cylinder("fountain", (0, 0.2, 0), 0.08, 0.02, segments=12)
    for x, z in ((-0.33, -0.33), (0.33, -0.33), (-0.33, 0.33), (0.33, 0.33)):
        mesh.box("park-grass", (x, 0.04, z), (0.16, 0.02, 0.16))
        tree(mesh, x, z, 1.05)
    for x, z, rot in ((0, -0.32, 0), (0, 0.32, 0)):
        mesh.box("bench", (x, 0.06, z), (0.16, 0.03, 0.05))


def single_tree(mesh, r):
    """One planted tree, a little taller than the copse's."""
    tree(mesh, r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), r.uniform(1.6, 1.9))


def handle(mesh):
    """A round grip on a waiting plan's end: a white disc in a dark ring,
    standing on a short post so it shows over lots and roads."""
    mesh.cylinder("mark-dot", (0, 0.1, 0), 0.2, 0.04, segments=20)
    mesh.cylinder("cursor", (0, 0.125, 0), 0.15, 0.02, segments=20)
    mesh.cylinder("mark-dot", (0, 0.04, 0), 0.03, 0.08, segments=8)


def mark_water(mesh):
    """A water drop: these lots need a water tower within reach to grow."""
    mesh.sphere("mark-water", (0, 0.12, 0), 0.1, rings=5, segments=10)
    mesh.cone("mark-water", (0, 0.27, 0), 0.085, 0.16, segments=10)


def woods(mesh, r):
    """A copse: a few trees of two greens, standing on the grass."""
    for i in range(r.randint(4, 6)):
        x, z = r.uniform(-0.32, 0.32), r.uniform(-0.32, 0.32)
        s = r.uniform(0.9, 1.5)
        mesh.cylinder("trunk", (x, 0.06 * s, z), 0.02 * s, 0.12 * s, segments=5)
        mesh.sphere(r.choice(("tree", "tree-dark")), (x, 0.2 * s, z), 0.09 * s, rings=3, segments=6, squash=1.2)


def water(mesh, mask):
    """Lake water to the cell's edge where a neighbour is water too, and a
    sandy bank on every side that is land. N=1, E=2, S=4, W=8."""
    mesh.box("water-deep", (0, -0.01, 0), (1.0, 0.02, 1.0))
    mesh.box("water", (0, 0.004, 0), (0.7, 0.008, 0.7))
    sides = {1: (0, -1), 2: (1, 0), 4: (0, 1), 8: (-1, 0)}
    for bit, (dx, dz) in sides.items():
        if mask & bit:
            mesh.box("water", (dx * 0.425, 0.004, dz * 0.425), (0.15 if dx else 0.7, 0.008, 0.15 if dz else 0.7))
        else:
            mesh.box("sand", (dx * 0.44, 0.012, dz * 0.44), (0.12 if dx else 1.0, 0.024, 0.12 if dz else 1.0))
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        horizontal = 2 if sx > 0 else 8
        vertical = 4 if sz > 0 else 1
        if mask & horizontal and mask & vertical:
            mesh.box("water", (sx * 0.425, 0.004, sz * 0.425), (0.15, 0.008, 0.15))
        else:
            mesh.box("sand", (sx * 0.44, 0.012, sz * 0.44), (0.12, 0.024, 0.12))


def car(mesh, colour, offset=(0, 0, 0), rotate=False):
    """A small car pointing along -Z, sized for one lane; `rotate` turns it
    to point along X, `offset` moves it (a car parked in a yard)."""
    ox, _, oz = offset

    def at(x, y, z):
        return (ox + z, y, oz + x) if rotate else (ox + x, y, oz + z)

    def size(w, h, d):
        return (d, h, w) if rotate else (w, h, d)
    mesh.box(colour, at(0, 0.045, 0), size(0.1, 0.05, 0.2), bevel=0.012)
    mesh.box(colour, at(0, 0.085, 0.015), size(0.085, 0.04, 0.1), bevel=0.01)
    mesh.box("glass-light", at(0, 0.085, -0.036), size(0.08, 0.03, 0.004))
    for x in (-0.05, 0.05):
        for z in (-0.065, 0.065):
            mesh.cylinder("tyre", at(x, 0.022, z), 0.022, 0.016, segments=8,
                          rotation=(90, 0, 0) if rotate else (0, 0, 90))


def ground(mesh, size):
    """The borough's land: a slab of grass `size` cells across, soil beneath."""
    mesh.box("grass", (0, -0.02, 0), (size, 0.04, size))
    mesh.box("grass-edge", (0, -0.1, 0), (size + 0.02, 0.12, size + 0.02))
    mesh.box("soil", (0, -0.4, 0), (size, 0.5, size), bevel=0.04)


# --- Catalogue --------------------------------------------------------------

# Single-cell buildings beyond the zones, by the name the game knows them by.
SERVICES = {
    "wind-turbine": wind_turbine, "water-tower": water_tower, "clinic": clinic,
    "school": school, "police": police, "fire-station": fire_station,
    "playground": playground, "plaza": plaza, "tree": single_tree,
}

GROUND_SIZE = 24


def large_homes(mesh, square):
    """A compact pair for two tiles, or a shared courtyard for four tiles."""
    width, depth = 1.78, 1.78 if square else 0.86
    mesh.box("park-grass", (0, 0.021, 0), (width, 0.042, depth), bevel=0.016)
    z = 0.08 if not square else -0.18
    for x, wall, eaves, rise, roof in (
        (-0.4, "timber-red", 0.62, 0.21, "roof-slate"),
        (0.4, "timber-ochre" if square else "timber-sage", 0.53, 0.18, "roof-terracotta"),
    ):
        house_depth = 0.75 if square else 0.51
        timber_gable(mesh, wall, roof, x, z, 0.65, house_depth, eaves, rise, base=0.042)
        timber_front(mesh, x, z, 0.65, house_depth, eaves, floors=2)
        front = z - house_depth / 2
        path_length = depth / 2 + front
        mesh.box("path", (x, 0.024, front - path_length / 2), (0.13, 0.006, path_length))
    garden_box(mesh, 0, -depth / 2 + 0.12, 0.36)
    if square:
        mesh.box("path", (0, 0.024, 0.49), (0.81, 0.006, 0.40), bevel=0.016)
        mesh.box("bench", (0, 0.095, 0.58), (0.32, 0.075, 0.088), bevel=0.008)
        for x in (-0.66, 0.66):
            tree(mesh, x, 0.61, 1.3)


def large_building(mesh, zone, square):
    """A purpose-built two- or four-cell building, centered and facing north."""
    if zone == "homes":
        large_homes(mesh, square)
        return
    width = 1.70
    depth = 1.60 if square else 0.68
    wall = {"shops": "wall-white", "works": "concrete"}[zone]
    height = {"shops": 0.55, "works": 0.65}[zone]
    mesh.box("grass-edge", (0, 0.035, 0), (1.80, 0.07, 1.78 if square else 0.86))
    mesh.box(wall, (0, 0.07 + height / 2, 0), (width, height, depth), bevel=0.02)
    mesh.box("roof-flat", (0, 0.07 + height + 0.035, 0), (width + 0.04, 0.07, depth + 0.04))
    if zone == "shops":
        windows(mesh, 0, 0, width, depth, 0.32, 0.22, 7, faces="N", material="glass-light", size=0.16)
        mesh.box("awning-red", (0, 0.60, -depth / 2 - 0.045), (1.50, 0.05, 0.12))
        door(mesh, 0, 0, depth, width=0.15, height=0.24)
    else:
        windows(mesh, 0, 0, width, depth, 0.42, 0.13, 6, faces="N")
        mesh.box("metal", (0, 0.22, -depth / 2 - 0.01), (0.36, 0.3, 0.02))
        mesh.cylinder("concrete-dark", (0.55, 0.91, 0.12), 0.08, 0.35, segments=8)


def large_hospital(mesh):
    """A two-by-two hospital with a clear red medical cross."""
    mesh.box("grass-edge", (0, 0.035, 0), (1.8, 0.07, 1.8))
    mesh.box("wall-white", (0, 0.48, 0), (1.62, 0.82, 1.50), bevel=0.025)
    mesh.box("roof-flat", (0, 0.92, 0), (1.68, 0.07, 1.56))
    windows(mesh, 0, 0, 1.62, 1.50, 0.55, 0.16, 6)
    mesh.box("clinic-cross", (0, 0.95, 0), (0.58, 0.025, 0.16))
    mesh.box("clinic-cross", (0, 0.95, 0), (0.16, 0.025, 0.58))
    door(mesh, 0, 0, 1.50, width=0.22, height=0.26)


def catalogue():
    """Every model Borough uses: (name, folder, builder)."""
    items = []
    for zone in ZONES:
        for density in DENSITIES:
            for variant in range(1, VARIANTS + 1):
                name = f"{zone}-{density}-{variant}"
                build = BUILDERS[(zone, density)]
                if zone == "homes" and density < 3:
                    items.append((name, "buildings", lambda m, n=name, b=build, v=variant: b(m, rng_for(n), v)))
                else:
                    items.append((name, "buildings", lambda m, n=name, b=build: b(m, rng_for(n))))
    for zone in ZONES:
        for shape in ("wide", "square"):
            items.append((f"{zone}-{shape}", "large", lambda m, z=zone, q=shape == "square": large_building(m, z, q)))
    items.append(("hospital-square", "large", large_hospital))
    for mask in range(16):
        items.append((f"road-{mask}", "roads", lambda m, k=mask: road(m, k)))
    for zone in ZONES:
        items.append((f"lot-{zone}", "lots", lambda m, z=zone: lot(m, z)))
    items.append(("cursor", "ui", cursor))
    items.append(("cursor-bad", "ui", lambda m: cursor(m, "cursor-bad")))
    items.append(("map-covered", "ui", lambda m: cursor(m, "map-covered")))
    items.append(("map-new", "ui", lambda m: cursor(m, "map-new")))
    items.append(("mark-road", "ui", mark_road))
    items.append(("mark-smoke", "ui", mark_smoke))
    items.append(("smoke-puff", "ui", smoke_puff))
    items.append(("mark-power", "ui", mark_power))
    items.append(("mark-wait", "ui", mark_wait))
    items.append(("park", "buildings", lambda m: park(m, rng_for("park"))))
    for variant in (1, 2):
        items.append((f"woods-{variant}", "land", lambda m, v=variant: woods(m, rng_for(f"woods-{v}"))))
    for mask in range(16):
        items.append((f"water-{mask}", "land", lambda m, k=mask: water(m, k)))
    for colour in ("red", "blue", "yellow"):
        items.append((f"car-{colour}", "ui", lambda m, c=colour: car(m, f"car-{c}")))
    items.append(("power-plant", "buildings", lambda m: power_plant(m, rng_for("power"))))
    for name, make in SERVICES.items():
        items.append((name, "buildings", lambda m, n=name, b=make: b(m, rng_for(n))))
    items.append(("mark-water", "ui", mark_water))
    items.append(("handle", "ui", handle))
    items.append(("ground", "land", lambda m: ground(m, GROUND_SIZE)))
    return items


def prefab(name, folder):
    return {
        "format_version": 1,
        "metadata": {"name": name},
        "entities": [{
            "id": name,
            "name": name,
            "transform_3d": {"position": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]},
            "components": {"sindri.model": {"asset": f"models/{folder}/{name}.glb", "layer": 0}},
        }],
    }


def bounds(mesh):
    points = [p for positions, _, _ in mesh.groups.values() for p in positions]
    return [[min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]]


TEXTURES = textures.library()


def build(out_dir):
    """Write every model, its prefab and catalogue.json under `out_dir`."""
    entries = []
    for name, folder, make in catalogue():
        mesh = Mesh()
        make(mesh)
        model = out_dir / "models" / folder / f"{name}.glb"
        model.parent.mkdir(parents=True, exist_ok=True)
        used = {m: t for m, t in TEXTURES.items() if m in mesh.groups and mesh.groups[m][2]}
        mesh.write(model, MATERIALS, name=name, textures=used)
        pre = out_dir / "prefabs" / f"{name}.prefab"
        pre.parent.mkdir(parents=True, exist_ok=True)
        pre.write_text(json.dumps(prefab(name, folder), indent=2) + "\n")
        low, high = bounds(mesh)
        triangles = sum(len(i) // 3 for _, _, i in mesh.groups.values())
        entries.append({"name": name, "kind": folder, "model": f"models/{folder}/{name}.glb",
                        "prefab": f"prefabs/{name}.prefab", "min": [round(v, 4) for v in low],
                        "max": [round(v, 4) for v in high], "triangles": triangles})
    (out_dir / "catalogue.json").write_text(json.dumps({"ground_size": GROUND_SIZE, "items": entries}, indent=2) + "\n")
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ASSETS)
    args = parser.parse_args()
    entries = build(args.out)
    print(f"wrote {len(entries)} models to {args.out / 'models'}")


if __name__ == "__main__":
    main()
