"""Borough's interface as an entity tree, the way a page is a DOM.

The scene holds what the interface *is*: elements, their nesting, their ids
and classes, their words. `assets/ui/borough.weave` holds how it *looks*:
sizes, colours, spacing, layout, and how that changes with the screen. Decay
fills in live values by id (`Ui.set_text`, `Ui.set_fill`, `Ui.set_class`)
and shows or hides whole elements (`World.set_active`).

Authored component values here are only a fallback for a host without the
stylesheet, so they are kept plain: transparent boxes, white text.
"""

UI_FONT = "fonts/Inter.ttf"
BRAND_FONT = "fonts/AlegreyaSans-Bold.ttf"
ICONS = "textures/icons"


class Tree:
    """Collects entities in document order, each knowing its parent and depth."""

    def __init__(self):
        self.entities = []
        self.lifts = {}

    def add(self, entity_id, classes, components, parent=None, depth=0, disabled=False, lift=None):
        """`lift` raises an element and everything inside it above the rest of
        the interface: messages, cards and dialogs draw over the bars."""
        if lift is None:
            lift = self.lifts.get(parent, 0)
        self.lifts[entity_id] = lift
        layer = 100 + lift + depth * 10
        for kind in ("sindri.ui.shape", "sindri.ui.text", "sindri.ui.image"):
            if kind in components:
                components[kind].setdefault("layer", layer + (1 if kind != "sindri.ui.shape" else 0))
                components[kind].setdefault("anchor", "center")
        components["weave.style"] = {"classes": classes}
        # No transform: the stylesheet places and sizes every element, and an
        # element anchored to a screen edge is placed from that edge.
        entity = {"id": entity_id, "name": entity_id, "components": components}
        if parent:
            entity["parent"] = parent
        if disabled:
            entity["disabled"] = True
        self.entities.append(entity)
        return entity_id


def box(fill=(0, 0, 0, 0)):
    return {"sindri.ui.shape": {"kind": "rect", "fill": list(fill), "stroke": [0, 0, 0, 0],
                                "stroke_width": 0.0, "corner_radius": 0.0}}


def text(words, font=UI_FONT):
    return {"sindri.ui.text": {"text": words, "font": font, "font_size": 0.04,
                               "color": [1, 1, 1, 1]}}


def image(name):
    return {"sindri.ui.image": {"texture": f"{ICONS}/{name}.png" if "/" not in name else name,
                                "tint": [1, 1, 1, 1]}}


def bar():
    """A meter's fill: a white picture Decay fills a fraction of, from the left."""
    return {"sindri.ui.image": {"texture": "textures/white.png", "tint": [1, 1, 1, 1],
                                "fill": {"amount": 0.5, "from": "left"}}}


def with_button(components, label):
    components["sindri.ui.button"] = {"label": label}
    return components


# The dock: tools that act at once, and categories that open a tray.
DOCK = [
    # id, label, icon, kind ("tool" or "menu")
    ("tool-look", "Look", "look", "tool"),
    ("tool-road", "Road", "road", "tool"),
    ("menu-zones", "Zones", "zones", "menu"),
    ("menu-utilities", "Utilities", "utilities", "menu"),
    ("menu-services", "Services", "services", "menu"),
    ("menu-leisure", "Leisure", "leisure", "menu"),
    ("tool-clear", "Clear", "clear", "tool"),
    ("menu-map", "Map", "look", "menu"),
]

# Each category's tray: (key, label, icon, cost, has a demand meter, the
# level that opens it if it is not open from the start).
TRAYS = {
    "zones": [("homes", "Homes", "homes", "$5", True, None), ("shops", "Shops", "shops", "$5", True, None),
              ("works", "Works", "works", "$5", True, None)],
    "utilities": [("power", "Power plant", "power", "$100", False, None),
                  ("wind", "Wind turbine", "wind", "$120", False, "Village"),
                  ("tower", "Water tower", "tower", "$80", False, "Village")],
    "services": [("clinic", "Clinic", "clinic", "$150", False, "Small town"),
                 ("school", "School", "school", "$180", False, "Small town"),
                 ("police", "Police", "police", "$150", False, "Town"),
                 ("fire", "Fire station", "fire", "$150", False, "Town"),
                 ("hospital", "Hospital", "clinic", "$300", False, "City")],
    "leisure": [("park", "Park", "park", "$30", False, None),
                ("playground", "Playground", "playground", "$40", False, "Village"),
                ("plaza", "Plaza", "plaza", "$60", False, "Small town"), ("tree", "Tree", "tree", "$5", False, None)],
}


def hud():
    t = Tree()
    # A bare root: no shape, so it declares no anchor and each card anchors
    # itself to its own screen edge (the outermost declared anchor wins).
    root = t.add("hud", ["hud"], {"sindri.script": {"source": "scripts/hud.decay", "script": "Hud"}})

    # --- Top bar: who, when, how much, how they feel, what next -----------------
    top = t.add("topbar", ["topbar", "card"], box(), root, 1)
    brand = t.add("brand", ["brand"], box(), top, 2)
    t.add("brand-name", ["brand-name"], text("Borough", BRAND_FONT), brand, 3)
    chip = t.add("level-chip", ["level-chip"], box(), brand, 3)
    t.add("level-icon", ["level-icon"], image("star"), chip, 4)
    t.add("level", ["level"], text("Hamlet"), chip, 4)
    chip = t.add("date-chip", ["date-chip"], box(), brand, 3)
    t.add("date", ["date"], text("Jan · Year 1"), chip, 4)

    stats = t.add("stats", ["stats"], box(), top, 2)
    for key, icon, value in (("money", "coin", "$600"), ("pop", "people", "0"), ("jobs", "jobs", "0")):
        chip = t.add(f"stat-{key}", ["stat", key], box(), stats, 3)
        t.add(f"stat-{key}-icon", ["stat-icon"], image(icon), chip, 4)
        t.add(f"stat-{key}-value", ["stat-value"], text(value), chip, 4)
        if key == "money":
            t.add("stat-money-trend", ["stat-trend"], text("+0/mo"), chip, 4)
    # Speed is a control over the whole borough, so it sits with the numbers:
    # normal, fast, paused.
    speed = t.add("speed", ["stat", "speed"], with_button(box(), "Speed"), stats, 3)
    t.add("speed-icon", ["stat-icon"], image("fast"), speed, 4)
    t.add("pause-icon", ["stat-icon"], image("pause"), speed, 4, disabled=True)
    t.add("speed-cost", ["stat-value"], text("1x"), speed, 4)

    # Happiness and the goal share a card, a button that opens the report.
    civic = t.add("civic", ["civic"], with_button(box(), "Borough report"), top, 2)
    head = t.add("civic-head", ["civic-head"], box(), civic, 3)
    t.add("happy-icon", ["stat-icon", "heart"], image("heart"), head, 4)
    t.add("happy-value", ["happy-value"], text("60%"), head, 4)
    t.add("happy-trend", ["happy-trend"], text(""), head, 4)
    t.add("goal-icon", ["stat-icon", "goal-icon"], image("flag"), head, 4)
    t.add("goal-text", ["goal-text"], text("Lay 8 roads"), head, 4)
    t.add("goal-count", ["goal-count"], text("0/8"), head, 4)
    meter = t.add("goal-meter", ["meter"], box(), civic, 3)
    t.add("goal-fill", ["meter-fill"], bar(), meter, 4)

    # --- Toast: what just happened, or why it could not ---------------------------
    toast = t.add("toast", ["toast", "card"], box(), root, 1, lift=300)
    t.add("toast-icon", ["toast-icon"], image("alert"), toast, 2)
    t.add("toast-good", ["toast-icon", "good"], image("check"), toast, 2)
    t.add("toast-text", ["toast-text"], text("Drag to plan a road, then tap Build."), toast, 2)
    map_status = t.add("map-status", ["map-status", "card"], box(), root, 1, disabled=True, lift=125)
    t.add("map-status-text", ["map-status-text"], text("Map · Green covered · Red missing"), map_status, 2)

    # --- Inspector: what is this place ------------------------------------------
    card = t.add("inspector", ["inspector", "card"], box(), root, 1, disabled=True, lift=200)
    head = t.add("insp-head", ["insp-head"], box(), card, 2)
    t.add("insp-dot", ["insp-dot"], box(), head, 3)
    t.add("insp-title", ["insp-title"], text("Homes · Cottage"), head, 3)
    t.add("insp-spacer", ["spacer"], box(), head, 3)
    t.add("insp-close", ["insp-close"], with_button(image("close"), "Close"), head, 3)
    t.add("insp-detail", ["insp-detail"], text("4 residents"), card, 2)
    t.add("insp-coverage", ["insp-coverage"], text("Road: yes · Power: yes · Water: no"), card, 2)
    t.add("insp-status", ["insp-status"], text("Growing: homes are wanted"), card, 2)

    # --- Borough report: level, happiness and why -------------------------------
    report = t.add("report", ["report", "card"], box(), root, 1, disabled=True, lift=200)
    head = t.add("report-head", ["report-head"], box(), report, 2)
    t.add("report-title", ["report-title"], text("Borough report"), head, 3)
    t.add("report-spacer", ["spacer"], box(), head, 3)
    walkers = t.add("pedestrians-toggle", ["report-toggle"],
                    with_button(box(), "Toggle pedestrians"), head, 3)
    t.add("pedestrians-label", ["report-toggle-label"], text("Walkers on"), walkers, 4)
    seasons = t.add("seasons-toggle", ["report-toggle"],
                    with_button(box(), "Toggle seasons"), head, 3)
    t.add("seasons-label", ["report-toggle-label"], text("Seasons on"), seasons, 4)
    t.add("report-close", ["insp-close"], with_button(image("close"), "Close"), head, 3)
    t.add("report-level", ["report-level"], text("Hamlet · 0 of 20 residents to Village"), report, 2)
    t.add("report-lede", ["report-lede"], text("Happiness heading for 60%"), report, 2)
    t.add("report-worry", ["report-worry"], text("Residents are content."), report, 2)
    for key, label in (("work", "Work for everyone"), ("air", "Clean air"), ("green", "Green space"),
                       ("health", "Health care"), ("schools", "Schools"), ("safety", "Safety")):
        row = t.add(f"report-{key}", ["report-row"], box(), report, 2)
        t.add(f"report-{key}-label", ["report-label"], text(label), row, 3)
        t.add(f"report-{key}-spacer", ["spacer"], box(), row, 3)
        t.add(f"report-{key}-value", ["report-value"], text("0"), row, 3)
    t.add("report-foot", ["report-foot"],
          text("Happy residents bring more neighbours. Services within reach of homes add happiness."), report, 2)

    # --- Trays: a category's buildings, over the dock -------------------------------
    for menu, items in TRAYS.items():
        tray = t.add(f"tray-{menu}", ["tray", "card", menu], box(), root, 1, disabled=True, lift=100)
        for key, label, icon, cost, wants, opens in items:
            item = t.add(f"item-{key}", ["item", key], with_button(box(), label), tray, 2)
            # A locked item shows a padlock where its icon goes and the level
            # that opens it where its price goes.
            t.add(f"item-{key}-icon", ["item-icon"], image(icon), item, 3)
            if opens:
                t.add(f"item-{key}-lock", ["item-lock"], image("lock"), item, 3, disabled=True)
            t.add(f"item-{key}-label", ["item-label"], text(label), item, 3)
            t.add(f"item-{key}-cost", ["item-cost"], text(cost), item, 3)
            if opens:
                t.add(f"item-{key}-needs", ["item-cost", "needs"], text(opens), item, 3, disabled=True)
            if wants:
                well = t.add(f"item-{key}-want", ["want"], box(), item, 3)
                t.add(f"item-{key}-want-fill", ["want-fill"], bar(), well, 4)

    # A lot-size preference sits beside the zone types, reachable by touch.
    lot = t.add("lot-size", ["item"], with_button(box(), "Lot size"), "tray-zones", 2)
    t.add("lot-size-icon", ["item-icon"], image("zones"), lot, 3)
    t.add("lot-size-label", ["item-label"], text("Lot size"), lot, 3)
    t.add("lot-size-value", ["item-cost"], text("Auto"), lot, 3)

    # Compact, named map controls work without relying on color alone.
    map_panel = t.add("map-panel", ["map-panel", "card"], box(), root, 1, disabled=True, lift=120)
    map_groups = (
        (("off", "Off"), ("road", "Road"), ("power", "Power"), ("water", "Water"),
         ("health", "Health"), ("school", "School")),
        (("police", "Police"), ("fire", "Fire"), ("green", "Green"),
         ("pollution", "Pollution"), ("growth", "Growth")),
    )
    for row, options in zip(("map-row", "map-row-extra"), map_groups):
        map_row = t.add(row, ["map-row"], box(), map_panel, 2)
        for key, label in options:
            button = t.add(f"map-{key}", ["map-option"], with_button(box(), label), map_row, 3)
            t.add(f"map-{key}-label", ["map-label"], text(label), button, 4)

    # --- Actions: build or drop a waiting plan, or undo the last build -----------
    actions = t.add("actions", ["actions", "card"], box(), root, 1, disabled=True, lift=150)
    cancel = t.add("plan-cancel", ["action", "cancel"], with_button(box(), "Cancel"), actions, 2)
    t.add("plan-cancel-icon", ["action-icon"], image("close"), cancel, 3)
    t.add("plan-cancel-label", ["action-label"], text("Cancel"), cancel, 3)
    build = t.add("plan-build", ["action", "build"], with_button(box(), "Build"), actions, 2)
    t.add("plan-build-icon", ["action-icon"], image("check"), build, 3)
    t.add("plan-build-label", ["action-label"], text("Build · $0"), build, 3)
    undo = t.add("undo", ["action", "undo"], with_button(box(), "Undo"), actions, 2)
    t.add("undo-icon", ["action-icon"], image("undo"), undo, 3)
    t.add("undo-label", ["action-label"], text("Undo"), undo, 3)

    # --- Dock: tools and categories -----------------------------------------------
    dock = t.add("dock", ["dock", "card"], box(), root, 1)
    for ident, label, icon, _ in DOCK:
        key = ident.split("-", 1)[1]
        tool = t.add(ident, ["tool", key], with_button(box(), label), dock, 2)
        t.add(f"{ident}-icon", ["tool-icon"], image(icon), tool, 3)
        t.add(f"{ident}-label", ["tool-label"], text(label), tool, 3)
        if key == "zones":
            # The three zones' demand, side by side under the button.
            wants = t.add("zone-wants", ["zone-wants"], box(), tool, 3)
            for zone in ("homes", "shops", "works"):
                well = t.add(f"want-{zone}", ["want", "mini", zone], box(), wants, 4)
                t.add(f"want-{zone}-fill", ["want-fill"], bar(), well, 5)

    # --- Dialogs: a level reached ------------------------------------------------------
    scrim = t.add("scrim", ["scrim"], box(), root, 5, disabled=True, lift=400)
    dialog = t.add("dialog", ["dialog", "card"], box(), scrim, 6)
    t.add("dialog-icon", ["dialog-icon"], image("star"), dialog, 7)
    t.add("dialog-title", ["dialog-title"], text("Village!", BRAND_FONT), dialog, 7)
    t.add("dialog-text", ["dialog-text"], text("Your borough is now a village."), dialog, 7)
    t.add("dialog-button", ["dialog-button"], with_button(box(), "Continue"), dialog, 7)
    t.add("dialog-button-label", ["dialog-button-label"], text("Let's build"), "dialog-button", 8)
    return t.entities
