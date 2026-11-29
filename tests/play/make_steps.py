#!/usr/bin/env python3
"""Writes the long keyboard-driven play runs, which are tedious by hand.

    python3 tests/play/make_steps.py

The cursor starts on cell (12, 12). Keys: Digit1 Look, Digit2 Road, Digit3
Homes, Digit4 Shops, Digit5 Works, Digit6 Park, Digit7 Power, Digit8 Clear;
arrows move the cursor and
Enter uses the tool on its cell.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = {"look": 1, "road": 2, "homes": 3, "shops": 4, "works": 5, "park": 6, "power": 7, "clear": 8}


class Run:
    def __init__(self, *comment):
        self.steps = [f"# {line}" for line in comment] + ["wait:0.2"]
        self.x, self.z = 12, 12

    def go(self, x, z):
        while self.z < z: self.steps.append("key:ArrowDown"); self.z += 1
        while self.z > z: self.steps.append("key:ArrowUp"); self.z -= 1
        while self.x < x: self.steps.append("key:ArrowRight"); self.x += 1
        while self.x > x: self.steps.append("key:ArrowLeft"); self.x -= 1

    def row(self, tool, x0, x1, z):
        self.steps.append(f"key:Digit{TOOLS[tool]}")
        self.go(x0, z)
        for x in range(x0, x1 + 1):
            self.steps.append("key:Enter")
            if x < x1:
                self.go(x + 1, z)
        return self

    def look(self, x, z, *expects):
        """Choose Look, move to a cell and ask what is there."""
        self.steps.append(f"key:Digit{TOOLS['look']}")
        self.go(x, z)
        self.steps.append("key:Enter")
        self.steps += expects
        return self

    def then(self, *steps):
        self.steps += steps
        return self

    def write(self, name):
        (HERE / f"{name}.steps").write_text("\n".join(self.steps) + "\n")


Run("A sensible first year: homes and shops on one side of a high street,",
    "works at the far end, out of smoke range. The council re-elects,",
    "the dialog holds the year until it is answered.") \
    .row("road", 3, 20, 12).row("homes", 3, 9, 11).row("shops", 3, 6, 13).row("works", 16, 20, 13) \
    .row("power", 6, 6, 14).row("power", 17, 17, 14) \
    .then("expect:roads=18", "expect:lots=16", "expect:plants=2", "expect:unpowered=0", "key:F", "wait:12",
          "expect:terms>=1", "expect:dialog=1", "expect:voted_out=0", "expect:population>=16",
          "expect:jobs>=8", "expect:printed=re-elected", "shot:vote-won",
          "wait:2", "expect:month=1",
          "click:dialog-button", "expect:dialog=0", "wait:4", "expect:month>=2") \
    .write("first-year")

Run("Works beside every home: smoke over the washing lines, and the vote is lost.",
    "The dialog's New borough starts again from the beginning.") \
    .row("road", 6, 14, 12).row("homes", 6, 14, 11).row("works", 6, 14, 13).row("power", 10, 10, 15) \
    .then("key:F", "wait:12", "expect:voted_out=1", "expect:dialog=2", "expect:printed=voted",
          "shot:vote-lost", "click:dialog-button", "expect:dialog=0", "expect:voted_out=0",
          "expect:money=600", "expect:roads=0", "expect:month=1") \
    .write("voted-out")

Run("The Look tool explains a place: a lot with no road says so, then one",
    "with a road but no power, then one with both says it is waiting or growing.") \
    .row("homes", 12, 12, 12) \
    .look(12, 12, "expect:inspected=300", "expect:insp_kind=2", "expect:insp_mood=3",
          "expect:roadless=1", "shot:inspect-no-road") \
    .row("road", 12, 12, 13) \
    .then("expect:roadless=0", "expect:unpowered=1") \
    .look(12, 12, "expect:inspected=300", "expect:insp_mood=3") \
    .row("power", 16, 16, 12) \
    .then("expect:unpowered=0") \
    .look(12, 12, "expect:inspected=300", "expect:insp_mood<3", "key:Escape", "expect:inspected=-1") \
    .write("inspect")

Run("Readable stakes: works beside homes put clouds over them and the report",
    "says so; a lot with no road gets a pin; debt costs votes; the approval",
    "card opens and closes the report.") \
    .row("road", 6, 14, 12).row("homes", 6, 14, 11).row("works", 6, 14, 13).row("homes", 6, 6, 16) \
    .then("expect:roadless=1", "expect:unpowered=18") \
    .row("power", 10, 10, 15) \
    .then("expect:unpowered=0", "key:F", "wait:4",
          "expect:smoky_homes>=3", "expect:ap_air<0", "expect:ap_target<70", "expect:income>0",
          "click:civic", "expect:report=1", "shot:report",
          "click:report-close", "expect:report=0",
          "key:R", "expect:report=1", "key:R", "expect:report=0",
          "set:money=-900", "wait:1", "expect:ap_credit=-25") \
    .write("stakes")

Run("Parks lift the homes near them, and the borough is remembered: reloading",
    "(L) opens the scene again from the save, as starting the game does.") \
    .row("road", 6, 14, 12).row("homes", 6, 14, 11).row("shops", 6, 9, 13).row("works", 12, 14, 13) \
    .row("power", 10, 10, 15).row("park", 8, 10, 10) \
    .then("expect:parks=3", "key:F", "wait:3", "expect:ap_parks>0",
          "expect:roads=9", "expect:lots=16", "key:L", "wait:0.3",
          "expect:restored=1", "expect:roads=9", "expect:parks=3", "expect:plants=1") \
    .write("parks-and-saves")

Run("Life: a new borough has copses and a lake; the lake refuses building,",
    "a road over a copse clears it, cars come once there is somewhere to go,",
    "and the day turns.") \
    .then("expect:water>10", "expect:trees>3", "expect:hour>6", "expect:hour<9") \
    .row("road", 3, 3, 20) \
    .then("expect:roads=0", "expect:printed=Borough") \
    .row("road", 6, 18, 12).row("homes", 6, 12, 11).row("shops", 13, 16, 11).row("power", 12, 12, 14) \
    .then("expect:roads=13", "expect:cars>=1", "key:F", "wait:3", "expect:buildings>=3",
          "expect:cars>=2", "expect:hour>9", "shot:life") \
    .write("life")

Run("Growth explains itself: too many homes for the jobs leaves lots waiting,",
    "each with a bubble; zoning works gives them jobs and they fill.") \
    .row("road", 4, 19, 12).row("homes", 4, 19, 11).row("power", 11, 11, 14) \
    .then("key:F", "wait:3", "expect:waiting_homes>=6", "shot:waiting") \
    .row("works", 13, 19, 13) \
    .then("wait:6", "expect:waiting_homes<=4", "expect:population>=40", "expect:tallest>=2") \
    .write("growth")
