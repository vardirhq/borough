#!/usr/bin/env python3
"""Writes the long keyboard-driven play runs, which are tedious by hand.

    python3 tests/play/make_steps.py

The cursor starts on cell (12, 12). Keys: 1 Look, 2 Road, 3 Zones, 4
Utilities, 5 Services, 6 Leisure, 7 Clear. A category's key opens its tray
on its first tool and, pressed again, steps to the next open one. Arrows
move the cursor and Enter builds on its cell at once (the keyboard has no
plan to confirm). Every choice starts from Look, so the steps are the same
whatever was in hand before.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Each tool as the keys that reach it from Look, at the level it opens.
TOOLS = {
    "look": ["Digit1"], "road": ["Digit2"], "clear": ["Digit7"],
    "homes": ["Digit3"], "shops": ["Digit3", "Digit3"], "works": ["Digit3", "Digit3", "Digit3"],
    "power": ["Digit4"], "wind": ["Digit4", "Digit4"], "tower": ["Digit4", "Digit4", "Digit4"],
    "clinic": ["Digit5"], "school": ["Digit5", "Digit5"], "police": ["Digit5"] * 3, "fire": ["Digit5"] * 4,
    "park": ["Digit6"],
}


class Run:
    def __init__(self, *comment):
        self.steps = [f"# {line}" for line in comment] + ["wait:0.2"]
        self.x, self.z = 12, 12

    def go(self, x, z):
        while self.z < z: self.steps.append("key:ArrowDown"); self.z += 1
        while self.z > z: self.steps.append("key:ArrowUp"); self.z -= 1
        while self.x < x: self.steps.append("key:ArrowRight"); self.x += 1
        while self.x > x: self.steps.append("key:ArrowLeft"); self.x -= 1

    def pick(self, tool):
        self.steps.append("key:Digit1")
        self.steps += [f"key:{k}" for k in TOOLS[tool]]

    def row(self, tool, x0, x1, z):
        self.pick(tool)
        self.go(x0, z)
        for x in range(x0, x1 + 1):
            self.steps.append("key:Enter")
            if x < x1:
                self.go(x + 1, z)
        return self

    def look(self, x, z, *expects):
        """Choose Look, move to a cell and ask what is there."""
        self.pick("look")
        self.go(x, z)
        self.steps.append("key:Enter")
        self.steps += expects
        return self

    def then(self, *steps):
        self.steps += steps
        return self

    def write(self, name):
        (HERE / f"{name}.steps").write_text("\n".join(self.steps) + "\n")


def high_street(run):
    """Homes and shops on one side of a high street, works at the far end out
    of smoke range, and a plant at each end."""
    return run.row("road", 3, 20, 12).row("clear", 3, 9, 11).row("homes", 3, 9, 11) \
        .row("clear", 3, 6, 13).row("shops", 3, 6, 13).row("clear", 16, 20, 13).row("works", 16, 20, 13) \
        .row("power", 6, 6, 14).row("power", 17, 17, 14)


high_street(Run("A first year: a high street grows into a village. The level-up dialog",
                "holds the borough until it is answered and brings the county's grant;",
                "the year turns with no vote and nothing to lose.")) \
    .then("expect:roads=21", "expect:lots=16", "expect:plants=2", "expect:unpowered=0", "key:F", "wait:12",
          "expect:level=1", "expect:dialog=1", "expect:printed=level", "shot:level-up",
          "click:dialog-button", "expect:dialog=0", "wait:4",
          "set:month=12", "set:day=31", "set:second_of_day=86399", "wait:0.1", "expect:year=2",
          "expect:population>=20", "expect:goals_done>=3") \
    .write("first-year")

Run("Smoke from a coal plant and works puts clouds over homes and costs happiness,",
    "the report says why, and the borough carries on regardless.",
    "Keep houses single-tile so this fixture counts individual cottages.") \
    .then("key:B") \
    .row("road", 6, 14, 12).row("clear", 6, 14, 11).row("homes", 6, 14, 11) \
    .row("clear", 6, 14, 13).row("works", 6, 14, 13).row("clear", 6, 6, 16).row("homes", 6, 6, 16) \
    .then("expect:roadless=1", "expect:unpowered=18") \
    .row("power", 8, 8, 10) \
    .then("expect:unpowered=0", "key:F", "wait:6",
          "# Resume city time to finish the factory before pausing to inspect its chimney.",
          "set:dialog=0", "wait:3", "set:speed=0", "wait:0.6",
          "expect:construction_foundations=0", "expect:construction_scaffolds=0",
          "expect:smoke_emitters>=2", "expect:smoky_homes>=3", "expect:hp_air<0", "expect:hp_target<60",
          "shot:factory-smoke", "click:civic", "expect:report=1", "shot:report",
          "click:report-close", "expect:report=0",
          "key:R", "expect:report=1", "key:R", "expect:report=0",
          "set:money=-900", "set:speed=120",
          "set:month=12", "set:day=31", "set:second_of_day=86399", "wait:0.1",
          "expect:year=2", "expect:money<0", "expect:dialog=0") \
    .write("smoke")

Run("The Look tool explains a place: a lot with no road says so, then one",
    "with a road but no power, then one with both says it is waiting or growing.") \
    .row("homes", 12, 12, 12) \
    .look(12, 12, "expect:inspected=300", "expect:insp_kind=2", "expect:insp_mood=3",
          "expect:roadless=1", "shot:inspect-no-road") \
    .row("road", 12, 12, 13) \
    .then("expect:roadless=0", "expect:unpowered=1") \
    .look(12, 12, "expect:inspected=300", "expect:insp_mood=3") \
    .row("power", 12, 12, 14) \
    .then("expect:unpowered=0") \
    .look(12, 12, "expect:inspected=300", "expect:insp_mood<3", "key:Escape", "expect:inspected=-1") \
    .write("inspect")

Run("Parks make homes happier, and the borough is remembered: reloading",
    "(L) opens the scene again from the save, as starting the game does.") \
    .row("road", 6, 14, 12).row("clear", 6, 14, 11).row("homes", 6, 14, 11) \
    .row("clear", 6, 9, 13).row("shops", 6, 9, 13).row("clear", 12, 14, 13).row("works", 12, 14, 13) \
    .row("power", 10, 10, 14).row("park", 8, 10, 10) \
    .then("expect:parks=3", "key:F", "wait:3", "expect:hp_green>0",
          "expect:roads=12", "expect:lots=16", "set:dialog=0", "key:L", "wait:0.3",
          "expect:restored=1", "expect:roads=12", "expect:parks=3", "expect:plants=1") \
    .write("parks-and-saves")

Run("Life: a new borough has copses and a lake; the lake refuses building,",
    "a road over a copse clears it, and the first businesses send out delivery vans.") \
    .then("expect:water>10", "expect:trees>3", "expect:second_of_day>25920", "expect:second_of_day<25930") \
    .row("road", 3, 3, 20) \
    .then("expect:roads=3", "expect:printed=Borough") \
    .row("road", 6, 18, 12).row("homes", 6, 12, 11).row("shops", 13, 16, 11).row("power", 12, 12, 14) \
    .then("expect:roads=16", "expect:cars=0", "key:F", "wait:3", "expect:buildings>=3",
          "expect:delivery_routes>0", "expect:cars>0", "expect:second_of_day>26200", "shot:life") \
    .write("life")

Run("Growth explains itself: too many homes for the jobs leaves lots waiting,",
    "each with a bubble; zoning works gives them jobs and they fill. Past the",
    "first size, lots want water, and a tower lets them grow on.") \
    .row("road", 4, 19, 12).row("homes", 4, 19, 11).row("power", 11, 11, 14) \
    .then("key:F", "wait:3", "expect:waiting_homes>=6", "shot:waiting") \
    .row("works", 13, 19, 13) \
    .then("wait:6", "expect:waiting_homes<=4", "expect:population>=20", "expect:level>=1",
          "set:dialog=0", "wait:3", "expect:dry>=1", "expect:tallest=1") \
    .row("tower", 11, 11, 10) \
    .then("expect:dry=0", "wait:6", "expect:tallest>=2") \
    .write("growth")

Run("Services: once the borough is a town, clinics, schools, police and fire",
    "stations open; each covers the homes near it and adds to happiness.",
    "Before that, a locked tool says when it opens.") \
    .then("expect:tool=0", "key:Digit5", "expect:tool=0", "expect:menu=0",
          "set:level=3", "set:money=3000") \
    .row("road", 6, 14, 12).row("homes", 6, 14, 11).row("shops", 6, 9, 13).row("power", 16, 16, 12) \
    .row("clinic", 10, 10, 13).row("school", 11, 11, 13).row("police", 12, 12, 13).row("fire", 13, 13, 13) \
    .then("expect:services=4", "key:F", "wait:3", "expect:hp_health>0", "expect:hp_schools>0",
          "expect:hp_safety>0", "shot:services") \
    .write("services")

Run("Goals: the first suggests laying roads, and laying them pays its reward",
    "and moves on to the next; Undo takes a build back and returns its money.") \
    .then("expect:goal=0", "expect:goal_target=8", "expect:goal_now=3") \
    .row("road", 4, 8, 12) \
    .then("expect:goal=1", "expect:money=610", "expect:goal_target=6") \
    .row("road", 4, 4, 13) \
    .then("expect:money=600", "expect:can_undo=1", "key:U", "expect:money=610", "expect:roads=8",
          "expect:can_undo=0") \
    .write("goals")

Run("Busy skyline: a plant at the bottom left keeps its plume even with twelve",
    "chimneys nearer the center. The effect shares its pool across them.") \
    .then("key:P", "set:money=4000") \
    .row("power", 9, 12, 9).row("power", 9, 12, 10).row("power", 9, 12, 11) \
    .row("power", 12, 12, 16) \
    .then("expect:plants=13", "expect:smoke_emitters=13", "shot:edge-plume") \
    .write("smoke-screen-edge")

street = Run("A short high street grows both small shop styles beside a park and plaza.",
             "Switch to Look and zoom in so the frontages and public spaces are visible.")
street.then("key:P", "key:B", "set:level=2") \
    .row("road", 10, 14, 12).row("clear", 10, 13, 13).row("homes", 10, 13, 13) \
    .row("clear", 12, 13, 11).row("shops", 12, 13, 11).row("power", 12, 12, 14) \
    .row("park", 11, 11, 11).then("click:item-plaza")
street.go(14, 11)
street.then("key:Enter", "expect:parks=2", "key:P", "wait:4", "expect:population=16",
            "expect:buildings=6", "expect:jobs=10", "key:Digit1", "hold:E",
            "wait:0.55", "release:E", "shot:high-street").write("timber-high-street")

furniture = Run("Street furniture follows developed frontage, clears a new junction,",
                "and returns when the junction is undone or the town is reloaded.")
furniture.then("key:P").row("road", 10, 15, 12) \
    .then("expect:street_lamps=0", "expect:street_seats=0") \
    .row("park", 12, 13, 11).then("expect:street_lamps=1", "expect:street_seats=1") \
    .row("road", 12, 12, 13).then("expect:street_lamps=0", "expect:street_seats=1", "key:U",
                                 "expect:street_lamps=1", "expect:street_seats=1") \
    .row("clear", 13, 13, 11).then("expect:street_seats=0", "key:U", "expect:street_seats=1",
                                  "key:L", "wait:0.3", "expect:restored=1",
                                  "expect:street_lamps=1", "expect:street_seats=1") \
    .then("key:Digit1", "hold:E", "wait:0.7", "release:E", "shot:street-day", "key:F", "wait:12",
          "expect:daylight<0.1", "shot:street-night").write("street-furniture")


Run("Coal, wind, wells and a lake intake supply different amounts.",
    "Removing local supply causes shortages even when distant generators",
    "or intakes have spare capacity. Undo and reload restore the supply.") \
    .then("key:P", "key:B", "set:level=2", "set:money=4000") \
    .row("road", 8, 15, 12).row("homes", 8, 15, 11) \
    .row("shops", 8, 11, 13).row("works", 12, 15, 13) \
    .row("power", 12, 12, 10).row("power", 21, 21, 3).row("wind", 12, 12, 14) \
    .look(12, 14, "expect:insp_supply=40", "expect:power_capacity=328") \
    .row("tower", 13, 13, 10).look(13, 10, "expect:insp_supply=90", "expect:insp_lake_intake=0") \
    .row("tower", 1, 1, 19).look(1, 19, "expect:insp_supply=180", "expect:insp_lake_intake=1",
                                 "expect:water_capacity=270", "shot:lake-intake") \
    .then("key:Escape", "key:F", "wait:6", "key:P", "expect:power_demand>40",
          "expect:water_demand>0", "expect:power_delivered>40", "expect:water_delivered>0") \
    .row("clear", 12, 12, 10) \
    .then("expect:power_capacity=184", "expect:power_delivered=40", "key:Digit1",
          "click:menu-map", "click:map-power", "expect:overlay_short>0", "shot:power-shortage") \
    .then("key:U", "expect:power_capacity=328", "expect:power_delivered>40",
          "expect:overlay_short=0") \
    .row("clear", 13, 13, 10) \
    .then("expect:water_capacity=180", "expect:water_delivered=0", "key:Digit1",
          "click:menu-map", "click:map-water", "shot:water-no-reach", "key:U",
          "expect:water_capacity=270", "expect:water_delivered>0", "key:L", "wait:0.3",
          "expect:restored=1", "expect:power_capacity=328", "expect:water_capacity=270",
          "expect:power_delivered>40", "expect:water_delivered>0") \
    .write("utility-capacity")


Run("Power and water use the same road corridor, including taps two tiles out.",
    "A remote plant can supply a home outside its smoke footprint. A road cut isolates it.") \
    .then("key:P", "set:level=2", "set:money=4000") \
    .row("road", 3, 19, 12).row("clear", 3, 3, 10).row("power", 3, 3, 10) \
    .row("clear", 3, 3, 14).row("tower", 3, 3, 14) \
    .row("clear", 17, 18, 10).row("homes", 17, 18, 10).row("clear", 18, 18, 11).row("homes", 18, 18, 11) \
    .row("clear", 18, 18, 14).row("homes", 18, 18, 14).row("clear", 19, 19, 9).row("homes", 19, 19, 9) \
    .look(17, 10, "expect:insp_power=1", "expect:insp_water=1", "expect:insp_smoke=0") \
    .look(18, 14, "expect:insp_power=1", "expect:insp_water=1") \
    .look(19, 9, "expect:insp_power=0", "expect:insp_water=0") \
    .look(18, 11, "expect:insp_power=1", "expect:insp_water=1", "expect:insp_smoke=0") \
    .then("click:menu-map", "click:map-power", "expect:overlay_open>=17", "shot:road-utilities") \
    .row("clear", 10, 10, 12).look(18, 11, "expect:insp_power=0", "expect:insp_water=0", "expect:insp_smoke=0") \
    .then("key:U", "expect:insp_power=1", "expect:insp_water=1", "key:L", "wait:0.6", "expect:restored=1") \
    .then("key:Digit1", "set:cursor_x=18", "set:cursor_z=11", "key:Enter",
          "expect:insp_power=1", "expect:insp_water=1") \
    .write("utility-roads")
