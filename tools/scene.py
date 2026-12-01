#!/usr/bin/env python3
"""Writes Borough's scenes from the building catalogue.

    python3 tools/scene.py

- `assets/borough.scene`: the game. The City script's exported prefab
  fields are filled from `assets/catalogue.json`, so a new model in the
  generator only needs its field added to `scripts/city.decay`.
- `assets/review.scene`: every model in the catalogue on one board, under a
  fixed camera, for the review picture CI attaches to pull requests.
- `assets/stress.scene`: the whole land built up with the tallest buildings,
  the worst case for draw count, for checking a phone browser keeps up.

Run `python3 tools/buildings.py` first when the catalogue changes.
"""
import json
import math
from pathlib import Path

import ui
from buildings import VARIANTS

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT = "fonts/AlegreyaSans-Bold.ttf"
FONT_TEXT = "fonts/AlegreyaSans-Medium.ttf"

INK = [0.12, 0.16, 0.2, 1.0]
PAPER = [0.98, 0.97, 0.93, 0.92]
EDGE = [0.33, 0.42, 0.5, 1.0]


def transform(position=(0, 0, 0), rotation=(0, 0, 0, 1), scale=(1, 1, 1)):
    return {"position": list(position), "rotation": list(rotation), "scale": list(scale)}


def yaw_pitch(yaw, pitch):
    """The camera script's rotation: turn about Y by yaw, tip down by pitch."""
    a, b = math.sin(yaw / 2), math.cos(yaw / 2)
    c, d = math.sin(-pitch / 2), math.cos(-pitch / 2)
    return [round(v, 7) for v in (b * c, a * d, -a * c, b * d)]


def environment(sky=False):
    components = {}
    if sky:
        components["sindri.script"] = {"source": "scripts/sky.decay", "script": "Sky"}
    return {
        "id": "environment",
        "name": "Environment",
        "components": components | {"sindri.environment": {
            "background": [0.62, 0.8, 0.92, 1.0],
            "ambient_color": [0.86, 0.9, 1.0],
            "ambient_intensity": 0.55,
            "ambient_occlusion": {"enabled": True, "strength": 0.5},
            "shadows": {"enabled": True, "distance": 40.0, "map_size": 2048, "bias": 0.0015},
            "fog": {"enabled": True, "color": [0.62, 0.8, 0.92], "density": 0.0, "distance": 70.0,
                    "start": 40.0, "height": 0.0, "height_falloff": 0.0},
            "post_process": {"exposure": 0.0, "contrast": 1.05, "saturation": 1.08,
                             "tone_mapping": "aces", "vignette": 0.12},
            "bloom": {"enabled": True, "threshold": 0.6, "knee": 0.2, "intensity": 0.15, "passes": 3},
        }},
    }


def sun(sky=False):
    return {
        "id": "sun",
        "name": "Sun",
        "transform_3d": transform((0, 20, 0), yaw_pitch(math.radians(-30), math.radians(52))),
        "components": {"sindri.light": {"kind": "directional", "color": [1.0, 0.95, 0.86],
                                         "intensity": 2.2}} | (
            {"sindri.script": {"source": "scripts/sky.decay", "script": "Sun"}} if sky else {}),
    }


def camera(distance=26.0, script=True, target=(0.0, 0.0), yaw=45, pitch=55, far=120.0):
    yaw, pitch = math.radians(yaw), math.radians(pitch)
    level = math.cos(pitch) * distance
    position = (target[0] + math.sin(yaw) * level, math.sin(pitch) * distance,
                target[1] + math.cos(yaw) * level)
    components = {"sindri.camera": {"projection": "perspective", "vertical_fov_degrees": 32.0,
                                    "near": 0.5, "far": far}}
    if script:
        components["sindri.script"] = {"source": "scripts/camera.decay", "script": "CityCamera",
                                       "properties": {"distance": distance}}
    return {"id": "camera", "name": "Camera",
            "transform_3d": transform([round(v, 5) for v in position], yaw_pitch(yaw, pitch)),
            "components": components}


def model(entity_id, asset, position=(0, 0, 0), name=None):
    return {"id": entity_id, "name": name or entity_id, "transform_3d": transform(position),
            "components": {"sindri.model": {"asset": asset, "layer": 0}}}


def panel(entity_id, name, text, size=0.042, layer=20):
    """A line of status text on a soft panel; the HUD script lays it out."""
    return {
        "id": entity_id, "name": name,
        "transform_3d": transform((0, 0.9, 0), scale=(1.6, 0.07, 1)),
        "components": {
            "sindri.ui.shape": {"kind": "rect", "fill": PAPER, "stroke": EDGE, "stroke_width": 0.01,
                                "corner_radius": 0.3, "anchor": "center", "layer": layer},
            "sindri.ui.text": {"text": text, "font": FONT_TEXT, "font_size": size, "color": INK,
                               "anchor": "center", "layer": layer + 1},
        },
    }


def button(entity_id, name, label, fill):
    return {
        "id": entity_id, "name": name,
        "transform_3d": transform((0, -0.9, 0), scale=(0.3, 0.16, 1)),
        "components": {
            "sindri.ui.shape": {"kind": "rect", "fill": fill, "stroke": EDGE, "stroke_width": 0.012,
                                "corner_radius": 0.25, "anchor": "center", "layer": 30},
            "sindri.ui.button": {"label": label},
            "sindri.ui.text": {"text": label, "font": FONT, "font_size": 0.05, "color": INK,
                               "anchor": "center", "layer": 31},
        },
    }


def field(name):
    return name.replace("-", "_")


def game_scene(catalogue, classic=False):
    props = {field(item["name"]): item["prefab"] for item in catalogue["items"]
             if item["kind"] in ("buildings", "roads", "lots", "ui", "land", "large", "street", "construction", "seasonal")
             and not item["name"].startswith("ground")}
    if classic:
        props["classic"] = True
    entities = [
        environment(sky=True),
        sun(sky=True),
        camera(far=120.0 if classic else 400.0),
        model("ground", "models/land/ground.glb", name="Ground"),
        {"id": "city", "name": "City", "components": {"sindri.script": {
            "source": "scripts/city.decay", "script": "City", "properties": props}}},
    ]
    entities += [model(item["name"], item["model"]) | {"disabled": True}
                 for item in catalogue["items"] if item["name"].startswith("ground-")]
    if not classic:
        for entity in entities:
            if entity["id"] == "ground" or entity["id"].startswith("ground-"):
                entity["transform_3d"]["scale"] = [2, 1, 2]
    entities += ui.hud()
    return scene("Original Borough" if classic else "Borough", entities)


def menu_scene():
    """A quiet town and lakeshore behind the title controls."""
    entities = [environment(), sun(), camera(distance=23.0, script=False, target=(0, 0.2)),
                model("ground", "models/land/ground.glb")]
    for x in range(-2, 10):
        entities.append(model(f"street-{x + 2}", "models/roads/road-10.glb", (x + 0.5, 0, -1.5)))
    for i, (x, z, asset) in enumerate((
            (3.5, -2.5, "buildings/homes-1-3"), (4.5, -2.5, "buildings/shops-1-3"),
            (5.5, -2.5, "buildings/homes-2-3"), (6.5, -2.5, "buildings/homes-1-4"),
            (3.5, -0.5, "buildings/park"), (5.5, -0.5, "buildings/homes-2-4"),
            (7.5, -0.5, "buildings/school-alt"), (-5.5, -4.5, "land/ridge-2"),
            (-6.5, -3.5, "land/ridge-1"), (-7.5, -3.5, "land/ridge-2"),
            (5.5, -4.5, "land/woods-1"), (6.5, -4.5, "land/woods-2"),
            (-4.5, 4.5, "land/woods-1"), (-5.5, 5.5, "land/woods-2"),
            (-7.5, 3.5, "land/woods-1"), (7.5, 2.5, "land/woods-2"))):
        entities.append(model(f"scenery-{i}", f"models/{asset}.glb", (x, 0, z)))
    pond = {(x, z) for x in range(-8, -2) for z in range(-1, 4)
            if (x + 5.5) ** 2 / 8 + (z - 1) ** 2 / 5 < 1}
    for x, z in sorted(pond):
        mask = sum(bit for dx, dz, bit in ((0, -1, 1), (1, 0, 2), (0, 1, 4), (-1, 0, 8))
                   if (x + dx, z + dz) in pond)
        entities.append(model(f"pond-{x + 8}-{z + 1}", f"models/land/water-{mask}.glb", (x + 0.5, 0, z + 0.5)))
    return scene("Borough Menu", entities + ui.launcher())


def review_scene(catalogue):
    """Model families arranged to compare the silhouettes across variants."""
    entities = [environment(), sun(), camera(distance=35.0, script=False, target=(0, -0.5))]
    rows = {"homes": 0, "shops": 1, "works": 2}
    names = [item["name"] for item in catalogue["items"]]
    services = [i["name"] for i in catalogue["items"] if i["kind"] == "buildings"
                and i["name"].split("-")[0] not in rows]
    cars = [name for name in names if name.startswith("car-")]
    roads = 0
    for item in catalogue["items"]:
        name, kind = item["name"], item["kind"]
        if kind == "large":
            zone, shape, *finish = name.split("-")
            x = ((rows[zone] * 2 + bool(finish)) - 2.5) * 2.05 if zone in rows else 7.0
            z = -6.0 if shape == "wide" else -8.15
        elif name in services:
            index = services.index(name)
            x, z = (index % 10 - 4.5) * 1.10, -3.25 - index // 10 * 1.20
        elif kind == "buildings":
            zone, density, variant = name.split("-")
            slot = (int(density) - 1) * VARIANTS + int(variant) - 1
            x = (slot - (3 * VARIANTS - 1) / 2) * 1.05
            z = rows[zone] * 1.33 - 1.85
        elif kind == "roads":
            x, z = roads % 8 - 3.5, 3.55 + roads // 8
            roads += 1
        elif kind == "construction":
            x, z = 4.80, (3.55 if name == "site-foundation" else 4.55)
        elif name in ("street-lamp", "street-seat"):
            x, z = -4.80, (3.55 if name == "street-lamp" else 4.55)
        elif name.startswith("walker-"):
            _, pose, *style = name.split("-")
            index = int(style[0]) - 1 if style else 0
            x, z = (-3.1 + index * 0.56), (5.70 if pose == "left" else 6.04)
        elif name in cars:
            x, z = 0.55 + cars.index(name) * 0.55, 5.87
        elif kind == "lots":
            x, z = -6.9, ["lot-homes", "lot-shops", "lot-works"].index(name) * 1.33 - 1.85
        else:
            continue
        entities.append(model(name, item["model"], (x, 0, z)))
    return scene("Building review", entities)


def stress_scene(catalogue):
    """The whole land at its densest: every cell road or a tall building."""
    size = catalogue["ground_size"]
    tall = [i for i in catalogue["items"] if i["kind"] == "buildings" and i["name"].count("-") == 2
            and i["name"].split("-")[1] == "3"]
    entities = [environment(), sun(), camera(distance=34.0, script=False),
                model("ground", "models/land/ground.glb")]
    for z in range(size):
        for x in range(size):
            position = (x - size / 2 + 0.5, 0, z - size / 2 + 0.5)
            if z % 3 == 0:
                entities.append(model(f"r{x}-{z}", "models/roads/road-10.glb", position))
            else:
                item = tall[(x * 7 + z * 3) % len(tall)]
                entities.append(model(f"b{x}-{z}", item["model"], position))
    return scene("Stress", entities)


def scene(name, entities):
    return {"format_version": 10, "metadata": {"name": name}, "entities": entities}


def write(path, document):
    path.write_text(json.dumps(document, indent=2) + "\n")


def main():
    catalogue = json.loads((ASSETS / "catalogue.json").read_text())
    write(ASSETS / "menu.scene", menu_scene())
    write(ASSETS / "borough.scene", game_scene(catalogue))
    write(ASSETS / "classic.scene", game_scene(catalogue, classic=True))
    write(ASSETS / "review.scene", review_scene(catalogue))
    write(ASSETS / "stress.scene", stress_scene(catalogue))
    print("wrote borough.scene, review.scene, stress.scene")


if __name__ == "__main__":
    main()
