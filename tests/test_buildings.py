"""The building generator's contract: reproducible, valid GLBs that fit their cells."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import buildings  # noqa: E402


class Generated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.entries = {e["name"]: e for e in buildings.build(cls.out)}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_zone_density_and_variant_exists(self):
        for zone in buildings.ZONES:
            for density in buildings.DENSITIES:
                for variant in range(1, buildings.VARIANTS + 1):
                    self.assertIn(f"{zone}-{density}-{variant}", self.entries)

    def test_architecture_varies_within_each_zone_and_density(self):
        for zone in buildings.ZONES:
            for density in buildings.DENSITIES:
                entries = [self.entries[f"{zone}-{density}-{variant}"]
                           for variant in range(1, buildings.VARIANTS + 1)]
                shapes = {(tuple(e["min"]), tuple(e["max"]), e["triangles"]) for e in entries}
                self.assertGreater(len(shapes), 2, (zone, density))

    def test_multi_tile_models_fit_their_footprints(self):
        for zone in buildings.ZONES:
            for shape, width, depth in (("wide", 2, 1), ("square", 2, 2)):
                for finish in ("", "-alt"):
                    name = f"{zone}-{shape}{finish}"
                    entry = self.entries[name]
                    self.assertEqual(entry["kind"], "large")
                    low, high = entry["min"], entry["max"]
                    self.assertGreaterEqual(low[1], 0.0, name)
                    self.assertLessEqual(max(-low[0], high[0]), width / 2 - 0.04, name)
                    self.assertLessEqual(max(-low[2], high[2]), depth / 2 - 0.04, name)
                    self.assertGreater(high[0] - low[0], 0.9, name)

    def test_street_furniture_stays_on_the_sidewalk(self):
        for name in ("street-lamp", "street-seat"):
            low, high = self.entries[name]["min"], self.entries[name]["max"]
            self.assertGreaterEqual(low[1], 0.0, name)
            # The model sits 0.39 tiles from the road center. Its entire
            # depth must fit between the 0.28 carriageway and the tile edge.
            self.assertGreater(0.39 + low[2], buildings.ROAD / 2, name)
            self.assertLess(0.39 + high[2], 0.5, name)

    def test_seasonal_models_keep_the_same_bounds_and_triangle_count(self):
        for season in buildings.SEASON_COLORS:
            for original in ("ground", "park", "tree", "woods-1", "woods-2"):
                variant = f"{original}-{season}"
                for field in ("min", "max", "triangles"):
                    self.assertEqual(self.entries[original][field], self.entries[variant][field], variant)

    def test_sixteen_road_masks(self):
        self.assertEqual(sorted(n for n in self.entries if n.startswith("road-")),
                         sorted(f"road-{m}" for m in range(16)))

    def test_models_are_well_formed_glb(self):
        for entry in self.entries.values():
            data = (self.out / entry["model"]).read_bytes()
            magic, version, length = struct.unpack_from("<4sII", data)
            self.assertEqual((magic, version, length), (b"glTF", 2, len(data)), entry["name"])

    def test_buildings_fit_inside_their_cell(self):
        for entry in self.entries.values():
            if entry["kind"] != "buildings":
                continue
            low, high = entry["min"], entry["max"]
            self.assertGreaterEqual(low[1], 0.0, entry["name"])
            for axis in (0, 2):
                self.assertLessEqual(max(-low[axis], high[axis]), 0.46, entry["name"])

    def test_density_grows_taller(self):
        for zone in buildings.ZONES:
            tallest = [max(self.entries[f"{zone}-{d}-{v}"]["max"][1]
                           for v in range(1, buildings.VARIANTS + 1)) for d in buildings.DENSITIES]
            self.assertEqual(tallest, sorted(tallest), zone)

    def test_prefabs_point_at_their_models(self):
        for entry in self.entries.values():
            prefab = json.loads((self.out / entry["prefab"]).read_text())
            self.assertEqual(prefab["entities"][0]["components"]["sindri.model"]["asset"], entry["model"])

    def test_same_seed_same_bytes(self):
        with tempfile.TemporaryDirectory() as again:
            buildings.build(Path(again))
            for entry in self.entries.values():
                self.assertEqual((self.out / entry["model"]).read_bytes(),
                                 (Path(again) / entry["model"]).read_bytes(), entry["name"])

    def test_committed_assets_are_current(self):
        """Run `python3 tools/buildings.py` after changing the generator."""
        for entry in self.entries.values():
            for key in ("model", "prefab"):
                committed = buildings.ASSETS / entry[key]
                self.assertTrue(committed.exists(), f"{committed} missing")
                self.assertEqual(committed.read_bytes(), (self.out / entry[key]).read_bytes(),
                                 f"{entry[key]} is stale")


if __name__ == "__main__":
    unittest.main()
