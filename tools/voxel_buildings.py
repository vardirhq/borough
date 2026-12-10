#!/usr/bin/env python3
"""Spike: Borough's homes modelled as voxel volumes instead of meshes.

    python3 tools/voxel_buildings.py     # writes assets/models/voxel/*.glb and voxel-review.scene

Every building is a short program of volume operations (see `voxel.py`) at
32 voxels to a cell: blocks are added, windows and doors cut into them, and
roofs laid over them as true slopes. Same palette, same footprint and
seeding rules as `buildings.py`, so the two can stand side by side.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb import Mesh  # noqa: E402
from buildings import MATERIALS, TEXTURES, rng_for, tree, bounds  # noqa: E402
import buildings  # noqa: E402
import scene as scenes  # noqa: E402
from voxel import Volume  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
R = 32          # voxels to a cell
HALF = 13       # a one-cell building stays within -13..13 (0.81 of a cell)


class Building:
    """Architectural helpers over a Volume. Blocks are (x0, x1, z0, z1)."""

    def __init__(self, name):
        self.v = Volume(R)
        self.r = rng_for("voxel-" + name)
        self.extras = []   # smooth props (trees) drawn straight into the mesh

    # Raw volumes -----------------------------------------------------------
    def box(self, material, x0, x1, y0, y1, z0, z1, bevel=0):
        self.v.add(material, (x0, y0, z0, x1, y1, z1), bevel)

    def cut(self, x0, x1, y0, y1, z0, z1):
        self.v.cut((x0, y0, z0, x1, y1, z1))

    # Faces -------------------------------------------------------------------
    @staticmethod
    def span(face, blk):
        x0, x1, z0, z1 = blk
        return (x0, x1) if face in "NS" else (z0, z1)

    @staticmethod
    def on(face, blk, u0, u1, y0, y1, d0, d1):
        """A box on `face` of `blk`: u along the face, d inward (d < 0 is proud)."""
        x0, x1, z0, z1 = blk
        if face == "N":
            return (u0, y0, z0 + d0, u1, y1, z0 + d1)
        if face == "S":
            return (u0, y0, z1 - d1, u1, y1, z1 - d0)
        if face == "W":
            return (x0 + d0, y0, u0, x0 + d1, y1, u1)
        return (x1 - d1, y0, u0, x1 - d0, y1, u1)

    def window(self, face, blk, u0, w, y0, h, *, glass="glass", frame=None, sill="timber-trim",
               depth=1, shutters=None):
        if frame:
            self.v.paint(frame, self.on(face, blk, u0 - 1, u0 + w + 1, y0 - 1, y0 + h + 1, 0, 1))
        self.v.cut(self.on(face, blk, u0, u0 + w, y0, y0 + h, 0, depth))
        self.v.add(glass, self.on(face, blk, u0, u0 + w, y0, y0 + h, depth, depth + 1))
        if sill:
            self.v.add(sill, self.on(face, blk, u0 - 1, u0 + w + 1, y0 - 1, y0, -1, 0))
        if shutters:
            self.v.add(shutters, self.on(face, blk, u0 - 2, u0 - 1, y0, y0 + h, -1, 0))
            self.v.add(shutters, self.on(face, blk, u0 + w + 1, u0 + w + 2, y0, y0 + h, -1, 0))

    def windows(self, face, blk, y0, h, w, count, **kw):
        a, b = self.span(face, blk)
        for i in range(count):
            centre = a + (b - a) * (i + 0.5) / count
            self.window(face, blk, round(centre - w / 2), w, y0, h, **kw)

    def door(self, face, blk, u0, w=3, h=5, *, material="door", frame="timber-trim", step="kerb",
             canopy=None):
        self.v.paint(frame, self.on(face, blk, u0 - 1, u0 + w + 1, 0, h + 1, 0, 1))
        self.v.cut(self.on(face, blk, u0, u0 + w, 0, h, 0, 2))
        self.v.add(material, self.on(face, blk, u0, u0 + w, 0, h, 2, 3))
        if step:
            self.v.add(step, self.on(face, blk, u0 - 1, u0 + w + 1, 0, 1, -2, 0))
        if canopy:
            self.v.add(canopy, self.on(face, blk, u0 - 1, u0 + w + 1, h + 1, h + 2, -3, 0))

    def plinth(self, blk, material="wall-stone", height=1, bevel=0):
        """A step out round the foot of `blk`; `bevel` matches a bevelled wall."""
        x0, x1, z0, z1 = blk
        self.box(material, x0 - 1, x1 + 1, 0, height, z0 - 1, z1 + 1, bevel + 1 if bevel else 0)

    def band(self, blk, y, material="timber-trim", proud=1, height=1, bevel=0):
        x0, x1, z0, z1 = blk
        self.box(material, x0 - proud, x1 + proud, y, y + height, z0 - proud, z1 + proud,
                 bevel + proud if bevel else 0)

    def gable(self, wall, roof, blk, eaves, *, axis="x", pitch=1.0, overhang=1, hip=False, bevel=0):
        """Walls up to `eaves`, then a roof with overhanging eaves and recessed gables."""
        x0, x1, z0, z1 = blk
        self.box(wall, x0, x1, 0, eaves, z0, z1, bevel)
        style = "hip" if hip else f"gable-{axis}"
        self.v.roof(roof, (x0, z0, x1, z1), eaves, style=style, pitch=pitch, fill=wall,
                    overhang=overhang)
        return self

    def dormer(self, wall, roof, face, span, front, top, **kw):
        """A dormer in a roof slope; see Volume.dormer."""
        self.v.dormer(wall, roof, face, span, front, top, **kw)

    def chimney(self, x, z, y0, y1, material="wall-brick", w=2):
        self.box(material, x, x + w, y0, y1, z, z + w)
        self.box("concrete-dark", x - 1 if w > 2 else x, x + w + (1 if w > 2 else 0), y1, y1 + 1,
                 z, z + w)

    def hedge(self, x0, x1, z0, z1, h=2):
        self.box("tree-dark", x0, x1, 0, h, z0, z1)

    def path(self, x0, x1, z0, z1, material="path"):
        self.box(material, x0, x1, 0, 1, z0, z1)

    def tree(self, x, z, scale=1.0):
        self.extras.append(("tree", x / R, z / R, scale))

    def mesh(self):
        m = Mesh()
        self.v.mesh_into(m)
        for _, x, z, s in self.extras:
            tree(m, x, z, s)
        return m


# --- Homes, density 1: cottages ----------------------------------------------

def cottage(b, variant):
    wall = {1: "timber-red", 2: "timber-ochre", 3: "timber-sage", 4: "wall-cream"}[variant]

    def win(*a, **k):
        k.setdefault("sill", wall)
        b.window(*a, **k)

    def wins(*a, **k):
        k.setdefault("sill", wall)
        b.windows(*a, **k)

    if variant == 1:
        # Tall, narrow, steep slate roof, red boards, a chimney.
        blk = (-8, 5, -4, 9)
        b.gable("timber-red", "roof-slate", blk, 9, axis="x", pitch=1.25)
        # A dormer over the door lights the attic.
        b.dormer("timber-red", "roof-slate", "N", (-3, 1), -4, 14, pitch=1.25)
        b.door("N", blk, -3, step="kerb", canopy="roof-slate")
        win("N", blk, -7, 2, 4, 3, frame=None)
        win("N", blk, 2, 2, 4, 3, frame=None)
        wins("W", blk, 4, 3, 2, 2, frame=None)
        wins("E", blk, 4, 3, 2, 2, frame=None)
        b.chimney(1, 4, 9, 17)
        b.hedge(6, 12, -11, -9)
        b.path(-3, 0, -13, -5)
        b.tree(9, 7, 0.95)
    elif variant == 2:
        # Long, low and ochre with a lean-to on the east.
        blk = (-10, 7, -4, 7)
        b.gable("timber-ochre", "roof-terracotta", blk, 9, axis="x", pitch=0.6)
        lean = (7, 12, -3, 6)
        b.box("timber-trim", 7, 12, 0, 6, -3, 6)
        b.box("roof-terracotta", 7, 13, 6, 7, -4, 7)
        b.door("N", blk, -2, canopy=None)
        wins("N", blk, 4, 3, 3, 4, frame=None, shutters=None)
        win("N", lean, 8, 3, 2, 3, glass="glass-light", frame=None)
        win("W", blk, -1, 2, 4, 3, frame=None)
        b.chimney(-8, 1, 9, 15)
        b.path(-2, 1, -13, -5)
        b.hedge(-13, -7, -11, -9)
        b.tree(-10, 10, 0.85)
    elif variant == 3:
        # An L: the main house with a front gable wing.
        main = (-4, 11, 0, 11)
        wing = (-11, -2, -8, 4)
        b.gable("timber-sage", "roof-plum", main, 9, axis="x", pitch=0.85)
        b.gable("timber-trim", "roof-plum", wing, 7, axis="z", pitch=0.85)
        b.door("N", main, 3, canopy="roof-plum")
        win("N", main, 8, 2, 4, 3, frame=None)
        win("N", wing, -8, 3, 3, 3, frame="timber-sage", glass="glass")
        win("E", main, 4, 3, 4, 3, frame=None)
        b.chimney(6, 6, 9, 16, material="wall-stone")
        b.path(3, 6, -13, 0)
        b.box("bench", 7, 12, 0, 1, -11, -7)
        b.hedge(8, 11, -10, -8, h=2)
        b.tree(-9, 10, 0.9)
    else:
        # Cream, deep, hipped, with a timber annex.
        blk = (-9, 3, -7, 10)
        b.gable("wall-cream", "roof-terracotta", blk, 10, pitch=0.7, hip=True)
        annex = (3, 10, -2, 8)
        b.gable("timber-ochre", "roof-plum", annex, 6, axis="z", pitch=0.9)
        b.door("N", blk, -5, canopy="roof-terracotta")
        win("N", blk, -1, 2, 4, 3, frame=None, shutters="timber-sage")
        wins("W", blk, 4, 3, 2, 3, frame=None, shutters="timber-sage")
        win("N", annex, 5, 3, 2, 2, glass="glass-light", frame=None)
        b.chimney(-6, 5, 10, 16)
        b.path(-5, -2, -13, -7)
        b.hedge(1, 12, -11, -9)
        b.tree(10, 11, 0.8)


# --- Homes, density 2: a pair of townhouses -------------------------------------

def townhouses(b, variant):
    finishes = {
        1: (("timber-red", "roof-slate", 15), ("timber-ochre", "roof-terracotta", 12)),
        2: (("timber-sage", "roof-slate", 13), ("timber-red", "roof-plum", 16)),
        3: (("wall-cream", "roof-terracotta", 14), ("timber-sage", "roof-slate", 14)),
        4: (("wall-brick", "roof-slate", 17), ("timber-ochre", "roof-terracotta", 12)),
    }[variant]
    for i, (wall, roof, eaves) in enumerate(finishes):
        x0 = -12 + i * 12
        z0 = -6 + 2 * i
        blk = (x0, x0 + 11, z0, 11)
        # Front gables face the street: the pair reads as two houses.
        b.gable(wall, roof, blk, eaves, axis="z", pitch=1.0 if variant != 3 else 0.75, bevel=1)
        b.plinth(blk, "ridge-stone", bevel=1)
        b.door("N", blk, x0 + 2, canopy=roof if variant % 2 else None)
        # A bay window on the ground floor, glazed on three sides.
        b.box(wall, x0 + 5, x0 + 10, 1, 6, z0 - 2, z0)
        b.box(roof, x0 + 4, x0 + 11, 6, 7, z0 - 3, z0)
        b.window("N", (x0 + 5, x0 + 10, z0 - 2, z0), x0 + 6, 3, 2, 3, frame=None, sill=None)
        b.windows("N", blk, eaves - 7, 4, 2, 2, frame=None, sill=wall)
        b.window("N", blk, x0 + 5, 2, eaves + 2, 3, frame=None, sill=None)
        b.windows("W" if i == 0 else "E", blk, 3, 3, 2, 3, frame=None, sill=wall)
        if (i + variant) % 2:
            b.chimney(x0 + 8 if i else x0 + 2, 7, eaves + 2, eaves + 9)
        b.path(x0 + 2, x0 + 5, -13, z0)
    b.hedge(-1, 1, -12, -4, h=2)


# --- Homes, density 3: flats ------------------------------------------------------

def flats(b, variant):
    r = b.r
    floors = r.randint(5, 7)
    storey = 7
    wall = {1: "wall-brick", 2: "wall-cream", 3: "wall-rose", 4: "wall-stone"}[variant]
    w = (11, 12, 12, 10)[variant - 1]
    d = (9, 8, 9, 11)[variant - 1]
    blk = (-w, w, -d, d)
    top = 2 + floors * storey
    bev = 2                                          # corners chamfered all the way up
    b.box("wall-stone", -w, w, 0, 2, -d, d, bev)     # ground plinth
    b.box(wall, -w, w, 2, top, -d, d, bev)
    # Floor bands and a cornice.
    b.band(blk, 2 + storey, "concrete" if wall != "wall-stone" else "wall-cream", bevel=bev)
    b.band(blk, top, "concrete-dark", proud=1, height=1, bevel=bev)
    # Parapet around a flat roof.
    b.box("concrete", -w, w, top + 1, top + 3, -d, d, bev)
    b.cut(-w + 1, w - 1, top + 2, top + 3, -d + 1, d - 1)
    b.box("roof-flat", -w + 1, w - 1, top + 1, top + 2, -d + 1, d - 1)
    # Plant and a stair house on the roof.
    b.box("concrete", 3, 8, top + 2, top + 5, -2, 4)
    b.box("metal", -8, -3, top + 2, top + 4, 1, 5)
    # Windows on every floor, and recessed balconies at the front.
    bays = 3 if w <= 10 else 4
    for f in range(floors):
        y = 2 + f * storey + 2
        for face in "SEW":
            n = bays if face == "S" else max(2, round(bays * d / w))
            b.windows(face, blk, y, 4, 2, n, frame=None, sill=None)
        if f == 0:
            continue
        a, c = -w, w
        for i in range(bays):
            centre = a + (c - a) * (i + 0.5) / bays
            u0 = round(centre - 3)
            if (i + f + variant) % 2 == 0 or (variant == 2 and i % 3 != 1):
                # A loggia: cut in, glaze the back, rail the front.
                base = 2 + f * storey
                b.cut(u0, u0 + 6, base, base + storey - 1, -d, -d + 3)
                b.box("glass", u0, u0 + 6, base + 1, base + storey - 2, -d + 3, -d + 4)
                b.box("concrete", u0, u0 + 6, base, base + 1, -d, -d + 3)
                b.box(wall, u0, u0 + 6, base + 1, base + 3, -d, -d + 1)
            else:
                b.window("N", blk, u0 + 2, 2, base_y(f, storey), 4, frame=None, sill=None)
    # An entrance canopy and door.
    b.door("N", blk, -2, w=4, h=4, step="kerb", canopy="concrete-dark", frame="concrete")
    b.hedge(-w, -4, -d - 3, -d - 1)
    b.hedge(4, w, -d - 3, -d - 1)
    b.tree(-11, -12, 0.75)


def base_y(f, storey):
    return 2 + f * storey + 2


BUILDERS = {1: cottage, 2: townhouses, 3: flats}


DESIGNS = ROOT / "designs"          # hand-made recipes from the building editor
EDITOR = ROOT / "tools" / "editor"  # the editor's page and the data it loads


def write_model(name, volume, extras=()):
    out = ASSETS / "models" / "voxel"
    out.mkdir(parents=True, exist_ok=True)
    mesh = Mesh()
    volume.mesh_into(mesh)
    for _, x, z, s in extras:
        tree(mesh, x, z, s)
    used = {m: t for m, t in TEXTURES.items() if m in mesh.groups and mesh.groups[m][2]}
    mesh.write(out / f"{name}.glb", MATERIALS, name=name, textures=used)
    tris = sum(len(i) // 3 for _, _, i in mesh.groups.values())
    low, high = bounds(mesh)
    return (name, tris, low, high)


def build():
    made, examples = [], []
    for density, make in BUILDERS.items():
        for variant in range(1, 5):
            name = f"homes-{density}-{variant}"
            b = Building(name)
            make(b, variant)
            made.append(write_model(name, b.v, b.extras))
            examples.append({"name": name, "recipe": b.v.recipe()})
    for path in sorted(DESIGNS.glob("*.voxel.json")):
        name = path.name.removesuffix(".voxel.json")
        made.append(write_model(name, Volume.from_recipe(json.loads(path.read_text()))))
    palette = {name: "#%02x%02x%02x" % tuple(round(_srgb(c) * 255) for c in m.base[:3])
               for name, m in MATERIALS.items() if not name.startswith(("cursor", "map-", "mark-"))}
    EDITOR.mkdir(parents=True, exist_ok=True)
    (EDITOR / "borough-voxel.json").write_text(json.dumps(
        {"resolution": R, "palette": palette, "examples": examples}, separators=(",", ":")) + "\n")
    return made


def _srgb(linear):
    return 12.92 * linear if linear <= 0.0031308 else 1.055 * linear ** (1 / 2.4) - 0.055


def review(made):
    """Old meshes (front row) against voxel models (behind), and a street with
    voxel homes on its near side and the current models across the road."""
    env = __import__("os").environ
    target = (float(env.get("VX", "0")), float(env.get("VZ", "-3.2")))
    entities = [scenes.environment(), scenes.sun(),
                scenes.camera(distance=float(env.get("VD", "16")), script=False, target=target,
                              yaw=float(env.get("VYAW", "215")), pitch=float(env.get("VP", "45")))]
    entities.append(scenes.model("ground", "models/land/ground.glb", (0, -0.0, 0)))
    homes = [n for n, *_ in made if n.startswith("homes-")]
    for i, name in enumerate(homes):
        x = (i % 4) * 1.15 - 1.7 + (i // 4 - 1) * 4.8
        entities.append(scenes.model(f"old-{name}", f"models/buildings/{name}.glb", (x, 0, 1.3)))
        entities.append(scenes.model(f"vox-{name}", f"models/voxel/{name}.glb", (x, 0, 0.0)))
    for n, *_ in made:
        if not n.startswith("homes-"):
            entities.append(scenes.model(f"design-{n}", f"models/voxel/{n}.glb", (7.5, 0, 0.0)))
    turned = [0.0, 1.0, 0.0, 0.0]
    for x in range(-9, 10):
        entities.append(scenes.model(f"road-{x}", "models/roads/road-10.glb", (x, 0, -3.2)))
        name = homes[(x * 5 + 3) % len(homes)]
        entities.append(scenes.model(f"st-{x}", f"models/voxel/{name}.glb", (x, 0, -2.2)))
        old = homes[(x * 7 + 1) % len(homes)]
        across = scenes.model(f"across-{x}", f"models/buildings/{old}.glb", (x, 0, -4.2))
        across["transform_3d"]["rotation"] = turned
        entities.append(across)
    return scenes.scene("Voxel review", entities)


def main():
    made = build()
    for name, tris, low, high in made:
        print(f"{name}: {tris} triangles, x {low[0]:.2f}..{high[0]:.2f} z {low[2]:.2f}..{high[2]:.2f} "
              f"h {high[1]:.2f}")
    scenes.write(ASSETS / "voxel-review.scene", review(made))


if __name__ == "__main__":
    main()
