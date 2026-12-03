# Designing the interface

How Borough's interface goes from a design to the game. It was first done for
the "civic storybook" look, which replaced the plain dev-style cards in
December 2026. Follow the same steps for the next redesign or for a new
screen.

## The look

- **Surfaces** are cream paper (`--paper`, `--paper-2`) with a 2px `--line`
  border. Each sits on one hard shadow with no blur (`0px 5px 0px var(--shadow)`),
  like a printed card on a table.
- **Civic green** (`--accent`, `--accent-dark`, `--accent-deep`) marks what
  acts: the primary button, the chosen tool and the office's header band.
- **Seal gold** (`--gold`) is the council's mark: the seal on the title and in
  the planning office, the toast's medallion, and Call meeting.
- **Medallions** (`.medal`) are round badges that an icon sits in. Service
  colours (`--power`, `--water`, `--service`, ...) stay as they were.
- **Type:**
  - Alegreya Sans Bold (`BRAND_FONT`) for names: the title, card titles and
    the agenda item.
  - Inter for everything else.
- **Pressable things** move: `:hover` darkens them a step, `:active` uses
  `--press`, and a primary button's shadow shrinks when it is pressed.

The tokens are on `.hud` in `assets/ui/borough.weave`. Change a colour there,
not in a rule.

## 1. Design it as a page

Draw the screens as plain HTML and CSS: the title menu, the play screen, and
the panel being changed. Draw each one at 1280×720 and at 390×844, and add a
sheet of the parts (palette, type, buttons in every state, chips, panels). The
proposal for the current look was a Design canvas artifact made this way. A
canvas, or any HTML page, works because a reviewer can open it in a browser
and comment on it.

Draw only what Weave can build, so that the design survives the translation:

- One `box-shadow` per element, and no `inset`.
- Gradients with at most three stops.
- Lengths in `px`, `%`, `vw` or `vh` (no `em`). `calc()` and `min()` work.
- Flex and grid (`repeat(n, 1fr)`; no `minmax` or named areas).
- No scrolling and no clipping. A panel shows a page of items, not a list
  that scrolls.
- Icons as flat glyphs that a tint can colour (`tools/icons.py` draws them).
  No photographs and no emoji.
- Text at 4.5:1 contrast or better against its surface.

`sindri capabilities weave` lists every property; one that isn't listed is
ignored.

## 2. Translate it into the tree and the stylesheet

The design is a reference, not code to paste. Borough's interface already has
an element tree whose ids the scripts bind, so a redesign restyles that tree.
It does not replace it.

- **Structure** goes in `tools/ui.py`. Add only the elements that the design
  needs and the tree lacks, such as a medallion wrapper around an icon, the
  title's plaque and tagline, or the region grid. Keep every existing id:
  `hud.decay`, `city.decay` and `launcher.decay` find elements by id, and the
  play tests click them by id.
- **Looks** go in `assets/ui/borough.weave`. Change the tokens first, then the
  rules for each component, and keep each rule's size and position unless the
  design moves it. Every new class needs a rule (`tests/test_interface.py`
  checks this).
- **Fonts** are set on the text component in `tools/ui.py`
  (`text(words, BRAND_FONT)`), not with `font-family` in Weave. In the pinned
  engine, text whose font comes from an `@font-face` doesn't draw. See the
  Weave section of `docs/working-with-sindri.md`.
- **New icons** are a function in `tools/icons.py` plus an entry in `ICONS`.
  Run `python3 tools/icons.py`.
- **Words that Decay writes** (a Continue button's detail line, a tile's
  status) are set by the script that owns the screen. Shared state stays
  numbers only.

Regenerate the scenes after changing the tree: `python3 tools/scene.py`.

Things the engine does differently from a browser, met while building the
council's sheet:

- **A position names the element's middle.** `anchor` picks the screen
  point; `x` and `y` place the element's centre from it, and a positive `y`
  moves it up. A card of known size is easy (`anchor: right; x: -250px` for
  a 468px sheet 16px from the edge). Something sized to its contents, like
  the status strip, goes in a full-width flex column (`.topstack`) that lines
  it up instead.
- **Only a shape has a background.** A chip is a box with a text inside it,
  not a styled text.
- **Weave can't change a picture.** An element that shows one of several
  icons (an option's kind, a pill's category) holds one image per icon, and
  Decay shows the one that applies (`OPTION_ICONS` and `RECORD_ICONS` in
  `tools/ui.py`, numbered the same in `city.decay`).
- **Inter has no arrows** (→, ‹, ›). Write "to", or draw a chevron icon.
- **Hidden things leave the layout** when Decay deactivates them, so a card
  that drops its second option can widen the first (`.single`).
- **Children of a plain box sit in its middle.** Give a pane `display: flex;
  direction: column; align-items: start` so its content starts at the top.

`sindri import html PAGE.html --out DIR` can turn a page into a scene and a
stylesheet. It is useful for a new, self-contained screen. For a screen that
exists, it gives you an element tree to read, not one to keep: it knows
nothing of the ids the scripts bind, and it skips `<img>`.

## 3. Look at it, and compare it with the design

```bash
tools/look.sh                      # target/look/<size>-<screen>.png
```

The script photographs the title, a building tray, the report and a council
meeting at 1280×720, 390×844 and 844×390. Open the pictures next to the design.
Fix what differs, and fix anything the design didn't foresee, such as a
transition caught mid-way or a word that wraps.

For a single screen, use `sindri render capture` or a `shot:` step in
`sindri play run`. For an element's computed style, use
`sindri style show --id ID`.

## 4. Check it

```bash
sindri project check --format json     # ok: true
python3 tests/check_hud_layout.py sindri
python3 -m unittest discover -s tests
tests/play.sh sindri
```

`check_hud_layout.py` is the one that a restyle usually breaks. It holds the
status strip to one row and at most 380px wide, and it checks that every
control stays inside its card at each size. Thicker borders, medallions and
taller headers all take space:

- **Phone (≤ 760px wide):** take the space back in that size's `@media` rule.
  Don't give up the look everywhere for one size.
- **Below 350px:** the status medallions fold back to bare glyphs.
- **Landscape:** the council uses a compact header, hides the minutes'
  chips, and stacks its option cards as rows.
