"""Check the resolved HUD boxes at desktop and phone viewport sizes."""

import json
from pathlib import Path
import subprocess
import sys


PROJECT = Path(__file__).resolve().parents[1]
TOLERANCE = 1.5  # Allow for pixel snapping at the edges of a box.


def boxes(sindri, size, steps, *ids):
    command = [sindri, "play", "run", str(PROJECT), "--size", size,
               "--steps", steps, "--format", "json"]
    for entity in ids:
        command.extend(("--track", entity))
    report = json.loads(subprocess.check_output(command, text=True))
    result = report["boxes"]
    for entity in ids:
        assert entity in result, f"{size}: {entity} was not laid out"
        assert min(result[entity]["width"], result[entity]["height"]) > 0, (
            f"{size}: {entity} has an empty box"
        )
    return result


def contains(outer, inner):
    return all(
        outer[axis] - TOLERANCE <= inner[axis]
        and inner[axis] + inner[length] <= outer[axis] + outer[length] + TOLERANCE
        for axis, length in (("x", "width"), ("y", "height"))
    )


def check(sindri, size):
    built = "wait:0.2 key:P key:Digit2 key:Enter"
    menu = boxes(sindri, size, built + " click:menu-map wait:0.1",
                 "map-panel", "map-off", "map-road", "map-pollution", "map-growth", "undo")
    panel = menu["map-panel"]
    for name in ("map-off", "map-road", "map-pollution", "map-growth"):
        assert contains(panel, menu[name]), f"{size}: {name} spills outside the Map menu"
    assert abs(menu["map-off"]["width"] - menu["map-road"]["width"]) <= TOLERANCE, (
        f"{size}: selecting a Map button changes its width"
    )
    assert menu["undo"]["y"] + menu["undo"]["height"] <= panel["y"] + TOLERANCE, (
        f"{size}: Undo overlaps the Map menu"
    )

    report_header = ("report-title", "pedestrians-toggle", "seasons-toggle", "report-close")
    report = boxes(sindri, size, built + " key:R wait:0.1", "report", "report-foot", *report_header)
    for name in (*report_header, "report-foot"):
        assert contains(report["report"], report[name]), f"{size}: {name} spills outside the report"
    for left, right in zip(report_header, report_header[1:]):
        assert report[left]["x"] + report[left]["width"] <= report[right]["x"] + TOLERANCE, (
            f"{size}: {left} overlaps {right}"
        )

    if size == "390x844":
        inspected = boxes(sindri, size, built + " key:Digit1 key:Enter wait:0.1", "inspector", "undo")
        assert inspected["undo"]["y"] + inspected["undo"]["height"] <= inspected["inspector"]["y"] + TOLERANCE, (
            f"{size}: Undo overlaps the inspector"
        )

        toast = boxes(sindri, size, built + " wait:0.1", "toast", "toast-good", "toast-text")
        assert contains(toast["toast"], toast["toast-text"]), f"{size}: toast text spills outside its card"
        icon_edge = toast["toast-good"]["x"] + toast["toast-good"]["width"]
        assert icon_edge <= toast["toast-text"]["x"] + TOLERANCE, f"{size}: toast text overlaps its icon"


if __name__ == "__main__":
    for viewport in ("1280x720", "390x844", "844x390"):
        check(sys.argv[1], viewport)
        print(f"HUD fits at {viewport}")
