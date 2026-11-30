#!/usr/bin/env python3
"""Generate isolated rush-hour benchmark projects with Borough's real models."""

import argparse
import json
from pathlib import Path
from shutil import copyfile
import math

import scene


CASES = (
    ("overview", 0),
    ("overview", 250),
    ("overview", 1000),
    ("overview", 2500),
    ("street", 0),
    ("street", 2500),
)

WALKERS = ("walker-left", "walker-right")
CARS = ("car-red", "car-blue", "car-yellow")


def place_crowd(document, count):
    roads = [e["transform_3d"]["position"] for e in document["entities"] if e["id"].startswith("r")]
    walking = count * 4 // 5
    for kind, total, variants in (("walker", walking, WALKERS), ("car", count - walking, CARS)):
        for index in range(total):
            slot, tile = divmod(index, len(roads))
            x, _, z = roads[tile * 17 % len(roads)]
            side = -1 if slot % 2 == 0 else 1
            variant = variants[index % len(variants)]
            if kind == "walker":
                x += -0.44 + (slot // 2) * 0.1
                z += side * 0.37
                folder = "street"
                height = 0.02
            else:
                x += -0.32 + (slot // 2) * 0.32
                z += side * 0.13
                folder = "ui"
                height = 0.033
            entity = scene.model(f"{kind}-{index}", f"models/{folder}/{variant}.glb", (x, height, z))
            entity["transform_3d"]["rotation"] = scene.yaw_pitch(side * math.pi / 2, 0)
            document["entities"].append(entity)


def write_project(destination, catalogue, view, count):
    document = scene.stress_scene(catalogue)
    document["metadata"]["name"] = f"Rush hour: {view}, {count} actors"
    if view == "street":
        for index, entity in enumerate(document["entities"]):
            if entity["id"] == "camera":
                document["entities"][index] = scene.camera(distance=9, script=False, target=(0.5, 0.5))
                break
    place_crowd(document, count)
    assets = destination / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    scene.write(assets / "rush-hour.scene", document)
    (destination / "sindri.toml").write_text(
        'format_version = 1\n\n[project]\nname = "Borough rush hour"\nmain_scene = "assets/rush-hour.scene"\n'
    )
    model_paths = {
        e["components"]["sindri.model"]["asset"] for e in document["entities"]
        if "sindri.model" in e["components"]
    }
    for asset in sorted(model_paths):
        dst = assets / asset
        dst.parent.mkdir(parents=True, exist_ok=True)
        copyfile(scene.ASSETS / asset, dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    catalogue = json.loads((scene.ASSETS / "catalogue.json").read_text())
    for view, count in CASES:
        write_project(args.output / f"{view}-{count}", catalogue, view, count)


if __name__ == "__main__":
    main()
