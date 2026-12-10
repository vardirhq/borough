"""Voxels as a modelling medium: buildings made from volumes, not cubes.

A `Volume` is a fine grid of cells (`resolution` cells per world unit, one
world unit being one Borough cell). A building is a short program of
operations on it:

    add(material, box)        fill a box of cells
    cut(box)                  empty a box: recesses, openings, arcades
    paint(material, box)      recolour cells that already exist
    roof(...)                 a sloped roof over a footprint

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
FULL = None
ZERO = (0.0, 0.0, 0.0, 0.0)
EPS = 1e-6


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

    def add(self, material, box):
        self.ops.append({"op": "add", "material": material, "box": list(box)})
        for key in self._range(box):
            self.cells[key] = (material, FULL, material)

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

        style: gable-x (ridge along x), gable-z, hip, shed (rising to +Z,
        towards the back), or flat (a one-cell slab). `pitch` is rise over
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
            d = {"gable-x": dz, "gable-z": dx, "hip": min(dx, dz), "shed": pz - z0}.get(style, 0)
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
        if old[1] is FULL:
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
            self.add(op["material"], tuple(op["box"]))
        elif kind == "cut":
            self.cut(tuple(op["box"]))
        elif kind == "paint":
            self.paint(op["material"], tuple(op["box"]))
        elif kind == "roof":
            self.roof(op["material"], tuple(op["footprint"]), op["base"],
                      style=op.get("style", "gable-x"), pitch=op.get("pitch", 1.0),
                      fill=op.get("fill"), ridge=op.get("ridge"),
                      overhang=op.get("overhang", 0), eave=op.get("eave", 1.0))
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
        layers = {}
        for (x, y, z), (material, shape, _) in self.cells.items():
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
                        # A shaped cell standing on us covers our top.
                        if axis == 1 and side == 1 and neighbour[1][0] == ZERO:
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
        runs = {}
        for key, cell in self.cells.items():
            if cell[1] is not FULL:
                self._shaped(mesh, world, *key, *cell, runs,
                             draw_top=(key, False) not in done,
                             draw_bottom=(key, True) not in done)
        self._merge_sides(mesh, world, runs)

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
            if cell[1] is not FULL:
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
                    if c is None or c[1] is FULL or c[0] != material or \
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

    def _shaped(self, mesh, world, x, y, z, material, shape, side_material, runs, *,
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
        if not flat:
            if draw_bottom:
                plane(bottom, material, True)
        elif (x, y - 1, z) not in self.cells:
            plane(bottom, side_material, True)

        sides = ((0, 1, (0, -1)), (1, 2, (1, 0)), (2, 3, (0, 1)), (3, 0, (-1, 0)))
        match = {0: (3, 2), 1: (0, 3), 2: (1, 0), 3: (2, 1)}
        for i, j, (dx, dz) in sides:
            bi, ti, bj, tj = bottom[i], top[i], bottom[j], top[j]
            neighbour = self.cells.get((x + dx, y, z + dz))
            if neighbour is not None:
                if neighbour[1] is FULL:
                    continue
                nb, nt = neighbour[1][:2]
                k, l = match[i]
                if (min(nt[k], 1) >= min(ti, 1) - EPS and min(nt[l], 1) >= min(tj, 1) - EPS
                        and max(nb[k], 0) <= max(bi, 0) + EPS and max(nb[l], 0) <= max(bj, 0) + EPS):
                    continue
            # Collect the face by its plane, height band and the lines that
            # cut it, so runs of identical faces along an eave merge. u runs
            # along the world axis the edge follows, upward.
            (ax, az), (bx, bz) = c[i], c[j]
            along = 0 if dz else 2                # the edge runs along x, or z
            u0 = min(ax, bx) if along == 0 else min(az, bz)
            lo, hi = (i, j) if (ax, az) < (bx, bz) else (j, i)
            lines = []
            for h in (top, bottom):
                slope = h[hi] - h[lo]
                lines += [round(slope, 6), round(h[lo] - slope * u0, 6)]
            layer = z + max(dz, 0) if dz else x + max(dx, 0)
            plane = (along, layer, dx + dz, y, side_material, *lines)
            runs.setdefault(plane, set()).add(u0)

    def _merge_sides(self, mesh, world, runs):
        for (along, layer, out, y, material, st, it, sb, ib), starts in runs.items():
            for ua, ub in _spans(starts):
                # The face, u along the edge and h up, under the top line and
                # over the bottom line.
                poly = [(ua, 0.0), (ub, 0.0), (ub, 1.0), (ua, 1.0)]
                poly = _clip(poly, lambda p: it + st * p[0] - p[1])
                poly = _clip(poly, lambda p: p[1] - (ib + sb * p[0]))
                if len(poly) < 3:
                    continue
                if along == 0:
                    pts = [world((u, y + h, layer)) for u, h in poly]
                    inner = world(((ua + ub) / 2, y + 0.5, layer - out * 0.5))
                else:
                    pts = [world((layer, y + h, u)) for u, h in poly]
                    inner = world((layer - out * 0.5, y + 0.5, (ua + ub) / 2))
                mesh.polygon(material, pts, inner)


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
