# Working with Sindri: a report from building Borough

Borough is a small city builder made with Sindri as an **external project**:
its own repository, content only (scenes, Decay, Weave, generated assets), built
against one pinned engine commit. This report is what building it was like:
what worked, what got in the way, which engine gaps it found and what would
help most. It is written for the people working on the engine, and kept up to
date as Borough grows.

Each finding says how sure it is: **confirmed** (reproduced, cause known),
**observed** (reproduced, cause not pinned down) or **opinion**.

*Engine pinned at the time of writing:* `909aca8` (main, 26 Nov 2026).

## Summary

The engine's agent-facing tooling is the best part of working with it.
`sindri project new`, `sindri project check`, the Decay checker and above all
`sindri play run` with `expect:` steps turned "does it work?" into a command
with an exit code, so every feature in Borough has a headless test that plays
it, and CI runs them. Weave is close enough to CSS that thinking in web design
works, and the result looks like a real product.

The costs were in the places where the engine is still young: a few Weave
layout behaviours that differ from CSS without saying so, Decay limits that
force verbose workarounds (38 prefab fields, words that cannot live in shared
state), and a lack of 3D instancing in the original engine pin.

## Setting up an external project

**Worked well**

- `sindri project new` writes a project with an `AGENTS.md`, a Claude skill,
  scene and prefab JSON schemas and VS Code settings. The guide's rule, "learn
  the shapes from the engine, never from memory", is the right one: every
  shape I needed was answered by `sindri capabilities …`.
- The external-project pattern (low-tide-3d and mujaffa-remaster did it first)
  works: pin a commit, build `sindri`, `decay-lsp` and `sindri-export` once per
  pin in CI and cache them. A Borough change that touches no engine code never
  waits on an engine build; the first run took about 7 minutes, later ones a
  few.
- `sindri-export` exports a project from outside the engine repository with
  no special handling.

**Friction**

- *Confirmed.* Building the CLI needs ALSA and udev development headers, even
  though the CLI plays headless and makes no sound. Every CI job and fresh
  container pays for an apt install. A feature flag that leaves audio and
  input backends out of `sindri-cli` would remove it.
- *Confirmed.* `--scene` takes a scene's **file name** (`review.scene`), not
  its path from the manifest or its `metadata.name`. The error ("sindri.toml
  lists no scene review") does not say what it expected. Accepting the path
  as written in `sindri.toml`, or listing the names it knows, would help.
- *Opinion.* There is no versioned release to depend on, so "which engine"
  is a commit SHA in a file. That is fine for now; a tag per engine milestone
  would let external projects say what they need.

## Headless play and testing

**Worked well**

- `sindri play run --steps "…"` with `expect:` is the single most useful tool
  here. A failed expectation exits 1 and reports what was there instead, so a
  play run is a test. Borough has twelve, from the toolbar and its trays to
  planning, resizing and moving a road before building it, a first year that
  levels up, services, goals and saves. They caught real regressions while
  rebuilding the interface and the rules.
- `probe:<x>,<y>` says which element a pixel shows and which one a press
  there would reach. It settled in one run that a button was laid out where
  the test pressed, which pointed the search for why it never saw the press
  at the stylesheet's animation (see Weave, 10).
- `click:<id>` presses a laid-out UI element by id, so interface tests do not
  depend on pixel positions. `move`, `down` and `up` drive the world.
- `shot:` and `render capture` work in CI on software Vulkan (Mesa lavapipe),
  so every pull request carries pictures of the game at its sizes.

**Friction**

- *Confirmed.* A board value that no script has written yet is reported as
  "nothing", so `expect:planned=0` fails until a script writes it. Borough
  writes every value once at start. Reporting a `state` field's declared
  starting value would remove the boilerplate.
- *Confirmed.* `click:` takes an entity **id**, while `World.find` in Decay
  takes a **name**. Borough gives UI elements the same id and name to avoid
  thinking about it; one convention for both would be easier.
- *Opinion.* There is no step for a second finger, so two-finger pan and
  pinch cannot be tested headless. A `touch:<id>,<x>,<y>` / `lift:<id>` pair
  would cover them.
- *Confirmed.* Steps are split at whitespace, so `expect:printed=Borough
  opened` becomes two steps and the second fails to parse, printing the whole
  usage text. Quoting, or reading steps from a file one per line, would fix
  it.
- *Confirmed.* Saves work headless: a run keeps its save in memory, and
  `Scene.restart` of the current scene restores from it, so Borough's
  save-and-restore has a play test.

## Decay

**Worked well**

- The checker's messages are precise and say what to write instead
  ("`lowercase` is a property, not a function: write `.lowercase`").
- `state Game { … }` gives a typed, shared board that tests read for free.
- `shared const` across files keeps tool and mood numbers in one place.
- Splitting the game into a model/controller script (`city.decay`) and a view
  script (`hud.decay`) that only renders the board worked cleanly.

**Gaps**

- *Confirmed.* **A function cannot change a `List` or `Map` passed to it**:
  parameters are `let`, and the checker says so clearly ("`marks` is a
  `let`, so it cannot change"). Borough's five maps of floating signs became
  one map keyed by cell and sign, so one function can keep them. Fine once
  known; the guide could say it next to collections.

1. *Confirmed.* **A script reaches a prefab only through an exported field.**
   Borough's City script declares 44 `@export let …: Prefab` fields (one per model) and long
   if-chains to choose among them, all of it generated. A `List<Prefab>`
   export or spawning a project prefab by path would make the catalogue data.
2. *Confirmed.* **Shared `state` holds numbers, flags and enums only.** Every
   message, inspector line and dialog text has to be written into its element
   by id from the script that decides it, and the board carries numbers the
   view styles by. Strings in state would let the view own all its text and
   tests read messages directly.
3. *Confirmed.* **No way to change an entity's model.** A building that grows
   is despawned and its next size spawned. It works; an upgrade animation or a
   stable entity would want the model settable.
4. *Confirmed.* **`decay-lsp --check a.decay b.decay`, run from the project
   root, reports a sibling file's `state` members as unknown**, while
   `--check .`, the same files from inside their directory, and the runtime
   all see them. Borough's CI checks the whole project, which is clean.
5. *Confirmed.* A trailing comma after the last argument of a call
   (`Vec3(a, b, c,)`) is a syntax error. Most languages people come from allow
   it, and generated code produces it.
6. *Confirmed.* **Key names are not checked at compile time.**
   `Input.Keyboard.just_pressed("F9")` passes the checker and then fails the
   script on every frame ("there is no key called `F9`"). The names are a
   closed set the checker could know; a typo is otherwise a runtime crash.
7. *Confirmed.* **`Scene.go` to the scene already playing does nothing**;
   `Scene.restart` is the one that reloads. The docs say so, but only in the
   paragraph after the table; an error or a hint on `go` to the current scene
   would catch it.
8. *Confirmed.* **Two more things the checker accepts and the runtime
   refuses**, every frame: reading another entity's light
   (`World.find("Sun").light.intensity`, "unknown path `light`"), and binding
   a component to a local (`let sky = this.environment; sky.bloom.intensity =
   …`, "unknown path `this.environment`"). Each fails a script on every frame
   until fixed, so a test catches it at once, but the checker could too. A
   script can change only its own entity's light, so Borough's sun has a
   script of its own fed through the board.
9. *Opinion.* **The save API is right for this.** A flat key/value store with
   text means a 24×24 borough is one 1,152-character string, and "nothing
   writes to a disk" keeps saving every change cheap.

## Weave

Weave is the part that most changed what Borough looks like. Design tokens as
custom properties, components as classes, state as classes a script toggles,
flexbox, `@media` for phones upright and on their side, transitions and
`@keyframes`: the interface was built the way a small web app is, and it holds
together at 1280×720, 390×844 and 844×390.

**Differences from CSS that cost time**

1. *Confirmed.* **An element takes its anchor from the outermost ancestor
   that declares one.** A full-screen `.hud` root with a `sindri.ui.shape`
   declares `center`, so every card under it anchors to the middle of the
   screen whatever its own `anchor` says. The root must have no shape, text or
   image. This is documented in the hierarchy source, not in the Weave guide,
   and nothing warns about it. A `project check` warning for an anchor that
   an ancestor overrides would have saved an hour.
2. *Confirmed.* **`text-align` does not move a single line within a wider
   box.** It places lines within the text block, and the block is centred by
   its anchor. To left-align a label, Borough sizes it to its words
   (`width: auto`) and lets the row or column place it at the start.
3. *Confirmed.* **`x` and `y` refuse percentages** ("invalid `x` value
   `-50%`"), so an absolutely positioned child cannot be placed relative to its
   parent's size. Borough keeps meter fills in the flow instead.
4. *Confirmed.* **No way to change an image's picture**, from Weave or Decay.
   An icon that depends on state is two elements, one shown at a time.
5. *Confirmed, fixed in the engine.* **`text-wrap: word` did nothing unless
   the scene had written a `bounds` on the text.** The stylesheet only
   updated a `bounds` array the scene already had; a text that left it to
   its default never got a box to wrap in, so a long message ran off both
   edges of a phone. Fixed in vardirhq/sindri-engine#710. Borough now lets the
   stylesheet provide the text box.
6. *Observed.* **On a portrait screen (390×844), a label sized to its words is
   placed a little left of where it should be, by up to about 18px, and by
   different amounts for labels of the same length.** The same layout at
   844×390 and 1280×720 is exact. It looks like the measured width and the
   drawn width disagree at that size. The council report's rows show it.
   Shrinking the authored font size did not change it. Not yet diagnosed.
7. *Observed, on a real phone.* **A headless capture at the phone's size
   did not match the phone.** At 410×725 the capture fitted the top bar in
   two rows; on the phone (Chrome, Android, same CSS size) its text came out
   wider, approval wrapped onto a third row, the bar overflowed its fixed
   height and the toast below it was drawn under the numbers. The lesson
   Borough took: on phones, give every row of a card its own fixed height
   and never let the layout depend on text width. The engine could help by
   letting a card size itself to its children (`height: fit-content` on a
   wrapping row) and by drawing later siblings over earlier ones whatever
   their depth.
8. *Confirmed.* **Draw order follows each element's `layer`, which Borough
   derives from depth**, so a toast one level deep drew under a stat chip
   four levels deep in another card. Borough now lifts whole overlays
   (toast, cards, dialog) above the bars. A `z-index` that applies to an
   element and everything in it, as in CSS stacking contexts, would make
   this the stylesheet's decision.
9. *Opinion.* There is no `display: none`; hiding is `World.set_active` from
   Decay. That is workable, but a class-driven `hidden` would let the
   stylesheet own visibility the way it owns everything else.
10. *Confirmed.* **An animation that moves `y` replaces the element's own
    `y`, and pressing a child restarts it.** The Build bar rose into place
    with `@keyframes` from one `y` to another; a press on its button
    restarted the animation, the bar jumped away from under the pointer, and
    the release landed on the land, so `Ui.is_pressed` never fired. Borough
    no longer animates anything with a button in it. An animation that
    offsets from the element's place (like CSS `transform: translateY`)
    rather than replacing it, and one that does not restart on `:active`,
    would make entrance animations safe.
11. *Observed.* `@keyframes` inside `@media` passed `project check`, but
    whether they replace the outer ones on a phone was not confirmed, so
    Borough no longer relies on it.
12. *Observed, at engine `7fe6f8a`.* **Text whose font comes from an
    `@font-face` does not draw.** These rules pass `project check`:

    ```
    @font-face { font-family: "Body"; src: url(fonts/Inter.ttf); }
    .hud { font-family: "Body"; }
    ```

    The font is the same file every text component already names. But every
    label under `.hud` disappeared in `play run` and `render capture`, and
    nothing was reported.

    The `src` also resolves against the asset root, not the stylesheet's
    folder: `url(../fonts/Inter.ttf)` from `ui/borough.weave` is refused.
    The refusal is a misleading parse error at the file's last line
    ("expected '{' after selector `@font-face src`"). The likely cause is
    that the `@origin` marker isn't found for a rule at the top of the file,
    so the stylesheet's own path is empty when `src` resolves.

    Borough sets each text's font on its component in `tools/ui.py` instead
    (`docs/interface-design.md`).

13. *Confirmed, at engine `7fe6f8a`.* **The arrow keys move the interface's
    focus, and Enter presses the focused button.** After a click, the
    arrows move focus from button to button, and `Ui.is_pressed` is true for
    the button that Enter presses. Borough also uses the arrows to move its
    cursor and Enter to build. So a play run (or a player) that clicks a tray
    item, moves the cursor up twice and builds pressed the Settings gear
    instead: the `hospital` steps failed when the status strip moved to the
    top left. No button can opt out of focus, and a script can't clear it.
    Borough ignores a press on the gear in a frame where Enter went down.
    Buttons that would do harm when pressed by mistake need the same guard
    until the engine lets a game turn off focus navigation.

## Assets and rendering

- Generating every model in Python and writing GLB with a small writer (copied
  from the engine's `tools/glb.py`) works very well: flat-shaded low-poly
  models import without fuss, and a review scene rendered in CI shows every
  model on every pull request.
- The environment component (ambient occlusion, shadows, tone mapping, fog)
  makes plain coloured boxes look finished, and every field of it, and of a
  light, can be animated from Decay, which made a day cycle a 60-line script.
- *Confirmed.* Embedded base-colour textures in GLBs import and tile as
  their sampler says. Borough's textures are drawn in code as greyscale
  detail multiplied by the material colour, so the palette stays in one
  place.
- *Confirmed gap.* **Model textures are not mipmapped**, so fine detail
  shimmers as the camera pulls back. Borough keeps its textures soft and
  low-contrast because of it.
- *Confirmed.* A material can glow (emissive) but nothing at runtime can
  change it, so windows cannot be switched on at dusk. Borough gives windows
  a faint constant glow that daylight drowns and the night, with bloom,
  shows.
- *Adopted.* [Sindri PR #713](https://github.com/vardirhq/sindri-engine/pull/713)
  batches compatible imported GLBs in the color and shadow passes. Borough's
  repeated buildings, roads, walkers and cars use it automatically. See the
  [crowd benchmark](crowd-benchmark.md) for the draw counts. Physical phone
  frame rates still need measurement.

## The exported page

- *Confirmed.* **The page's build stamp sits in the bottom-right corner over
  the game**, with pointer events on, and prints the whole `--build-id` it
  is given. Borough passed a full 40-character commit hash, which ran across
  its tool dock. It now passes seven characters and keeps the dock clear of
  the corner. The stamp is worth keeping; fading it after a few seconds, or
  putting it in the error panel and the console only, would keep it out of
  the game.

## Recommendations, most useful first

1. **Measure town and crowd performance on phones.** Use imported model
   instancing and the crowd benchmark to decide how far to grow the map.
2. **Prefabs as data in Decay:** a `List<Prefab>` export or spawn-by-path.
3. **Strings in shared `state`.**
4. **Fix or document the Weave differences above**, especially the anchor
   inheritance rule, and warn about it in `project check`.
5. **A headless step for touches**, so multi-touch can be tested.
6. **An audio-free build of `sindri-cli`** for CI and agents.
7. **Report a `state` field's starting value on the board** before any script
   writes it.
8. **Stacking for UI**: a `z-index` that lifts an element and its subtree, so
   overlays are the stylesheet's to order.
9. **Entrance animations that offset rather than replace** an element's
   position, and that a press does not restart.
