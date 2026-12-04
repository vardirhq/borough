# AGENTS.md

Guidance for coding agents working on Borough. Read it before changing
anything. The repository's files and the pinned engine are authoritative over
anything remembered from earlier sessions.

## What this is

Borough is a small city builder for the Sindri engine, made to be played on a
phone as much as at a desk: plan with a finger, confirm with Build, pan with
two. You lay roads, zone land for homes, shops and works, and the borough
grows where its zones are wanted; utilities, services and leisure decide how
happy residents are and how tall it grows. It is a calm builder: there is no
way to lose. Levels open new buildings, and goals suggest what to try next. `docs/plan.md` is the design and the order of work; read it before
changing how the game plays.

It is an **external project**: nothing in the engine depends on it. CI builds
the engine's tools at the commit in `.sindri-engine` and checks, plays and
exports the game against them. A gap in the engine is fixed in
`vardirhq/sindri-engine`, as a general capability, and then the pin is bumped
here in its own pull request.

## Layout

- `assets/` is the asset root. Asset paths in scenes, prefabs and scripts are
  relative to it (`models/buildings/homes-1-1.glb`).
- `assets/scripts/*.decay`: `city.decay` is the model and controller (land,
  tools and the build menu, plans and Undo, coverage, growth, money,
  happiness, levels, goals, the inspector's words, and the planning office:
  developers' districts, issues and planners, council meetings and
  commissioning);
  `hud.decay` is the view, drawing the board into the interface; `camera.decay`
  the camera.
- `assets/ui/borough.weave` is the interface's stylesheet; `tools/ui.py` is
  its element tree; `tools/icons.py` draws its icons.
- `City` advances the saved clock. `Sky` (on the environment) reads the time
  and sets the sky's colours. `Sun` (on the sun) turns and tints its own
  light. A script can only change its own entity's light, and environment
  fields must be written as full `this.environment.…` paths.
- `tools/textures.py` draws surface textures as greyscale detail; the GLB
  multiplies them by the material's colour. Keep them soft: the engine does
  not mipmap model textures, so busy detail shimmers. Their PNGs use stored
  deflate blocks so the committed models stay byte-identical everywhere.
- `assets/menu.scene` is the title menu, `assets/borough.scene` hosts 48×48 regions,
  and `assets/classic.scene` hosts the original 24×24 town. `review.scene` shows every model;
  `stress.scene` is the land built up at its densest.
- `tools/buildings.py` generates every model and its prefab;
  `tools/scene.py` generates the scenes. **Never edit generated files by
  hand**: models, prefabs, `catalogue.json` and the generated scenes.
- `tests/test_buildings.py` holds the generator's contract;
  `tests/play/*.steps` are headless play runs with `expect:` checks, run by
  `tests/play.sh`.

## Making buildings

Buildings are code, not modelling. A zone (homes, shops, works), a density
(1 to 3) and a variant name a model; its builder in `tools/buildings.py` makes
it from boxes, wedges and cylinders, seeded by its name so it never changes by
accident.

- Colours come from `MATERIALS`; add a colour there, never inline.
- One-cell buildings stay inside the 0.86 footprint; larger buildings fit
  their specified two- or four-cell footprint. All stand on y = 0 and face -Z.
  Tests check these bounds and that single-cell density grows taller.
- After changing the generator: `python3 tools/buildings.py && python3
  tools/scene.py`, then `python3 -m unittest discover -s tests`. Commit the
  regenerated files; CI fails when they are stale.
- A new model the game spawns needs an `@export let` field in
  `scripts/city.decay` named like the model (`homes-1-1` → `homes_1_1`);
  `tools/scene.py` fills it from the catalogue.
- Reuse model assets where it fits the art. Sindri automatically instances
  compatible opaque draws of the same GLB in the color and shadow passes.
- Look at the result: `sindri render capture --scene review.scene --size
  1600x1000 --steps "wait:0.1" --out review.png`. CI uploads the same picture.

## The interface

Think of it as a small web app. `tools/ui.py` is the DOM: elements, nesting,
ids, classes and placeholder words. `assets/ui/borough.weave` is the CSS:
every size, colour, gap and layout, design tokens as `--variables` on `.hud`,
and the phone layouts as `@media` rules at the end. Decay never places or
sizes an element; it sets words (`Ui.set_text`), meters (`Ui.set_fill`),
state classes (`Ui.set_class`: `.selected`, `.locked`, `.warn`, `.danger`) and
shows or hides whole elements (`World.set_active`).

- Read `sindri capabilities weave-guide` before writing Weave; it is close to
  CSS but not the same.
- The `.hud` root must declare no shape, text or image: an element anchors to
  the outermost ancestor that declares an anchor, so a root with a shape pins
  every card to the middle of the screen.
- `text-align` only places lines within a text block; a single line is
  placed by its box. Left-align a line by sizing it to its words
  (`width: auto`) in a row or a column with `align-items: start`.
- A meter is a well with its fill image in the flow at full size; Decay sets
  how much draws.
- Give a class a rule when you add it; `tests/test_interface.py` checks.
- Look at every change at three sizes: `--size 1280x720`, `390x844` (phone
  upright) and `844x390` (phone on its side). `tools/look.sh` photographs the
  main screens at all three.
- A redesign goes design page → `tools/ui.py` and `borough.weave` → look →
  check, keeping every id; `docs/interface-design.md` is the process and the
  current look's tokens. Fonts are set on the text component
  (`BRAND_FONT`), not with Weave's `font-family`.
- Shared `state` holds numbers, flags and enums only, so words go straight
  into their element and the board carries what the HUD styles by.

## Saves

The original borough uses `borough.*` keys. The larger regions use independent
`borough.valley.*`, `borough.coast.*`, and `borough.lakes.*` keys. The launcher
remembers the last region under `borough.selected_world`. Starting over in a
region (hold its tile on the title) blanks that town's `land` and `land.v2`
and bumps a counter at `<base>town` (e.g. `borough.coast.town`); a counter of
N moves the region's keys to `<base>t<N>.` (`region_save_prefix` in
`terrain.decay`), so the new town also gets a new seed. Save has no per-key
delete, so the old town's other keys stay orphaned. Within each region,
`land.v2` encodes the complete map for its fixed dimensions. Larger regions
use three base-36 job-address digits and a larger school-address field. `borough.land.v2` contains a
version character, the two-character kind/size record for each cell, and one
footprint character per cell. The original `borough.land` is retained as a
recovery copy and is read when no versioned save exists. New saves validate
footprint membership before restoring. Older digit-only kind encodings remain
readable; variants are derived from cells. In a play run the save lives in
memory; key `L` restarts the scene and restores it.

## Gameplay scripts

- Shared state is the `state Game` block in `city.decay`; every value in it
  is on the board `sindri play run` reports, which is what tests read.
- Check scripts from the project root: `decay-lsp --check .` (from a Sindri
  checkout, `cargo run -q -p decay-lsp -- --check ../borough`). Listing files
  one by one can report a sibling's `state` as missing; that is a checker bug,
  not yours.
- Prove behaviour with a play run, not the checker alone. Add a
  `tests/play/<name>.steps` file for anything a player can do. `click:` takes
  an entity **ID** (`tool-homes`), not its name. The long keyboard runs are
  written by `tests/play/make_steps.py`; edit that, not their output.
- A step is split at spaces, so an `expect:printed=` value cannot hold one.
- Key names are checked only when the key is read: a name the engine does
  not know (`F9`) fails the script every frame at runtime, not in the checker.
- Run them all: `tests/play.sh path/to/sindri`.

## Engine pin

`.sindri-engine` holds one commit of `vardirhq/sindri-engine`. Bump it in a
pull request of its own, after the engine change it needs has merged, and fix
what the new engine breaks in the same pull request.

## Learn the shapes from the engine, never from memory

Sindri is not in your training data the way older engines are, and a guess
is usually a field the engine silently ignores. Ask the binary, which answers
for the engine you are building against:

```bash
sindri capabilities                 # what can be asked
sindri capabilities components      # every component: fields, defaults, meanings
sindri capabilities scene           # JSON Schema for a .scene (prefab: .prefab)
sindri capabilities decay           # the script API, with types
sindri capabilities decay-language  # the language itself
sindri capabilities weave           # every style property
sindri capabilities decay-guide     # how to write Decay, with examples: read before the first script
sindri capabilities weave-guide     # how to write Weave: selectors, cascade, layout, animation
```

`.sindri/scene.schema.json` and `.sindri/prefab.schema.json` are the same
schemas, so an editor validates scenes as you write them. After upgrading
Sindri, write them again with `sindri capabilities scene >
.sindri/scene.schema.json` (and `prefab`).

## Find your way without reading everything

Scenes are long files. Ask about them instead of reading them whole:

```bash
sindri project overview                       # scenes, prefabs, scripts, components in use
sindri scene outline --scene main             # a scene as a tree, one line an entity
sindri entity find --component sindri.sprite  # or --name, --script, --prefab, --scene
sindri entity show --id player                # one entity exactly as written
sindri asset uses --asset textures/hero.png   # everything naming a file, before moving it
```

## Write Decay and Weave against the engine

```bash
sindri script api Physics                     # one name in the API, with its members
sindri script check --file draft.decay        # compile a draft against this project
sindri style match --selector ".hud .button"  # what a selector reaches
sindri style show --id score                  # why an element looks as it does
```

## Check, then look

After every change:

```bash
sindri project check --format json
```

reads every scene, prefab, script and stylesheet as a run does and reports
each problem with a stable `code`, its file, and its line or entity. Fix all
errors before going on; `ok` is false while any remain.

A clean check is not a working game. Play it and look:

```bash
sindri play run --steps "wait:1 hold:D wait:0.5 release:D shot:moved" --track player --format json
sindri render capture --out shot.png --steps "wait:1"
```

`play run` plays headless at a fixed 60 steps a second with scripted input
(`sindri help` lists the steps) and reports the shared board, where each
`--track`ed entity ended up, and what scripts printed and failed, by frame.
`shot` steps and `render capture` write pictures: open them and check that
what you meant is on the screen.

## Keep

- Entity ids stable: scripts, parents and prefab overrides name entities by
  them.
- `editor` blocks as they are; they are the editor's, and runtimes ignore
  them.
- Scenes in their canonical form: the editor writes them back byte for byte,
  so your diffs and its saves do not fight.

## Without a shell

`sindri mcp install` registers it with your agent (`--client claude`,
`claude-desktop`, `cursor`, `vscode` or `codex`). `sindri mcp` serves the
same commands as read-only MCP tools
(`project_check`, `play_run`, `capture`, `capabilities`), answering with the
same JSON and with pictures inline.
