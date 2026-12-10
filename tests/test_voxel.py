"""The voxel kernel's meshes are closed and face outwards (so they enclose a
positive volume), and bevels hold exactly the volume they describe."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from glb import Mesh  # noqa: E402
from voxel import Volume  # noqa: E402
import voxel_buildings  # noqa: E402


def measure(volume):
    """(enclosed volume, length of open edges), in voxels.

    Every edge of a closed surface is matched by edges running the other way
    along the same line, even where faces meet in T-junctions; what is left
    over borders a hole."""
    mesh = Mesh()
    r = volume.r
    volume.mesh_into(mesh)
    enclosed, lines = 0.0, {}
    for positions, _, indices in mesh.groups.values():
        for t in range(0, len(indices), 3):
            tri = [[v * r for v in positions[i]] for i in indices[t:t + 3]]
            a, b, c = tri
            n = cross([b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)])
            enclosed += sum(a[k] * n[k] for k in range(3)) / 6
            for p, q in ((a, b), (b, c), (c, a)):
                d = [q[k] - p[k] for k in range(3)]
                length = math.sqrt(sum(x * x for x in d))
                d = [x / length for x in d]
                lead = next(x for x in d if abs(x) > 1e-9)
                sign = 1 if lead > 0 else -1
                d = [x * sign for x in d]
                tp, tq = (sum(p[k] * d[k] for k in range(3)), sum(q[k] * d[k] for k in range(3)))
                foot = tuple(round(p[k] - tp * d[k], 3) + 0.0 for k in range(3))
                key = (tuple(round(x, 4) + 0.0 for x in d), foot)
                lines.setdefault(key, []).append((min(tp, tq), max(tp, tq), sign))
    open_length = 0.0
    for spans in lines.values():
        cuts = sorted({round(t, 5) for s in spans for t in s[:2]})
        for t0, t1 in zip(cuts, cuts[1:]):
            mid = (t0 + t1) / 2
            if sum(s[2] for s in spans if s[0] < mid < s[1]):
                open_length += t1 - t0
    return enclosed, open_length


def cross(u, w):
    return (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])


class Closed(unittest.TestCase):
    def assertClosed(self, volume, expected=None):
        enclosed, holes = measure(volume)
        self.assertGreater(enclosed, 0)
        self.assertLess(holes, 1e-3, "open edges")
        if expected is not None:
            self.assertAlmostEqual(enclosed, expected, places=4)

    def test_bevelled_box(self):
        for bevel in (1, 2, 3):
            v = Volume()
            v.add("wall-brick", (-6, 0, -4, 6, 9, 5), bevel=bevel)
            self.assertClosed(v, 12 * 9 * 9 - 4 * bevel * bevel / 2 * 9)

    def test_bevel_under_a_band(self):
        v = Volume()
        v.add("wall-brick", (0, 0, 0, 8, 6, 8), bevel=2)
        v.add("concrete", (-1, 6, -1, 9, 7, 9), bevel=3)
        v.add("wall-brick", (0, 7, 0, 8, 10, 8))
        self.assertClosed(v, 8 * 8 * 6 - 4 * 2 * 6 + 10 * 10 - 4 * 4.5 + 8 * 8 * 3)

    def test_dormers(self):
        for face, span, front in (("N", (-2, 3), -2), ("S", (-2, 3), 11), ("W", (0, 5), -6),
                                  ("E", (0, 5), 9)):
            for style in ("gable", "shed"):
                v = Volume()
                v.add("wall-cream", (-8, 0, -4, 11, 8, 13))
                axis = "x" if face in "NS" else "z"
                v.roof("roof-slate", (-8, -4, 11, 13), 8, style=f"gable-{axis}", pitch=1.1,
                       fill="wall-cream", overhang=1)
                v.dormer("wall-cream", "roof-slate", face, span, front, 15, style=style,
                         pitch=0.9 if style == "gable" else 0.3)
                with self.subTest(face=face, style=style):
                    self.assertEqual(v.ops[-1]["op"], "dormer")
                    self.assertIn("glass", {c[0] for c in v.cells.values()})
                    self.assertClosed(v)
                    again = Volume.from_recipe(v.recipe())
                    self.assertEqual(again.cells, v.cells)

    def test_homes(self):
        for density, make in voxel_buildings.BUILDERS.items():
            for variant in range(1, 5):
                b = voxel_buildings.Building(f"homes-{density}-{variant}")
                make(b, variant)
                with self.subTest(home=f"{density}-{variant}"):
                    self.assertClosed(b.v)


if __name__ == "__main__":
    unittest.main()
