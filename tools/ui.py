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


TOOLS = [
    # id, label, icon, cost text, has a demand meter
    ("look", "Look", "look", "Free", False),
    ("road", "Road", "road", "$10", False),
    ("homes", "Homes", "homes", "$5", True),
    ("shops", "Shops", "shops", "$5", True),
    ("works", "Works", "works", "$5", True),
    ("park", "Park", "park", "$30", False),
    ("power", "Power", "power", "$100", False),
    ("clear", "Clear", "clear", "$2", False),
]


def hud():
    t = Tree()
    # A bare root: no shape, so it declares no anchor and each card anchors
    # itself to its own screen edge (the outermost declared anchor wins).
    root = t.add("hud", ["hud"], {"sindri.script": {"source": "scripts/hud.decay", "script": "Hud"}})

    # --- Top bar: who, when, how much, how they feel ---------------------------
    top = t.add("topbar", ["topbar", "card"], box(), root, 1)
    brand = t.add("brand", ["brand"], box(), top, 2)
    t.add("brand-name", ["brand-name"], text("Borough", BRAND_FONT), brand, 3)
    chip = t.add("date-chip", ["date-chip"], box(), brand, 3)
    t.add("date", ["date"], text("Jan · Year 1"), chip, 4)

    stats = t.add("stats", ["stats"], box(), top, 2)
    for key, icon, value in (("money", "coin", "$600"), ("pop", "people", "0"), ("jobs", "jobs", "0")):
        chip = t.add(f"stat-{key}", ["stat", key], box(), stats, 3)
        t.add(f"stat-{key}-icon", ["stat-icon"], image(icon), chip, 4)
        t.add(f"stat-{key}-value", ["stat-value"], text(value), chip, 4)
        if key == "money":
            t.add("stat-money-trend", ["stat-trend"], text("+0/mo"), chip, 4)
    # Speed is a control over the whole borough, so it sits with the numbers.
    speed = t.add("speed", ["stat", "speed"], with_button(box(), "Fast forward"), stats, 3)
    t.add("speed-icon", ["stat-icon"], image("fast"), speed, 4)
    t.add("speed-cost", ["stat-value"], text("1x"), speed, 4)

    # The approval card is a button: it opens the council report.
    civic = t.add("civic", ["civic"], with_button(box(), "Council report"), top, 2)
    head = t.add("civic-head", ["civic-head"], box(), civic, 3)
    t.add("approval-icon", ["stat-icon", "heart"], image("heart"), head, 4)
    t.add("approval-value", ["approval-value"], text("65%"), head, 4)
    t.add("approval-trend", ["approval-trend"], text(""), head, 4)
    t.add("vote", ["vote"], text("Vote in 12 months"), head, 4)
    meter = t.add("approval-meter", ["meter"], box(), civic, 3)
    t.add("approval-fill", ["meter-fill"], bar(), meter, 4)
    t.add("approval-mark", ["meter-mark"], box(), meter, 4)

    # --- Toast: what just happened, or why it could not ---------------------------
    toast = t.add("toast", ["toast", "card"], box(), root, 1, lift=300)
    t.add("toast-icon", ["toast-icon"], image("alert"), toast, 2)
    t.add("toast-good", ["toast-icon", "good"], image("check"), toast, 2)
    t.add("toast-text", ["toast-text"], text("Lay a road, then zone beside it."), toast, 2)

    # --- Inspector: what is this place ------------------------------------------
    card = t.add("inspector", ["inspector", "card"], box(), root, 1, disabled=True, lift=200)
    head = t.add("insp-head", ["insp-head"], box(), card, 2)
    t.add("insp-dot", ["insp-dot"], box(), head, 3)
    t.add("insp-title", ["insp-title"], text("Homes · Cottage"), head, 3)
    t.add("insp-spacer", ["spacer"], box(), head, 3)
    t.add("insp-close", ["insp-close"], with_button(image("close"), "Close"), head, 3)
    t.add("insp-detail", ["insp-detail"], text("4 residents"), card, 2)
    t.add("insp-status", ["insp-status"], text("Growing: homes are wanted"), card, 2)

    # --- Council report: why approval is moving ---------------------------------
    report = t.add("report", ["report", "card"], box(), root, 1, disabled=True, lift=200)
    head = t.add("report-head", ["report-head"], box(), report, 2)
    t.add("report-title", ["report-title"], text("Council report"), head, 3)
    t.add("report-spacer", ["spacer"], box(), head, 3)
    t.add("report-close", ["insp-close"], with_button(image("close"), "Close"), head, 3)
    t.add("report-lede", ["report-lede"], text("Heading for 70%"), report, 2)
    t.add("report-worry", ["report-worry"], text("Residents are content."), report, 2)
    for key, label in (("work", "Work for everyone"), ("filled", "Jobs filled"), ("air", "Clean air"),
                       ("credit", "Council in credit"), ("parks", "Parks nearby"), ("growth", "A growing town")):
        row = t.add(f"report-{key}", ["report-row"], box(), report, 2)
        t.add(f"report-{key}-label", ["report-label"], text(label), row, 3)
        t.add(f"report-{key}-spacer", ["spacer"], box(), row, 3)
        t.add(f"report-{key}-value", ["report-value"], text("0"), row, 3)
    t.add("report-foot", ["report-foot"], text("Approval moves a third of the way there each month."), report, 2)

    # --- Dock: the tools ---------------------------------------------------------
    dock = t.add("dock", ["dock", "card"], box(), root, 1)
    for key, label, icon, cost, wants in TOOLS:
        tool = t.add(f"tool-{key}", ["tool", key], with_button(box(), label), dock, 2)
        t.add(f"tool-{key}-icon", ["tool-icon"], image(icon), tool, 3)
        t.add(f"tool-{key}-label", ["tool-label"], text(label), tool, 3)
        t.add(f"tool-{key}-cost", ["tool-cost"], text(cost), tool, 3)
        if wants:
            well = t.add(f"tool-{key}-want", ["want"], box(), tool, 3)
            t.add(f"tool-{key}-want-fill", ["want-fill"], bar(), well, 4)

    # --- The vote: a dialog over a dimmed borough -------------------------------------
    scrim = t.add("scrim", ["scrim"], box(), root, 5, disabled=True, lift=400)
    dialog = t.add("dialog", ["dialog", "card"], box(), scrim, 6)
    t.add("dialog-icon", ["dialog-icon"], image("ballot"), dialog, 7)
    t.add("dialog-title", ["dialog-title"], text("Re-elected", BRAND_FONT), dialog, 7)
    t.add("dialog-text", ["dialog-text"], text("68% of residents voted for you."), dialog, 7)
    t.add("dialog-button", ["dialog-button"], with_button(box(), "Continue"), dialog, 7)
    t.add("dialog-button-label", ["dialog-button-label"], text("Carry on"), "dialog-button", 8)
    return t.entities
