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
VARIANTS = 4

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
    "ridge-stone": Material("#7d817d", 0.95),
    "ridge-face": Material("#9b9b8d", 0.96),
    "forest-floor": Material("#679f52", 0.95),
    "tree-dark": Material("#3f7a3e", 0.95),
    "car-red": Material("#d6453d", 0.35, 0.2),
    "car-blue": Material("#3c74c4", 0.35, 0.2),
    "car-yellow": Material("#f0b631", 0.35, 0.2),
    "car-white": Material("#e4e7e5", 0.35, 0.2),
    "car-green": Material("#51765e", 0.35, 0.2),
    "car-charcoal": Material("#494e55", 0.35, 0.2),
    "car-teal": Material("#3c8790", 0.35, 0.2),
    "walker-denim": Material("#315571", 0.9),
    "walker-mustard": Material("#d4aa43", 0.88),
    "walker-purple": Material("#89557c", 0.88),
    "walker-skin-warm": Material("#bd8567", 0.88),
    "walker-skin-deep": Material("#835440", 0.88),
    "walker-hair": Material("#382f2d", 0.9),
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
    "plaza-border": Material("#a59a86", 0.92),
    "lantern-metal": Material("#505b5b", 0.85),
    "lantern-glass": Material("#ffe1a1", 0.6, 0.0, "#ffc970", 0.45),
    "fountain": Material("#bfc6cc", 0.7),
}

# Same meshes and surface textures in every season. Only the landscape
# palette changes, so the silhouettes and occupied space stay identical.
SEASON_COLORS = {
    "spring": {"grass": "#a8c87e", "grass-edge": "#7b9c5b", "park-grass": "#97b374",
               "tree": "#eaa5b1", "tree-dark": "#619d50"},
    "autumn": {"grass": "#b7a36c", "grass-edge": "#87764b", "park-grass": "#b5a469",
               "tree": "#c86336", "tree-dark": "#e2a143"},
    "winter": {"grass": "#e0e8e6", "grass-edge": "#9baeb4", "park-grass": "#dde7e6",
               "tree": "#d4e1df", "tree-dark": "#567779"},
}

WALLS = {
    "homes": ["wall-cream", "wall-sand", "wall-rose", "wall-brick"],
    "works": ["concrete", "concrete-dark", "wall-brick"],
}
ROOFS = ["roof-terracotta", "roof-slate", "roof-plum"]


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
    """Four cottages with different roof pitches, porches, and outbuildings."""
    if variant == 1:
        x, z, width, depth, eaves, rise = -0.05, 0.035, 0.41, 0.40, 0.28, 0.24
        wall, roof = "timber-red", "roof-slate"
        mesh.box("wall-brick", (0.035, 0.414, 0.115), (0.060, 0.19, 0.06))
        tree(mesh, 0.31, 0.26, r.uniform(0.8, 1.04))
    elif variant == 2:
        x, z, width, depth, eaves, rise = -0.055, 0.03, 0.52, 0.35, 0.32, 0.135
        wall, roof = "timber-ochre", "roof-terracotta"
        mesh.box("timber-trim", (0.284, 0.103, 0.011), (0.145, 0.206, 0.22))
        mesh.box(roof, (0.285, 0.214, 0.011), (0.197, 0.023, 0.27), rotation=(0, 0, -12))
        mesh.box("glass", (0.284, 0.13, -0.104), (0.079, 0.076, 0.008))
        tree(mesh, -0.315, 0.266, r.uniform(0.8, 1.04))
    elif variant == 3:
        x, z, width, depth, eaves, rise = 0.045, 0.07, 0.52, 0.43, 0.29, 0.19
        wall, roof = "timber-sage", "roof-plum"
        timber_gable(mesh, "timber-trim", roof, -0.214, 0.14, 0.18, 0.28, 0.17, 0.08)
        mesh.box("path", (-0.24, 0.009, -0.17), (0.16, 0.018, 0.22))
    else:
        x, z, width, depth, eaves, rise = -0.10, 0.03, 0.38, 0.54, 0.33, 0.16
        wall, roof = "wall-cream", "roof-terracotta"
        mesh.box("wall-brick", (-0.18, 0.395, 0.20), (0.07, 0.20, 0.07))
        timber_gable(mesh, "timber-ochre", "roof-plum", 0.28, 0.10, 0.18, 0.31, 0.17, 0.08)
    timber_gable(mesh, wall, roof, x, z, width, depth, eaves, rise)
    timber_front(mesh, x, z, width, depth, eaves)
    mesh.box("path", (x, 0.005, -0.29), (0.105, 0.010, 0.25))
    garden_box(mesh, 0.26, -0.289, 0.19)


def home_2(mesh, _r, variant):
    """Two colorful timber homes, stepped for a broken street roofline."""
    colors = ("timber-red", "timber-ochre") if variant == 1 else ("timber-sage", "timber-red")
    heights = (0.52, 0.43) if variant == 1 else (0.44, 0.56)
    spacing, width = 0.201, 0.348
    if variant == 3:
        colors, heights = ("wall-cream", "timber-sage"), (0.48, 0.48)
        spacing, width = 0.17, 0.338
    elif variant == 4:
        colors, heights = ("wall-brick", "timber-ochre"), (0.59, 0.42)
    for i, x in enumerate((-spacing, spacing)):
        wall = colors[i]
        roof, rise = ("roof-slate", 0.15) if wall != "timber-ochre" else ("roof-terracotta", 0.12)
        z = 0.04 + 0.04 * i
        timber_gable(mesh, wall, roof, x, z, width, 0.48, heights[i], rise)
        timber_front(mesh, x, z, width, 0.48, heights[i], floors=2)
        mesh.box("path", (x, 0.006, -0.31), (0.105, 0.012, 0.2))
    garden_box(mesh, 0.0, -0.27, 0.17)


def home_3(mesh, r, variant):
    """A block of flats: floors of windows, a flat roof with its plant."""
    floors = r.randint(5, 7)
    floor = 0.22
    w, d = r.uniform(0.62, 0.78), r.uniform(0.5, 0.62)
    h = floors * floor
    wall = r.choice(["wall-cream", "wall-brick", "wall-stone"])
    if variant == 3:
        wall, w, d = "wall-rose", 0.75, 0.52
    elif variant == 4:
        wall, w, d = "timber-sage", 0.59, 0.69
    mesh.box(wall, (0, h / 2, 0), (w, h, d), bevel=0.01)
    mesh.box("roof-flat", (0, h + 0.02, 0), (w + 0.02, 0.04, d + 0.02))
    mesh.box("concrete", (w * 0.2, h + 0.08, 0), (0.14, 0.1, 0.12))
    for f in range(floors):
        windows(mesh, 0, 0, w, d, floor * (f + 0.55), 0.1, 4 if w > 0.7 else 3)
    if r.random() < 0.5 or variant == 3:
        for f in range(1, floors):
            mesh.box("concrete", (0, floor * f, -d / 2 - 0.03), (w * 0.7, 0.015, 0.06))
    if variant == 4:
        for x in (-0.19, 0.19):
            mesh.box("timber-trim", (x, h / 2, -d / 2 - 0.006), (0.034, h, 0.018))
        mesh.wedge("roof-plum", (0, h + 0.13, 0), (w + 0.025, 0.20, d + 0.03))
    door(mesh, 0, 0, d, width=0.14)
    tree(mesh, -0.36, -0.34, 0.8)


# --- Shops ------------------------------------------------------------------

def striped_canopy(mesh, color, x, z, y, width, depth=0.13):
    """Broad bands stay legible on a small roadside shop."""
    strip = width / 5
    for i in range(5):
        material = color if i % 2 == 0 else "timber-trim"
        mesh.box(material, (x + (i - 2) * strip, y, z - depth / 2),
                 (strip, 0.018, depth), rotation=(-15, 0, 0))


def shopfront(mesh, x, front, width, color, *, base=0):
    """A glazed shop window, door, signboard and canopy opening onto the road."""
    mesh.box("timber-trim", (x, base + 0.137, front - 0.009), (width * 0.91, 0.24, 0.018))
    mesh.box("glass-light", (x - width * 0.117, base + 0.15, front - 0.02),
             (width * 0.52, 0.137, 0.009))
    mesh.box("door", (x + width * 0.283, base + 0.117, front - 0.021),
             (width * 0.211, 0.184, 0.011))
    mesh.box("glass-light", (x + width * 0.283, base + 0.163, front - 0.028),
             (width * 0.139, 0.075, 0.006))
    striped_canopy(mesh, color, x, front, base + 0.253, width * 0.92)
    mesh.box("door", (x, base + 0.309, front - 0.009), (width * 0.57, 0.067, 0.018))
    mesh.box("sign", (x, base + 0.31, front - 0.02), (width * 0.37, 0.024, 0.006))


def shop_1(mesh, _r, variant):
    """Four small storefronts with different proportions and awnings."""
    if variant == 1:
        wall, roof, awning = "timber-sage", "roof-slate", "awning-red"
        width, depth, eaves, rise = 0.53, 0.41, 0.345, 0.20
    elif variant == 2:
        wall, roof, awning = "timber-ochre", "roof-plum", "awning-green"
        width, depth, eaves, rise = 0.63, 0.38, 0.37, 0.12
        mesh.box("wall-brick", (0.235, 0.419, 0.096), (0.058, 0.142, 0.061))
    elif variant == 3:
        wall, roof, awning = "wall-cream", "roof-terracotta", "awning-blue"
        width, depth, eaves, rise = 0.42, 0.55, 0.39, 0.15
    else:
        wall, roof, awning = "timber-red", "roof-flat", "awning-green"
        width, depth, eaves, rise = 0.70, 0.42, 0.37, 0.045
        mesh.box("sign", (0.27, 0.29, -0.20), (0.09, 0.10, 0.04))
    z = 0.085
    mesh.box("plaza-stone", (0, 0.01, -0.055), (0.82, 0.02, 0.72), bevel=0.012)
    timber_gable(mesh, wall, roof, 0, z, width, depth, eaves, rise, base=0.02)
    shopfront(mesh, 0, z - depth / 2, width, awning, base=0.02)
    windows(mesh, 0, z, width, depth, eaves * 0.49, 0.114, 2, faces="ESW", material="glass-light")
    if variant == 1:
        for x, color in ((-0.235, "awning-green"), (-0.13, "play-yellow")):
            mesh.box("bench", (x, 0.035, -0.27), (0.102, 0.052, 0.096))
            mesh.box(color, (x, 0.066, -0.27), (0.08, 0.022, 0.076), bevel=0.008)
    else:
        street_bench(mesh, -0.17, -0.31, base=0.02, back=False)
        garden_box(mesh, 0.22, -0.286, 0.18)


def shop_2(mesh, _r, variant):
    """A stepped pair of shops with upper rooms and two separate canopies."""
    finishes = (("timber-red", "roof-slate", "awning-green"),
                ("timber-ochre", "roof-terracotta", "awning-red")) if variant == 1 else (
                ("timber-sage", "roof-slate", "awning-blue"),
                ("wall-cream", "roof-plum", "awning-red"))
    if variant == 3:
        finishes = (("wall-rose", "roof-terracotta", "awning-green"),
                    ("wall-brick", "roof-slate", "awning-blue"))
    elif variant == 4:
        finishes = (("wall-cream", "roof-flat", "awning-red"),
                    ("timber-ochre", "roof-flat", "awning-blue"))
    mesh.box("plaza-stone", (0, 0.01, -0.025), (0.86, 0.02, 0.83), bevel=0.008)
    for i, (wall, roof, canopy) in enumerate(finishes):
        x = (i - 0.5) * 0.394
        eaves = 0.60 - 0.055 * ((i + variant) % 2)
        width, depth, front = 0.35, 0.48, -0.191
        if variant == 3:
            width, depth, front = 0.31, 0.51, -0.206
            eaves -= 0.041
        rise = 0.055 if variant == 4 else 0.15
        timber_gable(mesh, wall, roof, x, 0.049, width, depth, eaves, rise, base=0.02)
        shopfront(mesh, x, front, width, canopy, base=0.02)
        windows(mesh, x, 0.049, width, depth, eaves - 0.106, 0.105, 2, size=0.073)


def shop_3(mesh, r, variant):
    """An office tower: a glass shaft, stepped back at the top."""
    floors = r.randint(8, 11)
    floor = 0.2
    w, d = r.uniform(0.5, 0.62), r.uniform(0.5, 0.62)
    h = floors * floor
    mesh.box("wall-stone", (0, 0.1, 0), (w + 0.06, 0.2, d + 0.06))
    mesh.box("glass-light" if variant == 3 else "glass", (0, h / 2 + 0.1, 0), (w, h, d))
    for f in range(1, floors + 1):
        mesh.box("roof-slate" if variant == 4 else "wall-white", (0, 0.1 + f * floor, 0), (w + 0.012, 0.02, d + 0.012))
    mesh.box("glass", (0, h + 0.22, 0), (w * 0.6, 0.24, d * 0.6))
    mesh.box("wall-white", (0, h + 0.35, 0), (w * 0.62, 0.02, d * 0.62))
    mesh.cylinder("metal", (w * 0.15, h + 0.5, 0), 0.008, 0.3, segments=4)
    if variant == 3:
        mesh.box("wall-white", (0, h * 0.28, d * 0.44), (w * 1.18, h * 0.50, 0.14), bevel=0.012)
    if variant == 4:
        for x in (-w / 3, w / 3):
            mesh.box("wall-stone", (x, h / 2 + 0.1, -d / 2), (0.04, h, 0.024))
    door(mesh, 0, 0, d + 0.06, width=0.16, height=0.14)


# --- Works ------------------------------------------------------------------

def sawtooth(mesh, material, cx, cz, w, d, y, teeth):
    """A north-light roof: a row of wedges, steep face to the north."""
    tooth = d / teeth
    for i in range(teeth):
        z = cz - d / 2 + tooth * (i + 0.5)
        mesh.wedge(material, (cx, y + 0.05, z), (tooth, 0.1, w), rotation=(0, 90, 0))


def works_1(mesh, r, variant):
    """A workshop: a shed with a north-light roof, a flue and a yard."""
    w, d, h = r.uniform(0.5, 0.62), r.uniform(0.46, 0.56), r.uniform(0.24, 0.3)
    wall = r.choice(WALLS["works"])
    mesh.box(wall, (0, h / 2, -0.06), (w, h, d))
    if variant == 3:
        mesh.wedge("roof-slate", (0, h + 0.08, -0.06), (w, 0.16, d))
    else:
        sawtooth(mesh, "roof-flat", 0, -0.06, w, d, h, 2 if variant == 4 else 3)
    mesh.box("metal", (0, 0.11, -0.06 - d / 2 - 0.006), (w * 0.4, 0.2, 0.012))
    mesh.box("kerb", (0, 0.005, 0.32), (w, 0.01, 0.18))
    mesh.cylinder("metal", (0.18, 0.39, 0.08), 0.032, 0.32, segments=8)
    for i in range(r.randint(1, 3)):
        mesh.box("door", (-w / 3 + i * 0.12, 0.04, 0.3), (0.08, 0.08, 0.08))


def works_2(mesh, r, variant):
    """A factory: a long hall, an office end and a chimney."""
    w, d, h = FOOT - 0.04, r.uniform(0.5, 0.6), r.uniform(0.38, 0.46)
    wall = r.choice(WALLS["works"])
    mesh.box(wall, (0, h / 2, 0), (w, h, d))
    if variant == 4:
        mesh.box("roof-slate", (0.075, h + 0.046, 0), (w * 0.80, 0.092, d + 0.02))
    else:
        sawtooth(mesh, "roof-flat", 0.05, 0, w * 0.75, d, h, 2 if variant == 3 else 4)
    mesh.box("wall-stone", (-w / 2 + 0.11, h / 2 + 0.06, 0), (0.22, h + 0.12, d + 0.02))
    windows(mesh, -w / 2 + 0.11, 0, 0.22, d + 0.02, h * 0.75, 0.08, 2, faces="NS")
    mesh.box("metal", (0.1, 0.13, -d / 2 - 0.006), (0.22, 0.24, 0.012))
    mesh.cylinder("wall-brick", (0.31, 0.69, 0.18), 0.05, 0.9, top=0.04, segments=8)


def works_3(mesh, r, variant):
    """A plant: a tall hall, storage tanks, twin stacks and a gantry."""
    w, d, h = r.uniform(0.44, 0.52), FOOT - 0.04, r.uniform(0.62, 0.74)
    mesh.box("wall-brick" if variant == 3 else "concrete-dark", (-0.17, h / 2, 0), (w, h, d))
    if variant >= 3:
        sawtooth(mesh, "roof-slate", -0.17, 0, w, d, h, 3 if variant == 3 else 5)
    else:
        mesh.box("roof-flat", (-0.17, h + 0.02, 0), (w + 0.02, 0.04, d + 0.02))
    windows(mesh, -0.17, 0, w, d, h * 0.8, 0.06, 4, faces="NE", material="glass-light")
    for z in (-0.2, 0.18):
        tank_height = 0.58 if variant == 4 else 0.34
        mesh.cylinder("tank", (0.27, tank_height / 2, z), 0.13, tank_height, segments=10)
        mesh.cylinder("metal", (0.27, (0.59 if variant == 4 else 0.35), z), 0.13, 0.02, top=0.08, segments=10)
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


def street_bench(mesh, x, z, *, base=0, back=True):
    for offset in (-0.065, 0.065):
        mesh.box("lantern-metal", (x + offset, base + 0.018, z), (0.019, 0.036, 0.048))
    mesh.box("bench", (x, base + 0.042, z), (0.19, 0.024, 0.068), bevel=0.005)
    if back:
        mesh.box("bench", (x, base + 0.079, z + 0.028), (0.19, 0.063, 0.016))


def lantern(mesh, x, z, base):
    mesh.cylinder("lantern-metal", (x, base + 0.107, z), 0.013, 0.214, segments=6)
    mesh.box("lantern-glass", (x, base + 0.231, z), (0.051, 0.052, 0.051), bevel=0.006)
    mesh.wedge("lantern-metal", (x, base + 0.271, z), (0.069, 0.036, 0.061))


WALKER_STYLES = (
    ("timber-red", "roof-slate", "wall-sand", "school-roof", 1.0, False),
    ("walker-mustard", "walker-denim", "walker-skin-deep", "walker-hair", 1.05, True),
    ("walker-denim", "concrete-dark", "walker-skin-warm", "timber-trim", 0.93, False),
    ("walker-purple", "lantern-metal", "wall-sand", "walker-hair", 1.12, True),
    ("timber-sage", "roof-plum", "walker-skin-deep", "walker-mustard", 0.95, False),
    ("roof-terracotta", "walker-denim", "walker-skin-warm", "roof-slate", 1.02, True),
)


def walker(mesh, stride, style=0):
    """Clothes, skin, hair or cap, coat length, and an optional backpack."""
    coat, trousers, skin, cap, length, backpack = WALKER_STYLES[style]
    for side in (-1, 1):
        swing = side * stride
        mesh.box(trousers, (side * 0.018, 0.047, swing * 0.018),
                 (0.030, 0.090, 0.027), rotation=(-swing * 23, 0, 0))
        mesh.box("lantern-metal", (side * 0.018, 0.013, swing * 0.036 - 0.009),
                 (0.031, 0.024, 0.050))
        mesh.box(coat, (side * 0.037, 0.117, -swing * 0.014),
                 (0.017, 0.068, 0.021), rotation=(swing * 22, 0, 0))
    mesh.box(coat, (0, 0.124, 0), (0.067, 0.083 * length, 0.046), bevel=0.006)
    mesh.sphere(skin, (0, 0.189, -0.008), 0.029, rings=4, segments=8)
    mesh.sphere(cap, (0, 0.207, -0.003), 0.030, rings=4, segments=8)
    if backpack:
        mesh.box("lantern-metal", (0, 0.12, 0.027), (0.044, 0.057, 0.028), bevel=0.005)


def street_lamp(mesh):
    """A warm, self-lit lantern on a tall, slim pole."""
    mesh.cylinder("lantern-metal", (0, 0.023, 0), 0.037, 0.046, segments=8)
    mesh.cylinder("lantern-metal", (0, 0.087, 0), 0.012, 0.126, segments=6)
    lantern(mesh, 0, 0, 0.148)


def street_seat(mesh):
    """A little resting spot that fits across the width of a sidewalk."""
    street_bench(mesh, -0.10, 0)
    garden_box(mesh, 0.097, 0, 0.138)


def park(mesh, r):
    """A pocket garden with a pond, flower beds and a bench under trees."""
    mesh.box("park-grass", (0, 0.015, 0), (0.9, 0.03, 0.9), bevel=0.01)
    mesh.box("path", (0, 0.034, 0), (0.9, 0.006, 0.12))
    for z in (-0.255, 0.255):
        mesh.box("path", (0, 0.034, z), (0.13, 0.006, 0.39))
    mesh.cylinder("plaza-border", (0.244, 0.035, -0.237), 0.155, 0.018, segments=12)
    mesh.cylinder("pond", (0.244, 0.048, -0.237), 0.138, 0.011, segments=12)
    for x, z, s in ((-0.29, -0.24, 1.34), (-0.29, 0.28, 1.14), (0.30, 0.31, 1.1)):
        tree(mesh, x, z, s * r.uniform(0.9, 1.08))
    street_bench(mesh, 0.23, 0.116, base=0.03)
    garden_box(mesh, -0.248, 0.122, 0.225)
    garden_box(mesh, 0.0, 0.38, 0.16)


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


def town_hall(mesh):
    """Town hall with a clock tower and a paved approach to the street."""
    mesh.box("path", (0, 0.009, -0.353), (0.29, 0.018, 0.214))
    timber_gable(mesh, "timber-red", "roof-slate", 0, 0.055, 0.74, 0.49, 0.44, 0.16)
    windows(mesh, 0, 0.055, 0.74, 0.49, 0.17, 0.104, 4)
    windows(mesh, 0, 0.055, 0.74, 0.49, 0.345, 0.085, 4)
    tower_z = -0.111
    timber_gable(mesh, "timber-trim", "roof-slate", 0, tower_z, 0.25, 0.226, 0.72, 0.15)
    door(mesh, 0, tower_z, 0.226, width=0.112, height=0.174)
    mesh.box("kerb", (0, 0.022, -0.244), (0.165, 0.044, 0.066))
    for z, side in ((-0.232, -1), (0.01, 1)):
        mesh.cylinder("wall-white", (0, 0.642, z), 0.069, 0.012, segments=16,
                      rotation=(90, 0, 0))
        mesh.box("door", (0, 0.659, z + side * 0.009), (0.009, 0.041, 0.005))
        mesh.box("door", (0.016, 0.640, z + side * 0.009), (0.038, 0.009, 0.005))


def clinic(mesh, r, alternate=False):
    """A clinic: a white two-storey block, a red cross on its front."""
    mesh.box("wall-sand" if alternate else "wall-white", (0, 0.24, 0.04), (0.7, 0.48, 0.5), bevel=0.01)
    if alternate:
        timber_gable(mesh, "wall-sand", "roof-slate", 0, 0.04, 0.7, 0.5, 0.04, 0.15, base=0.48)
    else:
        mesh.box("roof-flat", (0, 0.49, 0.04), (0.72, 0.02, 0.52))
    windows(mesh, 0, 0.04, 0.7, 0.5, 0.14, 0.1, 5, faces="NEW", material="glass-light")
    windows(mesh, 0, 0.04, 0.7, 0.5, 0.34, 0.1, 5, faces="NESW")
    door(mesh, 0, 0.04, 0.5, width=0.16)
    mesh.box("clinic-cross", (0, 0.4, -0.22), (0.14, 0.04, 0.012))
    mesh.box("clinic-cross", (0, 0.4, -0.22), (0.04, 0.14, 0.012))
    mesh.box("wall-white", (0, 0.2, -0.3), (0.3, 0.02, 0.12))


def school(mesh, r, alternate=False):
    """A school: a brick hall with a clock gable, and a playground at the side."""
    mesh.box("play-sand", (0, 0.012, 0), (0.86, 0.024, 0.86))
    mesh.box("timber-ochre" if alternate else "wall-brick", (-0.08, 0.17, 0.06), (0.66, 0.34, 0.42), bevel=0.01)
    if alternate:
        timber_gable(mesh, "timber-ochre", "roof-terracotta", -0.08, 0.06, 0.66, 0.42, 0.04, 0.19, base=0.34)
    else:
        mesh.wedge("school-roof", (-0.08, 0.42, 0.06), (0.7, 0.16, 0.46), rotation=(0, 90, 0))
    windows(mesh, -0.08, 0.06, 0.66, 0.42, 0.18, 0.14, 6, faces="NS", material="glass-light", size=0.07)
    mesh.box("wall-cream", (-0.08, 0.36, -0.17), (0.18, 0.2, 0.06))
    mesh.wedge("school-roof", (-0.08, 0.5, -0.17), (0.2, 0.08, 0.08), rotation=(0, 0, 0))
    mesh.cylinder("wall-white", (-0.08, 0.38, -0.205), 0.05, 0.01, segments=12, rotation=(90, 0, 0))
    door(mesh, -0.08, 0.06, 0.42, width=0.12)
    mesh.box("metal", (0.36, 0.08, 0.3), (0.012, 0.16, 0.012))
    mesh.box("play-red", (0.36, 0.17, 0.3), (0.1, 0.03, 0.06))


def police(mesh, r, alternate=False):
    """A police station: a stone block, a blue band, a lamp at the door."""
    mesh.box("wall-brick" if alternate else "wall-stone", (0, 0.2, 0.05), (0.7, 0.4, 0.5), bevel=0.01)
    mesh.box("police-blue", (0, 0.36, 0.05), (0.705, 0.06, 0.505))
    if alternate:
        mesh.wedge("roof-slate", (0, 0.485, 0.05), (0.72, 0.17, 0.52))
    else:
        mesh.box("roof-flat", (0, 0.41, 0.05), (0.72, 0.02, 0.52))
    windows(mesh, 0, 0.05, 0.7, 0.5, 0.18, 0.12, 4, faces="NESW")
    door(mesh, 0, 0.05, 0.5, width=0.14)
    mesh.sphere("police-light", (0, 0.26, -0.22), 0.035, rings=3, segments=8)
    for x in (-0.25, 0.25):
        car(mesh, "police-blue", offset=(x, 0, -0.36), rotate=True)


def fire_station(mesh, r, alternate=False):
    """A fire station: a red hall with two tall doors and a hose tower."""
    mesh.box("wall-stone" if alternate else "fire-red", (-0.06, 0.2, 0.05), (0.62, 0.4, 0.52), bevel=0.01)
    mesh.box("roof-flat", (-0.06, 0.41, 0.05), (0.64, 0.02, 0.54))
    for x in (-0.2, 0.08):
        mesh.box("fire-red" if alternate else "fire-door", (x, 0.13, -0.215), (0.2, 0.26, 0.012))
    windows(mesh, -0.06, 0.05, 0.62, 0.52, 0.33, 0.06, 4, faces="N")
    mesh.box("fire-red" if alternate else "wall-brick", (0.32, 0.33, 0.22), (0.14, 0.66, 0.14))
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


def plaza(mesh, _r):
    """A cobbled square with an inset pattern and a tiered fountain."""
    mesh.box("plaza-border", (0, 0.017, 0), (0.9, 0.034, 0.9), bevel=0.01)
    mesh.box("plaza-stone", (0, 0.028, 0), (0.81, 0.023, 0.81), bevel=0.01)
    mesh.box("path", (0, 0.042, 0), (0.52, 0.008, 0.52), rotation=(0, 45, 0))
    mesh.cylinder("fountain", (0, 0.066, 0), 0.213, 0.044, segments=16)
    mesh.cylinder("pond", (0, 0.093, 0), 0.181, 0.012, segments=16)
    mesh.cylinder("fountain", (0, 0.151, 0), 0.035, 0.11, segments=8)
    mesh.cylinder("fountain", (0, 0.203, 0), 0.096, 0.035, top=0.11, segments=12)
    mesh.cylinder("pond", (0, 0.224, 0), 0.084, 0.011, segments=12)
    mesh.cylinder("fountain", (0, 0.248, 0), 0.018, 0.05, segments=7)
    for x, z in ((-0.316, -0.303), (0.316, 0.303)):
        mesh.box("park-grass", (x, 0.052, z), (0.178, 0.025, 0.178), bevel=0.013)
        tree(mesh, x, z, 1.05)
    garden_box(mesh, 0.275, -0.321, 0.23)
    garden_box(mesh, -0.275, 0.321, 0.23)
    street_bench(mesh, 0, -0.324, base=0.04, back=False)
    street_bench(mesh, 0, 0.324, base=0.04)
    lantern(mesh, -0.365, 0.03, 0.04)
    lantern(mesh, 0.365, -0.03, 0.04)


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


def car(mesh, colour, offset=(0, 0, 0), rotate=False, body="compact"):
    """A small car pointing along -Z, sized for one lane; `rotate` turns it
    to point along X, `offset` moves it (a car parked in a yard)."""
    ox, _, oz = offset

    def at(x, y, z):
        return (ox + z, y, oz + x) if rotate else (ox + x, y, oz + z)

    def size(w, h, d):
        return (d, h, w) if rotate else (w, h, d)
    if body != "compact":
        width, length, cab, height, cab_z = {
            "wagon": (0.110, 0.228, 0.145, 0.052, 0.024),
            "van": (0.124, 0.240, 0.185, 0.088, 0.016),
            "pickup": (0.117, 0.244, 0.081, 0.065, -0.019),
            "coupe": (0.105, 0.211, 0.092, 0.030, 0.010),
        }[body]
        mesh.box(colour, at(0, 0.046, 0), size(width, 0.052, length), bevel=0.012)
        mesh.box(colour, at(0, 0.067 + height / 2, cab_z), size(width * 0.91, height, cab), bevel=0.010)
        mesh.box("glass-light", at(0, 0.068 + height / 2, cab_z - cab / 2), size(width * 0.76, height * 0.66, 0.005))
        for side in (-1, 1):
            mesh.box("glass", at(side * width * 0.458, 0.068 + height / 2, cab_z - 0.017),
                     size(0.004, height * 0.56, cab * 0.43))
            mesh.box("timber-trim", at(side * width * 0.32, 0.051, -length / 2), size(0.016, 0.014, 0.005))
            for axle in (-0.34, 0.34):
                mesh.cylinder("tyre", at(side * width / 2, 0.022, axle * length), 0.022, 0.016, segments=8,
                              rotation=(90, 0, 0) if rotate else (0, 0, 90))
        if body == "pickup":
            mesh.box("lantern-metal", at(0, 0.075, 0.064), size(width * 0.69, 0.010, 0.073))
        return
    mesh.box(colour, at(0, 0.045, 0), size(0.1, 0.05, 0.2), bevel=0.012)
    mesh.box(colour, at(0, 0.085, 0.015), size(0.085, 0.04, 0.1), bevel=0.01)
    mesh.box("glass-light", at(0, 0.085, -0.036), size(0.08, 0.03, 0.004))
    for x in (-0.05, 0.05):
        for z in (-0.065, 0.065):
            mesh.cylinder("tyre", at(x, 0.022, z), 0.022, 0.016, segments=8,
                          rotation=(90, 0, 0) if rotate else (0, 0, 90))


def ridge(mesh, variant):
    """Low granite outcrops, with two silhouettes across a ridge."""
    mesh.cone("ridge-stone", (-0.045, 0.25, 0.025), 0.41, 0.50, segments=6)
    if variant == 1:
        mesh.cone("ridge-face", (0.14, 0.20, -0.15), 0.25, 0.40, segments=5)
        mesh.cone("ridge-stone", (-0.19, 0.14, -0.16), 0.20, 0.28, segments=5)
    else:
        mesh.cone("ridge-face", (-0.08, 0.32, 0.10), 0.29, 0.64, segments=6)
        mesh.cone("ridge-stone", (0.23, 0.17, 0.01), 0.20, 0.34, segments=5)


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


def large_homes(mesh, square, alternate):
    """A compact pair for two tiles, or a shared courtyard for four tiles."""
    width, depth = 1.78, 1.78 if square else 0.86
    mesh.box("park-grass", (0, 0.021, 0), (width, 0.042, depth), bevel=0.016)
    z = 0.08 if not square else -0.18
    for x, wall, eaves, rise, roof in (
        (-0.4, "timber-red", 0.62, 0.21, "roof-slate"),
        (0.4, "timber-ochre" if square else "timber-sage", 0.53, 0.18, "roof-terracotta"),
    ):
        house_depth = 0.75 if square else 0.51
        if alternate:
            wall, roof = ("wall-cream", "roof-plum") if x < 0 else ("timber-sage", "roof-slate")
            eaves, rise = (0.46, 0.29) if x < 0 else (0.66, 0.085)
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


def market_hall(mesh, square, alternate):
    """A covered market with a paved forecourt, fitted to its zoned lot."""
    lot_depth = 1.78 if square else 0.86
    mesh.box("plaza-border", (0, 0.02, 0), (1.80, 0.04, lot_depth))
    mesh.box("plaza-stone", (0, 0.035, 0), (1.70, 0.018, lot_depth - 0.085), bevel=0.01)
    z = 0.32 if square else 0.105
    depth = 0.83 if square else 0.50
    wall, roof, rise = ("wall-brick", "roof-terracotta", 0.12) if alternate else ("timber-red", "roof-slate", 0.23)
    timber_gable(mesh, wall, roof, 0, z, 1.48, depth, 0.58, rise, base=0.044)
    for x in (-0.44, 0.0, 0.44):
        shopfront(mesh, x, z - depth / 2, 0.418, "awning-blue" if alternate else "awning-green", base=0.044)
    windows(mesh, 0, z, 1.48, depth, 0.452, 0.102, 5, faces="NESW", material="glass-light", size=0.099)
    if square:
        for x, canopy in ((-0.55, "awning-red"), (0.55, "awning-blue")):
            mesh.box("bench", (x, 0.117, -0.57), (0.285, 0.144, 0.19), bevel=0.01)
            for leg in (-0.113, 0.113):
                mesh.box("bench", (x + leg, 0.247, -0.59), (0.023, 0.22, 0.025))
            striped_canopy(mesh, canopy, x, -0.435, 0.354, 0.31, depth=0.28)
        street_bench(mesh, 0, -0.468, base=0.044, back=False)
        garden_box(mesh, 0, -0.726, 0.22)
    else:
        garden_box(mesh, 0.50, -0.33, 0.18)
        garden_box(mesh, -0.50, -0.33, 0.18)


def large_building(mesh, zone, square, alternate=False):
    """A purpose-built two- or four-cell building, centered and facing north."""
    if zone == "homes":
        large_homes(mesh, square, alternate)
        return
    if zone == "shops":
        market_hall(mesh, square, alternate)
        return
    width = 1.70
    depth = 1.60 if square else 0.68
    wall = "wall-brick" if alternate else "concrete"
    height = 0.65
    mesh.box("grass-edge", (0, 0.035, 0), (1.80, 0.07, 1.78 if square else 0.86))
    mesh.box(wall, (0, 0.07 + height / 2, 0), (width, height, depth), bevel=0.02)
    if alternate:
        sawtooth(mesh, "roof-slate", 0, 0, width, depth, 0.07 + height, 4 if square else 2)
    else:
        mesh.box("roof-flat", (0, 0.07 + height + 0.035, 0), (width + 0.04, 0.07, depth + 0.04))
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


def site_foundation(mesh):
    mesh.box("soil", (0, 0.016, 0), (0.86, 0.032, 0.86), bevel=0.015)
    mesh.box("plaza-border", (0, 0.044, 0.03), (0.67, 0.024, 0.64))
    mesh.box("concrete", (0, 0.066, 0.03), (0.55, 0.03, 0.50))
    for x in (-0.31, 0.31):
        mesh.box("concrete-dark", (x, 0.075, -0.36), (0.04, 0.10, 0.045))
    mesh.box("paint", (0, 0.126, -0.36), (0.67, 0.065, 0.025))
    for x in (-0.25, -0.125, 0, 0.125, 0.25):
        mesh.box("play-red", (x, 0.126, -0.375), (0.054, 0.064, 0.008))
    for layer in range(3):
        mesh.box("wall-brick", (0.31, 0.07 + layer * 0.032, 0.28), (0.13, 0.031, 0.12))


def site_scaffold(mesh):
    site_foundation(mesh)
    mesh.box("wall-brick", (0, 0.18, 0.21), (0.46, 0.20, 0.09))
    mesh.box("wall-brick", (-0.18, 0.14, 0.02), (0.09, 0.12, 0.30))
    for x in (-0.29, 0.29):
        for z in (-0.19, 0.24):
            mesh.box("tower-legs", (x, 0.28, z), (0.033, 0.49, 0.033))
    for z in (-0.19, 0.24):
        mesh.box("tower-legs", (0, 0.50, z), (0.60, 0.025, 0.026))
        for angle in (-33, 33):
            mesh.box("tower-legs", (0, 0.25, z), (0.66, 0.019, 0.023), rotation=(0, 0, angle))
    for z in (-0.14, -0.055, 0.03, 0.115, 0.20):
        mesh.box("timber-ochre", (0, 0.36, z), (0.61, 0.027, 0.077))
    for x in (-0.18, -0.065):
        mesh.box("timber-ochre", (x, 0.25, -0.24), (0.027, 0.41, 0.026), rotation=(12, 0, 0))
    for y in (0.12, 0.19, 0.26, 0.33, 0.40):
        mesh.box("timber-ochre", (-0.123, y, -0.24 - (0.25 - y) * 0.21), (0.14, 0.022, 0.023))


def catalogue():
    """Every model Borough uses: (name, folder, builder)."""
    items = []
    for zone in ZONES:
        for density in DENSITIES:
            for variant in range(1, VARIANTS + 1):
                name = f"{zone}-{density}-{variant}"
                build = BUILDERS[(zone, density)]
                items.append((name, "buildings", lambda m, n=name, b=build, v=variant: b(m, rng_for(n), v)))
    for zone in ZONES:
        for shape in ("wide", "square"):
            for alternate in (False, True):
                name = f"{zone}-{shape}" + ("-alt" if alternate else "")
                items.append((name, "large", lambda m, z=zone, q=shape == "square", a=alternate: large_building(m, z, q, a)))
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
    items.append(("site-foundation", "construction", site_foundation))
    items.append(("site-scaffold", "construction", site_scaffold))
    items.append(("street-lamp", "street", street_lamp))
    items.append(("street-seat", "street", street_seat))
    for style in range(len(WALKER_STYLES)):
        for pose, stride in (("left", -1), ("right", 1)):
            name = f"walker-{pose}" + (f"-{style + 1}" if style else "")
            items.append((name, "street", lambda m, step=stride, v=style: walker(m, step, v)))
    items.append(("park", "buildings", lambda m: park(m, rng_for("park"))))
    for variant in (1, 2):
        items.append((f"woods-{variant}", "land", lambda m, v=variant: woods(m, rng_for(f"woods-{v}"))))
    for mask in range(16):
        items.append((f"water-{mask}", "land", lambda m, k=mask: water(m, k)))
    for variant in (1, 2):
        items.append((f"ridge-{variant}", "land", lambda m, v=variant: ridge(m, v)))
    for colour, body in (("red", "compact"), ("blue", "compact"), ("yellow", "compact"),
                         ("white", "van"), ("green", "wagon"), ("charcoal", "pickup"), ("teal", "coupe")):
        items.append((f"car-{colour}", "ui", lambda m, c=colour, b=body: car(m, f"car-{c}", body=b)))
    items.append(("power-plant", "buildings", lambda m: power_plant(m, rng_for("power"))))
    for name, make in SERVICES.items():
        items.append((name, "buildings", lambda m, n=name, b=make: b(m, rng_for(n))))
        if name in ("clinic", "school", "police", "fire-station"):
            items.append((f"{name}-alt", "buildings", lambda m, n=name, b=make: b(m, rng_for(n), True)))
    items.append(("town-hall", "buildings", town_hall))
    items.append(("mark-water", "ui", mark_water))
    items.append(("handle", "ui", handle))
    items.append(("ground", "land", lambda m: ground(m, GROUND_SIZE)))
    landscape = [(name, make) for name, _, make in items
                 if name in ("ground", "park", "tree", "woods-1", "woods-2")]
    for season in SEASON_COLORS:
        items.extend((f"{name}-{season}", "seasonal", make) for name, make in landscape)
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
        materials = MATERIALS
        if folder == "seasonal":
            colors = SEASON_COLORS[name.rsplit("-", 1)[1]]
            materials = MATERIALS | {key: Material(color, MATERIALS[key].roughness) for key, color in colors.items()}
        mesh.write(model, materials, name=name, textures=used)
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
