"""Voxels as a modelling medium: buildings made from volumes, not cubes.

A `Volume` is a fine grid of cells (`resolution` cells per world unit, one
world unit being one Borough cell). A building is a short program of
operations on it:

    add(material, box)        fill a box of cells; `bevel` chamfers its corners
    cut(box)                  empty a box: recesses, openings, arcades
    paint(material, box)      recolour cells that already exist
    roof(...)                 a sloped roof over a footprint
    dormer(...)               a dormer set into a roof slope

Boxes are half-open voxel ranges `(x0, y0, z0, x1, y1, z1)`. x and z are
centred on the cell's middle, y = 0 is the ground, and -Z is the front.

Roofs are what keep the result from reading as cubes. A roof is a height
field over its footprint; a cell on its surface stores the height of its top
at each of its four corners, so a slope of any pitch is a true plane, not a
staircase. Past the walls (`overhang`), the roof is a thin slab whose
underside slopes too, so eaves and gable rims are crisp boards. A surface
cell's sides show the wall under the roof (`fill`), so a gable end is wall
right up to a clean roofline.

`mesh_into` writes the volume into a `glb.Mesh`, merging every run of flat
faces into one quad (greedy meshing) and hiding faces between filled cells.
The same rules are ported to the building editor (tools/editor/index.html):
change both together.
"""
import math

# A cell is (material, shape, side). shape is FULL for a cube, otherwise
# (bottom, top, middle): the heights of the roof slab's two planes at the
# corners x0z0, x1z0, x1z1, x0z1, relative to the cell's floor and not
# clamped, so the mesher can cut the true planes to the cell, and the top's
# true height at the cell's centre, which picks the diagonal a valley or
# ridge folds along.
# `side` is the material of its side and bottom faces (a roof's wall).
# A wedge, ("wedge", k), is a cube with corner k cut off down the diagonal
# between its neighbours: the cells along a bevelled corner.
FULL = None
ZERO = (0.0, 0.0, 0.0, 0.0)
EPS = 1e-6


def _slab(shape):
    return shape is not None and not isinstance(shape[0], str)


def _wedge(shape):
    return shape is not None and isinstance(shape[0], str)


def _wedge_full(shape, side):
    """Whether a wedge's side (0 -z, 1 +x, 2 +z, 3 -x) is a whole square."""
    return side in ((shape[1] + 1) % 4, (shape[1] + 2) % 4)


# Faces a dormer can look out of: the axis it looks along and the sign.
FACES = {"N": (2, -1), "S": (2, 1), "W": (0, -1), "E": (0, 1)}


def _clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


class Volume:
    def __init__(self, resolution=32):
        self.r = resolution
        self.cells = {}
        self.ops = []   # every operation applied, in order: the recipe

    # --- Operations ---------------------------------------------------------

    @staticmethod
    def _range(box):
        x0, y0, z0, x1, y1, z1 = box
        for x in range(x0, x1):
            for y in range(y0, y1):
                for z in range(z0, z1):
                    yield (x, y, z)

    def add(self, material, box, bevel=0):
        """Fill a box. `bevel` cuts its four upright corners at 45 degrees,
        that many voxels along each face; cells already there stay."""
        op = {"op": "add", "material": material, "box": list(box)}
        if bevel:
            op["bevel"] = bevel
        self.ops.append(op)
        x0, _, z0, x1, _, z1 = box
        for key in self._range(box):
            x, _, z = key
            shape = FULL
            if bevel:
                # Distance in from each corner, both ways: past the diagonal
                # is outside the box, on it is a half cell.
                ins = (x - x0 + z - z0, x1 - 1 - x + z - z0, x1 - 1 - x + z1 - 1 - z, x - x0 + z1 - 1 - z)
                k = min(range(4), key=lambda i: ins[i])
                if ins[k] < bevel - 1:
                    continue
                if ins[k] == bevel - 1:
                    shape = ("wedge", k)
            old = self.cells.get(key)
            if shape is not FULL and old is not None and old[1] is FULL:
                continue
            self.cells[key] = (material, shape, material)

    def cut(self, box):
        self.ops.append({"op": "cut", "box": list(box)})
        for key in self._range(box):
            self.cells.pop(key, None)

    def paint(self, material, box):
        self.ops.append({"op": "paint", "material": material, "box": list(box)})
        for key in self._range(box):
            cell = self.cells.get(key)
            if cell:
                self.cells[key] = (material, cell[1], material)

    def roof(self, material, footprint, base, *, style="gable-x", pitch=1.0,
             fill=None, ridge=None, overhang=0, eave=1.0):
        """A roof over `footprint` (x0, z0, x1, z1) rising from height `base`.

        style: gable-x (ridge along x), gable-z, hip, shed (low at the front,
        rising to +Z; shed-s, shed-e and shed-w are low on that side), or flat (a one-cell slab). `pitch` is rise over
        run. Under the walls' footprint the roof is solid `fill` (the wall's
        material) with `material` on its sloped surface; `overhang` carries
        it that many cells further as a slab `eave` cells thick. `ridge`
        caps the height above base, flattening the top.
        """
        op = {"op": "roof", "material": material, "footprint": list(footprint), "base": base,
              "style": style, "pitch": pitch}
        for key, value in (("fill", fill), ("ridge", ridge)):
            if value is not None:
                op[key] = value
        if overhang:
            op["overhang"] = overhang
        if eave != 1.0:
            op["eave"] = eave
        self.ops.append(op)
        wx0, wz0, wx1, wz1 = footprint
        o = overhang
        x0, z0, x1, z1 = wx0 - o, wz0 - o, wx1 + o, wz1 + o
        fill = fill or material

        def height(px, pz):
            if style == "flat":
                return base + 1
            dx = min(px - x0, x1 - px)
            dz = min(pz - z0, z1 - pz)
            d = {"gable-x": dz, "gable-z": dx, "hip": min(dx, dz), "shed": pz - z0,
                 "shed-s": z1 - pz, "shed-w": px - x0, "shed-e": x1 - px}.get(style, 0)
            h = d * pitch
            if ridge is not None:
                h = min(h, ridge)
            return base + h

        for x in range(x0, x1):
            for z in range(z0, z1):
                corners = (height(x, z), height(x + 1, z), height(x + 1, z + 1), height(x, z + 1))
                inside = wx0 <= x < wx1 and wz0 <= z < wz1
                # Under the walls the roof is solid from its base; past them
                # it is only the slab.
                start = base if inside else max(base, math.floor(min(corners) - eave))
                middle = height(x + 0.5, z + 0.5)
                for y in range(start, math.ceil(max(corners))):
                    # Heights relative to the cell's floor, not clamped: the
                    # mesher cuts the true plane to the cell.
                    top = tuple(c - y for c in corners)
                    bottom = ZERO if inside else tuple(c - eave - y for c in corners)
                    if max(top) <= EPS or min(bottom) >= 1 - EPS:
                        continue
                    if min(top) >= 1 - EPS and max(bottom) <= EPS:
                        m = fill if inside else material
                        self._join((x, y, z), (m, FULL, m))
                        continue
                    self._join((x, y, z), (material, (bottom, top, middle - y),
                                           fill if inside else material))

    def _join(self, key, new):
        """Lay a roof cell into the volume as a union with what is there.

        Solid cells stay; where two roofs share a cell the higher surface
        wins at each corner, so roofs that meet form a valley rather than
        one cutting a notch in the other.
        """
        old = self.cells.get(key)
        if old is None or (new[1] is FULL and old[1] is not FULL):
            self.cells[key] = new
            return
        if not _slab(old[1]):
            return
        (ob, ot, om), (nb, nt, nm) = old[1], new[1]
        bottom = tuple(min(a, b) for a, b in zip(ob, nb))
        top = tuple(max(a, b) for a, b in zip(ot, nt))
        higher = new if nm >= om else old
        # Prefer the wall's colour for the sides of a cell over walls. Where
        # one roof's rim passes over the other's slope, the union fills the
        # gap between them, so its sides are roof, not wall.
        gap = any(b1 > t2 + EPS for b1, t2 in zip(nb, ot)) or any(b1 > t2 + EPS for b1, t2 in zip(ob, nt))
        if gap:
            side = higher[0]
        else:
            side = new[2] if nb == ZERO else old[2] if ob == ZERO else higher[2]
        if min(top) >= 1 - EPS and max(bottom) <= EPS:
            self.cells[key] = (side, FULL, side)
        else:
            self.cells[key] = (higher[0], (bottom, top, max(om, nm)), side)

    def dormer(self, wall, roof, face, span, front, top, *, style="gable", pitch=1.0,
               glass="glass", overhang=1):
        """A dormer looking out of `face` (N, S, W or E) of a roof slope.

        `span` (u0, u1) is its width along the slope (x for N and S, z for W
        and E), `front` the plane of its front wall (z for N and S, x for W
        and E) and `top` the height of its eaves. Its walls reach down and
        back into the roof until they are buried, so it always meets the
        slope; its roof (`style` gable, or shed: one slope falling to the
        front) meets the main roof in valleys, and a window fills its front.
        """
        op = {"op": "dormer", "wall": wall, "roof": roof, "face": face, "span": list(span),
              "front": front, "top": top}
        for key, value, default in (("style", style, "gable"), ("pitch", pitch, 1.0),
                                    ("glass", glass, "glass"), ("overhang", overhang, 1)):
            if value != default:
                op[key] = value
        mark = len(self.ops)
        axis, sign = FACES[face]
        u0, u1 = span
        width = u1 - u0

        def box(ua, ub, ya, yb, da, db):
            """A box from ua to ub along the slope, da to db cells in from the front."""
            pa, pb = (front + da, front + db) if sign < 0 else (front - db, front - da)
            return (ua, ya, pa, ub, yb, pb) if axis == 2 else (pa, ya, ua, pb, yb, ub)

        def column(u, d):
            b = box(u, u + 1, 0, 1, d, d + 1)
            return b[0], b[2]

        # The roof's height along the front plane, from the cells behind it.
        edge = {"N": (0, 1), "S": (2, 3), "W": (0, 3), "E": (1, 2)}[face]

        def surface(u, d=0, low=False):
            """The roof's top in column (u, d): the highest along the front
            edge, or with `low` the lowest anywhere in the column."""
            x, z = column(u, d)
            for y in range(top + 47, max(top - 64, -1), -1):
                cell = self.cells.get((x, y, z))
                if cell is not None:
                    if _slab(cell[1]):
                        t = cell[1][1]
                        return y + (min(_clamp(h) for h in t) if low else max(_clamp(t[i]) for i in edge))
                    return y + 1
            return 0

        heights = [surface(u) for u in range(u0, u1)]
        bottom = max(0, math.floor(min(heights)))
        sill = math.ceil(max(heights) + 0.5)

        def rise(d):  # the dormer roof's height above `top`, d cells in
            if style == "gable":
                return (width / 2 + overhang) * pitch
            return (d + 1 + overhang) * pitch

        # Reach back until the roof behind rises over the dormer's roof, or,
        # if it never does, to the ridge.
        back, ridge, best = None, 0, -1.0
        for d in range(1, 64):
            low = min(surface(u, d, low=True) for u in range(u0, u1))
            if low >= top + rise(d + 1):
                back = d + 1
                break
            if low > best:
                ridge, best = d, low
        if back is None:
            back = ridge + 1
        self.add(wall, box(u0, u1, bottom, top, 0, back))
        if style == "gable":
            kind = "gable-z" if axis == 2 else "gable-x"
        else:
            kind = {"N": "shed", "S": "shed-s", "W": "shed-w", "E": "shed-e"}[face]
        b = box(u0, u1, 0, 1, 0, back)
        self.roof(roof, (b[0], b[2], b[3], b[5]), top, style=kind, pitch=pitch, fill=wall,
                  overhang=overhang)
        if width >= 3 and top - 1 - sill >= 1:
            self.cut(box(u0 + 1, u1 - 1, sill, top - 1, 0, 1))
            self.add(glass, box(u0 + 1, u1 - 1, sill, top - 1, 1, 2))
        del self.ops[mark:]
        self.ops.append(op)

    # --- Recipes -------------------------------------------------------------
    # A recipe is the list of operations that made a volume, as JSON: what the
    # building editor saves and what a generator could write.
    #   {"format": "borough-voxel/1", "resolution": 32, "ops": [
    #     {"op": "add", "material": "wall-cream", "box": [x0, y0, z0, x1, y1, z1]},
    #     {"op": "cut", "box": [...]},
    #     {"op": "paint", "material": "timber-trim", "box": [...]},
    #     {"op": "roof", "material": "roof-slate", "footprint": [x0, z0, x1, z1],
    #      "base": 9, "style": "gable-x", "pitch": 1.0, "fill": "wall-cream"}]}

    def apply(self, op):
        kind = op["op"]
        if kind == "add":
            self.add(op["material"], tuple(op["box"]), op.get("bevel", 0))
        elif kind == "cut":
            self.cut(tuple(op["box"]))
        elif kind == "paint":
            self.paint(op["material"], tuple(op["box"]))
        elif kind == "roof":
            self.roof(op["material"], tuple(op["footprint"]), op["base"],
                      style=op.get("style", "gable-x"), pitch=op.get("pitch", 1.0),
                      fill=op.get("fill"), ridge=op.get("ridge"),
                      overhang=op.get("overhang", 0), eave=op.get("eave", 1.0))
        elif kind == "dormer":
            self.dormer(op["wall"], op["roof"], op["face"], tuple(op["span"]), op["front"], op["top"],
                        style=op.get("style", "gable"), pitch=op.get("pitch", 1.0),
                        glass=op.get("glass", "glass"), overhang=op.get("overhang", 1))
        else:
            raise ValueError(f"unknown voxel operation {kind!r}")

    @classmethod
    def from_recipe(cls, recipe):
        if recipe.get("format") != "borough-voxel/1":
            raise ValueError("not a borough-voxel/1 recipe")
        volume = cls(recipe.get("resolution", 32))
        for op in recipe["ops"]:
            volume.apply(op)
        return volume

    def recipe(self):
        return {"format": "borough-voxel/1", "resolution": self.r, "ops": list(self.ops)}

    # --- Queries ------------------------------------------------------------

    def bounds(self):
        xs = [k[0] for k in self.cells]
        ys = [k[1] for k in self.cells]
        zs = [k[2] for k in self.cells]
        return (min(xs), min(ys), min(zs), max(xs) + 1, max(ys) + 1, max(zs) + 1)

    def _full(self, key):
        cell = self.cells.get(key)
        return cell is not None and cell[1] is FULL

    # --- Meshing ------------------------------------------------------------

    def mesh_into(self, mesh, offset=(0.0, 0.0, 0.0)):
        """Write every visible face into `mesh`, in world units."""
        s = 1.0 / self.r
        ox, oy, oz = offset

        def world(p):
            return (p[0] * s + ox, p[1] * s + oy, p[2] * s + oz)

        # Full cubes: collect visible faces per (axis, side, layer), then merge.
        # Faces cut by roof cells collect in `runs`, with the roof cells' sides.
        layers, runs, diagonals, caps = {}, {}, {}, {}
        for (x, y, z), (material, shape, _) in self.cells.items():
            if _wedge(shape):
                # A wedge's whole sides, where nothing stands against them,
                # merge with the cube faces around them.
                for i in ((shape[1] + 1) % 4, (shape[1] + 2) % 4):
                    dx, dz = STEP[i]
                    n = self.cells.get((x + dx, y, z + dz))
                    if n is None or (_wedge(n[1]) and not _wedge_full(n[1], (i + 2) % 4)):
                        axis, side = (0, dx) if dx else (2, dz)
                        p = (x, y, z)
                        u, v = [a for a in range(3) if a != axis]
                        layer = p[axis] + (1 if side == 1 else 0)
                        layers.setdefault((axis, side, layer), {})[(p[u], p[v])] = material
                continue
            if shape is not FULL:
                continue
            for axis in range(3):
                for side in (-1, 1):
                    n = [x, y, z]
                    n[axis] += side
                    neighbour = self.cells.get(tuple(n))
                    if neighbour is not None:
                        if neighbour[1] is FULL:
                            continue
                        if _wedge(neighbour[1]):
                            # A wedge's whole sides cover ours; above or below
                            # one, it draws the part of our face it leaves bare.
                            if axis == 1 or _wedge_full(neighbour[1], SIDE[(axis, -side)]):
                                continue
                        elif axis == 1:
                            # Under or over a roof cell, only what it leaves bare.
                            centre = world((x + 0.5, y + 0.5, z + 0.5))
                            for piece in _bare(x, y, z, side, neighbour[1]):
                                mesh.polygon(material, [world(p) for p in piece], centre)
                            continue
                        else:
                            # Beside one, what shows above its top and below
                            # its underside, merged along the row like an eave.
                            i = SIDE[(axis, side)]
                            k, l = MATCH[i]
                            nb, nt = neighbour[1][:2]
                            _side_run(runs, x, y, z, i, material, [(nt[k], nt[l], -1)])
                            _side_run(runs, x, y, z, i, material, [(nb[k], nb[l], 1)])
                            continue
                    u, v = [a for a in range(3) if a != axis]
                    p = (x, y, z)
                    layer = p[axis] + (1 if side == 1 else 0)
                    layers.setdefault((axis, side, layer), {})[(p[u], p[v])] = material
        for (axis, side, layer), mask in layers.items():
            u, v = [a for a in range(3) if a != axis]
            for material, (a0, b0, a1, b1) in _greedy(mask):
                corners = []
                for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                    p = [0, 0, 0]
                    p[axis], p[u], p[v] = layer, a, b
                    corners.append(world(p))
                inside = [0.0, 0.0, 0.0]
                inside[axis] = layer - side * 0.5
                inside[u] = (a0 + a1) / 2
                inside[v] = (b0 + b1) / 2
                mesh.polygon(material, corners, world(inside))

        # Roof planes: a column of roof cells cut from one plane draws that
        # plane once, and runs of columns on the same plane merge into one
        # quad, so a slope is a few quads rather than a slice per cell.
        tops, bottoms = self._columns()
        done = set()
        for planes, down in ((tops, False), (bottoms, True)):
            for keys in planes.values():
                done.update((k, down) for k in keys)
            self._merge_planes(mesh, world, planes, down)
        for key, cell in self.cells.items():
            if _slab(cell[1]):
                self._shaped(mesh, world, *key, *cell, runs, caps,
                             draw_top=(key, False) not in done,
                             draw_bottom=(key, True) not in done)
            elif _wedge(cell[1]):
                self._wedge(mesh, world, *key, *cell, runs, diagonals)
        self._merge_sides(mesh, world, runs)
        for key, starts in caps.items():
            if key[0] == "whole":
                # Whole-cell floors, merged into rectangles.
                _, y, down = key
                for material, (x0, z0, x1, z1) in _greedy(starts):
                    _face(mesh, world, material, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], down)
                continue
            # Floors along an eave, merged into strips.
            along, y, across, material, a, b, down = key
            for u0, u1 in _spans(starts):
                if along == 0:
                    pts = [(u0, y, across + a), (u1, y, across + a), (u1, y, across + b), (u0, y, across + b)]
                else:
                    pts = [(across + a, y, u0), (across + a, y, u1), (across + b, y, u1), (across + b, y, u0)]
                _face(mesh, world, material, pts, down)
        for (x, z, k, material), ys in diagonals.items():
            # A bevel's cut face, merged up the corner.
            c = _corners(x, z)
            a, b, inner = c[(k + 3) % 4], c[(k + 1) % 4], c[(k + 2) % 4]
            for y0, y1 in _spans(ys):
                pts = [world((a[0], y0, a[1])), world((b[0], y0, b[1])),
                       world((b[0], y1, b[1])), world((a[0], y1, a[1]))]
                mesh.polygon(material, pts, world(((a[0] + b[0] + inner[0]) / 3, (y0 + y1) / 2,
                                                   (a[1] + b[1] + inner[1]) / 3)))

    def _columns(self):
        """Columns whose roof plane can be drawn whole.

        Returns two dicts, for top and bottom planes: (x, z, material,
        heights) -> the cell keys that plane passes through, where heights
        are the plane's absolute heights at the column's four corners. A
        column qualifies when every cell the plane passes through is a roof
        cell of the same plane and material; anything else (a cut, a second
        roof) is drawn cell by cell.
        """
        stacks = {}
        for (x, y, z), cell in self.cells.items():
            if _slab(cell[1]):
                stacks.setdefault((x, z), []).append((y, cell))
        result = ({}, {})
        for (x, z), stack in stacks.items():
            for which, out in ((1, result[0]), (0, result[1])):
                y0, cell = stack[0]
                heights = tuple(round(y0 + h, 6) for h in cell[1][which])
                if which == 0 and max(abs(b) for b in cell[1][0]) <= EPS:
                    continue  # the flat floor of a roof over walls
                material = cell[0]
                ok = all(c[0] == material and
                         tuple(round(y + h, 6) for h in c[1][which]) == heights
                         for y, c in stack)
                if not ok:
                    continue
                need = range(math.floor(min(heights) + EPS), math.ceil(max(heights) - EPS))
                keys = []
                for y in need:
                    c = self.cells.get((x, y, z))
                    if c is None or not _slab(c[1]) or c[0] != material or \
                            tuple(round(y + h, 6) for h in c[1][which]) != heights:
                        ok = False
                        break
                    keys.append((x, y, z))
                if ok and keys:
                    middle = round(y0 + cell[1][2], 6) if which == 1 else None
                    out[(x, z, material, heights, middle)] = keys
        return result

    def _merge_planes(self, mesh, world, planes, down):
        flat, folded = {}, []
        for (x, z, material, h, middle) in planes:
            if abs(h[0] + h[2] - h[1] - h[3]) <= 1e-6:
                # Planar: h = a + b x + c z. Group by plane and material.
                b, c = h[1] - h[0], h[3] - h[0]
                a = h[0] - b * x - c * z
                key = (material, round(a, 5), round(b, 5), round(c, 5))
                flat.setdefault(key, {})[(x, z)] = material
            else:
                folded.append((x, z, material, h, middle))
        for (material, a, b, c), mask in flat.items():
            for _, (x0, z0, x1, z1) in _greedy(mask):
                pts = [(px, a + b * px + c * pz, pz) for px, pz in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
                _face(mesh, world, material, pts, down)
        for x, z, material, h, middle in folded:
            c = [(x, z), (x + 1, z), (x + 1, z + 1), (x, z + 1)]
            for tri in _fold(h, middle):
                _face(mesh, world, material, [(c[i][0], h[i], c[i][1]) for i in tri], down)

    def _shaped(self, mesh, world, x, y, z, material, shape, side_material, runs, caps, *,
                draw_top=True, draw_bottom=True):
        """A cell cut from a roof: the slab between its bottom and top planes,
        clipped to the cell, so a slope of any pitch stays one true plane."""
        bottom, top, middle = shape
        c = [(x, z), (x + 1, z), (x + 1, z + 1), (x, z + 1)]
        tris = _fold(top, middle)

        def plane(heights, material, down):
            for tri in tris:
                poly = [(c[i][0], heights[i], c[i][1]) for i in tri]
                poly = _clip(poly, lambda p: p[1])
                poly = _clip(poly, lambda p: 1 - p[1])
                if len(poly) < 3:
                    continue
                pts = [world((p[0], y + p[1], p[2])) for p in poly]
                cx, cy, cz = (sum(p[k] for p in pts) / len(pts) for k in range(3))
                mesh.polygon(material, pts, (cx, cy + (1e-3 if down else -1e-3), cz))

        above = self.cells.get((x, y + 1, z))
        if draw_top and not (above and above[1] is FULL and min(top) >= 1 - EPS):
            plane(top, material, False)
        flat = max(abs(b) for b in bottom) <= EPS
        if not flat and draw_bottom:
            plane(bottom, material, True)
        # Where this cell's solid meets the cell above or below and that one
        # has nothing there (a roof cut off at its base, or two roofs combined
        # in a column), close it with a flat face on the cell's floor or ceiling.
        below = self.cells.get((x, y - 1, z))
        if below is None or _slab(below[1]):
            under = [] if below is None else [tuple(1 - h for h in below[1][1])]
            if flat:
                if below is not None:
                    self._flat_face(caps, mesh, world, x, y, z, side_material, tris, [top] + under, True)
            elif min(bottom) < -EPS:
                self._flat_face(caps, mesh, world, x, y, z, material, tris,
                                [tuple(-b for b in bottom), top] + under, True)
        if max(top) > 1 + EPS and (above is None or _slab(above[1])):
            rim = [tuple(t - 1 for t in top), tuple(1 - b for b in bottom)]
            if above is None:
                self._flat_face(caps, mesh, world, x, y + 1, z, material, tris, rim, False)
            else:
                ab, at = above[1][:2]
                for bare in (ab, tuple(-t for t in at)):    # above its underside, or its top below
                    self._flat_face(caps, mesh, world, x, y + 1, z, material, tris, rim + [bare], False)
        if flat and below is None:
            plane(bottom, side_material, True)

        match = MATCH
        for i in range(4):
            j = (i + 1) % 4
            bi, ti, bj, tj = bottom[i], top[i], bottom[j], top[j]
            dx, dz = STEP[i]
            neighbour = self.cells.get((x + dx, y, z + dz))
            band = [(ti, tj, 1), (bi, bj, -1)]      # under the top, over the bottom
            if neighbour is None or (_wedge(neighbour[1]) and not _wedge_full(neighbour[1], (i + 2) % 4)):
                _side_run(runs, x, y, z, i, side_material, band)
            elif _slab(neighbour[1]):
                # Only what the roof cell beside us leaves bare: above its
                # top, or below its underside.
                nb, nt = neighbour[1][:2]
                k, l = match[i]
                _side_run(runs, x, y, z, i, side_material, band + [(nt[k], nt[l], -1)])
                _side_run(runs, x, y, z, i, side_material, band + [(nb[k], nb[l], 1)])

    @staticmethod
    def _flat_face(caps, mesh, world, x, y, z, material, tris, values, down):
        """A level face at height y over the part of cell column (x, z) where
        every list of corner values in `values` is above zero."""
        c = _corners(x, z)
        planar = all(abs(h[0] + h[2] - h[1] - h[3]) <= EPS for h in values)
        for tri in ((0, 1, 2, 3),) if planar else tris:
            poly = [(c[i][0], c[i][1], *(h[i] for h in values)) for i in tri]
            for k in range(len(values)):
                poly = _clip(poly, lambda p, k=k: p[2 + k])
            if len(poly) < 3 or _area([p[:2] for p in poly]) <= 1e-9:
                continue
            centre = [sum(p[k] for p in poly) / len(poly) for k in range(2 + len(values))]
            if min(centre[2:], default=1) <= EPS:
                continue                   # only touches the region's edge
            _cap(caps, mesh, world, x, y, z, material, [(p[0] - x, p[1] - z) for p in poly], down)

    def _wedge(self, mesh, world, x, y, z, material, shape, _, runs, diagonals):
        """A cell along a bevelled corner: half a cube, cut down its diagonal."""
        k = shape[1]
        c = _corners(x, z)
        diagonals.setdefault((x, z, k, material), set()).add(y)
        keep = [c[(k + 1) % 4], c[(k + 2) % 4], c[(k + 3) % 4]]
        cx, cz = sum(p[0] for p in keep) / 3, sum(p[1] for p in keep) / 3
        cut = [c[(k + 3) % 4], c[k], c[(k + 1) % 4]]
        for dy in (1, -1):
            n = self.cells.get((x, y + dy, z))
            h = y + (1 if dy == 1 else 0)
            if n is not None and (n[1] is FULL or (dy == 1 and _slab(n[1]) and n[1][0] == ZERO)):
                # A solid neighbour: its face over our cut corner shows.
                pts = [world((px, h, pz)) for px, pz in cut]
                mesh.polygon(n[0] if n[1] is FULL else n[2], pts,
                             world((sum(p[0] for p in cut) / 3, h + dy * 0.5, sum(p[1] for p in cut) / 3)))
                continue
            if n is not None and _wedge(n[1]) and n[1][1] == k:
                continue
            mesh.polygon(material, [world((px, h, pz)) for px, pz in keep],
                         world((cx, h - dy * 0.5, cz)))
        for side in ((k + 1) % 4, (k + 2) % 4):
            dx, dz = STEP[side]
            n = self.cells.get((x + dx, y, z + dz))
            if n is not None and (n[1] is FULL or (_wedge(n[1]) and _wedge_full(n[1], (side + 2) % 4))):
                continue
            if n is not None and _slab(n[1]):
                k, l = MATCH[side]
                _side_run(runs, x, y, z, side, material, [(n[1][1][k], n[1][1][l], -1)])
                _side_run(runs, x, y, z, side, material, [(n[1][0][k], n[1][0][l], 1)])
            # (Bare whole sides are drawn with the cubes.)

    def _merge_sides(self, mesh, world, runs):
        for (along, layer, out, y, material, lines), starts in runs.items():
            for ua, ub in _spans(starts):
                # The face, u along the edge and h up, cut by its lines.
                poly = [(ua, 0.0), (ub, 0.0), (ub, 1.0), (ua, 1.0)]
                for slope, at, sense in lines:
                    poly = _clip(poly, lambda p, a=slope, b=at, s=sense: s * (b + a * p[0] - p[1]))
                if len(poly) < 3:
                    continue
                if along == 0:
                    pts = [world((u, y + h, layer)) for u, h in poly]
                    inner = world(((ua + ub) / 2, y + 0.5, layer - out * 0.5))
                else:
                    pts = [world((layer, y + h, u)) for u, h in poly]
                    inner = world((layer - out * 0.5, y + 0.5, (ua + ub) / 2))
                mesh.polygon(material, pts, inner)


# A cell's sides, 0 to 3: the step to the neighbour each faces, and which
# side a cell shows to a neighbour along (axis, sign).
STEP = ((0, -1), (1, 0), (0, 1), (-1, 0))
SIDE = {(2, -1): 0, (0, 1): 1, (2, 1): 2, (0, -1): 3}
# Side i's corners (i, i + 1), as the neighbour across it numbers them.
MATCH = {0: (3, 2), 1: (0, 3), 2: (1, 0), 3: (2, 1)}


def _corners(x, z):
    return [(x, z), (x + 1, z), (x + 1, z + 1), (x, z + 1)]


def _side_run(runs, x, y, z, i, material, bounds):
    """Collect side i of a cell (corner i to i + 1), where `bounds` cut it:
    (height at corner i, height at corner i + 1, 1 to keep what is under the
    line or -1 over it). Faces are grouped by plane, height band and lines,
    so runs of identical faces along an eave merge. u runs along the world
    axis the edge follows."""
    square = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for hi, hj, sense in bounds:
        square = _clip(square, lambda p, a=hi, b=hj, s=sense: s * (a + (b - a) * p[0] - p[1]))
    if len(square) < 3 or _area(square) <= 1e-9:
        return
    c = _corners(x, z)
    j = (i + 1) % 4
    dx, dz = STEP[i]
    (ax, az), (bx, bz) = c[i], c[j]
    along = 0 if dz else 2                # the edge runs along x, or z
    u0 = min(ax, bx) if along == 0 else min(az, bz)
    flip = (ax, az) > (bx, bz)            # u runs from corner j to i
    lines = []
    for hi, hj, sense in bounds:
        lo, up = (hj, hi) if flip else (hi, hj)
        slope = up - lo
        lines.append((round(slope, 6), round(lo - slope * u0, 6), sense))
    layer = z + max(dz, 0) if dz else x + max(dx, 0)
    runs.setdefault((along, layer, dx + dz, y, material, tuple(sorted(lines))), set()).add(u0)


def _area(poly):
    return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))) / 2


def _bare(x, y, z, side, shape):
    """The parts of a cube's top (side 1) or bottom (-1) that a roof cell
    over or under it does not cover: polygons in voxel units."""
    bottom, top, middle = shape
    out = []
    level = 0 if side == 1 else 1          # the shared plane, in the roof cell's units
    c = _corners(x, z)
    for tri in _fold(top, middle):
        poly = [(c[i][0], bottom[i] - level, top[i] - level, c[i][1]) for i in tri]
        # Bare where the roof's underside is above the plane, or its top below.
        for keep in (lambda p: p[1], lambda p: -p[2]):
            piece = _clip(poly, keep)
            if len(piece) >= 3 and max(keep(p) for p in piece) > EPS:
                out.append([(p[0], y + (1 if side == 1 else 0), p[3]) for p in piece])
    return out


def _cap(caps, mesh, world, x, y, z, material, poly, down=True):
    """A floor under a roof cell, `poly` in the cell's units. One that spans
    the cell from side to side the same all the way is kept to merge with its
    neighbours into a strip; anything else is drawn now."""
    if _area(poly) >= 1 - 1e-9:
        caps.setdefault(("whole", y, down), {})[(x, z)] = material
        return
    for along in (0, 1):
        ends = [[round(p[1 - along], 6) for p in poly if abs(p[along] - e) <= 1e-9] for e in (0, 1)]
        if all(len(e) == 2 for e in ends) and len(poly) == 4 and sorted(ends[0]) == sorted(ends[1]):
            a, b = sorted(ends[0])
            key = (0, y, z, material, a, b, down) if along == 0 else (2, y, x, material, a, b, down)
            caps.setdefault(key, set()).add(x if along == 0 else z)
            return
    _face(mesh, world, material, [(x + p[0], y, z + p[1]) for p in poly], down)


def _spans(starts):
    """Consecutive runs of unit strips: {3, 4, 5, 9} -> (3, 6), (9, 10)."""
    run = None
    for u in sorted(starts):
        if run and u == run[1]:
            run[1] = u + 1
        else:
            if run:
                yield tuple(run)
            run = [u, u + 1]
    if run:
        yield tuple(run)


def _fold(h, middle=None):
    """Split a cell's four corner heights into two triangles. With the true
    height at the centre, take the diagonal that passes closest to it, so a
    valley or hip folds along its crease; otherwise the diagonal whose ends
    sit at the same height."""
    if middle is not None:
        a, b = abs((h[0] + h[2]) / 2 - middle), abs((h[1] + h[3]) / 2 - middle)
        if abs(a - b) > 1e-9:
            return ((0, 1, 2), (0, 2, 3)) if a < b else ((0, 1, 3), (1, 2, 3))
    if abs(h[0] - h[2]) <= abs(h[1] - h[3]):
        return ((0, 1, 2), (0, 2, 3))
    return ((0, 1, 3), (1, 2, 3))


def _face(mesh, world, material, pts, down):
    """A face given in voxel units, turned up (or down, for an underside)."""
    pts = [world(p) for p in pts]
    cx, cy, cz = (sum(p[k] for p in pts) / len(pts) for k in range(3))
    mesh.polygon(material, pts, (cx, cy + (1e-3 if down else -1e-3), cz))


def _clip(poly, inside):
    """Keep the part of a convex polygon where inside(point) >= 0."""
    out = []
    n = len(poly)
    for k in range(n):
        p, q = poly[k], poly[(k + 1) % n]
        fp, fq = inside(p), inside(q)
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            out.append(tuple(a + (b - a) * t for a, b in zip(p, q)))
    # Drop repeated points left by touching edges.
    clean = []
    for p in out:
        if not clean or max(abs(a - b) for a, b in zip(p, clean[-1])) > 1e-9:
            clean.append(p)
    if len(clean) > 1 and max(abs(a - b) for a, b in zip(clean[0], clean[-1])) <= 1e-9:
        clean.pop()
    return clean


def _greedy(mask):
    """Cover a {(a, b): material} mask with maximal same-material rectangles."""
    left = dict(mask)
    for key in sorted(mask):
        if key not in left:
            continue
        material = left[key]
        a0, b0 = key
        a1 = a0 + 1
        while left.get((a1, b0)) == material:
            a1 += 1
        b1 = b0 + 1
        while all(left.get((a, b1)) == material for a in range(a0, a1)):
            b1 += 1
        for a in range(a0, a1):
            for b in range(b0, b1):
                del left[(a, b)]
        yield material, (a0, b0, a1, b1)
