"""Check the resolved HUD boxes at desktop and phone viewport sizes."""

import json
from pathlib import Path
import subprocess
import sys


PROJECT = Path(__file__).resolve().parents[1]
TOLERANCE = 1.5  # Allow for pixel snapping at the edges of a box.


def boxes(sindri, size, steps, *ids, scene="classic.scene"):
    command = [sindri, "play", "run", str(PROJECT), "--scene", scene, "--size", size,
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


def check_status(sindri, size):
    status_ids = ("stat-money", "stat-pop", "stat-clock", "speed", "civic", "settings-open")
    large = ("wait:0.2 set:money=1543753 set:population=2264 set:year=81 "
             "set:second_of_day=86340")
    viewport_width = int(size.split("x")[0])
    for speed in (0, 120):
        status = boxes(sindri, size, f"{large} set:speed={speed} wait:0.1", "topbar", *status_ids)
        # A desk has room for the full strip (two-line stats, every speed); a
        # phone keeps one line a stat and the speed in use.
        widest = 720 if viewport_width > 760 else min(380, viewport_width - 8)
        assert status["topbar"]["height"] <= 52, f"{size}: the status strip takes a second row"
        assert status["topbar"]["width"] <= widest, f"{size}: the status strip is too wide"
        for name in status_ids:
            assert contains(status["topbar"], status[name]), f"{size}: {name} spills out of the status strip"
        for left, right in zip(status_ids, status_ids[1:]):
            assert status[left]["x"] + status[left]["width"] <= status[right]["x"] + TOLERANCE, (
                f"{size}: {left} overlaps {right}"
            )


def check_regions(sindri, size):
    screens = (
        ("menu.scene", "wait:0.2", "launcher-card", "launcher-continue", "launcher-original"),
        ("borough.scene", "wait:2 key:Escape wait:0.2", "regions-card", "regions-close", "regions-home"),
    )
    width, height = map(int, size.split("x"))
    viewport = {"x": 0, "y": 0, "width": width, "height": height}
    for scene, steps, card, *controls in screens:
        layout = boxes(sindri, size, steps, card, *controls, scene=scene)
        assert contains(viewport, layout[card]), f"{size}: {card} spills out of the viewport"
        for name in controls:
            assert contains(layout[card], layout[name]), f"{size}: {name} spills out of {card}"


def check_inspector(sindri, size):
    paused = "wait:0.2 key:P"
    home = (paused + " key:Digit1 key:Digit3 key:Enter set:overlay=7"
            " key:Digit1 key:Enter wait:0.1 expect:insp_kind=2")
    plant = (paused + " key:Digit1 key:Digit4 key:Enter"
             " key:Digit1 key:Enter wait:0.1 expect:insp_kind=6")
    width, height = map(int, size.split("x"))
    viewport = {"x": 0, "y": 0, "width": width, "height": height}
    title = ("insp-title", "insp-close", "insp-detail", "insp-status")
    for steps, rows in (
        (home, ("insp-utilities", "insp-water", "insp-water-value", "insp-school",
                "insp-school-value", "insp-walking-value", "insp-response-value")),
        (plant, ("insp-capacity", "insp-load", "insp-load-meter")),
    ):
        layout = boxes(sindri, size, steps, "inspector", *title, *rows)
        if steps == home:
            home_layout = layout
        assert contains(viewport, layout["inspector"]), f"{size}: inspector spills outside the viewport"
        for name in (*title, *rows):
            assert contains(layout["inspector"], layout[name]), f"{size}: {name} spills outside the inspector"

    for key in ("water", "school"):
        assert contains(home_layout[f"insp-{key}"], home_layout[f"insp-{key}-value"]), (
            f"{size}: {key} status spills outside its tile"
        )

    if width <= 760 and height > 460:
        layout = boxes(sindri, size, home, "inspector", "undo")
        assert layout["undo"]["y"] + layout["undo"]["height"] <= layout["inspector"]["y"] + TOLERANCE, (
            f"{size}: Undo overlaps the property inspector"
        )


def check(sindri, size):
    check_status(sindri, size)
    check_regions(sindri, size)
    check_inspector(sindri, size)
    built = "wait:0.2 key:P key:Digit2 key:Enter"
    map_options = ("map-off", "map-road", "map-pollution", "map-growth", "map-traffic", "map-rush")
    menu = boxes(sindri, size, built + " click:menu-map wait:0.1", "map-panel", *map_options, "undo")
    panel = menu["map-panel"]
    for name in map_options:
        assert contains(panel, menu[name]), f"{size}: {name} spills outside the Map menu"
    assert abs(menu["map-off"]["width"] - menu["map-road"]["width"]) <= TOLERANCE, (
        f"{size}: selecting a Map button changes its width"
    )
    undo = menu["undo"]
    separated = (
        undo["y"] + undo["height"] <= panel["y"] + TOLERANCE
        or panel["y"] + panel["height"] <= undo["y"] + TOLERANCE
        or panel["x"] + panel["width"] <= undo["x"] + TOLERANCE
    )
    assert separated, f"{size}: Undo overlaps the Map menu"

    planning_controls = ("planning-close", "planning-rules-open",
                         "planning-inbox", "planning-districts", "planning-decisions", "planning-empty")
    rules_controls = ("planning-priority", "planning-policy", "planning-works")
    nav = ("browse-build", "menu-plan", "menu-map")
    dock = boxes(sindri, size, "wait:0.2 expect:tool=0", "dock", *nav)
    for button in nav:
        assert contains(dock["dock"], dock[button]), f"{size}: {button} spills out of the dock"
        assert min(dock[button]["width"], dock[button]["height"]) >= 44, f"{size}: {button} tap target is too small"
    for left, right in zip(nav, nav[1:]):
        assert dock[left]["x"] + dock[left]["width"] <= dock[right]["x"] + TOLERANCE, f"{size}: dock overlaps"
    planning_steps = "wait:0.2 click:menu-map expect:map_menu=1 click:menu-plan expect:planning_panel=1 expect:map_menu=0"
    office = boxes(sindri, size, planning_steps, "planning-panel", *planning_controls)
    width, height = map(int, size.split("x"))
    viewport = {"x": 0, "y": 0, "width": width, "height": height}
    assert contains(viewport, office["planning-panel"]), f"{size}: planning office spills outside the viewport"
    for name in planning_controls:
        assert contains(office["planning-panel"], office[name]), f"{size}: {name} spills outside the planning office"
    rules = boxes(sindri, size, planning_steps + " click:planning-rules-open expect:planning_rules=1",
                  "planning-panel", *rules_controls)
    for name in rules_controls:
        assert contains(rules["planning-panel"], rules[name]), f"{size}: {name} spills outside the standing rules"
    governed = ("wait:0.2 click:settings-open click:planning-mode expect:planning_mode=1 click:settings-close"
                " click:menu-plan expect:planning_panel=1")
    # A long-running town at a sitting: the longest header, with every button in reach.
    sitting = governed + " set:meeting_count=123 set:meeting_day=1 click:planning-meet wait:0.1"
    head = ("planning-minutes", "planning-meet", "planning-rules-open", "planning-close")
    governing = boxes(sindri, size, sitting, "planning-panel", "planning-head", *head)
    assert contains(viewport, governing["planning-panel"]), f"{size}: the council spills outside the viewport"
    for name in ("planning-rules-open", "planning-close"):
        assert contains(governing["planning-head"], governing[name]), f"{size}: {name} spills out of the council's header"
    for name in head:
        assert contains(governing["planning-panel"], governing[name]), f"{size}: {name} spills outside the planning office"

    settings_controls = ("settings-close", "planning-mode", "settings-hour", "planning-pause",
                         "pedestrians-toggle", "seasons-toggle", "settings-home")
    settings = boxes(sindri, size, "wait:0.2 click:settings-open expect:settings_panel=1", "settings", *settings_controls)
    assert contains(viewport, settings["settings"]), f"{size}: Settings spills outside the viewport"
    for name in settings_controls:
        assert contains(settings["settings"], settings[name]), f"{size}: {name} spills outside Settings"

    report_header = ("report-title", "report-close")
    report = boxes(sindri, size, built + " key:R wait:0.1", "report", "report-summary", "report-foot", *report_header)
    for name in (*report_header, "report-summary", "report-foot"):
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
    check_status(sys.argv[1], "320x720")
    check_inspector(sys.argv[1], "320x720")
    for viewport in ("1280x720", "390x844", "844x390", "360x740"):
        check(sys.argv[1], viewport)
        print(f"HUD fits at {viewport}")
