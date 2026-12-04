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
    ("tool-look", "Done", "check", "tool"),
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


# The kinds an agenda item can be, by the icon its pill shows (Decay's
# record_icon numbers them in this order), and the icon each option's card
# shows (option_icon in Decay).
RECORD_ICONS = ["power", "water", "road", "services", "leisure", "homes", "shops", "works"]
OPTION_ICONS = ["power", "wind", "tower", "road", "school", "park", "clinic", "fire", "police",
                "playground", "plaza", "homes", "shops", "works"]


def hud():
    t = Tree()
    # A bare root: no shape, so it declares no anchor and each card anchors
    # itself to its own screen edge (the outermost declared anchor wins).
    root = t.add("hud", ["hud"], {"sindri.script": {"source": "scripts/hud.decay", "script": "Hud"}})

    # --- Status strip: what matters while looking at the city --------------------
    # The strip and, under it, the pill that says the council is sitting: a
    # column at the top, to the left on a desk and centred on a phone.
    stack = t.add("topstack", ["topstack"], box(), root, 1)
    top = t.add("topbar", ["topbar", "card"], box(), stack, 2)
    for key, icon, value, detail in (("money", "coin", "$600", "+$0 a day"), ("pop", "people", "0", "60% happy")):
        chip = t.add(f"stat-{key}", ["stat", key], box(), top, 2)
        badge = t.add(f"stat-{key}-badge", ["medal", key], box(), chip, 3)
        t.add(f"stat-{key}-icon", ["stat-icon"], image(icon), badge, 4)
        words = t.add(f"stat-{key}-words", ["stat-words"], box(), chip, 3)
        t.add(f"stat-{key}-value", ["stat-value"], text(value), words, 4)
        t.add(f"stat-{key}-detail", ["stat-detail"], text(detail), words, 4)
    clock = t.add("stat-clock", ["stat", "clock"], box(), top, 2)
    words = t.add("stat-clock-words", ["stat-words"], box(), clock, 3)
    t.add("stat-clock-value", ["stat-value"], text("07:12"), words, 4)
    t.add("stat-clock-detail", ["stat-detail"], text("1 Jan · Y1"), words, 4)
    # Time: pause, then the running speeds. On a phone only the speed in use
    # shows, and pressing it steps to the next.
    speeds = t.add("speeds", ["stat", "speeds"], box(), top, 2)
    speed = t.add("speed", ["speed"], with_button(box(), "Pause"), speeds, 3)
    t.add("speed-icon", ["speed-icon"], image("pause"), speed, 4)
    t.add("pause-icon", ["speed-icon"], image("play"), speed, 4, disabled=True)
    for rate in (1, 30, 120, 3600):
        step = t.add(f"speed-{rate}", ["speed-step"], with_button(box(), f"{rate}× speed"), speeds, 3)
        t.add(f"speed-{rate}-label", ["speed-step-label"], text(f"{rate}×"), step, 4)
    civic = t.add("civic", ["stat", "civic"], with_button(box(), "Borough report"), top, 2)
    t.add("civic-icon", ["civic-icon"], image("chart"), civic, 3)
    t.add("civic-label", ["stat-value"], text("Report"), civic, 3)
    gear = t.add("settings-open", ["stat", "settings-open"], with_button(box(), "Settings"), top, 2)
    t.add("settings-open-icon", ["civic-icon"], image("gear"), gear, 3)
    pill = t.add("meeting-pill", ["meeting-pill"], box(), stack, 2, disabled=True)
    badge = t.add("meeting-pill-badge", ["medal", "meeting-pill-badge"], box(), pill, 3)
    t.add("meeting-pill-icon", ["meeting-pill-icon"], image("pause"), badge, 4)
    t.add("meeting-pill-text", ["meeting-pill-text"], text("Time is paused while the council sits"), pill, 3)

    # --- Toast: what just happened, or why it could not ---------------------------
    toast = t.add("toast", ["toast", "card"], box(), "topstack", 2, lift=300)
    badge = t.add("toast-badge", ["medal", "toast-badge"], box(), toast, 2)
    t.add("toast-icon", ["toast-icon"], image("alert"), badge, 3)
    t.add("toast-good", ["toast-icon", "good"], image("check"), badge, 3)
    t.add("toast-text", ["toast-text"], text("Drag to plan a road, then tap Build."), toast, 2)
    map_status = t.add("map-status", ["map-status", "card"], box(), root, 1, disabled=True, lift=125)
    t.add("map-status-text", ["map-status-text"], text("Map · Green covered · Red missing"), map_status, 2)

    # --- Inspector: what is this place ------------------------------------------
    card = t.add("inspector", ["inspector", "place-inspector", "card"], box(), root, 1, disabled=True, lift=200)
    head = t.add("insp-head", ["insp-head"], box(), card, 2)
    t.add("insp-dot", ["insp-dot"], box(), head, 3)
    t.add("insp-title", ["insp-title"], text("Homes · Cottage", BRAND_FONT), head, 3)
    t.add("insp-spacer", ["spacer"], box(), head, 3)
    t.add("insp-close", ["insp-close"], with_button(image("close"), "Close"), head, 3)
    t.add("insp-detail", ["insp-detail"], text("4 residents"), card, 2)
    t.add("insp-status", ["insp-status"], text("Growing: homes are wanted"), card, 2)
    utilities = t.add("insp-utilities", ["insp-utilities"], box(), card, 2, disabled=True)
    for key, label in (("road", "Road"), ("power", "Power"), ("water", "Water"), ("school", "School")):
        tile = t.add(f"insp-{key}", ["insp-metric"], box(), utilities, 3)
        t.add(f"insp-{key}-label", ["insp-metric-label"], text(label), tile, 4)
        t.add(f"insp-{key}-value", ["insp-metric-value"], text("Connected"), tile, 4)
    for key, label in (("walking", "On foot"), ("response", "Response")):
        row = t.add(f"insp-{key}", ["insp-fact"], box(), card, 2, disabled=True)
        t.add(f"insp-{key}-label", ["insp-fact-label"], text(label), row, 3)
        t.add(f"insp-{key}-value", ["insp-fact-value"], text(""), row, 3)
    capacity = t.add("insp-capacity", ["insp-capacity"], box(), card, 2, disabled=True)
    t.add("insp-load", ["insp-load"], text("13 / 144 used"), capacity, 3)
    meter = t.add("insp-load-meter", ["insp-load-meter"], box(), capacity, 3)
    t.add("insp-load-fill", ["insp-load-fill"], bar(), meter, 4)
    people = t.add("insp-people", ["resident-actions"], box(), card, 2, disabled=True)
    household = t.add("insp-household", ["resident-button"],
                      with_button(box(), "Open households"), people, 3, disabled=True)
    t.add("insp-household-label", ["resident-button-label"], text("Households"), household, 4)
    resident = t.add("insp-resident", ["resident-button"],
                     with_button(box(), "Open followable resident"), people, 3, disabled=True)
    t.add("insp-resident-label", ["resident-button-label"], text("Ingrid Andersen"), resident, 4)

    card = t.add("resident-card", ["inspector", "resident-card", "card"], box(), root, 1, disabled=True, lift=200)
    head = t.add("resident-head", ["insp-head"], box(), card, 2)
    t.add("resident-name", ["insp-title"], text("Ingrid Andersen", BRAND_FONT), head, 3)
    t.add("resident-spacer", ["spacer"], box(), head, 3)
    t.add("resident-close", ["insp-close"], with_button(image("close"), "Close resident"), head, 3)
    t.add("resident-job", ["insp-detail"], text("Shop worker"), card, 2)
    t.add("resident-status", ["insp-status"], text("At home · leaves at 08:00"), card, 2)
    actions = t.add("resident-actions", ["resident-actions"], box(), card, 2)
    for key, label in (("follow", "Follow"), ("skip", "Skip to event")):
        button = t.add(f"resident-{key}", ["resident-button"], with_button(box(), label), actions, 3)
        t.add(f"resident-{key}-label", ["resident-button-label"], text(label), button, 4)

    card = t.add("registry-card", ["inspector", "registry-card", "card"], box(), root, 1, disabled=True, lift=200)
    head = t.add("registry-head", ["insp-head"], box(), card, 2)
    t.add("registry-name", ["insp-title"], text("Resident", BRAND_FONT), head, 3)
    t.add("registry-spacer", ["spacer"], box(), head, 3)
    t.add("registry-close", ["insp-close"], with_button(image("close"), "Close household"), head, 3)
    t.add("registry-education", ["insp-detail"], text("Education"), card, 2)
    t.add("registry-family", ["registry-family"], text("Family"), card, 2)
    t.add("registry-work", ["insp-detail"], text("Employment"), card, 2)
    t.add("registry-school", ["insp-detail"], text("School progress"), card, 2)
    t.add("registry-routine", ["insp-detail"], text("At home"), card, 2)
    t.add("registry-car", ["insp-detail"], text("Vehicle"), card, 2)
    actions = t.add("registry-actions", ["resident-actions"], box(), card, 2)
    previous = t.add("registry-prev", ["resident-button", "registry-button"],
                     with_button(box(), "Previous resident"), actions, 3)
    t.add("registry-prev-label", ["resident-button-label"], text("Previous"), previous, 4)
    t.add("registry-page", ["registry-page"], text("1 / 4"), actions, 3)
    following = t.add("registry-next", ["resident-button", "registry-button"],
                      with_button(box(), "Next resident"), actions, 3)
    t.add("registry-next-label", ["resident-button-label"], text("Next"), following, 4)
    follow = t.add("registry-follow", ["resident-button", "registry-button"],
                   with_button(box(), "Follow resident"), actions, 3)
    t.add("registry-follow-label", ["resident-button-label"], text("Follow"), follow, 4)

    # --- Borough report: level, happiness and why -------------------------------
    report = t.add("report", ["report", "card"], box(), root, 1, disabled=True, lift=200)
    head = t.add("report-head", ["report-head"], box(), report, 2)
    t.add("report-title", ["report-title"], text("Borough report", BRAND_FONT), head, 3)
    t.add("report-spacer", ["spacer"], box(), head, 3)
    t.add("report-close", ["insp-close"], with_button(image("close"), "Close"), head, 3)
    t.add("report-level", ["report-level"], text("Hamlet · 0 of 20 residents to Village"), report, 2)
    t.add("report-summary", ["report-caption"], text("Jan 1 · Year 1 · 07:12 · 0 jobs"), report, 2)
    goal = t.add("report-goal", ["report-goal"], box(), report, 2)
    t.add("goal-icon", ["stat-icon"], image("flag"), goal, 3)
    t.add("goal-text", ["goal-text"], text("Lay 8 roads"), goal, 3)
    t.add("goal-count", ["goal-count"], text("0/8"), goal, 3)
    t.add("report-lede", ["report-lede"], text("Happiness 60% · Target 60%"), report, 2)
    t.add("report-worry", ["report-worry"], text("Residents are content."), report, 2)
    for key, label in (("work", "Work for everyone"), ("air", "Clean air"), ("green", "Green space"),
                       ("health", "Health care"), ("schools", "Schools"), ("safety", "Safety")):
        row = t.add(f"report-{key}", ["report-row"], box(), report, 2)
        t.add(f"report-{key}-label", ["report-label"], text(label), row, 3)
        t.add(f"report-{key}-spacer", ["spacer"], box(), row, 3)
        t.add(f"report-{key}-value", ["report-value"], text("0"), row, 3)
    t.add("report-budget", ["report-caption"], text("Balance $600 · +$0/day"), report, 2)
    t.add("report-foot", ["report-caption"], text("Daily tax $0.0 · upkeep $0.0"), report, 2)

    # --- Settings: how the borough is run and how it looks ----------------------
    card = t.add("settings", ["settings-card", "card"], box(), root, 1, disabled=True, lift=340)
    head = t.add("settings-head", ["insp-head", "panel-head"], box(), card, 2)
    seal = t.add("settings-seal", ["medal", "seal"], box(), head, 3)
    t.add("settings-seal-icon", ["seal-icon"], image("gear"), seal, 4)
    t.add("settings-title", ["insp-title"], text("Settings", BRAND_FONT), head, 3)
    t.add("settings-spacer", ["spacer"], box(), head, 3)
    t.add("settings-close", ["insp-close"], with_button(image("close"), "Close settings"), head, 3)
    sections = (
        ("council", "The council", (
            ("planning-mode", "planning-mode-text", "How the town grows",
             "settings-mode-detail", "You zone the land yourself", "Sandbox"),
            ("settings-hour", "settings-hour-text", "The council meets at",
             "settings-hour-detail", "Projects wait for the meeting", "09:00"),
            ("planning-pause", "planning-pause-text", "During a meeting",
             "settings-pause-detail", "The clock stops while you decide", "Pause"),
        )),
        ("town", "The town", (
            ("pedestrians-toggle", "pedestrians-label", "Walkers",
             "settings-walkers-detail", "Residents walk the streets", "On"),
            ("seasons-toggle", "seasons-label", "Seasons",
             "settings-seasons-detail", "Snow in winter, colour in autumn", "On"),
        )),
    )
    for key, heading, rows in sections:
        t.add(f"settings-{key}-heading", ["settings-heading"], text(heading), card, 2)
        for button_id, value_id, label, detail_id, detail, value in rows:
            row = t.add(f"{button_id}-row", ["settings-row"], box(), card, 2)
            words = t.add(f"{button_id}-words", ["settings-words"], box(), row, 3)
            t.add(f"{button_id}-name", ["settings-name"], text(label), words, 4)
            t.add(detail_id, ["settings-detail"], text(detail), words, 4)
            button = t.add(button_id, ["settings-value"], with_button(box(), label), row, 3)
            t.add(value_id, ["settings-value-label"], text(value), button, 4)
    foot = t.add("settings-foot", ["settings-foot"], box(), card, 2)
    t.add("settings-saved", ["settings-detail"], text("Saved with this region's town"), foot, 3)
    home = t.add("settings-home", ["settings-home"], with_button(box(), "Return to title"), foot, 3)
    t.add("settings-home-label", ["settings-value-label"], text("Title menu"), home, 4)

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
         ("health", "Health"), ("school", "School"), ("traffic", "Traffic")),
        (("police", "Police"), ("fire", "Fire"), ("green", "Green"),
         ("pollution", "Pollution"), ("growth", "Growth"), ("rush", "Rush"), ("regions", "Regions")),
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
    browse = t.add("browse-build", ["tool", "browse-build"], with_button(box(), "Build"), dock, 2, disabled=True)
    t.add("browse-build-icon", ["tool-icon"], image("zones"), browse, 3)
    t.add("browse-build-label", ["tool-label"], text("Build"), browse, 3)
    for ident, label, icon, _ in DOCK:
        key = ident.split("-", 1)[1]
        if key == "map":
            plan = t.add("menu-plan", ["tool", "plan"], with_button(box(), "Council"), dock, 2, disabled=True)
            t.add("menu-plan-icon", ["tool-icon"], image("clipboard"), plan, 3)
            t.add("menu-plan-label", ["tool-label"], text("Council"), plan, 3)
            # How many items wait on the agenda.
            badge = t.add("menu-plan-badge", ["tool-badge"], box(), plan, 4, disabled=True)
            t.add("menu-plan-badge-count", ["tool-badge-count"], text("3"), badge, 5)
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
    regions = t.add("regions", ["scrim"], box(), root, 5, disabled=True, lift=400)
    picker = t.add("regions-card", ["region-card", "card"], box(), regions, 6)
    header = t.add("regions-header", ["insp-head"], box(), picker, 7)
    t.add("regions-title", ["insp-title"], text("Regions", BRAND_FONT), header, 8)
    t.add("regions-spacer", ["spacer"], box(), header, 8)
    t.add("regions-close", ["insp-close"], with_button(image("close"), "Close regions"), header, 8)
    for key, label, detail in (
            ("valley", "River Valley", "Meandering river and wooded ridges"),
            ("coast", "Coastal Inlets", "Bays, headlands and an offshore island"),
            ("lakes", "Lake Country", "Inland lakes and forest clearings"),
            ("original", "Original Borough", "24×24 · The original town map")):
        item = t.add(f"regions-{key}", ["region-option"], with_button(box(), label), picker, 7)
        t.add(f"regions-{key}-title", ["region-name"], text(label), item, 8)
        t.add(f"regions-{key}-detail", ["region-detail"], text(detail), item, 8)
    preview = t.add("regions-overview", ["region-overview"], with_button(box(), "Zoom out"), picker, 7)
    t.add("regions-overview-label", ["region-name"], text("Zoom to overview"), preview, 8)
    home = t.add("regions-home", ["region-overview"], with_button(box(), "Return to title"), picker, 7)
    t.add("regions-home-label", ["region-name"], text("Title menu"), home, 8)
    # --- Council: a side sheet (a bottom sheet on a phone) -------------------------
    planning = t.add("planning-panel", ["planning-card", "card"], box(), root, 1, disabled=True, lift=330)
    head = t.add("planning-head", ["insp-head", "panel-head", "planning-head"], box(), planning, 2)
    seal = t.add("planning-seal", ["medal", "seal"], box(), head, 3)
    t.add("planning-seal-icon", ["seal-icon"], image("hall"), seal, 4)
    heading = t.add("planning-heading", ["planning-heading"], box(), head, 3)
    t.add("planning-title", ["insp-title"], text("Council meeting", BRAND_FONT), heading, 4)
    t.add("planning-subtitle", ["planning-subtitle"], text("The council meets at 09:00"), heading, 4)
    t.add("planning-spacer", ["spacer"], box(), head, 3)
    rules_open = t.add("planning-rules-open", ["head-button"], with_button(box(), "Standing rules"), head, 3)
    t.add("planning-rules-open-icon", ["head-button-icon"], image("sliders"), rules_open, 4)
    close = t.add("planning-close", ["head-button"], with_button(box(), "Close the council"), head, 3)
    t.add("planning-close-icon", ["head-button-icon"], image("close"), close, 4)

    body = t.add("planning-body", ["planning-body"], box(), planning, 2)
    # Minutes: what changed since the last meeting, and the mayor's right to
    # call one early.
    minutes = t.add("planning-minutes-row", ["planning-minutes-box"], box(), body, 3)
    line = t.add("planning-minutes-line", ["planning-minutes-line"], box(), minutes, 4)
    t.add("planning-minutes", ["small-caps"], text("Since last meeting"), line, 5)
    meet = t.add("planning-meet", ["planning-button", "planning-meet"], with_button(box(), "Call a council meeting now"),
                 line, 5)
    t.add("planning-meet-label", ["planning-label"], text("Call meeting"), meet, 6)
    notes = t.add("planning-notes", ["planning-notes"], box(), minutes, 4)
    for i in range(4):
        chip = t.add(f"planning-note-{i}", ["note-chip"], box(), notes, 5, disabled=True)
        t.add(f"planning-note-{i}-text", ["note-chip-text"], text("No change"), chip, 6)

    tabs = t.add("planning-tabs", ["planning-tabs"], box(), body, 3)
    for key, label in (("inbox", "Agenda"), ("districts", "Districts"), ("decisions", "Decisions")):
        item = t.add(f"planning-{key}", ["planning-button", "planning-tab"], with_button(box(), label), tabs, 4)
        t.add(f"planning-{key}-label", ["planning-label"], text(label), item, 5)

    work = t.add("planning-workspace", ["planning-workspace"], box(), body, 3)
    # The items on this page, as pills, and the pages.
    rail = t.add("planning-rail", ["planning-rail"], box(), work, 4)
    for i in range(3):
        pill = t.add(f"planning-record-{i}", ["planning-record"], with_button(box(), f"Select item {i + 1}"),
                     rail, 5, disabled=True)
        badge = t.add(f"planning-record-{i}-badge", ["medal", "record-badge"], box(), pill, 6)
        for icon in RECORD_ICONS:
            t.add(f"planning-record-{i}-{icon}", ["record-icon"], image(icon), badge, 7, disabled=True)
        t.add(f"planning-record-{i}-title", ["planning-record-title"], text("Power"), pill, 6)
    t.add("planning-rail-spacer", ["spacer"], box(), rail, 5)
    pages = t.add("planning-pages", ["planning-pages"], box(), rail, 5)
    for key, label in (("prev", "Previous page"), ("next", "Next page")):
        if key == "next":
            t.add("planning-page-label", ["planning-page-label"], text("1/1"), pages, 6)
        item = t.add(f"planning-{key}", ["planning-button", "page-button"], with_button(box(), label), pages, 6)
        t.add(f"planning-{key}-icon", ["page-icon"], image(key), item, 7)

    pane = t.add("planning-pane", ["planning-pane"], box(), work, 4)
    t.add("planning-empty", ["planning-notice"], text("Nothing to decide."), pane, 5)
    item = t.add("planning-content", ["planning-content"], box(), pane, 5, disabled=True)
    t.add("planning-case", ["small-caps", "planning-case"], text("#001 · Agenda"), item, 6)
    title = t.add("planning-title-row", ["planning-title-row"], box(), item, 6)
    t.add("planning-proposal", ["planning-proposal"], text("Power shortage", BRAND_FONT), title, 7)
    t.add("planning-title-spacer", ["spacer"], box(), title, 7)
    for key, classes, words in (("open", ["item-chip"], "Open 3 days"), ("raised", ["item-chip", "warn"], "Put off once")):
        chip = t.add(f"planning-{key}", classes, box(), title, 7, disabled=True)
        t.add(f"planning-{key}-text", ["item-chip-text"], text(words), chip, 8)
    t.add("planning-private", ["planning-evidence"], text("6 buildings can't grow"), item, 6)
    meter = t.add("planning-meter", ["planning-meter"], box(), item, 6, disabled=True)
    t.add("planning-meter-fill", ["planning-meter-fill"], bar(), meter, 7)
    # The choices: each a card with what it costs, what it gives, what it
    # harms, and the button that decides it.
    options = t.add("planning-options", ["planning-options"], box(), item, 6)
    for key, button, label in (("a", "approve", "Build A"), ("b", "counter", "Build B")):
        card = t.add(f"planning-option-{key}", ["option-card"], box(), options, 7)
        top = t.add(f"planning-{key}-top", ["option-top"], box(), card, 8)
        badge = t.add(f"planning-{key}-badge", ["medal", "option-badge"], box(), top, 9)
        for icon in OPTION_ICONS:
            t.add(f"planning-{key}-{icon}", ["option-icon"], image(icon), badge, 10, disabled=True)
        words = t.add(f"planning-{key}-words", ["option-words"], box(), top, 9)
        t.add(f"planning-{key}-label", ["small-caps", "option-label"], text(f"Option {key.upper()}"), words, 10)
        t.add(f"planning-{key}-name", ["option-name"], text("Coal plant", BRAND_FONT), words, 10)
        t.add(f"planning-{key}-cost", ["option-cost"], text("$100"), card, 8)
        t.add(f"planning-{key}-effect", ["option-effect"], text("+144 power"), card, 8)
        chip = t.add(f"planning-{key}-impact", ["item-chip", "option-impact"], box(), card, 8)
        t.add(f"planning-{key}-impact-text", ["item-chip-text"], text("Clean"), chip, 9)
        t.add(f"planning-{key}-upkeep", ["option-upkeep"], text("Upkeep $3.00 a day"), card, 8)
        t.add(f"planning-{key}-spacer", ["spacer"], box(), card, 8)
        classes = ["planning-button", "option-button"] + (["planning-primary"] if key == "a" else [])
        act = t.add(f"planning-{button}", classes, with_button(box(), label), card, 8)
        t.add(f"planning-{button}-label", ["planning-label"], text(label), act, 9)
    foot = t.add("planning-foot", ["planning-foot"], box(), item, 6)
    decline = t.add("planning-decline", ["planning-button", "planning-decline"], with_button(box(), "Not now"), foot, 7)
    t.add("planning-decline-label", ["planning-label"], text("Not now"), decline, 8)
    t.add("planning-assessment", ["planning-assessment"], text("Waiting holds back taxes."), foot, 7)
    focus = t.add("planning-focus", ["planning-button", "planning-focus"], with_button(box(), "Locate"), foot, 7)
    t.add("planning-focus-icon", ["planning-focus-icon"], image("pin"), focus, 8)

    # Standing rules: how the office runs, and what it decides by itself.
    rules = t.add("planning-rules", ["planning-rules"], box(), body, 3, disabled=True)
    for key, name, detail, value in (
            ("priority", "Priority", "What the planners put first", "Balanced"),
            ("policy", "Districts", "Approve developers' districts without asking", "Review"),
            ("works", "Projects", "Build cheap projects without a vote", "Review")):
        row = t.add(f"planning-{key}-row", ["settings-row"], box(), rules, 4)
        words = t.add(f"planning-{key}-words", ["settings-words"], box(), row, 5)
        t.add(f"planning-{key}-name", ["settings-name"], text(name), words, 6)
        t.add(f"planning-{key}-detail", ["settings-detail"], text(detail), words, 6)
        button = t.add(f"planning-{key}", ["settings-value"], with_button(box(), name), row, 5)
        t.add(f"planning-{key}-text", ["settings-value-label"], text(value), button, 6)
    t.add("planning-rules-note", ["settings-detail", "planning-rules-note"],
          text("Rules apply at every meeting. Press the sliders again to return to the agenda."), rules, 4)
    return t.entities


def launcher():
    t = Tree()
    root = t.add("launcher", ["hud"], {"sindri.script": {
        "source": "scripts/launcher.decay", "script": "Launcher"}})
    shade = t.add("launcher-shade", ["scrim", "launcher-shade"], box(), root, 5)
    brand = t.add("launcher-brand", ["launcher-brand"], box(), shade, 6)
    plaque = t.add("launcher-plaque", ["launcher-plaque"], box(), brand, 7)
    seal = t.add("launcher-seal", ["medal", "seal", "launcher-seal"], box(), plaque, 8)
    t.add("launcher-seal-icon", ["seal-icon"], image("hall"), seal, 9)
    t.add("launcher-title", ["launcher-title"], text("Borough", BRAND_FONT), plaque, 8)
    t.add("launcher-tagline", ["launcher-tagline"], text("Govern a calm little town"), brand, 7)
    card = t.add("launcher-card", ["region-card", "launcher-card", "card"], box(), shade, 6)
    primary = t.add("launcher-continue", ["launcher-continue"], with_button(box(), "Continue"), card, 7)
    play = t.add("launcher-continue-badge", ["medal", "launcher-play"], box(), primary, 8)
    t.add("launcher-continue-icon", ["launcher-play-icon"], image("play"), play, 9)
    words = t.add("launcher-continue-words", ["launcher-continue-words"], box(), primary, 8)
    t.add("launcher-continue-label", ["launcher-continue-label"], text("Start in River Valley"), words, 9)
    t.add("launcher-continue-detail", ["launcher-continue-detail"], text("A new town"), words, 9)
    rule = t.add("launcher-rule", ["launcher-rule"], box(), card, 7)
    t.add("launcher-rule-left", ["launcher-rule-line"], box(), rule, 8)
    t.add("launcher-rule-text", ["launcher-rule-text"], text("Start a new town"), rule, 8)
    t.add("launcher-rule-right", ["launcher-rule-line"], box(), rule, 8)
    grid = t.add("launcher-regions", ["launcher-regions"], box(), card, 7)
    for key, label, detail in (
            ("valley", "River Valley", "48×48 · River and ridges"),
            ("coast", "Coastal Inlets", "48×48 · Bays and an island"),
            ("lakes", "Lake Country", "48×48 · Lakes and forest"),
            ("original", "Original Borough", "24×24 · The first town")):
        item = t.add(f"launcher-{key}", ["region-option", "launcher-region", key], with_button(box(), label), grid, 8)
        t.add(f"launcher-{key}-picture", ["region-picture"], image(f"textures/regions/{key}.png"), item, 9)
        t.add(f"launcher-{key}-title", ["region-name"], text(label), item, 9)
        t.add(f"launcher-{key}-detail", ["region-detail"], text(detail), item, 9)
    more = t.add("launcher-more", ["launcher-more"], box(), card, 7)
    for key, label, icon in (("settings", "Settings", "gear"), ("help", "How to play", "flag")):
        button = t.add(f"launcher-{key}-open", ["launcher-more-button"], with_button(box(), label), more, 8)
        t.add(f"launcher-{key}-icon", ["launcher-more-icon"], image(icon), button, 9)
        t.add(f"launcher-{key}-label", ["settings-value-label"], text(label), button, 9)
    t.add("launcher-note", ["launcher-note"], text("Each region keeps its own town. Hold one to start over."), card, 7)

    # A region's own sheet: hold its tile (or right-click it) to continue
    # its town or start a new one there.
    sheet = t.add("launcher-town", ["scrim", "launcher-sheet"], box(), root, 5, disabled=True, lift=100)
    card = t.add("launcher-town-card", ["town-card", "card"], box(), sheet, 6)
    for key in ("valley", "coast", "lakes", "original"):
        t.add(f"launcher-town-picture-{key}", ["town-picture"], image(f"textures/regions/{key}.png"), card, 7, disabled=True)
    t.add("launcher-town-title", ["town-title"], text("River Valley", BRAND_FONT), card, 7)
    t.add("launcher-town-detail", ["settings-detail", "town-detail"], text("Year 12 · Small town"), card, 7)
    play = t.add("launcher-town-play", ["town-button", "primary"], with_button(box(), "Continue this town"), card, 7)
    t.add("launcher-town-play-label", ["town-button-label"], text("Continue this town"), play, 8)
    fresh = t.add("launcher-town-new", ["town-button"], with_button(box(), "Start a new town here"), card, 7)
    t.add("launcher-town-new-label", ["town-button-label"], text("Start a new town here"), fresh, 8)
    t.add("launcher-town-warning", ["town-warning"],
          text("The saved town here is gone for good. Other regions keep theirs."), card, 7, disabled=True)
    close = t.add("launcher-town-close", ["town-button", "quiet"], with_button(box(), "Cancel"), card, 7)
    t.add("launcher-town-close-label", ["town-button-label"], text("Cancel"), close, 8)

    # Settings from the title menu are the defaults every town starts from;
    # a town that changes one in play keeps its own.
    sheet = t.add("launcher-settings", ["scrim", "launcher-sheet"], box(), root, 5, disabled=True, lift=100)
    card = t.add("launcher-settings-card", ["settings-card", "card"], box(), sheet, 6)
    head = t.add("launcher-settings-head", ["insp-head", "panel-head"], box(), card, 7)
    seal = t.add("launcher-settings-seal", ["medal", "seal"], box(), head, 8)
    t.add("launcher-settings-seal-icon", ["seal-icon"], image("gear"), seal, 9)
    t.add("launcher-settings-title", ["insp-title"], text("Settings", BRAND_FONT), head, 8)
    t.add("launcher-settings-spacer", ["spacer"], box(), head, 8)
    t.add("launcher-settings-close", ["insp-close"], with_button(image("close"), "Close settings"), head, 8)
    for key, heading, rows in (
        ("council", "Every town starts with", (
            ("mode", "How the town grows", "Region default: council in the large regions"),
            ("hour", "The council meets at", "Projects wait for the meeting"),
            ("pause", "During a meeting", "The clock stops while you decide"))),
        ("town", "Looks", (
            ("walkers", "Walkers", "Residents walk the streets"),
            ("seasons", "Seasons", "Snow in winter, colour in autumn"))),
    ):
        t.add(f"launcher-settings-{key}", ["settings-heading"], text(heading), card, 7)
        for row_key, label, detail in rows:
            row = t.add(f"launcher-pref-{row_key}-row", ["settings-row"], box(), card, 7)
            words = t.add(f"launcher-pref-{row_key}-words", ["settings-words"], box(), row, 8)
            t.add(f"launcher-pref-{row_key}-name", ["settings-name"], text(label), words, 9)
            t.add(f"launcher-pref-{row_key}-detail", ["settings-detail"], text(detail), words, 9)
            button = t.add(f"launcher-pref-{row_key}", ["settings-value"], with_button(box(), label), row, 8)
            t.add(f"launcher-pref-{row_key}-value", ["settings-value-label"], text(""), button, 9)
    t.add("launcher-settings-note", ["settings-detail"], text("A town that changes a setting in play keeps its own."), card, 7)

    sheet = t.add("launcher-help", ["scrim", "launcher-sheet"], box(), root, 5, disabled=True, lift=100)
    card = t.add("launcher-help-card", ["help-card", "card"], box(), sheet, 6)
    head = t.add("launcher-help-head", ["insp-head", "panel-head"], box(), card, 7)
    seal = t.add("launcher-help-seal", ["medal", "seal"], box(), head, 8)
    t.add("launcher-help-seal-icon", ["seal-icon"], image("hall"), seal, 9)
    t.add("launcher-help-title", ["insp-title"], text("How to play", BRAND_FONT), head, 8)
    t.add("launcher-help-spacer", ["spacer"], box(), head, 8)
    t.add("launcher-help-close", ["insp-close"], with_button(image("close"), "Close how to play"), head, 8)
    for i, (icon, title, words) in enumerate((
        ("road", "Lay streets", "Build opens the tools. Drag to plan a road, then press Build to pay for it."),
        ("zones", "Zone or govern", "In Sandbox you zone homes, shops and works. Under the council, developers "
                                    "propose districts and you approve them."),
        ("power", "Keep the town running", "Power, water and services let buildings grow. Map shows who is covered."),
        ("hall", "Hold council meetings", "Each day the council puts its projects to you. Build A or B, or put one off."),
        ("heart", "Watch the report", "Report shows happiness, the next level and what residents are missing."),
    )):
        row = t.add(f"launcher-help-{i}", ["help-row"], box(), card, 7)
        badge = t.add(f"launcher-help-{i}-badge", ["medal", "help-badge"], box(), row, 8)
        t.add(f"launcher-help-{i}-icon", ["help-icon"], image(icon), badge, 9)
        words_box = t.add(f"launcher-help-{i}-words", ["settings-words"], box(), row, 8)
        t.add(f"launcher-help-{i}-name", ["settings-name"], text(title), words_box, 9)
        t.add(f"launcher-help-{i}-text", ["help-text"], text(words), words_box, 9)
    return t.entities
