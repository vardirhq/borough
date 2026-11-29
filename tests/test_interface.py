"""The interface's contract: every picture it names exists, and every icon is
drawn at its size. Bytes are not compared, because PNG encoding differs
between Pillow versions; run `python3 tools/icons.py` after changing an icon."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import icons  # noqa: E402
import ui  # noqa: E402

ASSETS = ROOT / "assets"


class Interface(unittest.TestCase):
    def test_every_icon_is_committed_at_its_size(self):
        from PIL import Image
        for name in icons.ICONS:
            path = ASSETS / "textures" / "icons" / f"{name}.png"
            self.assertTrue(path.exists(), f"{path} missing: run python3 tools/icons.py")
            with Image.open(path) as image:
                self.assertEqual(image.size, (icons.SIZE, icons.SIZE), name)
                self.assertEqual(image.mode, "RGBA", name)

    def test_every_picture_the_hud_names_exists(self):
        for entity in ui.hud():
            picture = entity["components"].get("sindri.ui.image")
            if picture:
                self.assertTrue((ASSETS / picture["texture"]).exists(), picture["texture"])

    def test_ids_are_unique_and_parents_exist(self):
        entities = ui.hud()
        ids = [e["id"] for e in entities]
        self.assertEqual(len(ids), len(set(ids)))
        for entity in entities:
            if "parent" in entity:
                self.assertIn(entity["parent"], ids, entity["id"])

    def test_the_root_declares_no_anchor(self):
        """A card anchors to its own screen edge only if no ancestor declares one."""
        root = ui.hud()[0]
        for kind in ("sindri.ui.shape", "sindri.ui.text", "sindri.ui.image"):
            self.assertNotIn(kind, root["components"])

    def test_every_class_the_scene_uses_is_styled(self):
        sheet = (ASSETS / "ui" / "borough.weave").read_text()
        styled = set(re.findall(r"\.([a-z][a-z0-9-]*)", sheet))
        for entity in ui.hud():
            for name in entity["components"]["weave.style"]["classes"]:
                self.assertIn(name, styled, f"{entity['id']} uses .{name}, which no rule styles")


if __name__ == "__main__":
    unittest.main()
